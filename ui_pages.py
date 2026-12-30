login_html_str = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>SKJ StockDesk - Login</title>
  <style>
    * { box-sizing: border-box; font-family: system-ui, sans-serif; }
    body { margin: 0; min-height: 100vh; display: grid; place-items: center; background: #f4f6f9; padding: 16px; }
    .card { width: 100%; max-width: 360px; background: #fff; border: 1px solid #d8dee9; border-radius: 10px; padding: 20px; }
    h2 { margin: 0 0 6px; font-size: 1.25rem; }
    p { margin: 0 0 16px; color: #6b7280; font-size: 0.88rem; }
    label { display: block; font-size: 0.85rem; margin-bottom: 5px; color: #374151; }
    input { width: 100%; padding: 9px 10px; border: 1px solid #cbd5e1; border-radius: 6px; margin-bottom: 12px; font-size: 0.92rem; }
    button { width: 100%; padding: 10px; border: none; border-radius: 6px; background: #1d4ed8; color: #fff; font-weight: 600; cursor: pointer; }
    .msg { margin-top: 10px; font-size: 0.85rem; color: #dc2626; min-height: 18px; }
  </style>
</head>
<body>
  <form class="card" id="loginForm">
    <h2>SKJ StockDesk</h2>
    <p>Office stock register login</p>
    <label for="username">Username</label>
    <input id="username" name="username" type="text" required autocomplete="username" />
    <label for="password">Password</label>
    <input id="password" name="password" type="password" required autocomplete="current-password" />
    <button type="submit">Login</button>
    <div class="msg" id="msg"></div>
  </form>
  <script>
    document.getElementById("loginForm").addEventListener("submit", function(e) {
      e.preventDefault();
      var msg = document.getElementById("msg");
      msg.textContent = "";
      var payload = {
        username: document.getElementById("username").value.trim(),
        password: document.getElementById("password").value
      };
      fetch("/api/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      }).then(function(res) {
        return res.json().then(function(data) { return { ok: res.ok, data: data }; });
      }).then(function(out) {
        if (!out.ok) { msg.textContent = (out.data && out.data.detail) || "Invalid credentials"; return; }
        if (out.data && out.data.token) {
          try { localStorage.setItem("stock_token", out.data.token); } catch (err) {}
          document.cookie = "stock_token=" + encodeURIComponent(out.data.token) + "; path=/; SameSite=Lax";
        }
        window.location.href = "/dashboard";
      }).catch(function() {
        msg.textContent = "Server reachable nahi hai";
      });
    });
  </script>
</body>
</html>"""

stock_html_str = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>SKJ StockDesk - Stock Register</title>
  <style>
    :root { --bg:#f4f6f9; --card:#fff; --border:#d8dee9; --primary:#1d4ed8; --text:#1f2937; --muted:#6b7280; --danger:#dc2626; --ok:#15803d; --warn:#b45309; }
    * { box-sizing:border-box; font-family:system-ui,sans-serif; }
    body { margin:0; padding:12px; background:var(--bg); color:var(--text); }
    .container { max-width:1180px; margin:auto; background:var(--card); padding:16px; border-radius:10px; border:1px solid var(--border); }
    .err-banner { display:block; background:#fef3c7; color:#92400e; border:1px solid #fcd34d; padding:8px 12px; border-radius:6px; margin-bottom:10px; font-size:0.85rem; }
    .err-banner.bad { background:#fee2e2; color:#991b1b; border-color:#fca5a5; }
    .topbar { display:flex; flex-wrap:wrap; gap:10px; justify-content:space-between; align-items:center; margin-bottom:12px; }
    .controls { display:flex; flex-wrap:wrap; gap:8px; align-items:center; }
    input, select, button { padding:7px 10px; border:1px solid var(--border); border-radius:6px; font-size:0.88rem; }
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
    .table-wrap { overflow-x:auto; }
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
  </style>
</head>
<body>
  <div class="container">
    <div class="err-banner" id="statusBanner">JS booting...</div>

    <div class="topbar">
      <h2>SKJ StockDesk</h2>
      <div class="controls">
        <label>Godown: <select id="godownSelect"></select></label>
        <label>Date: <input type="date" id="stockDate" /></label>
        <input type="text" id="searchBox" placeholder="Search item..." />
        <button type="button" class="warn" id="btnCarry">Carry Prev Closing</button>
        <button type="button" class="secondary" id="btnExportDaily">Export CSV</button>
        <button type="button" id="btnSaveDate">Save Date</button>
        <button type="button" class="secondary" id="btnLogout">Logout</button>
      </div>
    </div>

    <div class="tabs">
      <button type="button" class="secondary tab active" data-tab="daily">Daily Register</button>
      <button type="button" class="secondary tab" data-tab="master">Item Master</button>
      <button type="button" class="secondary tab" data-tab="monthly">Monthly Report</button>
      <button type="button" class="secondary tab" data-tab="yearly">Yearly Report</button>
    </div>

    <div class="summary" id="kpiRow"></div>

    <div class="panel active" id="panel-daily">
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th style="width:48px">S.l</th>
              <th style="min-width:150px">Item Name</th>
              <th style="width:85px">Unit</th>
              <th style="width:95px">Opening</th>
              <th style="width:92px">Inward (+)</th>
              <th style="width:92px">Outward (-)</th>
              <th style="width:95px">Sub-Wt (kg)</th>
              <th style="width:120px">Note</th>
              <th style="width:98px">Closing</th>
              <th style="width:58px">Del</th>
            </tr>
          </thead>
          <tbody id="dailyBody"></tbody>
        </table>
      </div>
      <div class="add-row">
        <button type="button" class="secondary" id="btnSyncMaster">Sync From Item Master</button>
        <span class="hint" style="margin:0;align-self:center;">Pehle Item Master mein items add karo, phir yahan Opening balance daalo.</span>
      </div>
    </div>

    <div class="panel" id="panel-master">
      <div class="add-row" style="margin-top:0;margin-bottom:12px;">
        <input type="text" id="masterName" placeholder="Item name (e.g. Zinc Ingot, Tape)" style="flex:1;min-width:180px;" />
        <select id="masterUnit" style="width:95px;">
          <option value="pcs">pcs</option>
          <option value="kg">kg</option>
          <option value="bag">bag</option>
          <option value="roll">roll</option>
          <option value="box">box</option>
          <option value="ltr">ltr</option>
          <option value="pair">pair</option>
        </select>
        <input type="text" id="masterNote" placeholder="Default note / wt" style="width:160px;" />
        <button type="button" id="btnAddMaster">+ Add To Master</button>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th style="width:52px">S.l</th>
              <th>Item Name</th>
              <th style="width:95px">Unit</th>
              <th>Default Note</th>
              <th style="width:70px">Action</th>
            </tr>
          </thead>
          <tbody id="masterBody"></tbody>
        </table>
      </div>
    </div>

    <div class="panel" id="panel-monthly">
      <div class="controls" style="margin-bottom:10px;">
        <label>Month: <input type="month" id="monthPicker" /></label>
        <button type="button" class="secondary" id="btnExportMonthly">Export Monthly CSV</button>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Godown</th><th>Item</th><th>Unit</th>
              <th class="num">Opening</th><th class="num">Inward</th>
              <th class="num">Outward</th><th class="num">Sub-Wt (kg)</th>
              <th class="num">Closing</th><th class="num">Days</th>
            </tr>
          </thead>
          <tbody id="monthlyBody"></tbody>
        </table>
      </div>
    </div>

    <div class="panel" id="panel-yearly">
      <div class="controls" style="margin-bottom:10px;">
        <label>Year: <input type="number" id="yearPicker" min="2020" max="2099" style="width:100px;" /></label>
        <button type="button" class="secondary" id="btnExportYearly">Export Yearly CSV</button>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Godown</th><th>Item</th><th>Unit</th>
              <th class="num">Opening</th><th class="num">Inward</th>
              <th class="num">Outward</th><th class="num">Sub-Wt (kg)</th>
              <th class="num">Closing</th><th class="num">Days</th>
            </tr>
          </thead>
          <tbody id="yearlyBody"></tbody>
        </table>
      </div>
    </div>
  </div>

  <script>
    (function() {
      var banner = document.getElementById("statusBanner");
      function setStatus(msg, isBad) {
        banner.textContent = msg;
        banner.className = isBad ? "err-banner bad" : "err-banner";
      }
      window.onerror = function(msg, src, line) {
        setStatus("JS Error: " + msg + " (line " + line + ")", true);
      };

      var mem = {};
      function getS(k) { try { return localStorage.getItem(k); } catch (e) { return mem[k] || null; } }
      function setS(k, v) { try { localStorage.setItem(k, v); } catch (e) { mem[k] = v; } }
      function keysS() {
        try { var a = []; for (var i = 0; i < localStorage.length; i++) a.push(localStorage.key(i)); return a; }
        catch (e) { return Object.keys(mem); }
      }

      var UNITS = ["pcs","kg","bag","roll","box","ltr","pair"];
      var GODOWNS_KEY = "sk_godowns_v6";
      var MASTER_KEY = "sk_master_v6";
      var PREFIX = "sk_daily_v6_";

      var godowns = ["Dhanbad"];
      try { var gRaw = JSON.parse(getS(GODOWNS_KEY)); if (Array.isArray(gRaw) && gRaw.length) godowns = gRaw; } catch (e) {}
      var activeGodown = godowns[0];

      var masterItems = [];
      try { var mRaw = JSON.parse(getS(MASTER_KEY)); if (Array.isArray(mRaw)) masterItems = mRaw; } catch (e) {}

      var godownSelect = document.getElementById("godownSelect");
      var dateInput = document.getElementById("stockDate");
      var monthPicker = document.getElementById("monthPicker");
      var yearPicker = document.getElementById("yearPicker");
      var searchBox = document.getElementById("searchBox");

      godownSelect.innerHTML = godowns.map(function(g) { return '<option value="' + g + '">' + g + '</option>'; }).join("");
      var today = new Date().toISOString().slice(0, 10);
      dateInput.value = today;
      monthPicker.value = today.slice(0, 7);
      yearPicker.value = today.slice(0, 4);

      function dayKey(g, d) { return PREFIX + g + "_" + d; }
      function calcClosing(r) { return Number((Number(r.opening || 0) + Number(r.inward || 0) - Number(r.outward || 0)).toFixed(3)); }
      function listDates(g) {
        var p = PREFIX + g + "_";
        return keysS().filter(function(k) { return k && k.indexOf(p) === 0; }).map(function(k) { return k.slice(p.length); }).sort();
      }
      function prevDay(g, target) {
        var prevs = listDates(g).filter(function(d) { return d < target; });
        if (!prevs.length) return null;
        var last = prevs[prevs.length - 1];
        try { return { date: last, rows: JSON.parse(getS(dayKey(g, last))) || [] }; } catch (e) { return null; }
      }
      function buildFromMaster(prevRows) {
        var map = {};
        (prevRows || []).forEach(function(r) { map[String(r.name || "").trim().toLowerCase()] = r; });
        return masterItems.map(function(m) {
          var p = map[String(m.name || "").trim().toLowerCase()];
          return { name: m.name, unit: m.unit || "pcs", opening: p ? calcClosing(p) : 0, inward: 0, outward: 0, sub_wt: 0, note: m.note || "" };
        });
      }
      function loadDay(g, target) {
        var raw = getS(dayKey(g, target));
        if (raw) { try { return JSON.parse(raw); } catch (e) {} }
        var p = prevDay(g, target);
        return buildFromMaster(p ? p.rows : []);
      }

      var dailyRows = loadDay(activeGodown, dateInput.value);

      function unitOpts(sel) {
        return UNITS.map(function(u) { return '<option value="' + u + '"' + (u === sel ? " selected" : "") + '>' + u + '</option>'; }).join("");
      }

      function renderKPIs() {
        var inSum = 0, outSum = 0, wtSum = 0, neg = 0;
        dailyRows.forEach(function(r) {
          inSum += Number(r.inward || 0);
          outSum += Number(r.outward || 0);
          wtSum += Number(r.sub_wt || 0);
          if (calcClosing(r) < 0) neg++;
        });
        document.getElementById("kpiRow").innerHTML =
          '<div class="kpi"><small>Godown</small><strong>' + activeGodown + '</strong></div>' +
          '<div class="kpi"><small>Master Items</small><strong>' + masterItems.length + '</strong></div>' +
          '<div class="kpi"><small>Inward</small><strong>' + inSum.toFixed(2) + '</strong></div>' +
          '<div class="kpi"><small>Outward</small><strong>' + outSum.toFixed(2) + '</strong></div>' +
          '<div class="kpi"><small>Sub-Wt (kg)</small><strong>' + wtSum.toFixed(3) + '</strong></div>' +
          '<div class="kpi"><small>Negative</small><strong style="color:' + (neg ? "#dc2626" : "#15803d") + '">' + neg + '</strong></div>';
      }

      function renderDaily() {
        var q = (searchBox.value || "").toLowerCase();
        var tbody = document.getElementById("dailyBody");
        if (!dailyRows.length) {
          tbody.innerHTML = '<tr><td colspan="10" style="text-align:center;color:#6b7280;">Item Master khali hai. "Item Master" tab mein items add karo.</td></tr>';
          renderKPIs();
          return;
        }
        var html = "";
        dailyRows.forEach(function(r, i) {
          if (q && String(r.name).toLowerCase().indexOf(q) === -1) return;
          var c = calcClosing(r);
          html += '<tr>' +
            '<td>' + (i + 1) + '</td>' +
            '<td>' + r.name + '</td>' +
            '<td>' + (r.unit || "pcs") + '</td>' +
            '<td><input class="num d-open" data-i="' + i + '" type="number" step="0.01" value="' + r.opening + '" /></td>' +
            '<td><input class="num d-in" data-i="' + i + '" type="number" step="0.01" value="' + r.inward + '" /></td>' +
            '<td><input class="num d-out" data-i="' + i + '" type="number" step="0.01" value="' + r.outward + '" /></td>' +
            '<td><input class="num d-wt" data-i="' + i + '" type="number" step="0.001" value="' + (r.sub_wt || 0) + '" /></td>' +
            '<td><input class="d-note" data-i="' + i + '" value="' + (r.note || "") + '" /></td>' +
            '<td class="num closing ' + (c < 0 ? "neg" : "") + '">' + c + '</td>' +
            '<td><button type="button" class="danger d-del" data-i="' + i + '">X</button></td>' +
          '</tr>';
        });
        tbody.innerHTML = html || '<tr><td colspan="10" style="text-align:center;color:#6b7280;">Search se match nahi hua.</td></tr>';
        renderKPIs();
      }

      function renderMaster() {
        var tbody = document.getElementById("masterBody");
        if (!masterItems.length) {
          tbody.innerHTML = '<tr><td colspan="5" style="text-align:center;color:#6b7280;">Abhi koi item nahi hai. Upar se items add karte jao.</td></tr>';
          return;
        }
        var html = "";
        masterItems.forEach(function(m, i) {
          html += '<tr>' +
            '<td>' + (i + 1) + '</td>' +
            '<td><input class="m-name" data-i="' + i + '" value="' + m.name + '" /></td>' +
            '<td><select class="m-unit" data-i="' + i + '">' + unitOpts(m.unit || "pcs") + '</select></td>' +
            '<td><input class="m-note" data-i="' + i + '" value="' + (m.note || "") + '" /></td>' +
            '<td><button type="button" class="danger m-del" data-i="' + i + '">X</button></td>' +
          '</tr>';
        });
        tbody.innerHTML = html;
      }

      function aggregate(filterFn) {
        var dates = listDates(activeGodown).filter(filterFn);
        var map = {};
        dates.forEach(function(d) {
          var dayR = [];
          try { dayR = JSON.parse(getS(dayKey(activeGodown, d))) || []; } catch (e) {}
          dayR.forEach(function(r) {
            var k = String(r.name || "").trim().toLowerCase();
            if (!k) return;
            if (!map[k]) map[k] = { godown: activeGodown, name: r.name, unit: r.unit || "pcs", opening: Number(r.opening || 0), inward: 0, outward: 0, sub_wt: 0, closing: calcClosing(r), days: 0 };
            map[k].inward += Number(r.inward || 0);
            map[k].outward += Number(r.outward || 0);
            map[k].sub_wt += Number(r.sub_wt || 0);
            map[k].closing = calcClosing(r);
            map[k].days += 1;
          });
        });
        return Object.keys(map).map(function(k) { return map[k]; });
      }

      function renderReport(mode) {
        var isM = mode === "monthly";
        var target = isM ? monthPicker.value : String(yearPicker.value);
        var data = aggregate(function(d) { return isM ? d.indexOf(target) === 0 : d.indexOf(target + "-") === 0; });
        var tbody = document.getElementById(isM ? "monthlyBody" : "yearlyBody");
        if (!data.length) {
          tbody.innerHTML = '<tr><td colspan="9" style="text-align:center;color:#6b7280;">No saved data for ' + target + '</td></tr>';
          return;
        }
        tbody.innerHTML = data.map(function(r) {
          return '<tr><td>' + r.godown + '</td><td>' + r.name + '</td><td>' + r.unit + '</td>' +
            '<td class="num">' + r.opening.toFixed(2) + '</td><td class="num">' + r.inward.toFixed(2) + '</td>' +
            '<td class="num">' + r.outward.toFixed(2) + '</td><td class="num">' + r.sub_wt.toFixed(3) + '</td>' +
            '<td class="num closing ' + (r.closing < 0 ? "neg" : "") + '">' + r.closing.toFixed(2) + '</td>' +
            '<td class="num">' + r.days + '</td></tr>';
        }).join("");
      }

      function downloadCSV(filename, lines) {
        var blob = new Blob([lines.join("\\n")], { type: "text/csv" });
        var a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
      }

      document.querySelectorAll(".tab").forEach(function(btn) {
        btn.addEventListener("click", function() {
          var mode = btn.getAttribute("data-tab");
          document.querySelectorAll(".tab").forEach(function(b) { b.className = "secondary tab" + (b === btn ? " active" : ""); });
          document.querySelectorAll(".panel").forEach(function(p) { p.className = "panel" + (p.id === "panel-" + mode ? " active" : ""); });
          if (mode === "monthly") renderReport("monthly");
          if (mode === "yearly") renderReport("yearly");
          setStatus("Ready (" + activeGodown + " | " + mode + ")", false);
        });
      });

      document.getElementById("btnAddMaster").addEventListener("click", function() {
        var nameEl = document.getElementById("masterName");
        var name = nameEl.value.trim();
        if (!name) { setStatus("Item naam daalo", true); return; }
        var unit = document.getElementById("masterUnit").value;
        var note = document.getElementById("masterNote").value.trim();
        masterItems.push({ name: name, unit: unit, note: note });
        setS(MASTER_KEY, JSON.stringify(masterItems));
        nameEl.value = "";
        document.getElementById("masterNote").value = "";
        renderMaster();
        var exists = dailyRows.some(function(r) { return String(r.name).toLowerCase() === name.toLowerCase(); });
        if (!exists) dailyRows.push({ name: name, unit: unit, opening: 0, inward: 0, outward: 0, sub_wt: 0, note: note });
        renderDaily();
        setStatus("Added to Master: " + name, false);
      });

      document.getElementById("masterBody").addEventListener("change", function(e) {
        var i = Number(e.target.getAttribute("data-i"));
        if (isNaN(i) || !masterItems[i]) return;
        if (e.target.className.indexOf("m-name") !== -1) masterItems[i].name = e.target.value.trim();
        if (e.target.className.indexOf("m-unit") !== -1) masterItems[i].unit = e.target.value;
        if (e.target.className.indexOf("m-note") !== -1) masterItems[i].note = e.target.value;
        setS(MASTER_KEY, JSON.stringify(masterItems));
      });

      document.getElementById("masterBody").addEventListener("click", function(e) {
        if (e.target.className.indexOf("m-del") === -1) return;
        var i = Number(e.target.getAttribute("data-i"));
        masterItems.splice(i, 1);
        setS(MASTER_KEY, JSON.stringify(masterItems));
        renderMaster();
      });

      document.getElementById("dailyBody").addEventListener("change", function(e) {
        var i = Number(e.target.getAttribute("data-i"));
        if (isNaN(i) || !dailyRows[i]) return;
        if (e.target.className.indexOf("d-open") !== -1) dailyRows[i].opening = parseFloat(e.target.value || 0);
        if (e.target.className.indexOf("d-in") !== -1) dailyRows[i].inward = parseFloat(e.target.value || 0);
        if (e.target.className.indexOf("d-out") !== -1) dailyRows[i].outward = parseFloat(e.target.value || 0);
        if (e.target.className.indexOf("d-wt") !== -1) dailyRows[i].sub_wt = parseFloat(e.target.value || 0);
        if (e.target.className.indexOf("d-note") !== -1) dailyRows[i].note = e.target.value;
        renderDaily();
      });

      document.getElementById("dailyBody").addEventListener("click", function(e) {
        if (e.target.className.indexOf("d-del") === -1) return;
        var i = Number(e.target.getAttribute("data-i"));
        dailyRows.splice(i, 1);
        renderDaily();
      });

      document.getElementById("btnSyncMaster").addEventListener("click", function() {
        var map = {};
        dailyRows.forEach(function(r) { map[String(r.name).toLowerCase()] = r; });
        dailyRows = masterItems.map(function(m) {
          return map[String(m.name).toLowerCase()] || { name: m.name, unit: m.unit || "pcs", opening: 0, inward: 0, outward: 0, sub_wt: 0, note: m.note || "" };
        });
        renderDaily();
        setStatus("Synced from Item Master", false);
      });

      document.getElementById("btnCarry").addEventListener("click", function() {
        var prev = prevDay(activeGodown, dateInput.value);
        if (!prev || !prev.rows.length) { setStatus("Pichle saved din ka data nahi mila", true); return; }
        var map = {};
        prev.rows.forEach(function(r) { map[String(r.name).toLowerCase()] = r; });
        dailyRows = dailyRows.map(function(r) {
          var p = map[String(r.name).toLowerCase()];
          return p ? { name: r.name, unit: r.unit, opening: calcClosing(p), inward: r.inward, outward: r.outward, sub_wt: r.sub_wt, note: r.note } : r;
        });
        renderDaily();
        setStatus("Carried closing from " + prev.date, false);
      });

      document.getElementById("btnSaveDate").addEventListener("click", function() {
        setS(dayKey(activeGodown, dateInput.value), JSON.stringify(dailyRows));
        setStatus("Saved " + activeGodown + " (" + dateInput.value + ")", false);
      });

      document.getElementById("btnExportDaily").addEventListener("click", function() {
        var lines = ["Godown,Sl,Item,Unit,Opening,Inward,Outward,SubWt_kg,Note,Closing"];
        dailyRows.forEach(function(r, i) {
          lines.push('"' + activeGodown + '",' + (i + 1) + ',"' + r.name + '",' + (r.unit || "pcs") + ',' + r.opening + ',' + r.inward + ',' + r.outward + ',' + (r.sub_wt || 0) + ',"' + (r.note || "") + '",' + calcClosing(r));
        });
        downloadCSV("stock_" + activeGodown + "_" + dateInput.value + ".csv", lines);
      });

      document.getElementById("btnExportMonthly").addEventListener("click", function() {
        var t = monthPicker.value;
        var data = aggregate(function(d) { return d.indexOf(t) === 0; });
        var lines = ["Godown,Item,Unit,Opening,Inward,Outward,SubWt_kg,Closing,Days"];
        data.forEach(function(r) { lines.push('"' + r.godown + '","' + r.name + '",' + r.unit + ',' + r.opening + ',' + r.inward + ',' + r.outward + ',' + r.sub_wt + ',' + r.closing + ',' + r.days); });
        downloadCSV("stock_" + activeGodown + "_monthly_" + t + ".csv", lines);
      });

      document.getElementById("btnExportYearly").addEventListener("click", function() {
        var t = String(yearPicker.value);
        var data = aggregate(function(d) { return d.indexOf(t + "-") === 0; });
        var lines = ["Godown,Item,Unit,Opening,Inward,Outward,SubWt_kg,Closing,Days"];
        data.forEach(function(r) { lines.push('"' + r.godown + '","' + r.name + '",' + r.unit + ',' + r.opening + ',' + r.inward + ',' + r.outward + ',' + r.sub_wt + ',' + r.closing + ',' + r.days); });
        downloadCSV("stock_" + activeGodown + "_yearly_" + t + ".csv", lines);
      });

      document.getElementById("btnLogout").addEventListener("click", function() {
        try { localStorage.removeItem("stock_token"); } catch (e) {}
        document.cookie = "stock_token=; path=/; max-age=0";
        window.location.href = "/login";
      });

      godownSelect.addEventListener("change", function() { activeGodown = godownSelect.value; dailyRows = loadDay(activeGodown, dateInput.value); renderDaily(); });
      dateInput.addEventListener("change", function() { dailyRows = loadDay(activeGodown, dateInput.value); renderDaily(); });
      monthPicker.addEventListener("change", function() { renderReport("monthly"); });
      yearPicker.addEventListener("change", function() { renderReport("yearly"); });
      searchBox.addEventListener("input", renderDaily);

      renderMaster();
      renderDaily();
      setStatus("Ready (" + activeGodown + " | " + dateInput.value + ")", false);
    })();
  </script>
</body>
</html>"""
