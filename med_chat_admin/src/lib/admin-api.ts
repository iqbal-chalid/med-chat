export type AdminUser = {
  id: number;
  username: string;
  email: string;
  full_name: string;
  is_superuser: boolean;
};

export type AdminModel = {
  model: string;
  label: string;
  icon: string;
  display: string;
  permissions: { view: boolean; add: boolean; change: boolean; delete: boolean };
  list: { columns: { name: string; label: string; widget?: string }[]; search: boolean; page_size: number };
  form: { fields: { name: string; label: string; widget: string; required: boolean; read_only?: boolean; choices?: { value: string; label: string }[] }[] };
  custom_forms: Record<string, unknown>;
};

export type AdminMetadata = {
  schema_version: string;
  application: string;
  apps: Record<string, { label: string; models: AdminModel[] }>;
};

export type ModelRows = { count: number; page: number; page_size: number; results: Record<string, unknown>[] };

const TOKEN_KEY = "medchat_admin_access";
const REFRESH_KEY = "medchat_admin_refresh";

export function apiBase(): string {
  const configured = process.env.NEXT_PUBLIC_API_BASE_URL?.trim();
  return (configured || "/api/admin/").replace(/\/+$/, "") + "/";
}

export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function saveTokens(access: string, refresh: string) {
  window.localStorage.setItem(TOKEN_KEY, access);
  window.localStorage.setItem(REFRESH_KEY, refresh);
}

export function clearTokens() {
  window.localStorage.removeItem(TOKEN_KEY);
  window.localStorage.removeItem(REFRESH_KEY);
}

async function request<T>(path: string, init: RequestInit = {}, authenticated = true): Promise<T> {
  const headers = new Headers(init.headers);
  if (!(init.body instanceof FormData) && init.body) headers.set("Content-Type", "application/json");
  const token = getAccessToken();
  if (authenticated && token) headers.set("Authorization", `Bearer ${token}`);
  const response = await fetch(`${apiBase()}${path.replace(/^\//, "")}`, { ...init, headers, cache: "no-store" });
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      message = body.detail || body.message || message;
    } catch { /* use status message */ }
    throw new Error(message);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export async function login(username: string, password: string) {
  const result = await request<{ access: string; refresh: string; user: AdminUser }>("auth/login/", {
    method: "POST", body: JSON.stringify({ username, password }),
  }, false);
  saveTokens(result.access, result.refresh);
  return result.user;
}

export const fetchMetadata = () => request<AdminMetadata>("metadata/");
export const fetchCurrentUser = () => request<AdminUser>("auth/me/");
export const fetchModelRows = (model: AdminModel, page = 1, search = "") => {
  const [app, name] = model.model.split(".");
  const query = new URLSearchParams({ page: String(page), page_size: String(model.list.page_size || 25) });
  if (search) query.set("search", search);
  return request<ModelRows>(`models/${app}/${name}/?${query.toString()}`);
};
