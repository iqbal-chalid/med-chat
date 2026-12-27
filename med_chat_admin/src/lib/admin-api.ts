export type AdminUser = {
  id: number;
  username: string;
  email: string;
  full_name: string;
  is_superuser: boolean;
};

export type AdminField = {
  name: string;
  label: string;
  type?: string;
  widget: string;
  required: boolean;
  nullable?: boolean;
  read_only?: boolean;
  primary_key?: boolean;
  help_text?: string;
  max_length?: number;
  choices?: { value: string; label: string }[];
  related_model?: string;
};

export type AdminModel = {
  model: string;
  label: string;
  icon: string;
  display: string;
  permissions: { view: boolean; add: boolean; change: boolean; delete: boolean };
  list: { columns: { name: string; label: string; widget?: string }[]; search: boolean; filters?: string[]; page_size: number };
  form: { fields: AdminField[] };
  custom_forms: Record<string, unknown>;
};

export type AdminMetadata = {
  schema_version: string;
  application: string;
  apps: Record<string, { label: string; models: AdminModel[] }>;
};

export type ModelRows = { count: number; page: number; page_size: number; results: Record<string, unknown>[] };
export type RelationOption = { id: string | number; label: string };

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
      if (body.detail) message = body.detail;
      else if (body.message) message = body.message;
      else if (typeof body === "object") message = Object.entries(body).map(([key, value]) => `${key}: ${Array.isArray(value) ? value.join(", ") : String(value)}`).join(" · ");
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
function modelPath(model: AdminModel) {
  const [app, name] = model.model.split(".");
  return `models/${app}/${name}/`;
}
export const fetchModelRows = (model: AdminModel, page = 1, search = "") => {
  const query = new URLSearchParams({ page: String(page), page_size: String(model.list.page_size || 25) });
  if (search) query.set("search", search);
  return request<ModelRows>(`${modelPath(model)}?${query.toString()}`);
};
export const fetchModelRecord = (model: AdminModel, id: string | number) =>
  request<Record<string, unknown>>(`${modelPath(model)}${encodeURIComponent(String(id))}/`);
function writeBody(data: Record<string, unknown>): BodyInit {
  const containsFile = Object.values(data).some(value => typeof File !== "undefined" && value instanceof File);
  if (!containsFile) return JSON.stringify(data);
  const form = new FormData();
  Object.entries(data).forEach(([key, value]) => {
    if (value === undefined || value === null) return;
    if (Array.isArray(value)) value.forEach(item => form.append(key, String(item)));
    else if (typeof File !== "undefined" && value instanceof File) form.append(key, value);
    else form.append(key, typeof value === "object" ? JSON.stringify(value) : String(value));
  });
  return form;
}
export const createModelRecord = (model: AdminModel, data: Record<string, unknown>) =>
  request<Record<string, unknown>>(modelPath(model), { method: "POST", body: writeBody(data) });
export const updateModelRecord = (model: AdminModel, id: string | number, data: Record<string, unknown>) =>
  request<Record<string, unknown>>(`${modelPath(model)}${encodeURIComponent(String(id))}/`, { method: "PATCH", body: writeBody(data) });
export const deleteModelRecord = (model: AdminModel, id: string | number) =>
  request<void>(`${modelPath(model)}${encodeURIComponent(String(id))}/`, { method: "DELETE" });
export const fetchRelationOptions = (model: AdminModel, fieldName: string, search = "") => {
  const [app, name] = model.model.split(".");
  const query = new URLSearchParams({ field: fieldName, search, limit: "200" });
  return request<{ results: RelationOption[] }>(`models/${app}/${name}/choices/?${query.toString()}`);
};
