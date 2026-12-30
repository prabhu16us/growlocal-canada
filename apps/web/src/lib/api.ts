const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface UserSummary {
  id: string;
  tenant_id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  role_name: string;
  created_at: string;
}

export interface TenantInfo {
  id: string;
  name: string;
  slug: string;
  plan_tier: string;
  status: string;
  data_residency_region: string;
}

export interface LocationInfo {
  id: string;
  business_id: string;
  name: string;
  city: string;
  province: string;
  country: string;
  is_primary: boolean;
}

export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("growlocal_access_token");
}

export function setStoredTokens(tokens: TokenResponse): void {
  localStorage.setItem("growlocal_access_token", tokens.access_token);
  localStorage.setItem("growlocal_refresh_token", tokens.refresh_token);
}

export function clearStoredTokens(): void {
  localStorage.removeItem("growlocal_access_token");
  localStorage.removeItem("growlocal_refresh_token");
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(options.headers);
  headers.set("Content-Type", "application/json");
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed (${res.status})`);
  }
  return res.json() as Promise<T>;
}

export async function downloadAuthenticatedCsv(
  path: string,
  filename: string
): Promise<void> {
  const token = getStoredToken();
  const headers = new Headers();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const res = await fetch(`${API_BASE_URL}${path}`, { headers });
  if (!res.ok) throw new Error("Export failed");
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}
