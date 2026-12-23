import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Activity, Boxes, CircleHelp, Cpu, Gauge, Globe2, LayoutDashboard,
  LogOut, Network, Plus, RadioTower, RefreshCw, ShieldCheck, Users, Wallet,
} from "lucide-react";

type Admin = { id: string; email: string; full_name: string; role: string; brand_id: string | null };
type Brand = { id: string; slug: string; name: string };
type Row = Record<string, unknown>;
type Tab = "dashboard" | "brands" | "nodes" | "plans" | "clients" | "subscriptions" | "inbounds" | "storeProducts" | "storeOrders" | "admins" | "auditLogs";

const API = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "") + "/api/v1";
const navigation: { id: Tab; label: string; icon: typeof LayoutDashboard }[] = [
  { id: "dashboard", label: "داشبورد", icon: LayoutDashboard },
  { id: "brands", label: "برندها", icon: Boxes },
  { id: "nodes", label: "نودها", icon: Network },
  { id: "plans", label: "پلن‌ها", icon: Wallet },
  { id: "clients", label: "کاربران", icon: Users },
  { id: "subscriptions", label: "اشتراک‌ها", icon: Activity },
  { id: "inbounds", label: "این‌باندها", icon: RadioTower },
  { id: "storeProducts", label: "محصولات فروشگاه", icon: Boxes },
  { id: "storeOrders", label: "سفارش‌های فروشگاه", icon: Wallet },
  { id: "admins", label: "مدیران سامانه", icon: ShieldCheck },
  { id: "auditLogs", label: "گزارش فعالیت", icon: Activity },
];

const resource: Record<Exclude<Tab, "dashboard">, { endpoint: string; title: string; columns: [string, string][]; fields: { name: string; label: string; type?: string; required?: boolean }[] }> = {
  brands: { endpoint: "brands", title: "مدیریت برندها", columns: [["name", "نام برند"], ["slug", "شناسه"], ["is_active", "وضعیت"]], fields: [{ name: "name", label: "نام برند", required: true }, { name: "slug", label: "شناسه انگلیسی", required: true }] },
  nodes: { endpoint: "nodes", title: "مدیریت نودها", columns: [["name", "نام نود"], ["address", "آدرس"], ["agent_id", "شناسه Agent"], ["status", "وضعیت"]], fields: [{ name: "name", label: "نام نود", required: true }, { name: "address", label: "IP یا دامنه", required: true }, { name: "agent_id", label: "Agent ID (حداقل ۸ کاراکتر)", required: true }, { name: "agent_secret", label: "کلید Agent (حداقل ۳۲ کاراکتر)", required: true }] },
  plans: { endpoint: "plans", title: "مدیریت پلن‌ها", columns: [["name", "نام پلن"], ["code", "کد"], ["duration_days", "مدت (روز)"], ["traffic_limit_bytes", "حجم (Byte)"], ["price_minor", "قیمت (واحد خرد)"], ["currency", "ارز"]], fields: [{ name: "code", label: "کد پلن", required: true }, { name: "name", label: "نام پلن", required: true }, { name: "duration_days", label: "مدت به روز", type: "number", required: true }, { name: "traffic_limit_bytes", label: "حجم به Byte", type: "number", required: true }, { name: "price_minor", label: "قیمت به واحد خرد", type: "number", required: true }, { name: "currency", label: "ارز (مثلاً EUR)", required: true }] },
  clients: { endpoint: "clients", title: "مدیریت کاربران", columns: [["display_name", "نام"], ["email", "ایمیل"], ["telegram_id", "شناسه تلگرام"], ["is_active", "وضعیت"]], fields: [{ name: "display_name", label: "نام کاربر", required: true }, { name: "email", label: "ایمیل", type: "email", required: true }, { name: "telegram_id", label: "Telegram ID (اختیاری)" }] },
  subscriptions: { endpoint: "subscriptions", title: "مدیریت اشتراک‌ها", columns: [["client_id", "شناسه کاربر"], ["plan_id", "شناسه پلن"], ["status", "وضعیت"], ["expires_at", "تاریخ انقضا"], ["used_bytes", "مصرف (Byte)"]], fields: [{ name: "client_id", label: "Client ID", required: true }, { name: "plan_id", label: "Plan ID", required: true }] },
  inbounds: { endpoint: "inbounds", title: "مدیریت این‌باندها", columns: [["tag", "Tag"], ["protocol", "پروتکل"], ["listen_port", "پورت"], ["network", "Network"], ["security", "Security"]], fields: [{ name: "node_id", label: "Node ID", required: true }, { name: "tag", label: "Inbound Tag", required: true }, { name: "protocol", label: "پروتکل (vless/vmess/trojan/shadowsocks)", required: true }, { name: "listen_port", label: "پورت", type: "number", required: true }, { name: "network", label: "Network", required: true }, { name: "security", label: "Security", required: true }] },
  storeProducts: { endpoint: "store/products", title: "محصولات فروشگاه", columns: [["name", "محصول"], ["code", "کد"], ["price_minor", "قیمت خرد"], ["currency", "ارز"], ["delivery_type", "تحویل"]], fields: [{ name: "code", label: "کد محصول", required: true }, { name: "name", label: "نام محصول", required: true }, { name: "description", label: "توضیحات" }, { name: "price_minor", label: "قیمت خرد", type: "number", required: true }, { name: "currency", label: "ارز", required: true }, { name: "delivery_type", label: "نوع تحویل (manual/subscription)", required: true }] },
  storeOrders: { endpoint: "store/orders", title: "سفارش‌های فروشگاه", columns: [["id", "شناسه سفارش"], ["client_id", "کاربر"], ["product_id", "محصول"], ["quantity", "تعداد"], ["total_minor", "مبلغ خرد"], ["status", "وضعیت"]], fields: [{ name: "client_id", label: "Client ID", required: true }, { name: "product_id", label: "Product ID", required: true }, { name: "quantity", label: "تعداد", type: "number", required: true }] },
  admins: { endpoint: "admins", title: "مدیریت مدیران", columns: [["full_name", "نام مدیر"], ["email", "ایمیل"], ["role", "نقش"], ["brand_id", "شناسه برند"], ["is_active", "وضعیت"]], fields: [{ name: "email", label: "ایمیل", type: "email", required: true }, { name: "full_name", label: "نام کامل", required: true }, { name: "password", label: "گذرواژه (حداقل ۱۴ کاراکتر)", type: "password", required: true }, { name: "role", label: "نقش (brand_admin/support)", required: true }] },
  auditLogs: { endpoint: "audit-logs", title: "گزارش فعالیت مدیران", columns: [["created_at", "زمان"], ["action", "عملیات"], ["resource_type", "نوع منبع"], ["resource_id", "شناسه منبع"], ["actor_id", "مدیر"]], fields: [] },
};

async function request<T>(path: string, token: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(API + path, {
    ...init,
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}`, ...(init.headers || {}) },
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.detail || `HTTP ${response.status}`);
  return body as T;
}

function Login({ onLogin }: { onLogin: (token: string) => Promise<void> }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(event: React.FormEvent) {
    event.preventDefault(); setBusy(true); setError("");
    try {
      const response = await fetch(API + "/auth/token", { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body: new URLSearchParams({ username: email, password }) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "ورود ناموفق بود");
      await onLogin(data.access_token);
    } catch (e) { setError(e instanceof Error ? e.message : "خطای نامشخص"); }
    finally { setBusy(false); }
  }
  return <div className="login-screen"><form className="login-card" onSubmit={submit}>
    <div className="brand-lockup login-brand"><div className="brand-mark">A</div><div><strong>AVANO</strong><span>CONTROL CENTER</span></div></div>
    <div className="eyebrow">SECURE ADMIN ACCESS</div><h1>ورود به پنل مدیریت</h1><p>برای ادامه، اطلاعات حساب مدیر را وارد کنید.</p>
    <label>ایمیل مدیر<input type="email" autoComplete="username" value={email} onChange={e => setEmail(e.target.value)} required /></label>
    <label>گذرواژه<input type="password" autoComplete="current-password" value={password} onChange={e => setPassword(e.target.value)} required /></label>
    {error && <div className="form-error">{error}</div>}
    <button className="primary-button login-submit" disabled={busy}>{busy ? "در حال ورود..." : "ورود امن به سامانه"}</button>
    <small>اتصال رمزنگاری‌شده با توکن دسترسی کوتاه‌مدت</small>
  </form></div>;
}

function App() {
  const [token, setToken] = useState(() => sessionStorage.getItem("avano_access_token") || "");
  const [admin, setAdmin] = useState<Admin | null>(null);
  const [brands, setBrands] = useState<Brand[]>([]);
  const [brandId, setBrandId] = useState("");
  const [tab, setTab] = useState<Tab>("dashboard");
  const [rows, setRows] = useState<Row[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [formOpen, setFormOpen] = useState(false);
  const [form, setForm] = useState<Record<string, string>>({});

  const signOut = useCallback(() => {
    sessionStorage.removeItem("avano_access_token"); setToken(""); setAdmin(null); setBrands([]); setRows([]);
  }, []);

  const onLogin = useCallback(async (newToken: string) => {
    sessionStorage.setItem("avano_access_token", newToken);
    setToken(newToken);
    const profile = await request<Admin>("/auth/me", newToken);
    setAdmin(profile);
  }, []);

  useEffect(() => {
    if (!token) return;
    let active = true;
    request<Admin>("/auth/me", token).then(profile => { if (active) setAdmin(profile); }).catch(() => { if (active) signOut(); });
    return () => { active = false; };
  }, [token, signOut]);

  const load = useCallback(async () => {
    if (!token || !admin) return;
    setLoading(true); setError("");
    try {
      const brandList = await request<Brand[]>("/brands", token);
      setBrands(brandList);
      const effectiveBrand = admin.role === "super_admin" ? brandId : (admin.brand_id || "");
      if (tab === "dashboard") {
        const [nodes, clients, plans, subscriptions] = await Promise.all([
          request<Row[]>("/nodes", token), request<Row[]>("/clients", token),
          request<Row[]>("/plans", token), request<Row[]>("/subscriptions", token),
        ]);
        setRows([{ kind: "summary", nodes: nodes.length, clients: clients.length, plans: plans.length, subscriptions: subscriptions.length }]);
      } else {
        const meta = resource[tab];
        const query = admin.role === "super_admin" && effectiveBrand ? `?brand_id=${encodeURIComponent(effectiveBrand)}` : "";
        setRows(await request<Row[]>(`/${meta.endpoint}${query}`, token));
      }
    } catch (e) { setError(e instanceof Error ? e.message : "دریافت اطلاعات ناموفق بود"); }
    finally { setLoading(false); }
  }, [token, admin, tab, brandId]);

  useEffect(() => { if (admin) void load(); }, [admin, load]);

  const fields = useMemo(() => tab === "dashboard" ? [] : resource[tab].fields, [tab]);
  function openForm() {
    const initial: Record<string, string> = {};
    if (tab !== "brands") initial.brand_id = admin?.role === "super_admin" ? (brandId || brands[0]?.id || "") : (admin?.brand_id || "");
    for (const field of fields) initial[field.name] = "";
    setForm(initial); setFormOpen(true);
  }
  async function runOrderAction(row: Row, action: "approve" | "pay" | "fulfill") {
    const id = String(row.id || "");
    if (action === "pay" && !window.confirm("فقط در صورتی ادامه دهید که پرداخت مشتری را خارج از سامانه بررسی کرده‌اید. آیا پرداخت را تأیید می‌کنید؟")) return;
    setError("");
    try {
      if (action === "approve") await request(`/store/orders/${id}/approve`, token, { method: "POST" });
      if (action === "pay") {
        const payment = await request<{ id: string }>(`/store/orders/${id}/payments`, token, { method: "POST", body: JSON.stringify({ provider: "manual" }) });
        await request(`/store/payments/${payment.id}/confirm`, token, { method: "POST" });
      }
      if (action === "fulfill") await request(`/store/orders/${id}/fulfill`, token, { method: "POST" });
      await load();
    } catch (e) { setError(e instanceof Error ? e.message : "تغییر وضعیت سفارش ناموفق بود"); }
  }

  async function createRecord(event: React.FormEvent) {
    event.preventDefault(); if (tab === "dashboard") return;
    setError("");
    try {
      const payload: Record<string, unknown> = { ...form };
      for (const field of fields) if (field.type === "number") payload[field.name] = Number(form[field.name]);
      await request(`/${resource[tab].endpoint}`, token, { method: "POST", body: JSON.stringify(payload) });
      setFormOpen(false); await load();
    } catch (e) { setError(e instanceof Error ? e.message : "ثبت اطلاعات ناموفق بود"); }
  }

  if (!token || !admin) return <Login onLogin={onLogin} />;

  const summary = rows[0] || {};
  return <main className="app-shell">
    <aside className="sidebar">
      <div className="brand-lockup"><div className="brand-mark">A</div><div><strong>AVANO</strong><span>CONTROL CENTER</span></div></div>
      <div className="workspace-label">فضای کاری</div>
      <select className="workspace-select" value={brandId} onChange={e => setBrandId(e.target.value)} disabled={admin.role !== "super_admin"}>
        <option value="">{admin.role === "super_admin" ? "همه برندها" : (brands[0]?.name || "برند من")}</option>
        {brands.map(b => <option value={b.id} key={b.id}>{b.name}</option>)}
      </select>
      <div className="nav-label">مدیریت</div>
      <nav>{navigation.filter(item => item.id !== "admins" || admin.role === "super_admin").map(({ id, label, icon: Icon }) => <button key={id} className={tab === id ? "nav-item active" : "nav-item"} onClick={() => { setTab(id); setFormOpen(false); }}><Icon size={18} /><span>{label}</span></button>)}</nav>
      <div className="nav-label lower-label">سیستم</div>
      <div className="nav-item"><ShieldCheck size={18} /><span>{admin.role}</span></div>
      <button className="nav-item" onClick={signOut}><LogOut size={18} /><span>خروج امن</span></button>
      <div className="sidebar-bottom"><div className="avatar">{admin.full_name.slice(0, 2)}</div><div className="account"><strong>{admin.full_name}</strong><span>{admin.email}</span></div><CircleHelp size={18} /></div>
    </aside>
    <section className="main-area">
      <header className="topbar"><div className="breadcrumb">AVANO <span>/</span> {navigation.find(n => n.id === tab)?.label}</div><div className="top-actions"><span className="environment"><i /> اتصال API</span><button className="language-button"><Globe2 size={16} /> فارسی</button><div className="avatar small">{admin.full_name.slice(0, 2)}</div></div></header>
      <div className="page-content">
        <div className="page-heading"><div><div className="eyebrow">CONTROL PLANE <span>•</span> LIVE API</div><h1>{tab === "dashboard" ? "داشبورد مدیریت" : resource[tab].title}</h1><p>مدیریت متمرکز زیرساخت AVANO و سرویس‌های متصل</p></div><div className="heading-actions"><button className="secondary-button" onClick={() => void load()}><RefreshCw size={15} /> بروزرسانی</button>{tab !== "dashboard" && tab !== "auditLogs" && <button className="primary-button" onClick={openForm}><Plus size={16} /> ثبت مورد جدید</button>}</div></div>
        {error && <div className="form-error page-error">{error}</div>}
        {tab === "dashboard" ? <>
          <div className="notice"><div className="notice-icon"><ShieldCheck size={19} /></div><div><strong>اتصال به API برقرار است</strong><p>آمار زیر از API دریافت می‌شود. وضعیت آنلاین نودها تا زمان پیاده‌سازی Node Agent قابل تأیید نیست.</p></div><span className="notice-tag">AUTHENTICATED</span></div>
          <div className="section-title"><h2>نمای کلی</h2><span>اطلاعات فعلی پایگاه داده</span></div>
          <div className="stats-grid">
            <Stat title="کاربران ثبت‌شده" value={summary.clients ?? "—"} icon={<Users size={19} />} tone="blue" />
            <Stat title="پلن‌ها" value={summary.plans ?? "—"} icon={<Boxes size={19} />} tone="violet" />
            <Stat title="اشتراک‌ها" value={summary.subscriptions ?? "—"} icon={<Gauge size={19} />} tone="green" />
            <Stat title="نودهای ثبت‌شده" value={summary.nodes ?? "—"} icon={<Cpu size={19} />} tone="amber" />
          </div>
          <div className="content-grid"><article className="panel-card"><div className="panel-heading"><div><h2>برندهای فعال</h2><p>فضاهای کاری مجزا</p></div></div>{brands.length ? brands.map(b => <div className="simple-row" key={b.id}><span>{b.name}</span><code>{b.slug}</code></div>) : <Empty text="هنوز برندی ثبت نشده است." />}</article><article className="panel-card"><div className="panel-heading"><div><h2>وضعیت زیرساخت</h2><p>وضعیت قابلیت‌های اجرایی</p></div><RadioTower size={18} className="muted-icon" /></div><div className="simple-row"><span>مدیریت نودها</span><b className="status-pending">در انتظار Node Agent</b></div><div className="simple-row"><span>هسته Xray</span><b className="status-pending">اتصال پیاده‌سازی نشده</b></div><div className="simple-row"><span>پرداخت و ربات تلگرام</span><b className="status-pending">در انتظار اتصال</b></div></article></div>
        </> : <article className="panel-card table-panel">
          <div className="panel-heading"><div><h2>{resource[tab].title}</h2><p>{rows.length} مورد ثبت‌شده</p></div><span className="table-state">{loading ? "در حال دریافت..." : "داده زنده API"}</span></div>
          {formOpen && <form className="record-form" onSubmit={createRecord}>
            {tab !== "brands" && <label>برند<select value={form.brand_id || ""} onChange={e => setForm(v => ({ ...v, brand_id: e.target.value }))} required><option value="">انتخاب برند</option>{brands.map(b => <option key={b.id} value={b.id}>{b.name}</option>)}</select></label>}
            {fields.map(field => <label key={field.name}>{field.label}<input type={field.type || "text"} value={form[field.name] || ""} required={field.required} onChange={e => setForm(v => ({ ...v, [field.name]: e.target.value }))} /></label>)}
            <div className="form-actions"><button type="button" className="secondary-button" onClick={() => setFormOpen(false)}>انصراف</button><button className="primary-button">ذخیره اطلاعات</button></div>
          </form>}
          {loading ? <Empty text="در حال دریافت اطلاعات..." /> : rows.length ? <div className="table-wrap"><table><thead><tr>{resource[tab].columns.map(c => <th key={c[0]}>{c[1]}</th>)}{tab === "storeOrders" && <th>عملیات</th>}</tr></thead><tbody>{rows.map((row, i) => <tr key={String(row.id || i)}>{resource[tab].columns.map(([key]) => <td key={key}>{formatValue(row[key])}</td>)}{tab === "storeOrders" && <td className="row-actions">{row.status === "pending_review" && <button className="mini-action" onClick={() => void runOrderAction(row, "approve")}>تأیید سفارش</button>}{row.status === "awaiting_payment" && <button className="mini-action" onClick={() => void runOrderAction(row, "pay")}>تأیید دستی پرداخت</button>}{row.status === "paid" && <button className="mini-action" onClick={() => void runOrderAction(row, "fulfill")}>تکمیل سفارش</button>}</td>}</tr>)}</tbody></table></div> : <Empty text="هنوز موردی ثبت نشده است. برای شروع از «ثبت مورد جدید» استفاده کنید." />}
        </article>}
        <div className="footer-note"><span>AVANO PANEL · 0.2.0</span><span>کنترل دسترسی سمت سرور و جداسازی داده‌ها بر اساس برند</span></div>
      </div>
    </section>
  </main>;
}

function Stat({ title, value, icon, tone }: { title: string; value: unknown; icon: React.ReactNode; tone: string }) {
  return <article className="stat-card"><div className="stat-top"><span>{title}</span><div className={`stat-icon ${tone}`}>{icon}</div></div><div className="stat-value">{String(value)}</div><div className="stat-foot">دریافت‌شده از پایگاه داده</div></article>;
}
function Empty({ text }: { text: string }) { return <div className="empty-state"><div className="empty-graphic"><Boxes size={24} /></div><strong>{text}</strong></div>; }
function formatValue(value: unknown): string {
  if (value === null || value === undefined || value === "") return "—";
  if (typeof value === "boolean") return value ? "فعال" : "غیرفعال";
  if (typeof value === "object") return String(value);
  return String(value);
}
export default App;
