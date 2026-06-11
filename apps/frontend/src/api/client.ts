/**
 * Minimal API client for the GST backend.
 *
 * Sprint 0: a thin fetch wrapper plus the health call used by the shell.
 * No domain endpoints yet.
 */

const API_BASE = import.meta.env.VITE_API_BASE ?? '/api';

export async function apiGet<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { Accept: 'application/json' },
  });
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
  return (await response.json()) as T;
}

export interface HealthResponse {
  status: string;
  service: string;
  environment: string;
}

export function getHealth(): Promise<HealthResponse> {
  return apiGet<HealthResponse>('/healthz');
}
