from __future__ import annotations

LOGIN_CSS = """
:root {
  --bg-1: #0b1120;
  --bg-2: #111c36;
  --card: rgba(15, 23, 42, 0.94);
  --border: rgba(148, 163, 184, 0.24);
  --text: #f8fafc;
  --muted: #94a3b8;
  --accent: #38bdf8;
  --accent-2: #2563eb;
  --danger: #f87171;
}
* { box-sizing: border-box; font-family: system-ui, sans-serif; }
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
    radial-gradient(circle at 18% 15%, rgba(56, 189, 248, 0.18), transparent 42%),
    radial-gradient(circle at 85% 80%, rgba(37, 99, 235, 0.22), transparent 48%),
    linear-gradient(155deg, var(--bg-1), var(--bg-2));
  background-repeat: no-repeat;
  background-attachment: fixed;
}
.card {
  width: 100%;
  max-width: 380px;
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 22px 20px;
  box-shadow: 0 20px 45px rgba(2, 6, 23, 0.55);
}
.brand-mark {
  font-size: 1.5rem;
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
  background: rgba(56, 189, 248, 0.1);
  padding: 2px 8px;
  border-radius: 999px;
  margin-bottom: 14px;
}
h2 { margin: 0 0 6px; font-size: 1.25rem; }
p { margin: 0 0 16px; color: var(--muted); font-size: 0.88rem; }
label { display: block; font-size: 0.85rem; margin-bottom: 5px; color: #cbd5e1; }
input, select {
  width: 100%;
  padding: 9px 10px;
  border: 1px solid rgba(148, 163, 184, 0.28);
  border-radius: 8px;
  margin-bottom: 12px;
  font-size: 0.92rem;
  background: rgba(2, 6, 23, 0.65);
  color: var(--text);
}
input:focus, select:focus {
  outline: none;
  border-color: var(--accent);
}
button {
  width: 100%;
  padding: 10px;
  border: none;
  border-radius: 8px;
  background: linear-gradient(135deg, var(--accent-2), var(--accent));
  color: #fff;
  font-weight: 600;
  cursor: pointer;
}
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
.contact-toggle:hover {
  border-color: var(--accent);
}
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
.contact-pop.open {
  display: block;
}
.contact-brand {
  color: #e2e8f0;
  font-weight: 600;
  margin-bottom: 6px;
}
.contact-links {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}
.contact-links a {
  color: var(--accent);
  text-decoration: none;
  font-weight: 500;
}
.contact-links a:hover {
  text-decoration: underline;
}
"""

DASHBOARD_CSS = """
:root {
  --bg:#eef2f7; --card:#fff; --border:#d8dee9; --primary:#1d4ed8;
  --text:#1f2937; --muted:#6b7280; --danger:#dc2626; --ok:#15803d; --warn:#b45309;
  --st-ok-bg:#ecfdf5; --st-ok-bd:#6ee7b7; --st-ok-tx:#047857;
  --st-low-bg:#fffbeb; --st-low-bd:#fcd34d; --st-low-tx:#b45309;
  --st-out-bg:#fef2f2; --st-out-bd:#fca5a5; --st-out-tx:#b91c1c;
}
* { box-sizing:border-box; font-family:system-ui,sans-serif; }
html, body { min-height:100%; margin:0; }
body {
  margin:0;
  padding:12px;
  background-color:var(--bg);
  background-image:
    radial-gradient(circle at 12% 0%, rgba(56, 189, 248, 0.2), transparent 36%),
    linear-gradient(180deg, #0b1120 0%, #172554 210px, var(--bg) 210px, var(--bg) 100%);
  background-repeat:no-repeat;
  background-attachment:fixed;
  color:var(--text);
}
body[data-theme="dark"] {
  --bg:#0b1120; --card:#0f172a; --border:#334155; --primary:#3b82f6;
  --text:#f1f5f9; --muted:#94a3b8; --danger:#f87171; --ok:#4ade80; --warn:#fbbf24;
  --st-ok-bg:rgba(16, 185, 129, 0.14); --st-ok-bd:#10b981; --st-ok-tx:#6ee7b7;
  --st-low-bg:rgba(245, 158, 11, 0.16); --st-low-bd:#f59e0b; --st-low-tx:#fcd34d;
  --st-out-bg:rgba(239, 68, 68, 0.18); --st-out-bd:#ef4444; --st-out-tx:#fca5a5;
  background-image:
    radial-gradient(circle at 15% 0%, rgba(56, 189, 248, 0.16), transparent 40%),
    linear-gradient(180deg, #020617 0%, #0f172a 240px, #0b1120 240px, #0b1120 100%);
}
.container {
  width:100%; max-width:1440px; margin:auto; background:var(--card);
  padding:16px; border-radius:12px; border:1px solid var(--border);
  box-shadow:0 12px 30px rgba(15,23,42,0.1);
}
.brand-bar { display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:8px; padding-bottom:10px; border-bottom:1px solid #e2e8f0; margin-bottom:12px; }
body[data-theme="dark"] .brand-bar { border-bottom-color:#334155; }
.brand-skj {
  font-size:1.35rem; font-weight:900; letter-spacing:0.08em; line-height:1.1;
  background:linear-gradient(90deg, #0284c7, #4f46e5);
  -webkit-background-clip:text; -webkit-text-fill-color:transparent;
}
.brand-company { font-size:0.84rem; color:#475569; font-weight:600; }
body[data-theme="dark"] .brand-company { color:#cbd5e1; }
.err-banner { display:block; background:#fef3c7; color:#92400e; border:1px solid #fcd34d; padding:8px 12px; border-radius:6px; margin-bottom:10px; font-size:0.85rem; }
.err-banner.bad { background:#fee2e2; color:#991b1b; border-color:#fca5a5; }
.topbar { display:flex; flex-wrap:wrap; gap:10px; justify-content:space-between; align-items:center; margin-bottom:12px; }
.controls { display:flex; flex-wrap:wrap; gap:6px; align-items:center; }
input, select, button { padding:7px 10px; border:1px solid var(--border); border-radius:6px; font-size:0.88rem; }
input:focus, select:focus { outline:none; border-color:var(--primary); }
button { cursor:pointer; background:var(--primary); color:#fff; border:none; font-weight:500; }
button:disabled { opacity:0.65; cursor:wait; }
button.secondary { background:#e5e7eb; color:#111827; }
button.warn { background:#fef3c7; color:var(--warn); }
button.danger { background:#fee2e2; color:var(--danger); }
body[data-theme="dark"] button.secondary { background:#1e293b; color:#e2e8f0; border:1px solid #334155; }
body[data-theme="dark"] button.warn { background:rgba(251, 191, 36, 0.16); color:#fde68a; }
body[data-theme="dark"] button.danger { background:rgba(248, 113, 113, 0.18); color:#fecaca; }
.tabs { display:flex; gap:8px; margin-bottom:12px; flex-wrap:wrap; }
.tab.active, .ledger-filter.active { background:#0f172a; color:#fff; }
body[data-theme="dark"] .tab.active,
body[data-theme="dark"] .ledger-filter.active { background:#2563eb; color:#fff; }
.summary { display:grid; grid-template-columns:repeat(auto-fit,minmax(140px,1fr)); gap:8px; margin-bottom:12px; }
.kpi { border:1px solid var(--border); border-radius:8px; padding:10px; background:#f8fafc; }
.kpi small { color:var(--muted); display:block; font-size:0.78rem; }
.kpi strong { font-size:1.05rem; }
body[data-theme="dark"] .kpi { background:#111c36; }

/* Left Available Stock + Right Entry/Register Layout */
.desk-grid { display:grid; grid-template-columns:320px minmax(0,1fr); gap:14px; align-items:start; }
.stock-aside { border:1px solid var(--border); border-radius:10px; padding:10px; background:#f8fafc; position:sticky; top:10px; max-height:74vh; overflow:auto; }
.aside-head { display:flex; justify-content:space-between; align-items:center; margin-bottom:8px; }
.avail-item {
  display:flex; justify-content:space-between; align-items:center; gap:8px;
  padding:8px 10px; border-radius:8px; background:#fff; border:1px solid var(--border);
  border-left:4px solid var(--border); margin-bottom:6px; cursor:pointer;
}
.avail-item:hover { border-color:var(--primary); }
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
.entry-card { border:1px solid var(--border); border-radius:10px; padding:10px; margin-bottom:12px; background:#f8fafc; }
.entry-row { display:flex; gap:8px; flex-wrap:wrap; align-items:center; }
body[data-theme="dark"] .stock-aside,
body[data-theme="dark"] .entry-card { background:#111c36; }
body[data-theme="dark"] .avail-item { background:#0f172a; }

.table-wrap { overflow-x:auto; border:1px solid #e2e8f0; border-radius:8px; }
table { width:100%; border-collapse:collapse; min-width:800px; }
th, td { border:1px solid var(--border); padding:6px 7px; text-align:left; font-size:0.85rem; }
th { background:#f1f5f9; }
td input, td select { width:100%; padding:4px; border:1px solid transparent; background:transparent; }
td input:focus, td select:focus { border-color:var(--primary); background:#fff; outline:none; }
body[data-theme="dark"] .table-wrap { border-color:#334155; }
body[data-theme="dark"] th { background:#1e293b; color:#e2e8f0; }
body[data-theme="dark"] input,
body[data-theme="dark"] select { background:#0b1120; color:#f8fafc; }
body[data-theme="dark"] td input,
body[data-theme="dark"] td select { background:transparent; color:#f8fafc; }
body[data-theme="dark"] td input:focus,
body[data-theme="dark"] td select:focus { background:#1e293b; }
.num { text-align:right; font-variant-numeric:tabular-nums; }
.closing { font-weight:700; color:var(--ok); }
.closing.stock-ok { color:var(--st-ok-tx); background:var(--st-ok-bg); }
.closing.stock-low { color:var(--st-low-tx); background:var(--st-low-bg); }
.closing.stock-out, .closing.neg { color:var(--st-out-tx); background:var(--st-out-bg); }
.add-row { margin-top:12px; display:flex; flex-wrap:wrap; gap:8px; align-items:center; }
.panel { display:none; }
.panel.active { display:block; }
.hint { font-size:0.82rem; color:var(--muted); margin-top:8px; }
.role-badge { font-size:0.78rem; padding:3px 8px; border-radius:999px; background:#e2e8f0; color:#0f172a; font-weight:600; }
body[data-theme="dark"] .role-badge { background:#1e293b; color:#e2e8f0; }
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
  .stock-aside { position:static; max-height:240px; }
}
@media (max-width:640px) {
  body { padding:8px; background-attachment:scroll; }
  .container { padding:12px; }
  .controls > * { flex:1 1 auto; }
}
"""
