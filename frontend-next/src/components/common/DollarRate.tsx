import { memo } from 'react';
import type { DollarQuote } from '@/types/dollar';
import { formatCurrency, formatDateTime } from '@/utils/formatters';

interface DollarRateSelectorProps {
  quotes: DollarQuote[];
  value: string;
  onChange: (casa: string) => void;
}

/** Compact selector (RF-03) of the dollar quote applied to the ARS→USD
 * conversion. It only renders once the quotes are available. */
export const DollarRateSelector = memo(function DollarRateSelector({
  quotes,
  value,
  onChange,
}: DollarRateSelectorProps) {
  if (quotes.length === 0) return null;

  return (
    <label className="flex items-center gap-2 text-xs text-gray-500">
      Tipo de dólar
      <select
        aria-label="Tipo de dólar"
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className="px-2 py-1 border border-gray-300 rounded-md shadow-sm text-xs focus:outline-none focus:ring-blue-500 focus:border-blue-500"
      >
        {quotes.map((quote) => (
          <option key={quote.casa} value={quote.casa}>
            {quote.nombre}
          </option>
        ))}
      </select>
    </label>
  );
});

/** Transparency line (RF-04): chosen rate type, applied selling value and its
 * update timestamp, rendered right under the converted amount. */
export const DollarRateReference = memo(function DollarRateReference({ quote }: { quote: DollarQuote }) {
  return (
    <p className="mt-1 text-xs text-gray-500">
      {quote.nombre} · Venta {formatCurrency(quote.venta, 'ARS')} · Actualizado{' '}
      {formatDateTime(quote.fechaActualizacion)}
    </p>
  );
});

/** Graceful degradation when the quotes service fails: the ARS amounts stay
 * visible and this single message reports the unavailable conversion. */
export const DollarRateUnavailable = memo(function DollarRateUnavailable() {
  return (
    <p data-testid="dollar-rate-error" className="mt-1 text-xs text-amber-600">
      Cotización no disponible temporalmente. Los montos se muestran en pesos.
    </p>
  );
});
