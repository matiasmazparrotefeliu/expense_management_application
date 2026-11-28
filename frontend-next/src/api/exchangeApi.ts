import type { DollarQuote } from '../types/dollar';

// External public API: no auth header, so it never goes through `apiClient`
// (whose interceptor injects the JWT and reacts to 401 with a logout).
const DOLLAR_QUOTES_URL = 'https://dolarapi.com/v1/dolares';

export const getDollarQuotes = async (): Promise<DollarQuote[]> => {
  const response = await fetch(DOLLAR_QUOTES_URL);
  if (!response.ok) {
    throw new Error('Dollar quotes request failed');
  }
  return response.json();
};
