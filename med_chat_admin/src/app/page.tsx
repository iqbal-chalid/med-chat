"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Activity, ArrowDownRight, ArrowUpRight, CalendarDays, ChevronDown, ChevronLeft,
  ChevronRight, ClipboardList, Database, Eye, Hospital, LayoutDashboard, LogOut,
  Menu, Pencil, Plus, RefreshCw, Search, Settings2, ShieldCheck, Stethoscope,
  Trash2, X, Save, ArrowLeft
} from "lucide-react";
import {
  AdminField, AdminMetadata, AdminModel, AdminUser, clearTokens, createModelRecord,
  deleteModelRecord, fetchCurrentUser, fetchMetadata, fetchModelRecord, fetchModelRows,
  fetchRelationOptions, getAccessToken, login, ModelRows, RelationOption, updateModelRecord
} from "@/lib/admin-api";

type NavItem = { label: string; model?: AdminModel };
type ScreenMode = "list" | "detail" | "create" | "edit";

function LoginScreen({ onLogin }: { onLogin: (username: string, password: string) => Promise<void> }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(e: React.FormEvent) {
    e.preventDefault(); setBusy(true); setError("");
    try { await onLogin(username, password); }
    catch (err) { setError(err instanceof Error ? err.message : "Unable to sign in."); }
    finally { setBusy(false); }
  }
  return <main className="login-page"><div className="login-art"><div className="brand-lockup"><div className="brand-mark"><Activity size={25}/></div><span>MedChat<span className="brand-light"> Admin</span></span></div><div className="art-copy"><div className="eyebrow">CARE OPERATIONS, CONNECTED</div><h1>One workspace.<br/>Better care operations.</h1><p>Manage your healthcare network, appointments, people, and services from one place.</p><div className="art-stats"><div><strong>01</strong><span>Unified workspace</span></div><div><strong>02</strong><span>Secure by design</span></div><div><strong>03</strong><span>Built for teams</span></div></div></div><div className="art-orb orb-one"/><div className="art-orb orb-two"/></div><div className="login-panel"><form className="login-card" onSubmit={submit}><div className="mobile-brand"><div className="brand-mark"><Activity size={22}/></div><strong>MedChat Admin</strong></div><div className="eyebrow">ADMINISTRATOR ACCESS</div><h2>Welcome back</h2><p className="muted">Sign in with your Django staff account.</p><label>Username<input autoComplete="username" value={username} onChange={e=>setUsername(e.target.value)} placeholder="Enter your username" required/></label><label>Password<input type="password" autoComplete="current-password" value={password} onChange={e=>setPassword(e.target.value)} placeholder="Enter your password" required/></label>{error && <div className="error-message">{error}</div>}<button className="primary-button full" disabled={busy}>{busy ? "Signing in…" : "Sign in to workspace"}</button><div className="secure-note"><ShieldCheck size={15}/> Access is managed by Django staff permissions</div></form><span className="login-footer">© {new Date().getFullYear()} MedChat · Administration</span></div></main>;
}

function AppShell({ user, metadata, onLogout }: { user: AdminUser; metadata: AdminMetadata; onLogout: () => void }) {
  const [activeModel, setActiveModel] = useState<AdminModel | null>(null);
  const [rows, setRows] = useState<ModelRows | null>(null);
  const [record, setRecord] = useState<Record<string, unknown> | null>(null);
  const [recordId, setRecordId] = useState<string | number | null>(null);
  const [mode, setMode] = useState<ScreenMode>("list");
  const [formValues, setFormValues] = useState<Record<string, unknown>>({});
  const [relationOptions, setRelationOptions] = useState<Record<string, RelationOption[]>>({});
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [mobileOpen, setMobileOpen] = useState(false);
  const [activeSection, setActiveSection] = useState("Overview");
  const [collapsedGroups, setCollapsedGroups] = useState<Record<string, boolean>>({});
  const allModels = useMemo(() => Object.entries(metadata.apps).flatMap(([app, group]) => group.models.map(model => ({ app, model }))), [metadata]);
  const appGroups = useMemo(() => Object.entries(metadata.apps).map(([app, group]) => ({
    app, label: group.label, models: group.models.filter(model => model.permissions.view),
  })).filter(group => group.models.length > 0), [metadata]);

  const loadRows = useCallback(async (model: AdminModel, nextPage: number, query: string) => {
    setLoading(true); setError("");
    try { setRows(await fetchModelRows(model, nextPage, query)); }
    catch (e) { setError(e instanceof Error ? e.message : "Unable to load records."); setRows(null); }
    finally { setLoading(false); }
  }, []);
  useEffect(() => { if (activeModel && mode === "list") void loadRows(activeModel, page, search); }, [activeModel, page, search, mode, loadRows]);

  function select(item: NavItem) {
    setActiveSection(item.label); setActiveModel(item.model || null); setMode("list");
    setRecord(null); setRecordId(null); setPage(1); setSearch(""); setError(""); setNotice(""); setMobileOpen(false);
  }
  async function openRecord(id: string | number) {
    if (!activeModel) return;
    setLoading(true); setError(""); setNotice("");
    try { const data = await fetchModelRecord(activeModel, id); setRecord(data); setRecordId(id); setMode("detail"); }
    catch (e) { setError(e instanceof Error ? e.message : "Unable to load record details."); }
    finally { setLoading(false); }
  }
  async function beginCreate() {
    if (!activeModel) return;
    setRecord(null); setRecordId(null); setError(""); setNotice("");
    const initial: Record<string, unknown> = {};
    activeModel.form.fields.forEach(field => { if (!field.read_only) initial[field.name] = field.widget === "switch" ? false : field.widget === "multiselect" ? [] : ""; });
    setFormValues(initial); setMode("create");
  }
  async function beginEdit(id: string | number | null = recordId) {
    if (!activeModel || id === null) return;
    setError(""); setNotice("");
    try {
      const data = await fetchModelRecord(activeModel, id);
      setRecord(data); setRecordId(id); setFormValues(data); setMode("edit");
    } catch (e) { setError(e instanceof Error ? e.message : "Unable to load record for editing."); }
  }
  async function saveRecord(e: React.FormEvent) {
    e.preventDefault(); if (!activeModel) return;
    setSaving(true); setError(""); setNotice("");
    try {
      const payload: Record<string, unknown> = {};
      activeModel.form.fields.forEach(field => {
        if (field.read_only) return;
        const value = formValues[field.name];
        if (field.widget === "file" || field.widget === "image") {
          if (typeof File !== "undefined" && value instanceof File) payload[field.name] = value;
          else if (mode === "create" && !value && field.required) payload[field.name] = "";
          return;
        }
        if (value !== undefined) payload[field.name] = value === "" && !field.required ? null : value;
      });
      const saved = mode === "create"
        ? await createModelRecord(activeModel, payload)
        : await updateModelRecord(activeModel, recordId as string | number, payload);
      const savedId = (saved.id ?? saved.pk) as string | number | undefined;
      setRecord(saved); setRecordId(savedId ?? recordId); setMode("detail");
      setNotice(mode === "create" ? "Record created successfully." : "Record updated successfully.");
      if (savedId !== undefined) await loadRows(activeModel, page, search);
    } catch (e) { setError(e instanceof Error ? e.message : "Unable to save record."); }
    finally { setSaving(false); }
  }
  async function removeRecord(id: string | number | null = recordId) {
    if (!activeModel || id === null) return;
    if (!window.confirm(`Delete this ${activeModel.label.replace(/s$/i, "")} record? This action cannot be undone.`)) return;
    setSaving(true); setError(""); setNotice("");
    try { await deleteModelRecord(activeModel, id); setMode("list"); setRecord(null); setRecordId(null); setNotice("Record deleted successfully."); await loadRows(activeModel, page, search); }
    catch (e) { setError(e instanceof Error ? e.message : "Unable to delete record."); }
    finally { setSaving(false); }
  }

  useEffect(() => {
    if (!activeModel || (mode !== "create" && mode !== "edit" && mode !== "detail")) return;
    let cancelled = false;
    const relationFields = activeModel.form.fields.filter(f => f.related_model && (f.widget === "relationship" || f.widget === "multiselect"));
    Promise.all(relationFields.map(async field => {
      try { const result = await fetchRelationOptions(activeModel, field.name); return [field.name, result.results] as const; }
      catch { return [field.name, []] as const; }
    })).then(items => { if (!cancelled) setRelationOptions(current => ({ ...current, ...Object.fromEntries(items) })); });
    return () => { cancelled = true; };
  }, [activeModel, mode]);

  const totalModels = allModels.length;
  const totalGroups = Object.keys(metadata.apps).length;
  const title = mode === "create" ? `Add ${activeModel?.label.replace(/s$/i, "")}` : mode === "edit" ? `Edit ${activeModel?.label.replace(/s$/i, "")}` : mode === "detail" ? "Record details" : activeModel?.label;

  return <div className="admin-layout">
    {mobileOpen && <button className="mobile-scrim" aria-label="Close menu" onClick={() => setMobileOpen(false)}/>}
    <aside className={`sidebar ${mobileOpen ? "sidebar-open" : ""}`}>
      <div className="sidebar-brand"><div className="brand-mark"><Activity size={22}/></div><div><strong>MedChat</strong><span>ADMIN CONSOLE</span></div><button className="mobile-close" onClick={() => setMobileOpen(false)}><X size={18}/></button></div>
      <div className="workspace-switch"><div className="workspace-icon"><Hospital size={18}/></div><div><strong>MedChat Network</strong><span>Administration</span></div><ChevronDown size={15}/></div>
      <div className="nav-caption">WORKSPACE</div>
      <nav>
        <button className={`nav-link ${activeSection === "Overview" ? "active" : ""}`} onClick={() => select({ label: "Overview" })}><LayoutDashboard size={18}/><span>Overview</span></button>
        {appGroups.map(group => <div className="nav-group" key={group.app}>
          <button className="nav-group-heading" aria-expanded={!collapsedGroups[group.app]} onClick={() => setCollapsedGroups(current => ({ ...current, [group.app]: !current[group.app] }))}>
            <Database size={16}/><span>{group.label}</span><span className="nav-group-count">{group.models.length}</span><ChevronDown className={`nav-group-chevron ${collapsedGroups[group.app] ? "collapsed" : ""}`} size={15}/>
          </button>
          {!collapsedGroups[group.app] && <div className="nav-group-items">{group.models.map(model => <button key={model.model} className={`nav-link nav-model-link ${activeModel?.model === model.model ? "active" : ""}`} onClick={() => select({ label: model.label, model })}><span>{model.label}</span></button>)}</div>}
        </div>)}
      </nav>
      <div className="sidebar-bottom"><div className="nav-caption">SYSTEM</div><button className="nav-link" onClick={() => { setActiveSection("System settings"); setActiveModel(null); setMode("list"); }}><Settings2 size={18}/><span>Settings</span></button><div className="sidebar-user"><div className="avatar">{(user.full_name || user.username).slice(0, 1).toUpperCase()}</div><div className="user-copy"><strong>{user.full_name || user.username}</strong><span>{user.is_superuser ? "Superuser" : "Staff administrator"}</span></div><button className="icon-button" title="Sign out" onClick={onLogout}><LogOut size={17}/></button></div></div>
    </aside>
    <main className="main-area">
      <header className="topbar"><button className="mobile-menu icon-button" onClick={() => setMobileOpen(true)}><Menu size={20}/></button><div className="breadcrumbs"><span>MedChat</span><span>/</span><strong>{activeSection}</strong>{activeModel && <><span>/</span><strong>{activeModel.label}</strong></>}</div><div className="topbar-right"><span className="status-dot"/> <span className="online-label">System connected</span><div className="top-avatar">{(user.full_name || user.username).slice(0, 1).toUpperCase()}</div></div></header>
      <div className="content-area">
        {activeModel ? <section>
          <div className="page-heading"><div><div className="eyebrow">{activeModel.model.split(".")[0].toUpperCase()} MANAGEMENT</div><h1>{title}</h1><p>{mode === "list" ? `Manage ${activeModel.label.toLowerCase()} records and information.` : mode === "detail" ? "View the complete record information." : "Enter the record information below."}</p></div>
            <div className="heading-actions">
              {mode !== "list" && <button className="secondary-button" onClick={() => { setMode("list"); setError(""); setNotice(""); }}><ArrowLeft size={15}/> Back to list</button>}
              {mode === "list" && <button className="secondary-button" onClick={() => void loadRows(activeModel, page, search)}><RefreshCw size={15}/> Refresh</button>}
              {mode === "detail" && activeModel.permissions.change && <button className="primary-button" onClick={() => void beginEdit()}><Pencil size={15}/> Edit</button>}
              {mode === "detail" && activeModel.permissions.delete && <button className="danger-button" disabled={saving} onClick={() => void removeRecord()}><Trash2 size={15}/> Delete</button>}
              {mode === "list" && activeModel.permissions.add && <button className="primary-button" onClick={() => void beginCreate()}><Plus size={16}/> Add {activeModel.label.replace(/s$/i, "")}</button>}
            </div>
          </div>
          {error && <div className="inline-error">{error}</div>}
          {notice && <div className="success-message">{notice}</div>}
          {mode === "list" && <div className="table-card"><div className="table-toolbar"><div className="table-title"><strong>All {activeModel.label}</strong><span>{rows?.count ?? "—"} records</span></div>{activeModel.list.search && <div className="search-box"><Search size={16}/><input placeholder="Search records…" value={search} onChange={e => { setPage(1); setSearch(e.target.value); }}/></div>}</div><div className="table-wrap"><table><thead><tr>{activeModel.list.columns.map(col => <th key={col.name}>{col.label}</th>)}<th className="actions-cell">Actions</th></tr></thead><tbody>
            {loading ? <tr><td colSpan={activeModel.list.columns.length + 1} className="empty-cell">Loading records…</td></tr> : rows?.results.length ? rows.results.map((row, i) => <tr key={String(row.id ?? i)}>{activeModel.list.columns.map(col => <td key={col.name}>{formatValue(row[col.name])}</td>)}<td className="row-actions">
              {(activeModel.permissions.view || activeModel.permissions.change) && <button className="table-action" title="View details" onClick={() => void openRecord((row.id ?? row.pk) as string | number)}><Eye size={15}/></button>}
              {activeModel.permissions.change && <button className="table-action" title="Edit record" onClick={() => void beginEdit((row.id ?? row.pk) as string | number)}><Pencil size={15}/></button>}
              {activeModel.permissions.delete && <button className="table-action danger" title="Delete record" onClick={() => void removeRecord((row.id ?? row.pk) as string | number)}><Trash2 size={15}/></button>}
            </td></tr>) : <tr><td colSpan={activeModel.list.columns.length + 1} className="empty-cell">{error ? "Records could not be loaded." : "No records found."}</td></tr>}
          </tbody></table></div><div className="table-footer"><span>Showing {rows?.results.length ?? 0} of {rows?.count ?? 0} records</span><div className="pagination"><button className="icon-button" disabled={page <= 1 || loading} onClick={() => setPage(p => p - 1)}><ChevronLeft size={17}/></button><span>Page {rows?.page ?? page}</span><button className="icon-button" disabled={!rows || page * rows.page_size >= rows.count || loading} onClick={() => setPage(p => p + 1)}><ChevronRight size={17}/></button></div></div></div>}
          {mode === "detail" && record && <div className="record-card"><div className="record-card-heading"><div><span className="eyebrow">RECORD #{String(recordId)}</span><h2>{String(record.__str__ ?? activeModel.label)}</h2></div><span className="record-tag">Saved record</span></div><div className="detail-grid">{activeModel.form.fields.map(field => <div className="detail-field" key={field.name}><span>{field.label}</span><strong>{displayFieldValue(record[field.name], field, relationOptions[field.name])}</strong>{field.help_text && <small>{field.help_text}</small>}</div>)}</div></div>}
          {(mode === "create" || mode === "edit") && <form className="record-card" onSubmit={saveRecord}><div className="form-grid">{activeModel.form.fields.map(field => <AdminFormField key={field.name} field={field} value={formValues[field.name]} options={relationOptions[field.name] || []} onChange={value => setFormValues(current => ({ ...current, [field.name]: value }))}/>)}</div><div className="form-actions"><button type="button" className="secondary-button" onClick={() => setMode(mode === "edit" ? "detail" : "list")}>Cancel</button><button className="primary-button" disabled={saving}><Save size={15}/>{saving ? "Saving…" : "Save"}</button></div></form>}
        </section> : activeSection === "System settings" ? <section><div className="page-heading"><div><div className="eyebrow">CONFIGURATION</div><h1>System settings</h1><p>Application and administrator information.</p></div></div><div className="settings-grid"><div className="info-card"><div className="metric-icon purple"><ShieldCheck/></div><h3>Authentication</h3><p>Sign-in is handled by Django staff authentication. API requests use your access token.</p></div><div className="info-card"><div className="metric-icon teal"><Database/></div><h3>API connection</h3><p>Admin API endpoint: <code>{process.env.NEXT_PUBLIC_API_BASE_URL || "/api/admin/"}</code></p></div></div></section> : <><div className="welcome-row"><div><div className="eyebrow">ADMINISTRATION OVERVIEW</div><h1>Good day, {user.full_name?.split(" ")[0] || user.username}</h1><p>Here’s what’s happening across your MedChat workspace.</p></div><div className="date-chip"><CalendarDays size={16}/>{new Intl.DateTimeFormat("en", { weekday: "short", month: "short", day: "numeric", year: "numeric" }).format(new Date())}</div></div><div className="metrics-grid"><Metric icon={Database} label="Registered models" value={String(totalModels)} note="Available admin resources" tone="blue"/><Metric icon={LayoutDashboard} label="Business modules" value={String(totalGroups)} note="Connected Django apps" tone="violet"/><Metric icon={ShieldCheck} label="Access level" value={user.is_superuser ? "Full" : "Staff"} note="Django permissions apply" tone="green"/><Metric icon={Activity} label="API status" value="Connected" note="Metadata loaded successfully" tone="amber"/></div><div className="dashboard-grid"><div className="panel modules-panel"><div className="panel-heading"><div><h2>Workspace modules</h2><p>Choose a module to manage its records.</p></div><span className="subtle-count">{totalModels} resources</span></div><div className="module-grid">{Object.entries(metadata.apps).map(([key, group]) => <div className="module-card" key={key}><div className="module-card-top"><div className="module-icon"><Stethoscope size={19}/></div><span>{group.models.length} resources</span></div><h3>{group.label}</h3><p>{group.models.filter(m => m.permissions.view).map(m => m.label).slice(0, 3).join(" · ") || "No visible resources"}</p><button onClick={() => { const m = group.models.find(m => m.permissions.view); if (m) select({ label: m.label, model: m }); }}>Open module <ArrowUpRight size={15}/></button></div>)}</div></div><div className="panel quick-panel"><div className="panel-heading"><div><h2>Quick access</h2><p>Frequently used resources</p></div></div><div className="quick-list">{allModels.filter(x => x.model.permissions.view).slice(0, 6).map(({ model }) => <button key={model.model} onClick={() => select({ label: model.label, model })}><div className="quick-icon"><ClipboardList size={17}/></div><span>{model.label}</span><ArrowDownRight size={15}/></button>)}</div></div></div><div className="footer-note"><ShieldCheck size={15}/> Data access and actions are enforced by Django permissions.</div></>}
      </div>
    </main>
  </div>;
}

function AdminFormField({ field, value, options, onChange }: { field: AdminField; value: unknown; options: RelationOption[]; onChange: (value: unknown) => void }) {
  const id = `field-${field.name}`;
  const existingFile = (field.widget === "file" || field.widget === "image") && typeof value === "string" && value.length > 0;
  const common = { id, name: field.name, required: field.required && !existingFile, disabled: !!field.read_only };
  return <label className={`admin-field ${field.widget === "multiline" ? "wide-field" : ""}`} htmlFor={id}>
    <span>{field.label}{field.required && <em> *</em>}</span>
    {field.choices?.length ? <select {...common} value={value == null ? "" : String(value)} onChange={e => onChange(e.target.value)}><option value="">---------</option>{field.choices.map(choice => <option key={String(choice.value)} value={String(choice.value)}>{choice.label}</option>)}</select>
    : field.widget === "relationship" ? <select {...common} value={value == null ? "" : String(value)} onChange={e => onChange(e.target.value || null)}><option value="">---------</option>{options.map(option => <option key={String(option.id)} value={String(option.id)}>{option.label}</option>)}</select>
    : field.widget === "multiselect" ? <select {...common} multiple value={Array.isArray(value) ? value.map(String) : []} onChange={e => onChange(Array.from(e.target.selectedOptions).map(o => o.value))}>{options.map(option => <option key={String(option.id)} value={String(option.id)}>{option.label}</option>)}</select>
    : field.widget === "switch" ? <input {...common} type="checkbox" className="switch-input" checked={Boolean(value)} onChange={e => onChange(e.target.checked)}/>
    : field.widget === "image" || field.widget === "file" ? <><input {...common} type="file" accept={field.widget === "image" ? "image/*" : undefined} onChange={e => onChange(e.target.files?.[0] ?? null)}/>{typeof value === "string" && value && <small>Current file: {value}</small>}</>
    : field.widget === "multiline" ? <textarea {...common} value={value == null ? "" : String(value)} maxLength={field.max_length} onChange={e => onChange(e.target.value)} rows={4}/>
    : <input {...common} type={inputType(field)} value={formatInputValue(field, value)} maxLength={field.max_length} onChange={e => onChange(e.target.value)} />}
    {field.help_text && <small>{field.help_text}</small>}
  </label>;
}
function inputType(field: AdminField) {
  if (field.widget === "date") return "date";
  if (field.widget === "datetime") return "datetime-local";
  if (field.widget === "time") return "time";
  if (field.widget === "number") return "number";
  if (field.widget === "email") return "email";
  if (field.widget === "url") return "url";
  return "text";
}
function formatInputValue(field: AdminField, value: unknown) {
  if (value === null || value === undefined) return "";
  const text = String(value);
  if (field.widget === "datetime") return text.replace(" ", "T").slice(0, 16);
  if (field.widget === "date") return text.slice(0, 10);
  if (field.widget === "time") return text.slice(0, 8);
  return text;
}
function displayFieldValue(value: unknown, field: AdminField, options?: RelationOption[]) {
  if (value === null || value === undefined || value === "") return "—";
  if (field.widget === "switch" || typeof value === "boolean") return value ? "Yes" : "No";
  if (field.widget === "relationship" && options) return options.find(o => String(o.id) === String(value))?.label ?? String(value);
  if (field.widget === "multiselect" && Array.isArray(value) && options) return value.map(v => options.find(o => String(o.id) === String(v))?.label ?? String(v)).join(", ");
  if (field.choices) return field.choices.find(c => String(c.value) === String(value))?.label ?? String(value);
  if (Array.isArray(value)) return value.join(", ");
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}
function formatValue(value: unknown): string {
  if (value === null || value === undefined || value === "") return "—";
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}
function Metric({ icon: Icon, label, value, note, tone }: { icon: typeof Database; label: string; value: string; note: string; tone: string }) {
  return <div className="metric-card"><div className={`metric-icon ${tone}`}><Icon size={19}/></div><div className="metric-label">{label}</div><div className="metric-value">{value}</div><div className="metric-note">{note}</div></div>;
}

export default function Home() {
  const [user, setUser] = useState<AdminUser | null>(null);
  const [metadata, setMetadata] = useState<AdminMetadata | null>(null);
  const [checking, setChecking] = useState(true);
  const [fatalError, setFatalError] = useState("");
  const load = useCallback(async () => {
    try { const data = await fetchMetadata(); setMetadata(data); setFatalError(""); }
    catch (e) { setFatalError(e instanceof Error ? e.message : "Could not load Admin metadata."); clearTokens(); setUser(null); }
  }, []);
  useEffect(() => {
    if (!getAccessToken()) { setChecking(false); return; }
    void Promise.all([fetchCurrentUser(), fetchMetadata()]).then(([currentUser, data]) => { setUser(currentUser); setMetadata(data); }).catch(() => clearTokens()).finally(() => setChecking(false));
  }, []);
  async function handleLogin(username: string, password: string) { const loggedIn = await login(username, password); setUser(loggedIn); await load(); }
  function logout() { clearTokens(); setUser(null); setMetadata(null); }
  if (checking) return <div className="loading-screen"><div className="loading-mark"><Activity/></div><span>Loading MedChat Admin…</span></div>;
  if (!getAccessToken() || !metadata) return <><LoginScreen onLogin={handleLogin}/>{fatalError && <div className="toast-error">{fatalError}</div>}</>;
  if (!user) return <LoginScreen onLogin={handleLogin}/>;
  return <AppShell user={user} metadata={metadata} onLogout={logout}/>;
}
