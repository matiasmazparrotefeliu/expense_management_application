import apiClient from './client';
import type { Account } from '../types/auth';
import type { Category, CreateOperationPayload, ExtractedOperation, Operation, ActivePeriod } from '../types/operation';
import { API_ENDPOINTS } from '../utils/constants';

export const getAccounts = async (): Promise<Account[]> => {
  const response = await apiClient.get<Account[]>(API_ENDPOINTS.ACCOUNTS);
  return response.data;
};

export const getOperations = async (): Promise<Operation[]> => {
  const response = await apiClient.get<Operation[]>(API_ENDPOINTS.OPERATIONS);
  return response.data;
};

export const createAccount = async (data: import('../types/auth').CreateAccountPayload): Promise<Account> => {
  const response = await apiClient.post<Account>(API_ENDPOINTS.ACCOUNTS_NEW, data);
  return response.data;
};

export const updateAccountBaseBalance = async (id: number, accumulatedBaseBalance: number): Promise<Account> => {
  const response = await apiClient.put<Account>(`${API_ENDPOINTS.ACCOUNTS_BY_ID}/${id}`, {
    accumulated_base_balance: accumulatedBaseBalance,
  });
  return response.data;
};

export const getCategories = async (): Promise<Category[]> => {
  const response = await apiClient.get<Category[]>(API_ENDPOINTS.CATEGORIES);
  return response.data;
};

export const getActivePeriods = async (accountId: number): Promise<ActivePeriod[]> => {
  const response = await apiClient.get<ActivePeriod[]>(API_ENDPOINTS.OPERATIONS_ACTIVE_PERIODS, {
    params: { account_id: accountId },
  });
  return response.data;
};

export const createOperation = async (data: CreateOperationPayload): Promise<Operation> => {
  const response = await apiClient.post<Operation>(API_ENDPOINTS.OPERATIONS_NEW, data);
  return response.data;
};

export const getOperationById = async (id: number): Promise<Operation> => {
  const response = await apiClient.get<Operation>(`${API_ENDPOINTS.OPERATIONS_BY_ID}/${id}`);
  return response.data;
};

export const updateOperation = async (id: number, data: Partial<CreateOperationPayload>): Promise<void> => {
  await apiClient.put(`${API_ENDPOINTS.OPERATIONS_BY_ID}/${id}`, data);
};

export const deleteOperation = async (id: number): Promise<void> => {
  await apiClient.delete(`${API_ENDPOINTS.OPERATIONS_BY_ID}/${id}`);
};

export const extractOperationFromText = async (
  narration: string,
  accountId: number
): Promise<ExtractedOperation> => {
  const response = await apiClient.post<ExtractedOperation>(API_ENDPOINTS.OPERATIONS_FROM_TEXT, {
    text: narration,
    account_id: accountId,
  });
  return response.data;
};

