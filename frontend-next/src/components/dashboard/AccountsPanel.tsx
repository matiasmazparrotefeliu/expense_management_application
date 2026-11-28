import { memo, useCallback, useState } from 'react';
import type { Account } from '@/types/auth';
import { AccountSelectField } from './AccountSelectField';
import { SavingsBalance } from './SavingsBalance';

interface AccountsPanelProps {
  selectedAccountId: number | null;
  onSelectAccount: (id: number) => void;
  accounts: Account[];
  loading: boolean;
  /** Account whose balance is summarized inside the card; null hides the block. */
  selectedAccount: Account | null;
  /** Persists the selected account's accumulated base balance then refreshes the list. */
  onEditBaseBalance: (id: number, accumulatedBaseBalance: number) => Promise<void>;
}

/** Inline editor of the selected account's accumulated base balance: a single
 * input + flat save action row, styled like the limit rows of the reports. */
const BaseBalanceEditor = memo(function BaseBalanceEditor({
  account,
  onSave,
}: {
  account: Account;
  onSave: (id: number, accumulatedBaseBalance: number) => Promise<void>;
}) {
  const [value, setValue] = useState(String(account.accumulated_base_balance));
  const [saving, setSaving] = useState(false);
  const save = useCallback(async () => {
    const parsed = Number(value);
    if (!Number.isFinite(parsed) || parsed < 0) return;
    setSaving(true);
    try {
      await onSave(account.id, parsed);
    } finally {
      setSaving(false);
    }
  }, [account.id, onSave, value]);

  return (
    <div className="mt-3 flex items-center gap-2 flex-wrap">
      <label htmlFor="account-base-balance" className="text-sm text-gray-500">
        Balance acumulado base
      </label>
      <input
        id="account-base-balance"
        type="number"
        min="0"
        step="0.01"
        value={value}
        onChange={(e) => setValue(e.target.value)}
        className="min-w-0 flex-1 max-w-xs px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
      />
      <button
        type="button"
        onClick={save}
        disabled={saving}
        className="shrink-0 px-3 py-2 bg-blue-600 text-white text-sm font-medium rounded-md hover:bg-blue-700 disabled:opacity-50"
      >
        {saving ? 'Guardando...' : 'Guardar base'}
      </button>
    </div>
  );
});

export const AccountsPanel = memo(function AccountsPanel({
  selectedAccountId,
  onSelectAccount,
  accounts,
  loading,
  selectedAccount,
  onEditBaseBalance,
}: AccountsPanelProps) {
  if (loading) {
    return <div className="flex items-center justify-center py-4">Cargando cuentas...</div>;
  }

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold text-gray-900">Cuentas</h2>
      </div>

      {accounts.length === 0 ? (
        <div className="bg-white rounded-lg shadow p-6 text-center">
          <p className="text-gray-600">
            Aún no tenés cuentas. Usá &quot;Nueva cuenta&quot; en el encabezado para crear tu primera cuenta.
          </p>
        </div>
      ) : (
        <div className="bg-white rounded-lg shadow p-4 sm:p-6">
          <AccountSelectField
            id="account-select"
            accounts={accounts}
            value={selectedAccountId}
            onChange={onSelectAccount}
          />
          <SavingsBalance account={selectedAccount} />
          {selectedAccount && (
            <BaseBalanceEditor
              key={selectedAccount.id}
              account={selectedAccount}
              onSave={onEditBaseBalance}
            />
          )}
        </div>
      )}
    </div>
  );
});
