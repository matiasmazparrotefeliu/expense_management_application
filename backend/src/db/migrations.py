"""Programmatic Alembic runner applied at application startup.

Pattern adapted from the Smart Retail Platform (`backend/verify_db_schema.py`):
`main.py` (local runs and imports) and `scripts/entrypoint.py` (Docker) call
`MigrationRunner.sync_schema()`, which keeps the persisted schema in sync with
the ORM models and never relies on regenerating the database file:

1. Databases created by the old `create_all` bootstrap hold the app tables but
   no `alembic_version` row: they are adopted with `command.stamp("head")`.
2. `command.upgrade("head")` applies the pending revisions recorded in
   `alembic/versions/`; an orphaned `alembic_version` row (a revision file that
   no longer exists) is recovered with `command.stamp("head")` too.
3. `compare_metadata` diffs the ORM models against the reflected live schema;
   differences trigger an automatic `auto sync schema <timestamp>` revision
   that is generated and applied right away, so the schema follows new model
   changes without regenerating the database.

Pure type changes are excluded from the sync (`compare_type=False`): SQLite
reflects `Enum` columns as plain `VARCHAR`, so type comparison would flag
constant false positives and regenerate the same migration on every startup.
Type adjustments (e.g. Numeric precision) must go through a reviewed manual
`alembic revision --autogenerate` instead.

The CLI (`cd backend && alembic ...`) shares `backend/alembic.ini` and resolves
the URL through `src.db.config` inside `alembic/env.py`.
"""

import os
import sys
from datetime import datetime

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.util import CommandError
from sqlalchemy import inspect

from .. import models as app_models  # noqa: F401  (registers all tables on Base.metadata)
from .config import Base, db_url, engine


class MigrationRunner:
    """Applies pending Alembic migrations and keeps the schema in sync with the ORM models."""

    def __init__(self, backend_dir: str | None = None) -> None:
        """Optional `backend_dir` override for tests; defaults to this file's
        package root (`backend/`)."""
        self._backend_dir = backend_dir or os.path.dirname(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        )

    def _build_config(self) -> Config:
        """Point Alembic at this backend's script directory and database URL.

        `script_location` is always set absolute so invoking the runner from any
        working directory resolves `alembic/` correctly."""
        config = Config(os.path.join(self._backend_dir, "alembic.ini"))
        config.set_main_option(
            "script_location", os.path.join(self._backend_dir, "alembic")
        )
        # '%' must be doubled: configparser treats a bare '%' as an
        # interpolation marker (Render URLs often carry %XX escapes).
        config.set_main_option("sqlalchemy.url", db_url.replace("%", "%%"))
        return config

    def sync_schema(self) -> None:
        """Adopt or upgrade the database, then close any model drift.

        `upgrade head` must complete before the comparison: Alembic requires
        the database to sit at `head` before allowing `revision --autogenerate`."""
        config = self._build_config()
        self._stamp_legacy_schema(config)
        self._apply_upgrades(config)
        self._sync_from_models(config)

    def upgrade_pending(self) -> None:
        """Apply only the pending migrations (`upgrade head`, no comparison)."""
        config = self._build_config()
        self._stamp_legacy_schema(config)
        self._apply_upgrades(config)

    def _stamp_legacy_schema(self, config: Config) -> None:
        """Adopt databases created before Alembic (the old `create_all` bootstrap).

        They hold the app tables but no `alembic_version` row; stamping `head`
        marks the mirrored initial revision as applied so `upgrade` does not try
        to recreate the existing tables."""
        inspector = inspect(engine)
        if inspector.has_table("alembic_version") or not any(
            inspector.has_table(table_name) for table_name in Base.metadata.tables
        ):
            return
        print("Pre-Alembic schema found (no alembic_version); stamping head to adopt it.")
        command.stamp(config, "head")

    def _apply_upgrades(self, config: Config) -> None:
        """Run `upgrade head`, recovering an orphaned `alembic_version` row.

        When the recorded revision no longer exists in `alembic/versions/`,
        `command.stamp(..., purge=True)` clears the stale rows and marks `head`:
        a plain stamp re-resolves the recorded revision and raises the same
        "Can't locate revision" error (as seen on Render prod). Missing tables
        and columns are regenerated afterwards by the model drift sync."""
        try:
            command.upgrade(config, "head")
        except CommandError as exc:
            if "Can't locate revision" not in str(exc):
                raise
            print(
                "WARNING: alembic_version points to a revision that no longer exists; "
                "purging the version table and stamping head so the schema sync can "
                "restore the missing pieces.",
                file=sys.stderr,
            )
            command.stamp(config, "head", purge=True)

    def _sync_from_models(self, config: Config) -> None:
        """Generate and apply an automatic revision when models drift from the DB."""
        diffs = self._schema_diffs()
        if not diffs:
            print("No differences between the ORM models and the database schema.")
            return
        print("Differences detected between the ORM models and the database:")
        for diff in diffs:
            print(f"  - {diff}")
        message = f"auto sync schema {datetime.now():%Y%m%d_%H%M%S}"
        print(f"Generating migration: {message}")
        command.revision(config, autogenerate=True, message=message)
        print("Applying the generated migration (upgrade head).")
        command.upgrade(config, "head")

    def _schema_diffs(self) -> list:
        """Compare `Base.metadata` against the reflected schema (types excluded).

        `compare_type=False` avoids SQLite's Enum-to-VARCHAR reflection false
        positives; pure type adjustments are handled by manual autogenerated
        revisions instead."""
        with engine.connect() as connection:
            migration_context = MigrationContext.configure(
                connection, opts={"compare_type": False}
            )
            return compare_metadata(migration_context, Base.metadata)
