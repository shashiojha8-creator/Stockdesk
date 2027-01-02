from __future__ import annotations

LOGIN_CSS = """
:root {
  --bg-1: #070d19;
  --bg-2: #0f1a33;
  --card: rgba(15, 23, 42, 0.92);
  --border: rgba(148, 163, 184, 0.22);
  --text: #f8fafc;
  --muted: #94a3b8;
  --accent: #38bdf8;
  --accent-2: #2563eb;
  --danger: #f87171;
}
* { box-sizing: border-box; font-family: system-ui, -apple-system, sans-serif; }
html, body { min-height: 100%; margin: 0; }
body {
  margin: 0;
  min-height: 100vh;
  display: grid;
  place-items: center;
  padding: 16px;
  color: var(--text);
  background-color: var(--bg-1);
  background-image:
    radial-gradient(circle at 18% 12%, rgba(56, 189, 248, 0.16), transparent 40%),
    radial-gradient(circle at 85% 82%, rgba(37, 99, 235, 0.20), transparent 46%),
    linear-gradient(155deg, var(--bg-1), var(--bg-2));
  background-repeat: no-repeat;
  background-attachment: fixed;
}
.card {
  width: 100%;
  max-width: 390px;
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 24px 22px;
  box-shadow: 0 24px 54px rgba(2, 6, 23, 0.62);
  backdrop-filter: blur(12px);
}
.brand-mark {
  font-size: 1.55rem;
  font-weight: 900;
  letter-spacing: 0.08em;
  background: linear-gradient(90deg, #38bdf8, #818cf8);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}
.company-sub {
  margin: 4px 0 12px;
  font-size: 0.92rem;
  font-weight: 600;
  color: #e2e8f0;
}
.tag {
  display: inline-block;
  font-size: 0.72rem;
  color: var(--accent);
  border: 1px solid rgba(56, 189, 248, 0.35);
  background: rgba(56, 189, 248, 0.10);
  padding: 3px 9px;
  border-radius: 999px;
  margin-bottom: 14px;
}
h2 { margin: 0 0 6px; font-size: 1.25rem; }
p { margin: 0 0 16px; color: var(--muted); font-size: 0.88rem; }
label { display: block; font-size: 0.84rem; margin-bottom: 5px; color: #cbd5e1; }
input, select {
  width: 100%;
  padding: 10px 11px;
  border: 1px solid rgba(148, 163, 184, 0.25);
  border-radius: 9px;
  margin-bottom: 12px;
  font-size: 0.92rem;
  background: rgba(2, 6, 23, 0.68);
  color: var(--text);
  transition: border-color 0.15s ease, box-shadow 0.15s ease;
}
input:focus, select:focus {
  outline: none;
  border-color: var(--accent);
  box-shadow: 0 0 0 3px rgba(56, 189, 248, 0.16);
}
.pw-wrap {
  position: relative;
  display: flex;
  align-items: center;
  width: 100%;
  margin-bottom: 12px;
}
.pw-wrap input {
  width: 100%;
  margin-bottom: 0;
  padding-right: 44px;
}
.pw-toggle {
  position: absolute;
  right: 8px;
  top: 50%;
  transform: translateY(-50%);
  width: auto;
  padding: 4px 6px;
  background: transparent;
  border: none;
  box-shadow: none;
  color: var(--muted);
  font-size: 1rem;
  line-height: 1;
  cursor: pointer;
}
.pw-toggle:hover {
  color: var(--accent);
  filter: none;
}
button {
  width: 100%;
  padding: 10px;
  border: none;
  border-radius: 9px;
  background: linear-gradient(135deg, var(--accent-2), var(--accent));
  color: #fff;
  font-weight: 600;
  cursor: pointer;
  box-shadow: 0 8px 20px rgba(37, 99, 235, 0.32);
}
button:hover { filter: brightness(1.06); }
.msg { margin-top: 10px; font-size: 0.85rem; color: var(--danger); min-height: 18px; }

.contact-dock {
  position: fixed;
  right: 14px;
  bottom: 14px;
  z-index: 50;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 8px;
}
.contact-toggle {
  width: auto;
  padding: 7px 12px;
  border-radius: 999px;
  font-size: 0.78rem;
  font-weight: 600;
  background: rgba(15, 23, 42, 0.92);
  color: var(--text);
  border: 1px solid var(--border);
  box-shadow: 0 10px 25px rgba(2, 6, 23, 0.45);
}
.contact-toggle:hover { border-color: var(--accent); }
.contact-pop {
  display: none;
  min-width: 210px;
  max-width: 260px;
  padding: 10px 12px;
  border-radius: 10px;
  background: rgba(15, 23, 42, 0.96);
  border: 1px solid var(--border);
  box-shadow: 0 14px 32px rgba(2, 6, 23, 0.6);
  font-size: 0.78rem;
  color: var(--muted);
}
.contact-pop.open { display: block; }
.contact-brand { color: #e2e8f0; font-weight: 600; margin-bottom: 6px; }
.contact-links { display: flex; gap: 10px; flex-wrap: wrap; }
.contact-links a { color: var(--accent); text-decoration: none; font-weight: 500; }
.contact-links a:hover { text-decoration: underline; }
"""

DASHBOARD_CSS = """
:root {
  --bg:#eef2f7; --card:#ffffff; --surface:#f8fafc; --border:#d8dee9; --border-soft:#e2e8f0;
  --primary:#2563eb; --primary-glow:rgba(37, 99, 235, 0.16);
  --text:#0f172a; --muted:#64748b; --danger:#dc2626; --ok:#15803d; --warn:#b45309;
  --accent:#0284c7;
  --st-ok-bg:#ecfdf5; --st-ok-bd:#6ee7b7; --st-ok-tx:#047857;
  --st-low-bg:#fffbeb; --st-low-bd:#fcd34d; --st-low-tx:#b45309;
  --st-out-bg:#fef2f2; --st-out-bd:#fca5a5; --st-out-tx:#b91c1c;
}
* { box-sizing:border-box; font-family:system-ui,-apple-system,sans-serif; }
html, body { min-height:100%; margin:0; }
body {
  margin:0;
  padding:14px;
  background-color:var(--bg);
  background-image:
    radial-gradient(circle at 12% 0%, rgba(56, 189, 248, 0.18), transparent 36%),
    linear-gradient(180deg, #0b1120 0%, #172554 200px, var(--bg) 200px, var(--bg) 100%);
  background-repeat:no-repeat;
  background-attachment:fixed;
  color:var(--text);
}
body[data-theme="dark"] {
  --bg:#070d19; --card:#0f172a; --surface:#111c33; --border:rgba(148, 163, 184, 0.18); --border-soft:rgba(148, 163, 184, 0.12);
  --primary:#3b82f6; --primary-glow:rgba(59, 130, 246, 0.24);
  --text:#f1f5f9; --muted:#94a3b8; --danger:#f87171; --ok:#4ade80; --warn:#fbbf24;
  --accent:#38bdf8;
  --st-ok-bg:rgba(16, 185, 129, 0.14); --st-ok-bd:#10b981; --st-ok-tx:#6ee7b7;
  --st-low-bg:rgba(245, 158, 11, 0.16); --st-low-bd:#f59e0b; --st-low-tx:#fcd34d;
  --st-out-bg:rgba(239, 68, 68, 0.18); --st-out-bd:#ef4444; --st-out-tx:#fca5a5;
  background-color:#070d19;
  background-image:
    radial-gradient(circle at 14% 0%, rgba(56, 189, 248, 0.14), transparent 38%),
    radial-gradient(circle at 86% 6%, rgba(59, 130, 246, 0.12), transparent 36%),
    linear-gradient(180deg, #060b16 0%, #0b1326 240px, #070d19 240px, #070d19 100%);
}
.container {
  width:100%; max-width:1480px; margin:auto; background:var(--card);
  padding:16px 18px; border-radius:16px; border:1px solid var(--border);
  box-shadow:0 18px 42px rgba(2, 6, 23, 0.18);
}
body[data-theme="dark"] .container {
  background:rgba(15, 23, 42, 0.92);
  box-shadow:0 22px 54px rgba(2, 6, 23, 0.58);
  backdrop-filter:blur(10px);
}

/* Header & Session Strip (Logout isolated right) */
.brand-bar {
  display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;
  padding-bottom:12px; border-bottom:1px solid var(--border-soft); margin-bottom:12px;
}
.brand-bar > div:first-child { display:flex; flex-direction:column; gap:2px; min-width:0; }
.brand-bar > div:last-child { display:flex; align-items:center; gap:8px; flex-wrap:wrap; margin-left:auto; }
.brand-skj {
  font-size:1.38rem; font-weight:900; letter-spacing:0.06em; line-height:1.1;
  background:linear-gradient(90deg, #38bdf8, #818cf8);
  -webkit-background-clip:text; -webkit-text-fill-color:transparent;
}
.brand-company { font-size:0.83rem; color:var(--muted); font-weight:600; }

.err-banner {
  display:block; background:#fef3c7; color:#92400e; border:1px solid #fcd34d;
  padding:8px 12px; border-radius:8px; margin-bottom:12px; font-size:0.84rem;
}
.err-banner.bad { background:#fee2e2; color:#991b1b; border-color:#fca5a5; }
body[data-theme="dark"] .err-banner { background:rgba(245, 158, 11, 0.12); color:#fde68a; border-color:rgba(245, 158, 11, 0.35); }
body[data-theme="dark"] .err-banner.bad { background:rgba(239, 68, 68, 0.14); color:#fecaca; border-color:rgba(239, 68, 68, 0.38); }

/* Context & Action Bar */
.topbar {
  display:flex; flex-direction:column; gap:10px;
  margin-bottom:12px; padding:10px 12px; border-radius:12px;
  background:var(--surface); border:1px solid var(--border);
}
.topbar-head {
  display:flex; justify-content:space-between; align-items:center;
  gap:10px; flex-wrap:wrap;
}
.topbar-brand {
  display:flex; align-items:center; gap:8px; flex-wrap:wrap; min-width:0;
}
.topbar-utility {
  display:flex; align-items:center; gap:10px; margin-left:auto; flex-wrap:wrap;
}
.topbar-sep {
  width:1px; height:20px; background:var(--border);
}
.topbar-actions {
  display:flex; justify-content:space-between; align-items:center;
  gap:8px; flex-wrap:wrap;
}
.ctrl-group {
  display:flex; flex-wrap:wrap; gap:6px; align-items:center;
}
.ctrl-group > label {
  display:inline-flex; align-items:center; gap:6px;
  font-size:0.82rem; color:var(--muted); font-weight:600;
}
.controls { display:flex; flex-wrap:wrap; gap:6px; align-items:center; }
.controls > * { min-width:0; }
.controls > label { display:inline-flex; align-items:center; gap:6px; font-size:0.82rem; color:var(--muted); font-weight:600; }
input, select, button {
  padding:7px 11px; border:1px solid var(--border); border-radius:8px; font-size:0.85rem;
  transition:border-color 0.15s ease, box-shadow 0.15s ease, background 0.15s ease;
}
input:focus, select:focus { outline:none; border-color:var(--accent); box-shadow:0 0 0 3px var(--primary-glow); }
button {
  cursor:pointer; background:var(--primary); color:#fff; border:1px solid transparent; font-weight:600;
  white-space:nowrap;
}
button:hover:not(:disabled) { filter:brightness(1.07); }
button:disabled { opacity:0.65; cursor:wait; }
button.secondary { background:#e2e8f0; color:#0f172a; border-color:transparent; }
button.warn { background:#fef3c7; color:var(--warn); border-color:#fcd34d; }
button.danger { background:#fee2e2; color:var(--danger); border-color:#fca5a5; }
body[data-theme="dark"] button.secondary { background:#18243d; color:#e2e8f0; border:1px solid var(--border); }
body[data-theme="dark"] button.secondary:hover { border-color:var(--accent); }
body[data-theme="dark"] button.warn { background:rgba(245, 158, 11, 0.14); color:#fde68a; border-color:rgba(245, 158, 11, 0.35); }
body[data-theme="dark"] button.danger { background:rgba(239, 68, 68, 0.16); color:#fecaca; border-color:rgba(239, 68, 68, 0.38); }

/* Navigation Tabs */
.tabs {
  display:flex; gap:6px; margin-bottom:14px; flex-wrap:wrap;
  padding-bottom:10px; border-bottom:1px solid var(--border-soft);
}
.tab { border-radius:8px; padding:7px 12px; font-size:0.84rem; }
.tab.active, .ledger-filter.active {
  background:#0f172a; color:#fff; box-shadow:0 4px 14px rgba(15, 23, 42, 0.25);
}
body[data-theme="dark"] .tab.active,
body[data-theme="dark"] .ledger-filter.active {
  background:linear-gradient(135deg, #2563eb, #0284c7); color:#fff;
  border-color:rgba(56, 189, 248, 0.45);
  box-shadow:0 4px 16px rgba(37, 99, 235, 0.35);
}

/* Grouped Workspace Navigation */
.nav-zones {
  display:flex; flex-wrap:wrap; gap:10px; align-items:stretch;
  margin-bottom:14px; padding:10px; border-radius:12px;
  background:var(--surface); border:1px solid var(--border);
}
.nav-zone {
  display:flex; flex-direction:column; gap:6px;
  padding:8px 10px; border-radius:10px;
  background:var(--card); border:1px solid var(--border-soft);
}
.nav-zone-primary {
  border-color:rgba(56, 189, 248, 0.45);
}
.nav-zone-ops {
  flex:1 1 360px;
}
.nav-zone-side {
  margin-left:auto;
  border-color:rgba(251, 191, 36, 0.35);
}
.nav-label {
  font-size:0.7rem; font-weight:700; letter-spacing:0.05em;
  text-transform:uppercase; color:var(--muted);
}
.nav-zone .tabs {
  margin:0; padding:0; border:none; gap:6px; flex-wrap:wrap;
}
.tab.nav-audit {
  border-color:rgba(251, 191, 36, 0.65);
}
body[data-theme="dark"] .nav-zone {
  background:rgba(15, 23, 42, 0.72);
}

/* KPI Strip */
.summary {
  display:grid; grid-template-columns:repeat(auto-fit,minmax(156px,1fr));
  gap:10px; margin-bottom:14px; align-items:stretch;
}
.kpi {
  border:1px solid var(--border); border-radius:12px; padding:11px 13px;
  background:var(--surface); transition:border-color 0.15s ease, transform 0.15s ease;
  display:flex; flex-direction:column; justify-content:space-between; gap:4px; min-width:0;
}
.kpi:hover { border-color:var(--accent); transform:translateY(-1px); }
.kpi small { color:var(--muted); display:block; font-size:0.75rem; line-height:1.25; }
.kpi strong { font-size:1.12rem; letter-spacing:-0.01em; line-height:1.25; overflow-wrap:anywhere; }

/* Overview Charts & Cards */
.chart-grid { display:grid; grid-template-columns:repeat(auto-fit, minmax(320px, 1fr)); gap:12px; margin-bottom:14px; }
.chart-card {
  border:1px solid var(--border); border-radius:12px; padding:14px;
  background:var(--surface); min-width:0; display:flex; flex-direction:column; gap:8px;
}
.chart-card .avail-list { max-height:260px; overflow:auto; }
.status-pill { display:inline-flex; align-items:center; gap:5px; padding:2px 8px; border-radius:999px; font-size:0.72rem; font-weight:700; white-space:nowrap; }

/* Left Available Stock + Right Entry/Register Layout */
.desk-grid { display:grid; grid-template-columns:320px minmax(0,1fr); gap:14px; align-items:start; }
.stock-aside {
  border:1px solid var(--border); border-radius:12px; padding:12px;
  background:var(--surface); position:sticky; top:12px; max-height:74vh; overflow:auto;
}
.desk-main { min-width:0; }
.aside-head { display:flex; justify-content:space-between; align-items:center; gap:8px; margin-bottom:8px; flex-wrap:wrap; }
.avail-list { max-height:58vh; overflow:auto; padding-right:2px; }
.avail-item {
  display:flex; justify-content:space-between; align-items:center; gap:8px;
  padding:9px 10px; border-radius:10px; background:var(--card); border:1px solid var(--border);
  border-left:4px solid var(--border); margin-bottom:7px; cursor:pointer;
  transition:border-color 0.15s ease, background 0.15s ease;
}
.avail-item:hover { border-color:var(--accent); }
.avail-item.stock-ok { border-left-color:var(--st-ok-bd); background:var(--st-ok-bg); }
.avail-item.stock-low { border-left-color:var(--st-low-bd); background:var(--st-low-bg); }
.avail-item.stock-out { border-left-color:var(--st-out-bd); background:var(--st-out-bg); }
.st-dot { display:inline-block; width:8px; height:8px; border-radius:999px; margin-right:6px; vertical-align:middle; }
.st-dot.stock-ok { background:#10b981; }
.st-dot.stock-low { background:#f59e0b; }
.st-dot.stock-out { background:#ef4444; }
.st-qty.stock-ok { color:var(--st-ok-tx); }
.st-qty.stock-low { color:var(--st-low-tx); }
.st-qty.stock-out { color:var(--st-out-tx); }
.entry-card {
  border:1px solid var(--border); border-radius:12px; padding:12px; margin-bottom:12px;
  background:var(--surface);
}
.entry-row { display:flex; gap:8px; flex-wrap:wrap; align-items:center; }

.table-wrap { overflow-x:auto; border:1px solid var(--border); border-radius:10px; -webkit-overflow-scrolling:touch; }
table { width:100%; border-collapse:collapse; min-width:800px; }
th, td { border:1px solid var(--border-soft); padding:7px 8px; text-align:left; font-size:0.84rem; }
th { background:#f1f5f9; font-weight:600; }
tbody tr:hover { background:rgba(56, 189, 248, 0.04); }
td input, td select { width:100%; padding:4px; border:1px solid transparent; background:transparent; }
td input:focus, td select:focus { border-color:var(--accent); background:#fff; outline:none; box-shadow:none; }
body[data-theme="dark"] th { background:#162238; color:#cbd5e1; }
body[data-theme="dark"] tbody tr:hover { background:rgba(56, 189, 248, 0.06); }
body[data-theme="dark"] input,
body[data-theme="dark"] select { background:#070d19; color:#f8fafc; border-color:var(--border); }
body[data-theme="dark"] td input,
body[data-theme="dark"] td select { background:transparent; color:#f8fafc; border-color:transparent; }
body[data-theme="dark"] td input:focus,
body[data-theme="dark"] td select:focus { background:#162238; border-color:var(--accent); }
.num { text-align:right; font-variant-numeric:tabular-nums; }
.closing { font-weight:700; color:var(--ok); }
.closing.stock-ok { color:var(--st-ok-tx); background:var(--st-ok-bg); }
.closing.stock-low { color:var(--st-low-tx); background:var(--st-low-bg); }
.closing.stock-out, .closing.neg { color:var(--st-out-tx); background:var(--st-out-bg); }
.add-row { margin-top:12px; display:flex; flex-wrap:wrap; gap:8px; align-items:center; }
.panel { display:none; }
.panel.active { display:block; }
.hint { font-size:0.82rem; color:var(--muted); margin-top:8px; }
.role-badge {
  font-size:0.75rem; padding:4px 10px; border-radius:999px;
  background:#e2e8f0; color:#0f172a; font-weight:600; white-space:nowrap;
}
body[data-theme="dark"] .role-badge {
  background:rgba(56, 189, 248, 0.12); color:#7dd3fc; border:1px solid rgba(56, 189, 248, 0.25);
}
.admin-only, .mgr-admin-only { display:none; }
body[data-role="admin"] .admin-only,
body[data-role="admin"] .mgr-admin-only,
body[data-role="manager"] .mgr-admin-only { display:inline-flex; align-items:center; justify-content:center; }

/* Print Preview Modal */
.print-modal {
  display:none; position:fixed; inset:0; background:rgba(2, 6, 23, 0.72);
  z-index:9999; padding:16px; overflow:auto;
}
.print-modal.open { display:flex; justify-content:center; align-items:flex-start; }
.print-sheet {
  width:100%; max-width:1040px; background:#fff; color:#111827;
  border-radius:10px; padding:16px; box-shadow:0 20px 50px rgba(0, 0, 0, 0.35);
}
.print-sheet th { background:#f1f5f9; color:#111827; }
.print-sheet td { color:#111827; }
.print-head {
  display:flex; justify-content:space-between; align-items:center; gap:10px;
  flex-wrap:wrap; border-bottom:1px solid #cbd5e1; padding-bottom:10px; margin-bottom:12px;
}

@media print {
  body { background:#fff !important; padding:0 !important; }
  body > .container { display:none !important; }
  .print-modal { position:static !important; background:none !important; padding:0 !important; display:block !important; }
  .print-modal:not(.open) { display:none !important; }
  .print-sheet { box-shadow:none !important; border:none !important; padding:0 !important; max-width:none !important; }
  .no-print { display:none !important; }
  table { min-width:0 !important; width:100% !important; }
}

@media (max-width:860px) {
  .desk-grid { grid-template-columns:1fr; }
  .stock-aside { position:static; max-height:260px; }
  .chart-grid { grid-template-columns:1fr; }
  .nav-zone, .nav-zone-ops, .nav-zone-side { flex:1 1 100%; margin-left:0; }
}
@media (max-width:640px) {
  body { padding:8px; background-attachment:scroll; }
  .container { padding:12px; border-radius:12px; }
  .brand-bar { gap:8px; }
  .brand-bar > div:last-child { width:100%; justify-content:space-between; margin-left:0; }
  .topbar { padding:8px 10px; gap:8px; }
  .topbar-utility { gap:8px; }
  .topbar-utility #btnThemeToggle,
  .topbar-utility #btnLogout { padding:6px 10px; font-size:0.78rem; }
  .ctrl-group { width:100%; }
  .ctrl-group > button { flex:1 1 calc(50% - 6px); }
  .ctrl-group > label { width:100%; display:flex; align-items:center; justify-content:space-between; gap:8px; }
  .ctrl-group > label > select,
  .ctrl-group > label > input { flex:1; max-width:210px; }
  .controls > button { flex:1 1 calc(50% - 6px); }
  .controls > label { width:100%; display:flex; align-items:center; justify-content:space-between; gap:8px; }
  .controls > label > select,
  .controls > label > input { flex:1; max-width:210px; }
  .summary { grid-template-columns:repeat(2, minmax(0,1fr)); gap:8px; }
}
"""
