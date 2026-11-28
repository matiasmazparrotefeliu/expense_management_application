'use client';

import { useCallback, useEffect, useMemo, useState } from 'react';
import { useRouter } from 'next/navigation';
import { getMonthlySummary, saveBudgetLimit, deleteBudgetLimit } from '@/api/budgetApi';
import { getActivePeriods } from '@/api/operationsApi';
import type { MonthlySummary } from '@/types/budget';
import type { ActivePeriod } from '@/types/operation';
import { backendDetail } from '@/utils/apiErrors';
import { Button } from '@/components/common/Button/Button';
import { DollarRateSelector, DollarRateUnavailable } from '@/components/common/DollarRate';
import { AccountSelectField } from '@/components/dashboard/AccountSelectField';
import { useData } from '@/features/data/DataProvider';
import { useDollarQuote } from '@/hooks/useDollarQuote';
import { toUsd } from '@/utils/dollar';
import { PeriodSelector } from '@/components/reports/PeriodSelector';
import { SummaryCards } from '@/components/reports/SummaryCards';
import { GlobalLimitCard } from '@/components/reports/GlobalLimitCard';
import { CategoryBreakdown } from '@/components/reports/CategoryBreakdown';
import { ROUTES } from '@/utils/constants';

/** Monthly salary vs expenses analytics (`/reports/monthly`, RF-01 a RF-04).
 * Everything is scoped to the selected account — the summary, the active
 * periods and the spending caps receive its `account_id`, which keeps every
 * total in a single currency (each operation snapshots its account's currency).
 * Owns the fiscal-period selection — driven by the account's actual operations
 * — and refetches the authoritative summary on every period/account change or
 * limit mutation. */
export default function MonthlyReportView() {
  const router = useRouter();
  const { accounts, loading: loadingData, selectedAccountId, selectAccount } = useData();
  const selectedAccount = accounts.find((a) => a.id === selectedAccountId) ?? null;

  const [period, setPeriod] = useState(() => {
    const now = new Date();
    return { year: now.getFullYear(), month: now.getMonth() + 1 };
  });
  const [periods, setPeriods] = useState<ActivePeriod[]>([]);
  const [summary, setSummary] = useState<MonthlySummary | null>(null);
  const [periodSummaries, setPeriodSummaries] = useState<Record<string, MonthlySummary>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const isArs = summary?.currency === 'ARS';
  const { quotes, selectedRateType, selectedQuote, setSelectedRateType, error: dollarError } =
    useDollarQuote(isArs);

  const loadSummary = useCallback(async (
    selectedYear: number,
    selectedMonth: number,
    accountId: number
  ) => {
    setLoading(true);
    setError(null);
    try {
      const data = await getMonthlySummary(selectedYear, selectedMonth, accountId);
      setSummary(data);
    } catch (err) {
      setError(backendDetail(err, 'No se pudo cargar el resumen mensual'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (selectedAccountId !== null) {
      loadSummary(period.year, period.month, selectedAccountId);
    }
  }, [period, selectedAccountId, loadSummary]);

  // The period selector is data-driven (`GET /operations/active-periods?account_id=`,
  // scoped to the account): when the current month shows no operations on it,
  // the view falls back to its most recent active period. A failing load keeps
  // the current-month selection as the graceful default (the summary already
  // surfaces its own error state).
  useEffect(() => {
    if (selectedAccountId === null) return;
    let cancelled = false;
    (async () => {
      try {
        const now = new Date();
        const available = await getActivePeriods(selectedAccountId);
        if (cancelled) return;
        setPeriods(available);
        if (available.length === 0) return;
        const current = available.find(
          (p) => p.year === now.getFullYear() && p.month === now.getMonth() + 1
        );
        const target = current ?? available[0];
        setPeriod((prev) => (prev.year === target.year && prev.month === target.month ? prev : target));
      } catch {
        // keep the current-month selection; the summary state covers the error.
      }
    })();
    return () => { cancelled = true; };
  }, [selectedAccountId]);

  // Savings accumulation (RF-02..RF-05): one summary per active period is
  // cached so the card can sum only the positive months up to the selected
  // period — no refetch on period switches, only on account/periods changes.
  // A failing fetch leaves the cache empty (the card falls back to the
  // account's initial savings).
  useEffect(() => {
    if (selectedAccountId === null || periods.length === 0) {
      setPeriodSummaries({});
      return;
    }
    let cancelled = false;
    (async () => {
      try {
        const summaries = await Promise.all(
          periods.map((p) => getMonthlySummary(p.year, p.month, selectedAccountId))
        );
        if (cancelled) return;
        const byPeriod: Record<string, MonthlySummary> = {};
        periods.forEach((p, index) => {
          byPeriod[`${p.year}-${p.month}`] = summaries[index];
        });
        setPeriodSummaries(byPeriod);
      } catch {
        if (!cancelled) setPeriodSummaries({});
      }
    })();
    return () => { cancelled = true; };
  }, [periods, selectedAccountId]);

  const initialSavings = selectedAccount?.accumulated_base_balance ?? 0;

  // Accumulated savings up to the selected period inclusive: the initial
  // savings plus every month whose available money is strictly positive.
  // Months at or below zero neither add nor subtract (RF-03).
  const accumulatedSavings = useMemo(() => {
    return periods.reduce((total, p) => {
      const isUntilSelected =
        p.year < period.year || (p.year === period.year && p.month <= period.month);
      if (!isUntilSelected) return total;
      const net = periodSummaries[`${p.year}-${p.month}`]?.net_available ?? 0;
      return net > 0 ? total + net : total;
    }, initialSavings);
  }, [periods, periodSummaries, period, initialSavings]);

  const monthContribution = useMemo(() => {
    const net = periodSummaries[`${period.year}-${period.month}`]?.net_available ?? 0;
    return net > 0 ? net : 0;
  }, [periodSummaries, period]);

  // USD equivalent of the accumulated savings (RF-02): ARS accounts only and
  // zero for non-positive amounts, divided by the selected quote's selling
  // value. Recomputes on account, period or quote change.
  const usdEquivalent = useMemo(() => {
    if (!isArs || !selectedQuote) return null;
    return toUsd(accumulatedSavings, selectedQuote);
  }, [isArs, selectedQuote, accumulatedSavings]);

  const handlePeriodChange = useCallback((year: number, month: number) => {
    setPeriod((prev) => {
      // Only months with operations exist in the selector; switching to a year
      // where the current month had no operations jumps to the most recent
      // active month of that year.
      const monthsOfYear = periods
        .filter((p) => p.year === year)
        .map((p) => p.month)
        .sort((a, b) => b - a);
      if (monthsOfYear.length > 0 && !monthsOfYear.includes(month)) {
        return { year, month: monthsOfYear[0] };
      }
      if (prev.year === year && prev.month === month) return prev;
      return { year, month };
    });
  }, [periods]);

  const handleSetGlobalLimit = useCallback(async (amount: number) => {
    await saveBudgetLimit({
      account_id: selectedAccountId!,
      category_id: null,
      amount,
      month: period.month,
      year: period.year,
    });
    await loadSummary(period.year, period.month, selectedAccountId!);
  }, [selectedAccountId, period, loadSummary]);

  const handleRemoveGlobalLimit = useCallback(async () => {
    const limitId = summary?.global_limit?.id;
    if (limitId !== undefined) {
      await deleteBudgetLimit(limitId);
    }
    await loadSummary(period.year, period.month, selectedAccountId!);
  }, [summary, selectedAccountId, period, loadSummary]);

  const handleSetCategoryLimit = useCallback(async (categoryId: number, amount: number) => {
    await saveBudgetLimit({
      account_id: selectedAccountId!,
      category_id: categoryId,
      amount,
      month: period.month,
      year: period.year,
    });
    await loadSummary(period.year, period.month, selectedAccountId!);
  }, [selectedAccountId, period, loadSummary]);

  const handleRemoveCategoryLimit = useCallback(async (categoryId: number) => {
    const limitId = summary?.categories.find((row) => row.category_id === categoryId)?.limit?.id;
    if (limitId !== undefined) {
      await deleteBudgetLimit(limitId);
    }
    await loadSummary(period.year, period.month, selectedAccountId!);
  }, [summary, selectedAccountId, period, loadSummary]);

  if (loadingData) {
    return <div className="min-h-screen flex items-center justify-center bg-gray-50">Cargando resumen…</div>;
  }

  if (selectedAccountId === null) {
    return (
      <div className="min-h-screen bg-gray-50 py-8 px-4 sm:px-6 lg:px-8">
        <div className="max-w-5xl mx-auto">
          <div className="flex items-center justify-between mb-6">
            <h1 className="text-2xl font-bold text-gray-900">Resumen mensual</h1>
            <Button
              type="button"
              variant="secondary"
              onClick={() => router.push(ROUTES.DASHBOARD)}
              className="w-auto"
            >
              Volver
            </Button>
          </div>
          <div className="bg-white rounded-lg shadow p-6 text-center text-gray-600">
            Aún no tenés cuentas. Creá una para ver el resumen mensual.
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50 py-8 px-4 sm:px-6 lg:px-8">
      <div className="max-w-5xl mx-auto">
        <div className="flex items-center justify-between mb-6">
          <h1 className="text-2xl font-bold text-gray-900">Resumen mensual</h1>
          <Button
            type="button"
            variant="secondary"
            onClick={() => router.push(ROUTES.DASHBOARD)}
            className="w-auto"
          >
            Volver
          </Button>
        </div>

        {/* Unified control bar: account + period, every result on the page is
            scoped to this pair. Vertical stack below `lg`, single aligned line
            on wide screens. */}
        <div className="bg-white rounded-lg shadow p-4 sm:px-6 sm:py-5 mb-6">
          <div className="flex flex-col gap-4 lg:flex-row lg:items-center">
            <div className="lg:w-72 lg:shrink-0">
              <AccountSelectField
                id="report-account"
                accounts={accounts}
                value={selectedAccountId}
                onChange={selectAccount}
              />
            </div>
            <PeriodSelector period={period} periods={periods} onPeriodChange={handlePeriodChange} />
            {isArs && (
              <div className="lg:ml-auto">
                {dollarError ? (
                  <DollarRateUnavailable />
                ) : (
                  <DollarRateSelector
                    quotes={quotes}
                    value={selectedRateType}
                    onChange={setSelectedRateType}
                  />
                )}
              </div>
            )}
          </div>
        </div>

        {error ? (
          <div className="bg-white rounded-lg shadow p-6 text-center text-red-600">{error}</div>
        ) : summary ? (
          <>
            <SummaryCards
              summary={summary}
              accumulatedSavings={accumulatedSavings}
              monthContribution={monthContribution}
              initialSavings={initialSavings}
              usdEquivalent={usdEquivalent}
              usdQuote={selectedQuote}
            />

            <GlobalLimitCard
              key={summary.global_limit?.id ?? 'no-global-limit'}
              limit={summary.global_limit}
              onSaveLimit={handleSetGlobalLimit}
              onRemoveLimit={handleRemoveGlobalLimit}
            />

            <CategoryBreakdown
              categories={summary.categories}
              onSaveCategoryLimit={handleSetCategoryLimit}
              onRemoveCategoryLimit={handleRemoveCategoryLimit}
            />
          </>
        ) : (
          <div className="bg-white rounded-lg shadow p-6 text-center text-gray-600">
            No hay datos para el periodo seleccionado.
          </div>
        )}
      </div>
    </div>
  );
}
