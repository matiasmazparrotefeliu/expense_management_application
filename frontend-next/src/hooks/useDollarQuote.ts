import { useCallback, useEffect, useMemo, useState } from 'react';
import { getDollarQuotes } from '@/api/exchangeApi';
import type { DollarQuote } from '@/types/dollar';

const STORAGE_KEY = 'dollar_rate_type';
const DEFAULT_RATE_TYPE = 'oficial';

export interface DollarQuoteState {
  quotes: DollarQuote[];
  selectedRateType: string;
  selectedQuote: DollarQuote | null;
  setSelectedRateType: (casa: string) => void;
  error: boolean;
}

/** Loads the dollar quotes once per mount and keeps the user's selected rate
 * type in localStorage, so the choice made in the dashboard also applies to
 * the monthly report. Fetching only happens when `enabled` (ARS accounts):
 * USD accounts never show a conversion. A failed request surfaces `error` and
 * leaves the ARS amounts untouched. */
export function useDollarQuote(enabled = true): DollarQuoteState {
  const [quotes, setQuotes] = useState<DollarQuote[]>([]);
  const [rateType, setRateType] = useState(DEFAULT_RATE_TYPE);
  const [error, setError] = useState(false);

  useEffect(() => {
    const stored = window.localStorage.getItem(STORAGE_KEY);
    if (stored) setRateType(stored);
  }, []);

  useEffect(() => {
    if (!enabled) return;
    let cancelled = false;
    (async () => {
      try {
        const data = await getDollarQuotes();
        if (cancelled) return;
        setQuotes(data.filter((quote) => quote.venta > 0));
        setError(false);
      } catch {
        if (cancelled) return;
        setQuotes([]);
        setError(true);
      }
    })();
    return () => { cancelled = true; };
  }, [enabled]);

  const setSelectedRateType = useCallback((casa: string) => {
    setRateType(casa);
    window.localStorage.setItem(STORAGE_KEY, casa);
  }, []);

  const selectedQuote = useMemo(
    () => quotes.find((quote) => quote.casa === rateType) ?? quotes[0] ?? null,
    [quotes, rateType]
  );

  return {
    quotes,
    selectedRateType: selectedQuote?.casa ?? rateType,
    selectedQuote,
    setSelectedRateType,
    error,
  };
}
