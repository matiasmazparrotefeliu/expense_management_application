"""Alembic migration environment.

The connection URL comes from `src.db.config` (env-var priority `DB_URL` ->
`DATABASE_URL` and the per-driver normalization already applied there), so the
CLI and the programmatic runner never diverge from the application engine.
`target_metadata` points to the shared declarative `Base`; importing `src.models`
registers every table on the metadata so `--autogenerate` compares the ORM
models against the live schema. `render_as_batch` is required: SQLite cannot
ALTER most column attributes, so Alembic rewrites the table in a batch block.
"""

from logging.config import fileConfig
import sys
from pathlib import Path

from alembic import context
from sqlalchemy import engine_from_config, pool

# sys.path: los scripts de migración y `MigrationRunner` importan `src.*`, que
# exige `backend/` en el path tanto si Alembic corre como CLI (local) como si es
# invocado programáticamente por la app; la raíz del repo también se inserta por
# consistencia con los imports `backend.main` de los tests.
BACKEND_DIR = Path(__file__).resolve().parents[1]
for path_ in (str(BACKEND_DIR.parent), str(BACKEND_DIR)):
    if path_ not in sys.path:
        sys.path.insert(0, path_)

from src.db.config import Base, db_url
from src import models as app_models  # noqa: F401  (registers all tables on Base.metadata)

config = context.config
# '%' must be doubled: configparser treats a bare '%' as an interpolation
# marker and Render URLs often carry %XX escapes.
config.set_main_option("sqlalchemy.url", db_url.replace("%", "%%"))

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Ejecuta migraciones en modo 'offline' (sin conexión)."""
    context.configure(
        url=db_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        # compare_type off: SQLite reflects Enum columns as plain VARCHAR, so
        # type comparison flags constant false positives (see src.db.migrations).
        compare_type=False,
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Ejecuta migraciones en modo 'online' (con conexión)."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            # compare_type off: SQLite reflects Enum columns as plain VARCHAR, so
            # type comparison flags constant false positives (see src.db.migrations).
            compare_type=False,
            render_as_batch=True,
            transaction_per_migration=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
