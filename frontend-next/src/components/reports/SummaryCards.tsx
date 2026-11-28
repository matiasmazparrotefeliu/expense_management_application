import { memo } from 'react';
import type { MonthlySummary } from '@/types/budget';
import type { DollarQuote } from '@/types/dollar';
import { formatCurrency, formatPercentage } from '@/utils/formatters';
import { DollarRateReference } from '@/components/common/DollarRate';
import { BudgetProgressBar } from './BudgetProgressBar';

interface SummaryCardsProps {
  summary: MonthlySummary;
  /** Savings accumulated up to the selected period (initial + positive months). */
  accumulatedSavings?: number;
  /** This period's contribution: its net availability when positive, else 0. */
  monthContribution?: number;
  /** The account's configured initial savings. */
  initialSavings?: number;
  /** USD equivalent of the accumulated savings (ARS accounts only, RF-02). */
  usdEquivalent?: number | null;
  /** Quote applied to `usdEquivalent`, shown as its reference (RF-04). */
  usdQuote?: DollarQuote | null;
}

/** KPI panel (RF-02): salary income, total consumption (expense + transfer),
 * the net remainder of the salary, the accumulated savings (initial savings +
 * only the positive months up to the selected period) and the salary
 * consumption health bar. Non-salary income (banks interests, etc.) is shown
 * informational only: it does NOT grow the budget. Every amount is rendered in
 * the summary's currency: all aggregates belong to the selected account, which
 * snapshots its currency on every operation. */
export const SummaryCards = memo(function SummaryCards({
  summary,
  accumulatedSavings = 0,
  monthContribution = 0,
  initialSavings = 0,
  usdEquivalent = null,
  usdQuote = null,
}: SummaryCardsProps) {
  const otherIncome = summary.total_income - summary.total_salary;
  const inDeficit = summary.net_available < 0;
  const accumulatedInNegative = accumulatedSavings < 0;

  return (
    <div className="bg-white rounded-lg shadow p-4 sm:p-6 mb-6">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 mb-6">
        <div>
          <p className="text-sm text-gray-500">Ingresos del mes (sueldo)</p>
          <p data-testid="total-salary" className="mt-1 text-2xl sm:text-3xl font-bold text-green-600">
            {formatCurrency(summary.total_salary, summary.currency)}
          </p>
          <p className="mt-1 text-xs text-gray-500">
            Otros ingresos (no suman al sueldo): {formatCurrency(otherIncome, summary.currency)}
          </p>
        </div>
        <div>
          <p className="text-sm text-gray-500">Gastos del mes</p>
          <p data-testid="total-expenses" className="mt-1 text-2xl sm:text-3xl font-bold text-red-600">
            {formatCurrency(summary.total_expenses, summary.currency)}
          </p>
          <p className="mt-1 text-xs text-gray-500">
            Egresos + transferencias ({formatPercentage(summary.consumption_percentage)} del sueldo)
          </p>
        </div>
        <div>
          <p className="text-sm text-gray-500">Dinero disponible</p>
          <p
            data-testid="net-available"
            className={`mt-1 text-2xl sm:text-3xl font-bold ${inDeficit ? 'text-red-600' : 'text-gray-900'}`}
          >
            {formatCurrency(summary.net_available, summary.currency)}
          </p>
          {inDeficit ? (
            <p data-testid="deficit-warning" className="mt-1 text-xs font-medium text-red-600">
              Estás gastando más de lo que ingresas este mes.
            </p>
          ) : (
            <p className="mt-1 text-xs text-gray-500">Sueldo − gastos del periodo</p>
          )}
        </div>
        <div>
          <p className="text-sm text-gray-500">Ahorro acumulado</p>
          <p
            data-testid="accumulated-balance"
            className={`mt-1 text-2xl sm:text-3xl font-bold ${
              accumulatedInNegative ? 'text-red-600' : 'text-gray-900'
            }`}
          >
            {formatCurrency(accumulatedSavings, summary.currency)}
          </p>
          {usdEquivalent !== null && (
            <>
              <p data-testid="accumulated-usd" className="mt-1 text-sm text-gray-500">
                ≈ {formatCurrency(usdEquivalent, 'USD')}
              </p>
              {usdQuote && <DollarRateReference quote={usdQuote} />}
            </>
          )}
          <p className="mt-1 text-xs text-gray-500">
            Ahorro inicial: {formatCurrency(initialSavings, summary.currency)} · Aporte del mes:{' '}
            +{formatCurrency(monthContribution, summary.currency)}
          </p>
        </div>
      </div>

      <BudgetProgressBar
        percentage={summary.consumption_percentage}
        label="consumo del sueldo"
      />
    </div>
  );
});
