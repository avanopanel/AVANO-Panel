import { Activity, ArrowDownLeft, ArrowUpLeft, Boxes, CircleHelp, Cpu, Gauge, Globe2, LayoutDashboard, Network, RadioTower, Settings2, ShieldCheck, Users, Wallet } from "lucide-react";

const navigation = [
  { label: "داشبورد", icon: LayoutDashboard, active: true },
  { label: "کاربران", icon: Users },
  { label: "نودها", icon: Network },
  { label: "این‌باندها", icon: RadioTower },
  { label: "پلن‌ها و اشتراک‌ها", icon: Boxes },
  { label: "گزارش ترافیک", icon: Activity },
];

function App() {
  return (
    <main className="app-shell">
      <aside className="sidebar">
        <div className="brand-lockup">
          <div className="brand-mark">A</div>
          <div><strong>AVANO</strong><span>CONTROL CENTER</span></div>
        </div>
        <div className="workspace-label">فضای کاری</div>
        <button className="workspace-switch"><span className="workspace-dot" /> مدیریت مرکزی <span className="chevron">⌄</span></button>
        <div className="nav-label">مدیریت</div>
        <nav>
          {navigation.map(({ label, icon: Icon, active }) => (
            <a className={active ? "nav-item active" : "nav-item"} href="#" key={label} aria-current={active ? "page" : undefined}>
              <Icon size={18} strokeWidth={1.8} /><span>{label}</span>
            </a>
          ))}
        </nav>
        <div className="nav-label lower-label">سیستم</div>
        <a className="nav-item" href="#"><ShieldCheck size={18} /><span>مدیران و دسترسی‌ها</span></a>
        <a className="nav-item" href="#"><Settings2 size={18} /><span>تنظیمات</span></a>
        <div className="sidebar-bottom"><div className="avatar">AP</div><div className="account"><strong>مدیر سیستم</strong><span>حساب اصلی</span></div><CircleHelp size={18} /></div>
      </aside>

      <section className="main-area">
        <header className="topbar">
          <div className="breadcrumb">AVANO <span>/</span> داشبورد</div>
          <div className="top-actions"><span className="environment"><i /> محیط توسعه</span><button className="language-button"><Globe2 size={16} /> فارسی</button><div className="avatar small">AP</div></div>
        </header>

        <div className="page-content">
          <div className="page-heading">
            <div><div className="eyebrow">CONTROL PLANE <span>•</span> OVERVIEW</div><h1>داشبورد مدیریت</h1><p>نمای کلی وضعیت سرویس‌ها و زیرساخت AVANO</p></div>
            <div className="date-chip">نسخه اولیه <b>0.1.0</b></div>
          </div>

          <div className="notice"><div className="notice-icon"><ShieldCheck size={19} /></div><div><strong>محیط اولیه پروژه</strong><p>این داشبورد فعلاً رابط نمایشی است؛ هنوز به دیتابیس، نودها یا هسته Xray متصل نشده است.</p></div><span className="notice-tag">DEVELOPMENT</span></div>

          <div className="section-title"><h2>نمای کلی</h2><span>اطلاعات واقعی پس از اتصال API نمایش داده می‌شود</span></div>
          <div className="stats-grid">
            <article className="stat-card"><div className="stat-top"><span>کاربران فعال</span><div className="stat-icon blue"><Users size={19} /></div></div><div className="stat-value">—</div><div className="stat-foot">در انتظار اتصال دیتابیس</div></article>
            <article className="stat-card"><div className="stat-top"><span>نودهای آنلاین</span><div className="stat-icon green"><Network size={19} /></div></div><div className="stat-value">— <small>/ —</small></div><div className="stat-foot">عامل نود هنوز پیاده‌سازی نشده</div></article>
            <article className="stat-card"><div className="stat-top"><span>مصرف ترافیک</span><div className="stat-icon violet"><Gauge size={19} /></div></div><div className="stat-value">— <small>GB</small></div><div className="stat-foot">داده آماری موجود نیست</div></article>
            <article className="stat-card"><div className="stat-top"><span>وضعیت هسته</span><div className="stat-icon amber"><Cpu size={19} /></div></div><div className="stat-value status-pending">در انتظار</div><div className="stat-foot">اتصال امن Xray تعریف نشده</div></article>
          </div>

          <div className="content-grid">
            <article className="panel-card node-panel">
              <div className="panel-heading"><div><h2>وضعیت نودها</h2><p>نمایش سلامت سرورهای متصل</p></div><button className="text-button">مشاهده همه <ArrowLeftIcon /></button></div>
              <div className="empty-state"><div className="empty-graphic"><RadioTower size={25} /></div><strong>هنوز نودی ثبت نشده است</strong><p>پس از پیاده‌سازی Node Agent، می‌توانید سرورهای Xray را به پنل متصل کنید.</p><span className="outline-label">NODE AGENT · PLANNED</span></div>
            </article>
            <article className="panel-card activity-panel">
              <div className="panel-heading"><div><h2>فعالیت‌های اخیر</h2><p>رویدادهای ثبت‌شده در سامانه</p></div><Activity size={18} className="muted-icon" /></div>
              <div className="activity-empty"><div className="activity-line"><span className="activity-dot" /></div><div><strong>هنوز رویدادی ثبت نشده</strong><p>گزارش فعالیت مدیران و تغییرات سیستمی در این بخش قرار می‌گیرد.</p></div></div>
            </article>
          </div>

          <div className="footer-note"><span>AVANO PANEL</span><span>ساخته‌شده برای مدیریت متمرکز زیرساخت Xray</span></div>
        </div>
      </section>
    </main>
  );
}

function ArrowLeftIcon() {
  return <ArrowDownLeft size={14} className="rotated-arrow" />;
}

export default App;
