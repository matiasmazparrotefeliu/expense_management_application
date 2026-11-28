import { memo } from 'react';
import { formatCurrency } from '@/utils/formatters';
import type { Account } from '@/types/auth';
import { useDollarQuote } from '@/hooks/useDollarQuote';
import { toUsd } from '@/utils/dollar';
import {
  DollarRateReference,
  DollarRateSelector,
  DollarRateUnavailable,
} from '@/components/common/DollarRate';

interface SavingsBalanceProps {
  account: Account | null;
}

/** Balance block of the selected account. It renders without its own card:
 * `AccountsPanel` embeds it inside the account-selector card, so the
 * selection and its balance always live in the same visual block. ARS accounts
 * also show the USD equivalent of the balance (RF-01) with the applied quote,
 * its value and update timestamp (RF-04). */
export const SavingsBalance = memo(function SavingsBalance({ account }: SavingsBalanceProps) {
  const isArs = account?.currency === 'ARS';
  const { quotes, selectedRateType, selectedQuote, setSelectedRateType, error } =
    useDollarQuote(isArs);

  if (!account) return null;

  const usdEquivalent = selectedQuote ? toUsd(account.balance, selectedQuote) : null;

  return (
    <div className="mt-4 pt-4 border-t border-gray-200">
      <p className="text-sm text-gray-500">Balance total de ahorros</p>
      <p className="mt-1 text-2xl sm:text-3xl font-bold text-gray-900">
        {formatCurrency(account.balance, account.currency)}
      </p>
      {isArs &&
        (error ? (
          <DollarRateUnavailable />
        ) : (
          usdEquivalent !== null &&
          selectedQuote && (
            <>
              <p data-testid="balance-usd" className="mt-1 text-sm text-gray-500">
                ≈ {formatCurrency(usdEquivalent, 'USD')}
              </p>
              <DollarRateReference quote={selectedQuote} />
              <div className="mt-2">
                <DollarRateSelector
                  quotes={quotes}
                  value={selectedRateType}
                  onChange={setSelectedRateType}
                />
              </div>
            </>
          )
        ))}
    </div>
  );
});
