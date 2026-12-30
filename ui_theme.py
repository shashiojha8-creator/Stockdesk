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
"""

DASHBOARD_CSS = """
:root { --bg:#eef2f7; --card:#fff; --border:#d8dee9; --primary:#1d4ed8; --text:#1f2937; --muted:#6b7280; --danger:#dc2626; --ok:#15803d; --warn:#b45309; }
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
.container { max-width:1180px; margin:auto; background:var(--card); padding:16px; border-radius:12px; border:1px solid var(--border); box-shadow:0 12px 30px rgba(15,23,42,0.1); }
.brand-bar { display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:8px; padding-bottom:10px; border-bottom:1px solid #e2e8f0; margin-bottom:12px; }
.brand-skj {
  font-size:1.35rem;
  font-weight:900;
  letter-spacing:0.08em;
  line-height:1.1;
  background:linear-gradient(90deg, #0284c7, #4f46e5);
  -webkit-background-clip:text;
  -webkit-text-fill-color:transparent;
}
.brand-company { font-size:0.84rem; color:#475569; font-weight:600; }
.err-banner { display:block; background:#fef3c7; color:#92400e; border:1px solid #fcd34d; padding:8px 12px; border-radius:6px; margin-bottom:10px; font-size:0.85rem; }
.err-banner.bad { background:#fee2e2; color:#991b1b; border-color:#fca5a5; }
.topbar { display:flex; flex-wrap:wrap; gap:10px; justify-content:space-between; align-items:center; margin-bottom:12px; }
.controls { display:flex; flex-wrap:wrap; gap:8px; align-items:center; }
input, select, button { padding:7px 10px; border:1px solid var(--border); border-radius:6px; font-size:0.88rem; }
input:focus, select:focus { outline:none; border-color:var(--primary); }
button { cursor:pointer; background:var(--primary); color:#fff; border:none; font-weight:500; }
button.secondary { background:#e5e7eb; color:#111827; }
button.warn { background:#fef3c7; color:var(--warn); }
button.danger { background:#fee2e2; color:var(--danger); }
.tabs { display:flex; gap:8px; margin-bottom:12px; flex-wrap:wrap; }
.tab.active { background:#0f172a; color:#fff; }
.summary { display:grid; grid-template-columns:repeat(auto-fit,minmax(140px,1fr)); gap:8px; margin-bottom:12px; }
.kpi { border:1px solid var(--border); border-radius:8px; padding:10px; background:#f8fafc; }
.kpi small { color:var(--muted); display:block; font-size:0.78rem; }
.kpi strong { font-size:1.05rem; }
.table-wrap { overflow-x:auto; border:1px solid #e2e8f0; border-radius:8px; }
table { width:100%; border-collapse:collapse; min-width:800px; }
th, td { border:1px solid var(--border); padding:6px 7px; text-align:left; font-size:0.85rem; }
th { background:#f1f5f9; }
td input, td select { width:100%; padding:4px; border:1px solid transparent; background:transparent; }
td input:focus, td select:focus { border-color:var(--primary); background:#fff; outline:none; }
.num { text-align:right; font-variant-numeric:tabular-nums; }
.closing { font-weight:600; color:var(--ok); }
.closing.neg { color:var(--danger); }
.add-row { margin-top:12px; display:flex; flex-wrap:wrap; gap:8px; }
.panel { display:none; }
.panel.active { display:block; }
.hint { font-size:0.82rem; color:var(--muted); margin-top:8px; }
.role-badge { font-size:0.78rem; padding:3px 8px; border-radius:999px; background:#e2e8f0; color:#0f172a; font-weight:600; }
.admin-only, .mgr-admin-only { display:none; }
body[data-role="admin"] .admin-only,
body[data-role="admin"] .mgr-admin-only,
body[data-role="manager"] .mgr-admin-only { display:inline-flex; align-items:center; justify-content:center; }
@media (max-width:640px) {
  body { padding:8px; background-attachment:scroll; }
  .container { padding:12px; }
  .controls > * { flex:1 1 auto; }
}
"""
