import type { DollarQuote } from '@/types/dollar';

/** Converts an ARS amount to USD with the quote's selling value. Amounts at or
 * below zero convert to 0 (business rule of the ARS→USD equivalents). */
export function toUsd(amountArs: number, quote: DollarQuote): number {
  return Math.max(amountArs, 0) / quote.venta;
}
