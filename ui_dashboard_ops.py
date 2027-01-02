from __future__ import annotations

DASHBOARD_SCRIPT = """
    (function() {
      var banner = document.getElementById("statusBanner");
      function setStatus(msg, isBad) {
        if (!banner) return;
        banner.textContent = msg;
        banner.className = isBad ? "err-banner bad" : "err-banner";
      }
      window.onerror = function(msg, src, line) {
        setStatus("JS Error: " + msg + " (line " + line + ")", true);
      };

      var mem = {};
      function getS(k) { try { return localStorage.getItem(k); } catch (e) { return mem[k] || null; } }
      function setS(k, v) { try { localStorage.setItem(k, v); } catch (e) { mem[k] = v; } }
      function delS(k) { try { localStorage.removeItem(k); } catch (e) {} delete mem[k]; }
      function getCookie(name) {
        var m = document.cookie.match(new RegExp("(?:^|; )" + name.replace(/([.$?*|{}()\\[\\]\\\\/+^])/g, "\\\\$1") + "=([^;]*)"));
        return m ? decodeURIComponent(m[1]) : null;
      }
      function keysS() {
        try { var a = []; for (var i = 0; i < localStorage.length; i++) a.push(localStorage.key(i)); return a; }
        catch (e) { return Object.keys(mem); }
      }

      var rawRole = (getS("stock_role") || getCookie("stock_role") || "operator").toLowerCase();
      var role = (rawRole === "admin" || rawRole === "manager" || rawRole === "operator") ? rawRole : "operator";
      setS("stock_role", role);
      document.body.setAttribute("data-role", role);

      var THEME_KEY = "skj_dash_theme_v1";
      var btnTheme = document.getElementById("btnThemeToggle");
      var dashboardReady = false;
      function applyTheme(nextTheme) {
        var t = nextTheme === "dark" ? "dark" : "light";
        document.body.setAttribute("data-theme", t);
        setS(THEME_KEY, t);
        if (btnTheme) btnTheme.textContent = t === "dark" ? "Light Theme" : "Dark Theme";
        if (dashboardReady && typeof renderOverviewDashboard === "function") {
          renderOverviewDashboard();
        }
      }
      document.body.setAttribute("data-theme", (getS(THEME_KEY) === "dark") ? "dark" : "light");
      if (btnTheme) {
        btnTheme.textContent = (document.body.getAttribute("data-theme") === "dark") ? "Light Theme" : "Dark Theme";
        btnTheme.addEventListener("click", function() {
          var cur = document.body.getAttribute("data-theme") || "light";
          applyTheme(cur === "dark" ? "light" : "dark");
        });
      }

      var username = getS("stock_user") || getCookie("stock_user") || "";
      var userBadge = document.getElementById("userBadge");
      if (userBadge) userBadge.textContent = "User: " + (username || "-");
      var badge = document.getElementById("roleBadge");
      if (badge) badge.textContent = "Role: " + role.toUpperCase();

      var token = getS("stock_token") || getCookie("stock_token") || "";
      var authHeaders = function(extra) {
        var h = Object.assign({ "Content-Type": "application/json" }, extra || {});
        if (token) h["Authorization"] = "Bearer " + token;
        return h;
      };

      var DEFAULT_MIN_STOCK = 10;
      var GODOWNS_KEY = "sk_godowns_v6";
      var MASTER_KEY = "sk_master_v6";
      var PREFIX = "sk_daily_v6_";
      var LEDGER_PREFIX = "sk_ledger_v6_";

      function normItemName(val) {
        return String(val == null ? "" : val).trim().replace(/\\s+/g, " ");
      }
      function itemKey(val) {
        return normItemName(val).toLowerCase();
      }
      function normUnit(val) {
        var u = String(val == null ? "" : val).trim().replace(/\\s+/g, " ");
        return u ? u.toLowerCase() : "";
      }
      function isHeaderRow(c0, c1) {
        var a = itemKey(c0);
        var b = normUnit(c1);
        var nameHeaders = ["name", "item", "item name", "item_name", "material", "product"];
        var unitHeaders = ["", "unit", "uom", "units"];
        return nameHeaders.indexOf(a) !== -1 && unitHeaders.indexOf(b) !== -1;
      }
      function rowsToMasterPairs(rawRows) {
        var seen = {};
        var out = [];
        (rawRows || []).forEach(function(row, idx) {
          var c0 = Array.isArray(row) ? row[0] : (row && (row.name || row.item || row.Item || row.Name));
          var c1 = Array.isArray(row) ? row[1] : (row && (row.unit || row.Unit || row.uom || row.UOM));
          if (idx === 0 && isHeaderRow(c0, c1)) return;

          var name = normItemName(c0);
          var key = itemKey(name);
          if (!key) return;

          var unit = normUnit(c1) || "pcs";
          if (seen[key] !== undefined) {
            if (normUnit(c1)) out[seen[key]].unit = unit;
            return;
          }
          seen[key] = out.length;
          out.push({
            name: name,
            unit: unit,
            min_stock: DEFAULT_MIN_STOCK,
            sub_wt: 0,
            note: ""
          });
        });
        return out;
      }

      var godowns = ["Dhanbad"];
      try { var gRaw = JSON.parse(getS(GODOWNS_KEY)); if (Array.isArray(gRaw) && gRaw.length) godowns = gRaw; } catch (e) {}

      var lockedGodown = getS("stock_godown") || getCookie("stock_godown") || "";
      if (lockedGodown && godowns.indexOf(lockedGodown) === -1 && role !== "admin") {
        godowns = [lockedGodown];
      }
      var activeGodown = (lockedGodown && godowns.indexOf(lockedGodown) !== -1) ? lockedGodown : godowns[0];
      setS("stock_godown", activeGodown);

      var masterItems = [];
      try { var mRaw = JSON.parse(getS(MASTER_KEY)); if (Array.isArray(mRaw)) masterItems = mRaw; } catch (e) {}

      var godownSelect = document.getElementById("godownSelect");
      var dateInput = document.getElementById("stockDate");
      var monthPicker = document.getElementById("monthPicker");
      var yearPicker = document.getElementById("yearPicker");
      var periodFromInput = document.getElementById("periodFrom");
      var periodToInput = document.getElementById("periodTo");
      var searchBox = document.getElementById("searchBox");

      function getActiveDate() {
        return (dateInput && dateInput.value) ? dateInput.value : today;
      }

      function populateUserGodowns() {
        var sel = document.getElementById("usrNewGodown");
        if (!sel) return;
        var list = (Array.isArray(godowns) && godowns.length) ? godowns : ["Dhanbad"];
        sel.innerHTML = list.map(function(g) {
          return '<option value="' + escHtml(g) + '">' + escHtml(g) + '</option>';
        }).join("");
        if (list.indexOf(activeGodown) !== -1) sel.value = activeGodown;
      }

      function renderGodownOptions() {
        if (!godownSelect) return;
        godownSelect.innerHTML = godowns.map(function(g) { return '<option value="' + escHtml(g) + '">' + escHtml(g) + '</option>'; }).join("");
        if (godowns.indexOf(activeGodown) === -1 && godowns.length) activeGodown = godowns[0];
        godownSelect.value = activeGodown;
        setS("stock_godown", activeGodown);
        if (role === "operator") godownSelect.disabled = true;
        populateUserGodowns();
      }

      renderGodownOptions();

      var today = new Date().toISOString().slice(0, 10);
      if (dateInput) dateInput.value = today;
      if (monthPicker) monthPicker.value = today.slice(0, 7);
      if (yearPicker) yearPicker.value = today.slice(0, 4);
      if (periodFromInput && !periodFromInput.value) periodFromInput.value = today.slice(0, 8) + "01";
      if (periodToInput && !periodToInput.value) periodToInput.value = today;

      function isReportMode(mode) {
        return mode === "monthly" || mode === "yearly" || mode === "period";
      }

      function activateTab(mode) {
        if (!mode) return;
        if (isReportMode(mode) && role === "operator") {
          setStatus("403: Reports sirf Admin / Manager ke liye hain", true);
          return;
        }
        if (mode === "users" && role !== "admin") {
          setStatus("403: User Management sirf Admin ke liye hai", true);
          return;
        }
        document.querySelectorAll(".tab").forEach(function(b) {
          var isMatch = b.getAttribute("data-tab") === mode;
          b.className = "secondary tab" + (isMatch ? " active" : "");
        });
        document.querySelectorAll(".panel").forEach(function(p) {
          p.className = "panel" + (p.id === "panel-" + mode ? " active" : "");
        });
        if (mode === "dashboard") renderOverviewDashboard();
        if (mode === "master") refreshMasterFromServer(activeGodown);
        if (mode === "monthly") renderReport("monthly");
        if (mode === "yearly") renderReport("yearly");
        if (mode === "period") renderReport("period");
        if (mode === "recon") {
          initReconDraftFromDaily();
          renderReconTable();
          refreshReconsFromServer();
        }
        if (mode === "users") {
          populateUserGodowns();
          refreshUsersFromServer();
        }
        setStatus("Ready (" + activeGodown + " | " + mode + ")", false);
      }

      // --- User Management (Admin-Only) ---
      var usersList = [];
      function setUserMgmtStatus(msg, isBad) {
        var el = document.getElementById("userMgmtStatus");
        if (!el) return;
        el.textContent = msg;
        el.style.color = isBad ? "#dc2626" : "var(--muted)";
      }

      function renderUsersTable() {
        var tbody = document.getElementById("usersBody");
        if (!tbody) return;
        if (!usersList.length) {
          tbody.innerHTML = '<tr><td colspan="5" style="text-align:center;color:var(--muted);">No users found.</td></tr>';
          return;
        }
        tbody.innerHTML = usersList.map(function(u) {
          var uname = String(u.username || "");
          var urole = String(u.role || "operator").toLowerCase();
          var ugodown = String(u.godown || "Dhanbad");
          var isActive = u.active !== false;
          var isSelf = username && uname.toLowerCase() === username.toLowerCase();
          return '<tr>' +
            '<td><strong>' + escHtml(uname) + '</strong>' + (isSelf ? ' <small style="color:var(--muted);">(you)</small>' : '') + '</td>' +
            '<td><select class="u-role" data-u="' + escHtml(uname) + '">' +
              '<option value="operator"' + (urole === "operator" ? " selected" : "") + '>operator</option>' +
              '<option value="manager"' + (urole === "manager" ? " selected" : "") + '>manager</option>' +
              '<option value="admin"' + (urole === "admin" ? " selected" : "") + '>admin</option>' +
            '</select></td>' +
            '<td>' + escHtml(ugodown) + '</td>' +
            '<td>' + (isActive ? '<span class="role-badge">ACTIVE</span>' : '<span class="role-badge" style="opacity:0.65;">DISABLED</span>') + '</td>' +
            '<td>' +
              '<button type="button" class="secondary u-reset" data-u="' + escHtml(uname) + '" style="padding:4px 8px;font-size:0.78rem;">Reset Pass</button> ' +
              '<button type="button" class="' + (isActive ? "danger" : "secondary") + ' u-toggle" data-u="' + escHtml(uname) + '" data-next="' + (isActive ? "0" : "1") + '" style="padding:4px 8px;font-size:0.78rem;">' + (isActive ? "Disable" : "Enable") + '</button>' +
            '</td>' +
          '</tr>';
        }).join("");
      }

      function refreshUsersFromServer() {
        if (role !== "admin") return Promise.resolve();
        return fetch("/api/users", { credentials: "same-origin", headers: authHeaders() })
          .then(function(res) {
            return res.json().then(function(d) { return { ok: res.ok, status: res.status, data: d }; });
          })
          .then(function(out) {
            if (!out.ok) {
              setUserMgmtStatus("Users load failed (" + out.status + "): " + (out.data && out.data.detail ? out.data.detail : "error"), true);
              return;
            }
            usersList = Array.isArray(out.data && out.data.users) ? out.data.users : [];
            renderUsersTable();
            setUserMgmtStatus("Loaded " + usersList.length + " users.", false);
          })
          .catch(function() { setUserMgmtStatus("Network error while loading users.", true); });
      }

      var btnUserRefresh = document.getElementById("btnUserRefresh");
      if (btnUserRefresh) btnUserRefresh.addEventListener("click", refreshUsersFromServer);

      var btnUserAdd = document.getElementById("btnUserAdd");
      if (btnUserAdd) {
        btnUserAdd.addEventListener("click", function() {
          if (role !== "admin") { setStatus("403: Sirf Admin user create kar sakta hai", true); return; }
          var uEl = document.getElementById("usrNewName");
          var pEl = document.getElementById("usrNewPass");
          var rEl = document.getElementById("usrNewRole");
          var gEl = document.getElementById("usrNewGodown");
          var uVal = uEl ? String(uEl.value || "").trim() : "";
          var pVal = pEl ? String(pEl.value || "") : "";
          var rVal = rEl ? rEl.value : "operator";
          var gVal = gEl ? gEl.value : activeGodown;
          if (!uVal || pVal.length < 6) {
            setUserMgmtStatus("Username aur kam se kam 6-char password daalo.", true);
            return;
          }
          fetch("/api/users", {
            method: "POST",
            credentials: "same-origin",
            headers: authHeaders(),
            body: JSON.stringify({ username: uVal, password: pVal, role: rVal, godown: gVal })
          })
          .then(function(res) { return res.json().then(function(d) { return { ok: res.ok, status: res.status, data: d }; }); })
          .then(function(out) {
            if (!out.ok) {
              setUserMgmtStatus("Create failed (" + out.status + "): " + (out.data && out.data.detail ? out.data.detail : "error"), true);
              return;
            }
            if (uEl) uEl.value = "";
            if (pEl) pEl.value = "";
            setUserMgmtStatus("Created user: " + uVal + " (" + rVal + ")", false);
            refreshUsersFromServer();
          })
          .catch(function() { setUserMgmtStatus("Network error while creating user.", true); });
        });
      }

      var usersBodyEl = document.getElementById("usersBody");
      if (usersBodyEl) {
        usersBodyEl.addEventListener("change", function(e) {
          if (role !== "admin" || e.target.className.indexOf("u-role") === -1) return;
          var uname = e.target.getAttribute("data-u");
          var nextRole = e.target.value;
          fetch("/api/users/" + encodeURIComponent(uname), {
            method: "PATCH",
            credentials: "same-origin",
            headers: authHeaders(),
            body: JSON.stringify({ role: nextRole })
          })
          .then(function(res) { return res.json().then(function(d) { return { ok: res.ok, status: res.status, data: d }; }); })
          .then(function(out) {
            if (!out.ok) {
              setUserMgmtStatus("Role update failed (" + out.status + "): " + (out.data && out.data.detail ? out.data.detail : "error"), true);
              refreshUsersFromServer();
              return;
            }
            setUserMgmtStatus("Updated " + uname + " role to " + nextRole, false);
            refreshUsersFromServer();
          });
        });

        usersBodyEl.addEventListener("click", function(e) {
          if (role !== "admin") return;
          var uname = e.target.getAttribute("data-u");
          if (!uname) return;

          if (e.target.className.indexOf("u-reset") !== -1) {
            var newPwd = (window.prompt("New password for " + uname + " (min 6 chars):") || "").trim();
            if (!newPwd) return;
            fetch("/api/users/" + encodeURIComponent(uname), {
              method: "PATCH",
              credentials: "same-origin",
              headers: authHeaders(),
              body: JSON.stringify({ new_password: newPwd })
            })
            .then(function(res) { return res.json().then(function(d) { return { ok: res.ok, status: res.status, data: d }; }); })
            .then(function(out) {
              if (!out.ok) {
                setUserMgmtStatus("Reset failed (" + out.status + "): " + (out.data && out.data.detail ? out.data.detail : "error"), true);
                return;
              }
              setUserMgmtStatus("Password reset for " + uname + " (sessions revoked).", false);
            });
            return;
          }

          if (e.target.className.indexOf("u-toggle") !== -1) {
            var nextActive = e.target.getAttribute("data-next") === "1";
            fetch("/api/users/" + encodeURIComponent(uname), {
              method: "PATCH",
              credentials: "same-origin",
              headers: authHeaders(),
              body: JSON.stringify({ active: nextActive })
            })
            .then(function(res) { return res.json().then(function(d) { return { ok: res.ok, status: res.status, data: d }; }); })
            .then(function(out) {
              if (!out.ok) {
                setUserMgmtStatus("Status update failed (" + out.status + "): " + (out.data && out.data.detail ? out.data.detail : "error"), true);
                return;
              }
              setUserMgmtStatus((nextActive ? "Enabled " : "Disabled ") + uname, false);
              refreshUsersFromServer();
            });
          }
        });
      }

      function getMinStock(name, rowObj) {
        if (rowObj && rowObj.min_stock != null && rowObj.min_stock !== "" && !isNaN(Number(rowObj.min_stock))) {
          return Math.max(0, Number(rowObj.min_stock));
        }
        var target = itemKey(name);
        for (var i = 0; i < masterItems.length; i++) {
          if (itemKey(masterItems[i].name) === target) {
            var ms = Number(masterItems[i].min_stock);
            if (!isNaN(ms) && ms >= 0) return ms;
          }
        }
        return DEFAULT_MIN_STOCK;
      }

      function stockStatusClass(qty, name, rowObj) {
        var q = Number(qty || 0);
        if (q <= 0) return "stock-out";
        var minS = getMinStock(name, rowObj);
        if (q <= minS) return "stock-low";
        return "stock-ok";
      }

      function dayKey(g, d) { return PREFIX + g + "_" + d; }
      function ledgerKey(g, d) { return LEDGER_PREFIX + g + "_" + d; }
      function lockKey(g, d) { return "sk_lock_v6_" + g + "_" + d; }
      function isDayLocked(g, d) { return getS(lockKey(g, d)) === "1"; }
      function calcClosing(r) { return Number((Number(r.opening || 0) + Number(r.inward || 0) - Number(r.outward || 0)).toFixed(3)); }
      function parseMiscNum(r) {
        var v = parseFloat(r && r.misc_qty != null ? r.misc_qty : (r && r.misc ? r.misc : 0));
        return isNaN(v) ? 0 : v;
      }
      function calcAdjusted(r) {
        return Number((calcClosing(r) + parseMiscNum(r)).toFixed(3));
      }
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
      function seedMasterFromRows(rows) {
        if (!Array.isArray(rows) || !rows.length) return;
        var seen = {};
        var nextMaster = [];
        masterItems.forEach(function(m) {
          var k = itemKey(m.name);
          if (k && !seen[k]) { seen[k] = true; nextMaster.push(m); }
        });
        rows.forEach(function(r) {
          var name = normItemName(r && r.name);
          var k = itemKey(name);
          if (!k || seen[k]) return;
          seen[k] = true;
          nextMaster.push({
            name: name,
            unit: normUnit(r.unit) || "pcs",
            min_stock: (r.min_stock != null && !isNaN(Number(r.min_stock))) ? Number(r.min_stock) : DEFAULT_MIN_STOCK,
            sub_wt: Number(r.sub_wt || 0),
            note: String(r.note || "").trim()
          });
        });
        if (nextMaster.length !== masterItems.length) {
          masterItems = nextMaster;
          setS(MASTER_KEY, JSON.stringify(masterItems));
        }
      }
      function buildCumulativeRows(prevRows, masterList) {
        var map = {};
        (prevRows || []).forEach(function(r) {
          var k = itemKey(r && r.name);
          if (k) map[k] = r;
        });
        var baseList = (Array.isArray(masterList) && masterList.length)
          ? masterList
          : (prevRows || []).map(function(r) {
              return { name: r.name, unit: r.unit || "pcs", min_stock: r.min_stock, note: r.note || "" };
            });
        return baseList.map(function(m) {
          var k = itemKey(m.name);
          var p = map[k];
          var ms = (m.min_stock != null && !isNaN(Number(m.min_stock))) ? Number(m.min_stock) : DEFAULT_MIN_STOCK;
          var openingVal = p ? calcAdjusted(p) : 0;
          return {
            name: normItemName(m.name),
            unit: normUnit(m.unit || (p && p.unit) || "pcs") || "pcs",
            min_stock: ms,
            opening: Number(openingVal.toFixed(3)),
            inward: 0,
            outward: 0,
            sub_wt: 0,
            misc_qty: 0,
            note: m.note || "",
            misc: ""
          };
        });
      }
      function buildFromMaster(prevRows) {
        return buildCumulativeRows(prevRows, masterItems);
      }
      function loadDay(g, target) {
        var raw = getS(dayKey(g, target));
        if (raw) {
          try {
            var rows = JSON.parse(raw) || [];
            if (Array.isArray(rows) && rows.length) {
              return rows.map(function(r) {
                return Object.assign({ misc_qty: parseMiscNum(r), misc: r.misc || "" }, r);
              });
            }
          } catch (e) {}
        }
        var p = prevDay(g, target);
        if (p && Array.isArray(p.rows) && p.rows.length) {
          seedMasterFromRows(p.rows);
          return buildCumulativeRows(p.rows, masterItems);
        }
        return buildFromMaster([]);
      }
      function loadLedger(g, d) {
        try {
          var arr = JSON.parse(getS(ledgerKey(g, d))) || [];
          return Array.isArray(arr) ? arr : [];
        } catch (e) { return []; }
      }
      function saveLedger(g, d, arr) {
        setS(ledgerKey(g, d), JSON.stringify(Array.isArray(arr) ? arr : []));
      }

      var dailyRows = loadDay(activeGodown, getActiveDate());
      var ledgerEntries = loadLedger(activeGodown, getActiveDate());
      var ledgerFilter = "ALL";
      var stockInsightsMap = {};
      var lookupDateValue = "";
      var lookupRowsByKey = {};
      var dashCharts = {};

      function formatLastEntryText(rowObj, itemName, fallbackDate) {
        var le = rowObj && rowObj.last_entry;
        if (le && (le.date || le.type)) {
          var dt = le.date || fallbackDate || "-";
          var tm = le.time ? (" " + le.time) : "";
          var tp = le.type ? (" " + le.type) : "";
          return "Last: " + dt + tm + tp;
        }
        var k = itemKey(itemName);
        var entries = Array.isArray(ledgerEntries) ? ledgerEntries : [];
        for (var i = entries.length - 1; i >= 0; i--) {
          var e = entries[i];
          if (e && itemKey(e.name) === k) {
            var edt = e.date || fallbackDate || getActiveDate() || "-";
            var etm = e.time ? (" " + e.time) : "";
            var etp = e.type ? (" " + e.type) : "";
            return "Last: " + edt + etm + etp;
          }
        }
        return "Last: -";
      }

      function recomputeDailyFromLedger() {
        var byName = {};
        (Array.isArray(ledgerEntries) ? ledgerEntries : []).forEach(function(e) {
          var k = itemKey(e && e.name);
          if (!k) return;
          if (!byName[k]) byName[k] = { inward: 0, outward: 0, misc_qty: 0, sub_wt: 0, notes: [] };
          var qty = Number(e.qty || 0);
          var wt = Number(e.sub_wt || 0);
          if (e.type === "IN") byName[k].inward += qty;
          else if (e.type === "OUT") byName[k].outward += qty;
          else if (e.type === "MISC") byName[k].misc_qty += qty;
          byName[k].sub_wt += wt;
          if (e.note) byName[k].notes.push(e.note);
        });
        dailyRows = (Array.isArray(dailyRows) ? dailyRows : []).map(function(r) {
          var k = itemKey(r.name);
          var agg = byName[k];
          if (!agg) return Object.assign({}, r, { inward: 0, outward: 0, misc_qty: 0, sub_wt: 0 });
          return Object.assign({}, r, {
            inward: Number(agg.inward.toFixed(3)),
            outward: Number(agg.outward.toFixed(3)),
            misc_qty: Number(agg.misc_qty.toFixed(3)),
            sub_wt: Number(agg.sub_wt.toFixed(3)),
            note: agg.notes.length ? agg.notes[agg.notes.length - 1] : (r.note || "")
          });
        });
      }

      function getCumulativeBeforeDate(godownName, targetDate) {
        var dates = listDates(godownName).filter(function(d) { return d < targetDate; });
        var map = {};
        dates.forEach(function(d) {
          var rows = [];
          try { rows = JSON.parse(getS(dayKey(godownName, d))) || []; } catch (e) {}
          (Array.isArray(rows) ? rows : []).forEach(function(r) {
            var k = itemKey(r.name);
            if (!k) return;
            if (!map[k]) map[k] = { name: r.name, unit: r.unit || "pcs", qty: 0 };
            map[k].qty = Number((map[k].qty + (Number(r.inward || 0) - Number(r.outward || 0) + parseMiscNum(r))).toFixed(3));
          });
        });
        return map;
      }

      function applyCarryFromRows(prevRows, prevDateLabel) {
        var targetDate = getActiveDate();
        var map = {};
        (prevRows || []).forEach(function(r) { map[itemKey(r.name)] = r; });
        var prevCum = getCumulativeBeforeDate(activeGodown, targetDate);
        seedMasterFromRows(prevRows);

        var baseRows = (Array.isArray(dailyRows) && dailyRows.length) ? dailyRows : buildCumulativeRows(prevRows, masterItems);
        dailyRows = baseRows.map(function(r) {
          var k = itemKey(r.name);
          var p = map[k];
          var carryVal = 0;
          if (p) {
            carryVal = calcAdjusted(p);
          } else if (prevCum[k]) {
            carryVal = prevCum[k].qty;
          }
          return Object.assign({}, r, { opening: Number(carryVal.toFixed(3)) });
        });
        recomputeDailyFromLedger();
        setS(dayKey(activeGodown, targetDate), JSON.stringify(dailyRows));
        renderDaily();
        setStatus("Carried closing from " + prevDateLabel + " (cumulative)", false);
      }

      function fetchLatestPrevDayFromServer(targetGodown, targetDate) {
        var url = "/api/reports?mode=period&from=1900-01-01&to=" + encodeURIComponent(targetDate) + "&godown=" + encodeURIComponent(targetGodown);
        return fetch(url, { credentials: "same-origin", headers: authHeaders() })
          .then(function(res) { return res.ok ? res.json() : null; })
          .then(function(payload) {
            var recs = (payload && Array.isArray(payload.records))
              ? payload.records.filter(function(d) { return String(d.date || "") < targetDate && Array.isArray(d.rows) && d.rows.length; })
              : [];
            if (!recs.length) return null;
            recs.sort(function(a, b) { return String(a.date || "").localeCompare(String(b.date || "")); });
            var lastDoc = recs[recs.length - 1];
            var lastRows = Array.isArray(lastDoc.rows) ? lastDoc.rows : [];
            if (lastDoc.date) setS(dayKey(targetGodown, String(lastDoc.date)), JSON.stringify(lastRows));
            return { date: String(lastDoc.date || "server"), rows: lastRows };
          })
          .catch(function() { return null; });
      }

      function getSnapshotRows() {
        if (Array.isArray(dailyRows) && dailyRows.length) return dailyRows;
        return (Array.isArray(masterItems) ? masterItems : []).map(function(m) {
          return {
            name: m.name,
            unit: m.unit || "pcs",
            min_stock: (m.min_stock != null && !isNaN(Number(m.min_stock))) ? Number(m.min_stock) : DEFAULT_MIN_STOCK,
            opening: 0, inward: 0, outward: 0, misc_qty: 0, sub_wt: 0, note: m.note || ""
          };
        });
      }

      function renderOverviewCharts(snapRows) {
        try {
          if (!window.Chart) return;
          var safeRows = Array.isArray(snapRows) ? snapRows : [];
          var safeLedger = Array.isArray(ledgerEntries) ? ledgerEntries : [];
          var isDark = document.body.getAttribute("data-theme") === "dark";
          var tickColor = isDark ? "#94a3b8" : "#475569";
          var gridColor = isDark ? "rgba(148,163,184,0.14)" : "rgba(15,23,42,0.08)";

          var flowCanvas = document.getElementById("dashFlowChart");
          if (flowCanvas && typeof flowCanvas.getContext === "function") {
            var recentSlice = safeLedger.slice(-10);
            var labels = recentSlice.length
              ? recentSlice.map(function(e) { return (e.time || "") + " " + String(e.name || "").slice(0, 10); })
              : safeRows.slice(0, 6).map(function(r) { return String(r.name || ""); });
            var inSeries = recentSlice.length
              ? recentSlice.map(function(e) { return e.type === "IN" ? Number(e.qty || 0) : 0; })
              : safeRows.slice(0, 6).map(function(r) { return Number(r.inward || 0); });
            var outSeries = recentSlice.length
              ? recentSlice.map(function(e) { return e.type === "OUT" ? Number(e.qty || 0) : 0; })
              : safeRows.slice(0, 6).map(function(r) { return Number(r.outward || 0); });

            if (dashCharts.flow && typeof dashCharts.flow.destroy === "function") {
              dashCharts.flow.destroy();
            }
            dashCharts.flow = new window.Chart(flowCanvas.getContext("2d"), {
              type: "line",
              data: {
                labels: labels.length ? labels : ["-"],
                datasets: [
                  { label: "IN (+)", data: inSeries.length ? inSeries : [0], borderColor: "#38bdf8", backgroundColor: "rgba(56,189,248,0.16)", tension: 0.35, fill: true },
                  { label: "OUT (-)", data: outSeries.length ? outSeries : [0], borderColor: "#f97316", backgroundColor: "rgba(249,115,22,0.14)", tension: 0.35, fill: true }
                ]
              },
              options: {
                responsive: true,
                maintainAspectRatio: false,
                animation: false,
                plugins: { legend: { labels: { color: tickColor } } },
                scales: {
                  x: { ticks: { color: tickColor }, grid: { color: gridColor } },
                  y: { ticks: { color: tickColor }, grid: { color: gridColor } }
                }
              }
            });
          }

          var volCanvas = document.getElementById("dashVolumeChart");
          if (volCanvas && typeof volCanvas.getContext === "function") {
            var sorted = safeRows.slice().sort(function(a, b) { return calcAdjusted(b) - calcAdjusted(a); }).slice(0, 6);
            if (dashCharts.volume && typeof dashCharts.volume.destroy === "function") {
              dashCharts.volume.destroy();
            }
            var vLabels = sorted.map(function(r) { return String(r.name || ""); });
            var vData = sorted.map(function(r) { return calcAdjusted(r); });
            dashCharts.volume = new window.Chart(volCanvas.getContext("2d"), {
              type: "bar",
              data: {
                labels: vLabels.length ? vLabels : ["-"],
                datasets: [{
                  label: "Stock",
                  data: vData.length ? vData : [0],
                  backgroundColor: isDark ? "rgba(59,130,246,0.75)" : "rgba(37,99,235,0.75)",
                  borderRadius: 6
                }]
              },
              options: {
                responsive: true,
                maintainAspectRatio: false,
                animation: false,
                plugins: { legend: { display: false } },
                scales: {
                  x: { ticks: { color: tickColor }, grid: { display: false } },
                  y: { ticks: { color: tickColor }, grid: { color: gridColor } }
                }
              }
            });
          }
        } catch (err) {
          setStatus("Chart skipped: " + (err && err.message ? err.message : err), false);
        }
      }

      function renderOverviewDashboard() {
        var rows = getSnapshotRows();
        var topList = document.getElementById("dashTopStockList");
        var topCount = document.getElementById("dashTopCount");
        var lowList = document.getElementById("dashLowStockList");
        var alertCount = document.getElementById("dashAlertCount");
        var recentBody = document.getElementById("dashRecentBody");

        var sorted = rows.slice().sort(function(a, b) { return calcAdjusted(b) - calcAdjusted(a); });
        var topRows = sorted.slice(0, 5);
        if (topCount) topCount.textContent = topRows.length + " items";
        if (topList) {
          if (!topRows.length) {
            topList.innerHTML = '<div class="hint">No stock items available yet.</div>';
          } else {
            topList.innerHTML = topRows.map(function(r) {
              var qty = calcAdjusted(r);
              var cls = stockStatusClass(qty, r.name, r);
              return '<div class="avail-item ' + cls + '" data-name="' + escHtml(r.name) + '">' +
                '<div><span class="st-dot ' + cls + '"></span><strong>' + escHtml(r.name) + '</strong> <small style="color:var(--muted);">(' + escHtml(r.unit || "pcs") + ')</small></div>' +
                '<strong class="st-qty ' + cls + '">' + qty.toFixed(2) + '</strong>' +
              '</div>';
            }).join("");
          }
        }

        var alerts = rows.filter(function(r) {
          var q = calcAdjusted(r);
          return q <= getMinStock(r.name, r);
        });
        if (alertCount) alertCount.textContent = alerts.length + " alerts";
        if (lowList) {
          if (!alerts.length) {
            lowList.innerHTML = '<div class="hint">All items are above minimum stock.</div>';
          } else {
            lowList.innerHTML = alerts.slice(0, 6).map(function(r) {
              var qty = calcAdjusted(r);
              var minS = getMinStock(r.name, r);
              var cls = stockStatusClass(qty, r.name, r);
              var tag = qty <= 0 ? "OUT" : "LOW";
              return '<div class="avail-item ' + cls + '" data-name="' + escHtml(r.name) + '">' +
                '<div><span class="st-dot ' + cls + '"></span><strong>' + escHtml(r.name) + '</strong> <small style="color:var(--muted);">Min: ' + minS + '</small></div>' +
                '<strong class="st-qty ' + cls + '">' + tag + ' ' + qty.toFixed(2) + '</strong>' +
              '</div>';
            }).join("");
          }
        }

        if (recentBody) {
          var safeLedger = Array.isArray(ledgerEntries) ? ledgerEntries : [];
          var recent = safeLedger.slice(-6).reverse();
          if (!recent.length) {
            recentBody.innerHTML = '<tr><td colspan="5" style="text-align:center;color:var(--muted);">Aaj ki koi entry nahi hai.</td></tr>';
          } else {
            recentBody.innerHTML = recent.map(function(e) {
              return '<tr>' +
                '<td>' + escHtml(e.time || "-") + '</td>' +
                '<td>' + escHtml(e.name || "") + '</td>' +
                '<td>' + escHtml(e.type || "") + '</td>' +
                '<td class="num">' + Number(e.qty || 0).toFixed(2) + '</td>' +
                '<td>' + escHtml(e.note || "") + '</td>' +
              '</tr>';
            }).join("");
          }
        }

        renderOverviewCharts(rows);
      }

      function renderKPIs() {
        var kpiRow = document.getElementById("kpiRow");
        if (!kpiRow) return;
        var inSum = 0, outSum = 0, miscSum = 0, neg = 0, low = 0;
        (Array.isArray(dailyRows) ? dailyRows : []).forEach(function(r) {
          inSum += Number(r.inward || 0);
          outSum += Number(r.outward || 0);
          miscSum += parseMiscNum(r);
          var adj = calcAdjusted(r);
          if (adj <= 0) neg++;
          else if (adj <= getMinStock(r.name, r)) low++;
        });
        var dVal = getActiveDate();
        var lockTag = isDayLocked(activeGodown, dVal) ? "LOCKED" : "OPEN";
        var miscSign = miscSum > 0 ? "+" : "";
        var masterCount = (Array.isArray(masterItems) ? masterItems.length : 0) || (Array.isArray(dailyRows) ? dailyRows.length : 0);
        kpiRow.innerHTML =
          '<div class="kpi"><small>Godown</small><strong>' + escHtml(activeGodown) + '</strong></div>' +
          '<div class="kpi"><small>Master Items</small><strong>' + masterCount + '</strong></div>' +
          '<div class="kpi"><small>Inward</small><strong>' + inSum.toFixed(2) + '</strong></div>' +
          '<div class="kpi"><small>Outward</small><strong>' + outSum.toFixed(2) + '</strong></div>' +
          '<div class="kpi"><small>Misc (+/-)</small><strong>' + miscSign + miscSum.toFixed(2) + '</strong></div>' +
          '<div class="kpi"><small>Low / Out</small><strong style="color:' + (neg ? "#dc2626" : (low ? "#b45309" : "#15803d")) + '">' + low + ' / ' + neg + '</strong></div>' +
          '<div class="kpi"><small>Status</small><strong>' + lockTag + '</strong></div>';
      }

      function renderEntrySelect() {
        var names = getSnapshotRows().map(function(r) { return r.name; });
        var opts = names.length
          ? names.map(function(n) { return '<option value="' + escHtml(n) + '">' + escHtml(n) + '</option>'; }).join("")
          : '<option value="">-- Item Master mein item add karo --</option>';

        ["entryItem", "dashQuickItem"].forEach(function(id) {
          var sel = document.getElementById(id);
          if (!sel) return;
          var prevVal = sel.value;
          sel.innerHTML = opts;
          if (prevVal && names.indexOf(prevVal) !== -1) sel.value = prevVal;
        });
      }

      function renderAvailableStock() {
        var q = itemKey(searchBox ? searchBox.value : "");
        var list = document.getElementById("availStockList");
        var cnt = document.getElementById("availCount");
        var statusEl = document.getElementById("availLookupStatus");
        if (!list) return;
        var safeRows = Array.isArray(dailyRows) ? dailyRows : [];
        var filtered = safeRows.filter(function(r) {
          return !q || itemKey(r.name).indexOf(q) !== -1;
        });
        if (cnt) cnt.textContent = filtered.length + " items";
        var dVal = getActiveDate();
        if (statusEl) {
          if (lookupDateValue) {
            statusEl.textContent = "Lookup Date: " + lookupDateValue + " (vs Cur & " + dVal + ")";
          } else {
            statusEl.textContent = "Showing Current Stock + Selected Date (" + dVal + ")";
          }
        }
        if (!filtered.length) {
          list.innerHTML = '<div class="hint">No matching stock</div>';
          return;
        }
        list.innerHTML = filtered.map(function(r) {
          var k = itemKey(r.name);
          var selectedStock = (r.selected_date_stock != null && !isNaN(Number(r.selected_date_stock)))
            ? Number(r.selected_date_stock)
            : calcAdjusted(r);
          var insight = stockInsightsMap[k];
          var currentStock = (r.current_stock != null && !isNaN(Number(r.current_stock)))
            ? Number(r.current_stock)
            : (insight && insight.current_stock != null ? Number(insight.current_stock) : selectedStock);
          var minS = getMinStock(r.name, r);
          var cls = stockStatusClass(currentStock, r.name, r);

          var lookupRow = lookupDateValue ? lookupRowsByKey[k] : null;
          var lookupVal = lookupRow
            ? ((lookupRow.selected_date_stock != null && !isNaN(Number(lookupRow.selected_date_stock)))
                ? Number(lookupRow.selected_date_stock)
                : calcAdjusted(lookupRow))
            : null;
          var lastText = formatLastEntryText(lookupRow || r, r.name, lookupDateValue || dVal);

          return '<div class="avail-item ' + cls + '" data-name="' + escHtml(r.name) + '" title="Min Stock: ' + minS + '">' +
            '<div>' +
              '<span class="st-dot ' + cls + '"></span><strong>' + escHtml(r.name) + '</strong><br>' +
              '<small style="color:var(--muted);">' + escHtml(r.unit || "pcs") + ' | Min: ' + minS + '</small><br>' +
              '<small style="color:var(--muted);">Date (' + escHtml(dVal) + '): <strong>' + selectedStock.toFixed(2) + '</strong></small>' +
              (lookupDateValue ? ('<br><small style="color:var(--muted);">' + escHtml(lookupDateValue) + ': <strong>' + (lookupVal != null ? lookupVal.toFixed(2) : "-") + '</strong></small>') : '') +
              '<br><small style="color:var(--muted);">' + escHtml(lastText) + '</small>' +
            '</div>' +
            '<div style="text-align:right;"><small style="color:var(--muted);">Cur</small><br><strong class="st-qty ' + cls + '">' + currentStock.toFixed(2) + '</strong></div>' +
          '</div>';
        }).join("");
      }

      function runStockDateLookup() {
        var inp = document.getElementById("availLookupDate");
        var targetD = inp ? String(inp.value || "").trim() : "";
        if (!targetD) {
          setStatus("Particular date lookup ke liye date select karo", true);
          return;
        }
        lookupDateValue = targetD;
        lookupRowsByKey = {};
        var localRows = loadDay(activeGodown, targetD);
        localRows.forEach(function(r) { lookupRowsByKey[itemKey(r.name)] = r; });
        renderAvailableStock();

        var url = "/api/stock-on-date?godown=" + encodeURIComponent(activeGodown) + "&date=" + encodeURIComponent(targetD);
        fetch(url, { credentials: "same-origin", headers: authHeaders() })
          .then(function(res) { return res.ok ? res.json() : null; })
          .then(function(doc) {
            if (!doc || !Array.isArray(doc.rows)) return;
            lookupRowsByKey = {};
            doc.rows.forEach(function(r) { lookupRowsByKey[itemKey(r.name)] = r; });
            if (doc.stock_insights && typeof doc.stock_insights === "object") {
              stockInsightsMap = Object.assign({}, stockInsightsMap, doc.stock_insights);
            }
            renderAvailableStock();
            setStatus("Stock on " + targetD + " loaded", false);
          })
          .catch(function() {});
      }

      var btnAvailLookup = document.getElementById("btnAvailLookup");
      if (btnAvailLookup) btnAvailLookup.addEventListener("click", runStockDateLookup);
      var availLookupDateEl = document.getElementById("availLookupDate");
      if (availLookupDateEl) {
        availLookupDateEl.addEventListener("change", function() {
          if (availLookupDateEl.value) runStockDateLookup();
        });
      }
      var btnAvailReset = document.getElementById("btnAvailReset");
      if (btnAvailReset) {
        btnAvailReset.addEventListener("click", function() {
          lookupDateValue = "";
          lookupRowsByKey = {};
          if (availLookupDateEl) availLookupDateEl.value = "";
          renderAvailableStock();
          setStatus("Reset to Current Stock + Selected Date", false);
        });
      }

      function renderLedger() {
        var tbody = document.getElementById("ledgerBody");
        var sumEl = document.getElementById("ledgerSummary");
        if (!tbody) return;

        var running = {};
        (Array.isArray(dailyRows) ? dailyRows : []).forEach(function(r) { running[itemKey(r.name)] = Number(r.opening || 0); });

        var inTotal = 0, outTotal = 0, miscTotal = 0, shown = 0;
        var rowsHtml = [];

        (Array.isArray(ledgerEntries) ? ledgerEntries : []).forEach(function(e, idx) {
          var k = itemKey(e.name);
          var qty = Number(e.qty || 0);
          var cur = (running[k] != null ? running[k] : 0);
          if (e.type === "IN") { cur += qty; inTotal += qty; }
          else if (e.type === "OUT") { cur -= qty; outTotal += qty; }
          else { cur += qty; miscTotal += qty; }
          running[k] = Number(cur.toFixed(3));

          if (ledgerFilter !== "ALL" && e.type !== ledgerFilter) return;
          shown++;

          var badge = e.type === "IN" ? "IN (+)" : (e.type === "OUT" ? "OUT (-)" : "MISC");
          var cls = stockStatusClass(running[k], e.name);
          rowsHtml.push(
            '<tr>' +
              '<td>' + escHtml(e.time || "-") + '</td>' +
              '<td>' + escHtml(e.name) + '</td>' +
              '<td>' + badge + '</td>' +
              '<td class="num">' + qty.toFixed(2) + '</td>' +
              '<td class="num">' + Number(e.sub_wt || 0).toFixed(3) + '</td>' +
              '<td class="num closing ' + cls + '">' + running[k].toFixed(2) + '</td>' +
              '<td>' + escHtml(e.note || "") + '</td>' +
              '<td><button type="button" class="danger l-del" data-i="' + idx + '">X</button></td>' +
            '</tr>'
          );
        });

        if (sumEl) {
          sumEl.textContent = "IN: " + inTotal.toFixed(2) + " | OUT: " + outTotal.toFixed(2) + " | MISC: " + miscTotal.toFixed(2);
        }

        if (!shown) {
          tbody.innerHTML = '<tr><td colspan="8" style="text-align:center;color:#6b7280;">Is filter (' + escHtml(ledgerFilter) + ') mein aaj ki koi entry nahi hai.</td></tr>';
          return;
        }
        tbody.innerHTML = rowsHtml.join("");
      }

      var partySearchInput = document.getElementById("partySearchInput");
      var partyScopeSelect = document.getElementById("partyScopeSelect");
      var partyFromDate = document.getElementById("partyFromDate");
      var partyToDate = document.getElementById("partyToDate");
      var lastPartyEntries = [];

      function togglePartyDates() {
        var isCustom = partyScopeSelect && partyScopeSelect.value === "custom";
        if (partyFromDate) {
          partyFromDate.style.display = isCustom ? "inline-block" : "none";
          if (!partyFromDate.value) partyFromDate.value = today.slice(0, 8) + "01";
        }
        if (partyToDate) {
          partyToDate.style.display = isCustom ? "inline-block" : "none";
          if (!partyToDate.value) partyToDate.value = today;
        }
      }
      togglePartyDates();

      function collectLocalPartyEntries(qLower, scope, dCur, fDate, tDate) {
        var prefix = LEDGER_PREFIX + activeGodown + "_";
        var dates = keysS()
          .filter(function(k) { return k && k.indexOf(prefix) === 0; })
          .map(function(k) { return k.slice(prefix.length); })
          .sort()
          .filter(function(d) {
            if (scope === "day") return d === dCur;
            if (scope === "custom") return (!fDate || d >= fDate) && (!tDate || d <= tDate);
            return true;
          });

        var out = [];
        dates.forEach(function(d) {
          var arr = loadLedger(activeGodown, d);
          arr.forEach(function(e) {
            var note = String(e.note || "").trim();
            if (qLower && note.toLowerCase().indexOf(qLower) === -1) return;
            out.push({
              date: d,
              time: e.time || "-",
              name: normItemName(e.name),
              type: String(e.type || "OUT").toUpperCase(),
              qty: Number(e.qty || 0),
              sub_wt: Number(e.sub_wt || 0),
              note: note
            });
          });
        });
        return out;
      }

      function renderPartyLedgerResult(payload) {
        var wrap = document.getElementById("partyResultWrap");
        var tbody = document.getElementById("partyLedgerBody");
        var sumEl = document.getElementById("partySummary");
        var strip = document.getElementById("partyItemsStrip");
        if (!wrap || !tbody || !sumEl) return;

        var entries = (payload && Array.isArray(payload.entries)) ? payload.entries : [];
        lastPartyEntries = entries;

        var inSum = 0, outSum = 0, miscSum = 0, wtSum = 0;
        var itemMap = {};
        entries.forEach(function(e) {
          var qty = Number(e.qty || 0);
          var wt = Number(e.sub_wt || 0);
          wtSum += wt;
          var k = itemKey(e.name);
          if (!itemMap[k]) itemMap[k] = { name: e.name, inQ: 0, outQ: 0, miscQ: 0 };
          if (e.type === "IN") { inSum += qty; itemMap[k].inQ += qty; }
          else if (e.type === "OUT") { outSum += qty; itemMap[k].outQ += qty; }
          else { miscSum += qty; itemMap[k].miscQ += qty; }
        });

        var itemKeys = Object.keys(itemMap);
        var net = inSum - outSum + miscSum;
        sumEl.textContent =
          "Matches: " + entries.length +
          " | Items: " + itemKeys.length +
          " | IN: " + inSum.toFixed(2) +
          " | OUT: " + outSum.toFixed(2) +
          " | MISC: " + miscSum.toFixed(2) +
          " | Wt: " + wtSum.toFixed(3) +
          " | Net: " + net.toFixed(2);

        if (strip) {
          strip.innerHTML = itemKeys.map(function(k) {
            var it = itemMap[k];
            return '<span class="role-badge">' + escHtml(it.name) + ': +' + it.inQ.toFixed(1) + ' / -' + it.outQ.toFixed(1) + '</span>';
          }).join("");
        }

        wrap.style.display = "block";
        if (!entries.length) {
          tbody.innerHTML = '<tr><td colspan="7" style="text-align:center;color:#6b7280;">Is party/bill note ke liye koi entry nahi mili.</td></tr>';
          return;
        }
        tbody.innerHTML = entries.map(function(e) {
          return '<tr>' +
            '<td>' + escHtml(e.date) + '</td>' +
            '<td>' + escHtml(e.time) + '</td>' +
            '<td>' + escHtml(e.name) + '</td>' +
            '<td>' + escHtml(e.type) + '</td>' +
            '<td class="num">' + Number(e.qty || 0).toFixed(2) + '</td>' +
            '<td class="num">' + Number(e.sub_wt || 0).toFixed(3) + '</td>' +
            '<td>' + escHtml(e.note || "") + '</td>' +
          '</tr>';
        }).join("");
      }

      function runPartyLedgerSearch() {
        var qRaw = partySearchInput ? String(partySearchInput.value || "").trim() : "";
        var qLower = qRaw.toLowerCase();
        var scope = partyScopeSelect ? partyScopeSelect.value : "overall";
        var dCur = getActiveDate();
        var fDate = partyFromDate ? String(partyFromDate.value || "").trim() : "";
        var tDate = partyToDate ? String(partyToDate.value || "").trim() : "";

        if (scope === "custom" && (!fDate || !tDate || fDate > tDate)) {
          setStatus("Custom period ke liye valid From aur To dates do", true);
          return;
        }

        var localEntries = collectLocalPartyEntries(qLower, scope, dCur, fDate, tDate);
        renderPartyLedgerResult({ entries: localEntries });

        var url = "/api/party-ledger?godown=" + encodeURIComponent(activeGodown) +
          "&scope=" + encodeURIComponent(scope) +
          "&q=" + encodeURIComponent(qRaw) +
          "&date=" + encodeURIComponent(dCur) +
          "&from=" + encodeURIComponent(fDate) +
          "&to=" + encodeURIComponent(tDate);

        fetch(url, { credentials: "same-origin", headers: authHeaders() })
          .then(function(res) { return res.ok ? res.json() : null; })
          .then(function(payload) {
            if (payload && Array.isArray(payload.entries)) {
              renderPartyLedgerResult(payload);
            }
          })
          .catch(function() {});
      }

      if (partyScopeSelect) partyScopeSelect.addEventListener("change", togglePartyDates);
      var btnPartySearch = document.getElementById("btnPartySearch");
      if (btnPartySearch) btnPartySearch.addEventListener("click", runPartyLedgerSearch);
      if (partySearchInput) {
        partySearchInput.addEventListener("keydown", function(e) {
          if (e.key === "Enter") runPartyLedgerSearch();
        });
      }
      var btnPartyClear = document.getElementById("btnPartyClear");
      if (btnPartyClear) {
        btnPartyClear.addEventListener("click", function() {
          if (partySearchInput) partySearchInput.value = "";
          lastPartyEntries = [];
          var wrap = document.getElementById("partyResultWrap");
          var strip = document.getElementById("partyItemsStrip");
          var sumEl = document.getElementById("partySummary");
          if (wrap) wrap.style.display = "none";
          if (strip) strip.innerHTML = "";
          if (sumEl) sumEl.textContent = "Party ledger idle — note se search karo (Day / Custom / Overall).";
        });
      }
      var btnPartyExportCsv = document.getElementById("btnPartyExportCsv");
      if (btnPartyExportCsv) {
        btnPartyExportCsv.addEventListener("click", function() {
          if (!lastPartyEntries.length) { setStatus("Export ke liye pehle party ledger search karo", true); return; }
          var lines = ["Date,Time,Item,Type,Qty,Wt_kg,Note"];
          lastPartyEntries.forEach(function(e) {
            lines.push('"' + e.date + '","' + e.time + '","' + e.name + '",' + e.type + ',' + e.qty + ',' + e.sub_wt + ',"' + String(e.note || "").replace(/"/g, '""') + '"');
          });
          downloadCSV("party_ledger_" + activeGodown + "_" + (partyScopeSelect ? partyScopeSelect.value : "overall") + ".csv", lines);
        });
      }

      var reconDraftLines = [];
      var reconRecords = [];

      function initReconDraftFromDaily() {
        reconDraftLines = (Array.isArray(dailyRows) ? dailyRows : []).map(function(r) {
          var webClosing = calcAdjusted(r);
          return {
            name: r.name,
            unit: r.unit || "pcs",
            web_closing: webClosing,
            physical_qty: webClosing,
            resolution: "misc_adjust",
            reason: "count_fix"
          };
        });
      }

      function renderReconTable() {
        var tbody = document.getElementById("reconBody");
        if (!tbody) return;
        if (!reconDraftLines.length) initReconDraftFromDaily();
        if (!reconDraftLines.length) {
          tbody.innerHTML = '<tr><td colspan="7" style="text-align:center;color:#6b7280;">Tally ke liye items nahi mile.</td></tr>';
          return;
        }
        tbody.innerHTML = reconDraftLines.map(function(ln, idx) {
          var diff = Number((Number(ln.physical_qty || 0) - Number(ln.web_closing || 0)).toFixed(3));
          var diffSign = diff > 0 ? "+" : "";
          return '<tr data-r-idx="' + idx + '">' +
            '<td>' + escHtml(ln.name) + '</td>' +
            '<td class="num">' + Number(ln.web_closing || 0).toFixed(2) + '</td>' +
            '<td><input class="num r-phy" data-i="' + idx + '" type="number" step="0.01" value="' + Number(ln.physical_qty || 0) + '" /></td>' +
            '<td class="num r-diff ' + (diff !== 0 ? "neg" : "") + '">' + diffSign + diff.toFixed(2) + '</td>' +
            '<td><select class="r-res" data-i="' + idx + '">' +
              '<option value="misc_adjust"' + (ln.resolution === "misc_adjust" ? " selected" : "") + '>MISC Adjust</option>' +
              '<option value="flag_only"' + (ln.resolution === "flag_only" ? " selected" : "") + '>Flag Only (Bug)</option>' +
            '</select></td>' +
            '<td><input class="r-reason" data-i="' + idx + '" value="' + escHtml(ln.reason || "") + '" placeholder="damage / count_fix / calc_mismatch" /></td>' +
            '<td>' + escHtml(ln.unit || "pcs") + '</td>' +
          '</tr>';
        }).join("");
      }

      function updateReconDiffCell(idx) {
        var ln = reconDraftLines[idx];
        var tbody = document.getElementById("reconBody");
        if (!ln || !tbody) return;
        var cell = tbody.querySelector('tr[data-r-idx="' + idx + '"] .r-diff');
        if (!cell) return;
        var diff = Number((Number(ln.physical_qty || 0) - Number(ln.web_closing || 0)).toFixed(3));
        var diffSign = diff > 0 ? "+" : "";
        cell.textContent = diffSign + diff.toFixed(2);
        cell.className = "num r-diff" + (diff !== 0 ? " neg" : "");
      }

      function renderReconQueue() {
        var wrap = document.getElementById("reconQueue");
        if (!wrap) return;
        if (!reconRecords.length) {
          wrap.innerHTML = '<div class="hint">Is godown/date ke liye koi reconciliation record nahi hai.</div>';
          return;
        }
        wrap.innerHTML = reconRecords.map(function(rec) {
          var st = String(rec.status || "pending").toLowerCase();
          var lines = Array.isArray(rec.lines) ? rec.lines : [];
          var diffCount = lines.filter(function(l) { return Number(l.variance || 0) !== 0; }).length;
          var actions = "";
          if (role === "admin" && (st === "pending" || st === "draft")) {
            actions =
              '<button type="button" class="r-approve" data-id="' + escHtml(rec.recon_id) + '">Approve</button> ' +
              '<button type="button" class="danger r-reject" data-id="' + escHtml(rec.recon_id) + '">Reject</button>';
          }
          return '<div class="kpi" style="margin-bottom:8px;display:block;">' +
            '<div><strong>' + escHtml(rec.recon_id) + '</strong> | ' + escHtml(rec.date || "") + ' | Status: <strong>' + escHtml(st.toUpperCase()) + '</strong> | Diff items: ' + diffCount + '</div>' +
            '<div style="color:var(--muted);font-size:12px;margin:4px 0;">By: ' + escHtml(rec.created_by || "-") + (rec.reviewed_by ? (' | Reviewed: ' + escHtml(rec.reviewed_by)) : '') + (rec.note ? (' | Note: ' + escHtml(rec.note)) : '') + '</div>' +
            (actions ? ('<div style="margin-top:6px;">' + actions + '</div>') : '') +
          '</div>';
        }).join("");
      }

      function refreshReconsFromServer() {
        var statusFilter = document.getElementById("reconStatusFilter");
        var stVal = statusFilter ? statusFilter.value : "";
        var url = "/api/recons?godown=" + encodeURIComponent(activeGodown) +
          "&date=" + encodeURIComponent(getActiveDate()) +
          (stVal ? ("&status=" + encodeURIComponent(stVal)) : "");
        return fetch(url, { credentials: "same-origin", headers: authHeaders() })
          .then(function(res) { return res.ok ? res.json() : null; })
          .then(function(payload) {
            if (!payload || !Array.isArray(payload.records)) return;
            reconRecords = payload.records;
            renderReconQueue();
          })
          .catch(function() {});
      }

      var reconBodyEl = document.getElementById("reconBody");
      if (reconBodyEl) {
        reconBodyEl.addEventListener("input", function(e) {
          var idx = Number(e.target.getAttribute("data-i"));
          if (isNaN(idx) || !reconDraftLines[idx]) return;
          if (e.target.className.indexOf("r-phy") !== -1) {
            var v = parseFloat(e.target.value);
            reconDraftLines[idx].physical_qty = isNaN(v) ? 0 : v;
            updateReconDiffCell(idx);
          }
        });
        reconBodyEl.addEventListener("change", function(e) {
          var idx = Number(e.target.getAttribute("data-i"));
          if (isNaN(idx) || !reconDraftLines[idx]) return;
          if (e.target.className.indexOf("r-res") !== -1) reconDraftLines[idx].resolution = e.target.value;
          if (e.target.className.indexOf("r-reason") !== -1) reconDraftLines[idx].reason = e.target.value;
        });
      }

      var btnReconSavePending = document.getElementById("btnReconSavePending");
      if (btnReconSavePending) {
        btnReconSavePending.addEventListener("click", function() {
          if (!reconDraftLines.length) initReconDraftFromDaily();
          var noteEl = document.getElementById("reconNote");
          var noteVal = noteEl ? String(noteEl.value || "").trim() : "";
          fetch("/api/recons", {
            method: "POST",
            credentials: "same-origin",
            headers: authHeaders(),
            body: JSON.stringify({
              godown: activeGodown,
              date: getActiveDate(),
              status: "pending",
              note: noteVal,
              lines: reconDraftLines
            })
          })
          .then(function(res) { return res.json().then(function(d) { return { ok: res.ok, status: res.status, data: d }; }); })
          .then(function(out) {
            if (!out.ok) {
              setStatus("Recon save failed (" + out.status + "): " + (out.data && out.data.detail ? out.data.detail : "error"), true);
              return;
            }
            setStatus("Pending reconciliation saved (" + (out.data.recon ? out.data.recon.recon_id : "") + ")", false);
            refreshReconsFromServer();
          })
          .catch(function() { setStatus("Recon save network error", true); });
        });
      }

      var reconQueueEl = document.getElementById("reconQueue");
      if (reconQueueEl) {
        reconQueueEl.addEventListener("click", function(e) {
          var recId = e.target.getAttribute("data-id");
          if (!recId) return;
          var isApprove = e.target.className.indexOf("r-approve") !== -1;
          var isReject = e.target.className.indexOf("r-reject") !== -1;
          if (!isApprove && !isReject) return;
          if (role !== "admin") { setStatus("403: Sirf Admin approve/reject kar sakta hai", true); return; }

          var endpoint = "/api/recons/" + encodeURIComponent(recId) + (isApprove ? "/approve" : "/reject");
          var bodyPayload = isApprove ? { force_unlock: false, review_note: "" } : { review_note: "" };

          fetch(endpoint, {
            method: "POST",
            credentials: "same-origin",
            headers: authHeaders(),
            body: JSON.stringify(bodyPayload)
          })
          .then(function(res) {
            return res.json().then(function(d) {
              if (res.status === 423 && isApprove && window.confirm("Day locked hai. Force unlock karke approve karna hai?")) {
                return fetch(endpoint, {
                  method: "POST",
                  credentials: "same-origin",
                  headers: authHeaders(),
                  body: JSON.stringify({ force_unlock: true, review_note: "force_unlock_approve" })
                }).then(function(r2) { return r2.json().then(function(d2) { return { ok: r2.ok, status: r2.status, data: d2 }; }); });
              }
              return { ok: res.ok, status: res.status, data: d };
            });
          })
          .then(function(out) {
            if (!out.ok) {
              setStatus("Recon action failed (" + out.status + "): " + (out.data && out.data.detail ? out.data.detail : "error"), true);
              return;
            }
            setStatus("Recon " + recId + " " + (isApprove ? "APPROVED (MISC synced)" : "REJECTED"), false);
            refreshReconsFromServer();
            refreshFromServer(activeGodown, getActiveDate()).then(function() { initReconDraftFromDaily(); renderReconTable(); });
          })
          .catch(function() { setStatus("Recon action network error", true); });
        });
      }

      var reconStatusFilter = document.getElementById("reconStatusFilter");
      if (reconStatusFilter) reconStatusFilter.addEventListener("change", refreshReconsFromServer);

      function renderDaily() {
        var q = itemKey(searchBox ? searchBox.value : "");
        var tbody = document.getElementById("dailyBody");
        if (!Array.isArray(dailyRows)) dailyRows = [];
        if (!dailyRows.length) {
          if (tbody) {
            tbody.innerHTML = '<tr><td colspan="11" style="text-align:center;color:#6b7280;">Item Master khali hai. Admin/Manager "Item Master" tab mein items add kare.</td></tr>';
          }
          renderKPIs();
          renderEntrySelect();
          renderAvailableStock();
          renderLedger();
          renderOverviewDashboard();
          return;
        }
        var html = "";
        dailyRows.forEach(function(r, i) {
          if (q && itemKey(r.name).indexOf(q) === -1) return;
          var mVal = parseMiscNum(r);
          var adj = calcAdjusted(r);
          var minS = getMinStock(r.name, r);
          var cls = stockStatusClass(adj, r.name, r);
          html += '<tr>' +
            '<td>' + (i + 1) + '</td>' +
            '<td>' + escHtml(r.name) + '</td>' +
            '<td>' + escHtml(r.unit || "pcs") + '</td>' +
            '<td><input class="num d-open" data-i="' + i + '" type="number" step="0.01" value="' + r.opening + '" /></td>' +
            '<td><input class="num d-in" data-i="' + i + '" type="number" step="0.01" value="' + r.inward + '" /></td>' +
            '<td><input class="num d-out" data-i="' + i + '" type="number" step="0.01" value="' + r.outward + '" /></td>' +
            '<td><input class="num d-misc" data-i="' + i + '" type="number" step="0.01" value="' + mVal + '" /></td>' +
            '<td><input class="num d-wt" data-i="' + i + '" type="number" step="0.001" value="' + (r.sub_wt || 0) + '" /></td>' +
            '<td><input class="d-note" data-i="' + i + '" value="' + escHtml(r.note || "") + '" /></td>' +
            '<td class="num closing ' + cls + '" title="Base: ' + calcClosing(r) + ' | Misc: ' + mVal + ' | Min: ' + minS + '">' + adj + '</td>' +
            '<td><button type="button" class="danger d-del mgr-admin-only" data-i="' + i + '">X</button></td>' +
          '</tr>';
        });
        if (tbody) {
          tbody.innerHTML = html || '<tr><td colspan="11" style="text-align:center;color:#6b7280;">Search se match nahi hua.</td></tr>';
        }
        renderKPIs();
        renderEntrySelect();
        renderAvailableStock();
        renderLedger();
        renderOverviewDashboard();
      }

      function renderMaster() {
        var tbody = document.getElementById("masterBody");
        if (!tbody) return;
        if (!masterItems.length) {
          tbody.innerHTML = '<tr><td colspan="6" style="text-align:center;color:#6b7280;">Abhi koi item nahi hai. Upar se items add karte jao.</td></tr>';
          return;
        }
        var html = "";
        masterItems.forEach(function(m, i) {
          var ms = (m.min_stock != null && !isNaN(Number(m.min_stock))) ? Number(m.min_stock) : DEFAULT_MIN_STOCK;
          html += '<tr>' +
            '<td>' + (i + 1) + '</td>' +
            '<td><input class="m-name" data-i="' + i + '" value="' + escHtml(m.name) + '" /></td>' +
            '<td><input class="m-unit" data-i="' + i + '" value="' + escHtml(m.unit || "pcs") + '" /></td>' +
            '<td><input class="num m-min" data-i="' + i + '" type="number" step="0.01" min="0" value="' + ms + '" /></td>' +
            '<td><input class="m-note" data-i="' + i + '" value="' + escHtml(m.note || "") + '" /></td>' +
            '<td><button type="button" class="danger m-del mgr-admin-only" data-i="' + i + '">X</button></td>' +
          '</tr>';
        });
        tbody.innerHTML = html;
      }

      function mergeMasterList(incoming, updateNoteIfPresent) {
        var map = {};
        var deduped = [];

        masterItems.forEach(function(m) {
          var name = normItemName(m.name);
          var key = itemKey(name);
          if (!key) return;
          if (map[key] === undefined) {
            map[key] = deduped.length;
            deduped.push(Object.assign({}, m, { name: name, unit: normUnit(m.unit) || "pcs" }));
          }
        });

        var added = 0, updated = 0;
        (incoming || []).forEach(function(item) {
          var name = normItemName(item.name);
          var key = itemKey(name);
          if (!key) return;
          var nextUnit = normUnit(item.unit);
          if (map[key] !== undefined) {
            var ex = deduped[map[key]];
            var changed = false;
            if (nextUnit && ex.unit !== nextUnit) {
              ex.unit = nextUnit;
              changed = true;
            }
            if (item.min_stock != null && !isNaN(Number(item.min_stock)) && Number(ex.min_stock) !== Number(item.min_stock)) {
              ex.min_stock = Math.max(0, Number(item.min_stock));
              changed = true;
            }
            if (updateNoteIfPresent && item.note && ex.note !== item.note) {
              ex.note = item.note;
              changed = true;
            }
            if (changed) updated++;
          } else {
            map[key] = deduped.length;
            deduped.push({
              name: name,
              unit: nextUnit || "pcs",
              min_stock: (item.min_stock != null && !isNaN(Number(item.min_stock))) ? Math.max(0, Number(item.min_stock)) : DEFAULT_MIN_STOCK,
              sub_wt: Number(item.sub_wt || 0),
              note: item.note || ""
            });
            added++;
          }
        });

        masterItems = deduped;
        setS(MASTER_KEY, JSON.stringify(masterItems));

        var dailyMap = {};
        var cleanDaily = [];
        dailyRows.forEach(function(r) {
          var k = itemKey(r.name);
          if (!k) return;
          if (dailyMap[k] === undefined) {
            dailyMap[k] = cleanDaily.length;
            cleanDaily.push(Object.assign({}, r, { name: normItemName(r.name) }));
          }
        });

        masterItems.forEach(function(m) {
          var k = itemKey(m.name);
          if (dailyMap[k] !== undefined) {
            cleanDaily[dailyMap[k]].unit = m.unit || cleanDaily[dailyMap[k]].unit || "pcs";
            cleanDaily[dailyMap[k]].min_stock = m.min_stock != null ? m.min_stock : DEFAULT_MIN_STOCK;
          } else {
            cleanDaily.push({
              name: m.name,
              unit: m.unit || "pcs",
              min_stock: m.min_stock != null ? m.min_stock : DEFAULT_MIN_STOCK,
              opening: 0, inward: 0, outward: 0, sub_wt: Number(m.sub_wt || 0), misc_qty: 0, note: m.note || "", misc: ""
            });
          }
        });

        dailyRows = cleanDaily;
        setS(dayKey(activeGodown, getActiveDate()), JSON.stringify(dailyRows));
        renderMaster();
        renderDaily();
        return { added: added, updated: updated };
      }

      function aggregateRowsList(godownName, rowsList) {
        var map = {};
        (rowsList || []).forEach(function(r) {
          var k = itemKey(r.name);
          if (!k) return;
          var miscVal = parseMiscNum(r);
          if (!map[k]) {
            map[k] = {
              godown: godownName,
              name: r.name,
              unit: r.unit || "pcs",
              opening: Number(r.opening || 0),
              inward: 0,
              outward: 0,
              sub_wt: 0,
              misc_sum: 0,
              closing: 0,
              adjusted: 0,
              days: 0
            };
          }
          map[k].inward = Number((map[k].inward + Number(r.inward || 0)).toFixed(3));
          map[k].outward = Number((map[k].outward + Number(r.outward || 0)).toFixed(3));
          map[k].sub_wt = Number((map[k].sub_wt + Number(r.sub_wt || 0)).toFixed(3));
          map[k].misc_sum = Number((map[k].misc_sum + miscVal).toFixed(3));
          map[k].closing = Number((map[k].opening + map[k].inward - map[k].outward).toFixed(3));
          map[k].adjusted = Number((map[k].closing + map[k].misc_sum).toFixed(3));
          map[k].days += 1;
        });
        return Object.keys(map).map(function(k) { return map[k]; });
      }

      function aggregate(filterFn) {
        var dates = listDates(activeGodown).filter(filterFn);
        var allRows = [];
        dates.forEach(function(d) {
          var dayR = [];
          try { dayR = JSON.parse(getS(dayKey(activeGodown, d))) || []; } catch (e) {}
          dayR.forEach(function(r) { allRows.push(r); });
        });
        return aggregateRowsList(activeGodown, allRows);
      }

      function validatePeriodRange() {
        var fromV = periodFromInput ? String(periodFromInput.value || "").trim() : "";
        var toV = periodToInput ? String(periodToInput.value || "").trim() : "";
        if (!fromV || !toV) {
          return { ok: false, from: fromV, to: toV, error: "Period report ke liye From aur To dono dates chahiye." };
        }
        if (fromV > toV) {
          return { ok: false, from: fromV, to: toV, error: "From date To date se baad nahi ho sakti." };
        }
        return { ok: true, from: fromV, to: toV, error: "" };
      }

      function renderReportRows(tbodyId, data, emptyMsg) {
        var tbody = document.getElementById(tbodyId);
        if (!tbody) return;
        if (!data || !data.length) {
          tbody.innerHTML = '<tr><td colspan="11" style="text-align:center;color:#6b7280;">' + escHtml(emptyMsg) + '</td></tr>';
          return;
        }
        tbody.innerHTML = data.map(function(r) {
          var miscSign = r.misc_sum > 0 ? "+" : "";
          return '<tr><td>' + escHtml(r.godown) + '</td><td>' + escHtml(r.name) + '</td><td>' + escHtml(r.unit) + '</td>' +
            '<td class="num">' + Number(r.opening || 0).toFixed(2) + '</td><td class="num">' + Number(r.inward || 0).toFixed(2) + '</td>' +
            '<td class="num">' + Number(r.outward || 0).toFixed(2) + '</td><td class="num">' + Number(r.sub_wt || 0).toFixed(3) + '</td>' +
            '<td class="num">' + miscSign + Number(r.misc_sum || 0).toFixed(2) + '</td>' +
            '<td class="num closing ' + (Number(r.closing || 0) < 0 ? "neg" : "") + '">' + Number(r.closing || 0).toFixed(2) + '</td>' +
            '<td class="num closing ' + (Number(r.adjusted || 0) < 0 ? "neg" : "") + '">' + Number(r.adjusted || 0).toFixed(2) + '</td>' +
            '<td class="num">' + Number(r.days || 0) + '</td></tr>';
        }).join("");
      }

      function renderReport(mode) {
        if (mode === "period") {
          renderPeriodReport();
          return;
        }
        var isM = mode === "monthly";
        var target = isM ? (monthPicker ? monthPicker.value : "") : String(yearPicker ? yearPicker.value : "");
        var data = aggregate(function(d) { return isM ? d.indexOf(target) === 0 : d.indexOf(target + "-") === 0; });
        renderReportRows(isM ? "monthlyBody" : "yearlyBody", data, "No saved data for " + target);
      }

      function renderPeriodReport() {
        var v = validatePeriodRange();
        if (!v.ok) {
          setStatus("400: " + v.error, true);
          renderReportRows("periodBody", [], v.error);
          return;
        }
        var localData = aggregate(function(d) { return d >= v.from && d <= v.to; });
        renderReportRows("periodBody", localData, "No saved data for " + v.from + " to " + v.to);

        var url = "/api/reports?mode=period&from=" + encodeURIComponent(v.from) + "&to=" + encodeURIComponent(v.to) + "&godown=" + encodeURIComponent(activeGodown);
        fetch(url, { credentials: "same-origin", headers: authHeaders() })
          .then(function(res) {
            return res.text().then(function(txt) {
              var payload = {};
              try { payload = txt ? JSON.parse(txt) : {}; } catch (e) {}
              if (res.status === 403) { setStatus("403: Reports sirf Admin / Manager ke liye hain", true); return null; }
              if (res.status === 400) { setStatus("400: " + (payload.detail || "Invalid date range"), true); return null; }
              if (!res.ok) return null;
              return payload;
            });
          })
          .then(function(payload) {
            if (!payload || !Array.isArray(payload.records)) return;
            var sorted = payload.records.slice().sort(function(a, b) { return String(a.date || "").localeCompare(String(b.date || "")); });
            var flatRows = [];
            sorted.forEach(function(doc) {
              var dStr = String(doc.date || "");
              var rows = Array.isArray(doc.rows) ? doc.rows : [];
              if (dStr) setS(dayKey(activeGodown, dStr), JSON.stringify(rows));
              rows.forEach(function(r) { flatRows.push(r); });
            });
            var cloudAgg = aggregateRowsList(activeGodown, flatRows);
            renderReportRows("periodBody", cloudAgg, "No saved data for " + v.from + " to " + v.to);
          })
          .catch(function() {});
      }

      function escHtml(v) {
        return String(v == null ? "" : v)
          .replace(/&/g, "&amp;")
          .replace(/</g, "&lt;")
          .replace(/>/g, "&gt;")
          .replace(/"/g, "&quot;");
      }

      function downloadCSV(filename, lines) {
        var blob = new Blob([lines.join("\\n")], { type: "text/csv;charset=utf-8;" });
        var a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
      }

      function downloadExcel(filename, title, headers, rows) {
        var th = headers.map(function(h) { return "<th>" + escHtml(h) + "</th>"; }).join("");
        var trs = rows.map(function(r) {
          return "<tr>" + r.map(function(c) { return "<td>" + escHtml(c) + "</td>"; }).join("") + "</tr>";
        }).join("");
        var html =
          '<html><head><meta charset="UTF-8"></head><body>' +
          '<h3>' + escHtml(title) + '</h3>' +
          '<table border="1"><thead><tr>' + th + '</tr></thead><tbody>' + trs + '</tbody></table>' +
          '</body></html>';
        var blob = new Blob(["\\uFEFF" + html], { type: "application/vnd.ms-excel;charset=utf-8;" });
        var a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
      }

      function openPrintPreview(title, meta, headers, rows) {
        var modal = document.getElementById("printModal");
        var titleEl = document.getElementById("printTitle");
        var metaEl = document.getElementById("printMeta");
        var bodyEl = document.getElementById("printBody");
        if (!modal || !bodyEl) { window.print(); return; }
        if (titleEl) titleEl.textContent = title;
        if (metaEl) metaEl.textContent = meta;
        var th = headers.map(function(h) { return "<th>" + escHtml(h) + "</th>"; }).join("");
        var trs = rows.map(function(r) {
          return "<tr>" + r.map(function(c) { return "<td>" + escHtml(c) + "</td>"; }).join("") + "</tr>";
        }).join("");
        bodyEl.innerHTML = "<table><thead><tr>" + th + "</tr></thead><tbody>" + trs + "</tbody></table>";
        modal.className = "print-modal open";
        modal.setAttribute("aria-hidden", "false");
      }

      function getDailyExportData() {
        var headers = ["Godown","Sl","Item","Unit","Opening","Inward","Outward","Misc_Qty","SubWt_kg","Note","Adjusted_Closing"];
        var rows = dailyRows.map(function(r, i) {
          return [
            activeGodown, i + 1, r.name, r.unit || "pcs",
            r.opening, r.inward, r.outward, parseMiscNum(r),
            r.sub_wt || 0, r.note || "", calcAdjusted(r)
          ];
        });
        return { headers: headers, rows: rows };
      }

      function getReportExportData(mode) {
        var headers = ["Godown","Item","Unit","Opening","Inward","Outward","SubWt_kg","Misc_Sum","Closing","Adjusted","Days"];
        if (mode === "period") {
          var v = validatePeriodRange();
          if (!v.ok) return { ok: false, error: v.error, target: "", headers: headers, rows: [] };
          var pData = aggregate(function(d) { return d >= v.from && d <= v.to; });
          var pRows = pData.map(function(r) {
            return [r.godown, r.name, r.unit, r.opening, r.inward, r.outward, r.sub_wt, r.misc_sum, r.closing, r.adjusted, r.days];
          });
          return { ok: true, target: v.from + "_to_" + v.to, label: v.from + " to " + v.to, headers: headers, rows: pRows };
        }
        var isM = mode === "monthly";
        var target = isM ? (monthPicker ? monthPicker.value : "") : String(yearPicker ? yearPicker.value : "");
        var data = aggregate(function(d) { return isM ? d.indexOf(target) === 0 : d.indexOf(target + "-") === 0; });
        var rows = data.map(function(r) {
          return [r.godown, r.name, r.unit, r.opening, r.inward, r.outward, r.sub_wt, r.misc_sum, r.closing, r.adjusted, r.days];
        });
        return { ok: true, target: target, label: target, headers: headers, rows: rows };
      }

      function syncMasterToServer(targetGodown) {
        if (role === "operator") return Promise.resolve({ ok: false, status: 403 });
        return fetch("/api/master", {
          method: "POST",
          credentials: "same-origin",
          headers: authHeaders(),
          body: JSON.stringify({
            godown: targetGodown,
            items: masterItems.map(function(m) {
              return {
                name: normItemName(m.name),
                unit: normUnit(m.unit) || "pcs",
                min_stock: (m.min_stock != null && !isNaN(Number(m.min_stock))) ? Math.max(0, Number(m.min_stock)) : DEFAULT_MIN_STOCK,
                sub_wt: Number(m.sub_wt || 0),
                note: String(m.note || "").trim()
              };
            })
          })
        }).then(function(res) {
          return { ok: res.ok, status: res.status };
        }).catch(function() {
          return { ok: false, status: 0 };
        });
      }

      function syncDailyToServer(targetDate, lockedFlag, forceUnlock, miscReason) {
        return fetch("/api/daily/save", {
          method: "POST",
          credentials: "same-origin",
          headers: authHeaders(),
          body: JSON.stringify({
            godown: activeGodown,
            date: targetDate,
            rows: dailyRows,
            ledger: ledgerEntries,
            locked: !!lockedFlag,
            misc: miscReason || "",
            force_unlock: !!forceUnlock
          })
        }).then(function(res) {
          return res.text().then(function(txt) {
            var data = {};
            try { data = txt ? JSON.parse(txt) : {}; } catch (e) {}
            if (res.status === 423) { setStatus("423: Server lock active (" + targetDate + ")", true); return { ok: false, status: 423, data: data }; }
            if (res.status === 403) { setStatus("403: Permission denied by server", true); return { ok: false, status: 403, data: data }; }
            if (res.status === 401) { setStatus("401: Session expired — re-login karo", true); return { ok: false, status: 401, data: data }; }
            if (res.status === 400) { setStatus("400: " + (data.detail || txt || "Invalid payload"), true); return { ok: false, status: 400, data: data }; }
            if (!res.ok) { setStatus("Save failed (" + res.status + "): " + (data.detail || txt || "Server error"), true); return { ok: false, status: res.status, data: data }; }
            return { ok: true, status: res.status, data: data };
          });
        }).catch(function(err) {
          setStatus("Network error: local save hua, server unreachable (" + (err && err.message ? err.message : "") + ")", true);
          return { ok: false, status: 0, data: {} };
        });
      }

      function refreshGodownsFromServer() {
        return fetch("/api/godowns", { credentials: "same-origin", headers: authHeaders() })
          .then(function(res) { return res.ok ? res.json() : null; })
          .then(function(payload) {
            if (!payload || !Array.isArray(payload.godowns) || !payload.godowns.length) return;
            var names = payload.godowns.map(function(g) {
              return typeof g === "string" ? g : (g && g.name ? g.name : "");
            }).filter(Boolean);
            if (!names.length) return;
            if (role !== "admin" && lockedGodown) {
              var matched = names.filter(function(n) { return n.toLowerCase() === lockedGodown.toLowerCase(); });
              godowns = matched.length ? matched : [lockedGodown];
            } else {
              godowns = names;
            }
            setS(GODOWNS_KEY, JSON.stringify(godowns));
            renderGodownOptions();
          })
          .catch(function() {});
      }

      function refreshMasterFromServer(targetGodown) {
        var q = "/api/master?godown=" + encodeURIComponent(targetGodown);
        return fetch(q, { credentials: "same-origin", headers: authHeaders() })
          .then(function(res) {
            if (!res.ok) {
              setStatus("Master fetch failed (" + res.status + ")", true);
              return null;
            }
            return res.json();
          })
          .then(function(payload) {
            if (!payload || !Array.isArray(payload.items)) return;
            if (!payload.items.length) {
              if (!masterItems.length && dailyRows.length) {
                seedMasterFromRows(dailyRows);
              }
              renderMaster();
              renderKPIs();
              renderEntrySelect();
              renderOverviewDashboard();
              return;
            }
            var prevMap = {};
            masterItems.forEach(function(m) { prevMap[itemKey(m.name)] = m; });
            var seen = {};
            masterItems = [];
            payload.items.forEach(function(item) {
              var name = normItemName(item.name);
              var k = itemKey(name);
              if (!k || seen[k]) return;
              seen[k] = true;
              var prev = prevMap[k] || {};
              masterItems.push({
                name: name,
                unit: normUnit(item.unit) || prev.unit || "pcs",
                min_stock: (item.min_stock != null && !isNaN(Number(item.min_stock))) ? Number(item.min_stock) : (prev.min_stock != null ? prev.min_stock : DEFAULT_MIN_STOCK),
                sub_wt: item.sub_wt != null ? Number(item.sub_wt) : (prev.sub_wt || 0),
                note: item.note || prev.note || ""
              });
            });
            setS(MASTER_KEY, JSON.stringify(masterItems));
            renderMaster();
            renderKPIs();
            renderEntrySelect();
            renderOverviewDashboard();
          })
          .catch(function() {});
      }

      function refreshFromServer(targetGodown, targetDate) {
        var q = "/api/daily?godown=" + encodeURIComponent(targetGodown) + "&date=" + encodeURIComponent(targetDate);
        return fetch(q, { credentials: "same-origin", headers: authHeaders() })
          .then(function(res) { return res.ok ? res.json() : null; })
          .then(function(doc) {
            if (!doc || typeof doc !== "object") return null;
            if (doc.stock_insights && typeof doc.stock_insights === "object") {
              stockInsightsMap = doc.stock_insights;
            }
            if (typeof doc.locked === "boolean") {
              setS(lockKey(targetGodown, targetDate), doc.locked ? "1" : "0");
            }
            if (Array.isArray(doc.ledger)) {
              ledgerEntries = doc.ledger;
              saveLedger(targetGodown, targetDate, ledgerEntries);
            }
            if (Array.isArray(doc.rows) && doc.rows.length) {
              dailyRows = doc.rows.map(function(r) {
                return Object.assign({ misc_qty: parseMiscNum(r), misc: r.misc || "" }, r);
              });
              seedMasterFromRows(dailyRows);
              setS(dayKey(targetGodown, targetDate), JSON.stringify(dailyRows));
              renderDaily();
              return doc;
            }
            var prev = prevDay(targetGodown, targetDate);
            if (prev && Array.isArray(prev.rows) && prev.rows.length) {
              seedMasterFromRows(prev.rows);
              dailyRows = buildCumulativeRows(prev.rows, masterItems);
              recomputeDailyFromLedger();
              setS(dayKey(targetGodown, targetDate), JSON.stringify(dailyRows));
              renderDaily();
              return doc;
            }
            return fetchLatestPrevDayFromServer(targetGodown, targetDate).then(function(srvPrev) {
              if (srvPrev && Array.isArray(srvPrev.rows) && srvPrev.rows.length) {
                seedMasterFromRows(srvPrev.rows);
                dailyRows = buildCumulativeRows(srvPrev.rows, masterItems);
                recomputeDailyFromLedger();
                setS(dayKey(targetGodown, targetDate), JSON.stringify(dailyRows));
              } else {
                dailyRows = buildFromMaster([]);
              }
              renderDaily();
              return doc;
            });
          })
          .catch(function() { return null; });
      }

      var masterUnitSel = document.getElementById("masterUnit");
      var masterUnitCustom = document.getElementById("masterUnitCustom");
      if (masterUnitSel && masterUnitCustom) {
        masterUnitSel.addEventListener("change", function() {
          if (masterUnitSel.value === "__custom__") {
            masterUnitCustom.style.display = "inline-block";
            masterUnitCustom.focus();
          } else {
            masterUnitCustom.style.display = "none";
            masterUnitCustom.value = "";
          }
        });
      }

      document.querySelectorAll(".tab").forEach(function(btn) {
        btn.addEventListener("click", function() {
          activateTab(btn.getAttribute("data-tab"));
        });
      });

      var btnDashGoDaily = document.getElementById("btnDashGoDaily");
      if (btnDashGoDaily) {
        btnDashGoDaily.addEventListener("click", function() { activateTab("daily"); });
      }

      function appendLedgerEntry(name, type, qty, wt, note, statusElId) {
        var curDate = getActiveDate();
        if (isDayLocked(activeGodown, curDate) && role !== "admin") {
          setStatus("423: Day locked hai (" + curDate + ")", true);
          return false;
        }
        var cleanName = normItemName(name || "");
        var cleanType = type || "OUT";
        var numQty = parseFloat(qty || "0");
        var numWt = parseFloat(wt || "0");
        var cleanNote = String(note || "").trim();
        if (!cleanName || isNaN(numQty) || numQty === 0) {
          setStatus("Item aur non-zero Qty daalo", true);
          return false;
        }
        if (!dailyRows.some(function(r) { return itemKey(r.name) === itemKey(cleanName); })) {
          var mMatch = masterItems.find(function(m) { return itemKey(m.name) === itemKey(cleanName); });
          dailyRows.push({
            name: cleanName,
            unit: (mMatch && mMatch.unit) || "pcs",
            min_stock: (mMatch && mMatch.min_stock != null) ? Number(mMatch.min_stock) : DEFAULT_MIN_STOCK,
            opening: 0, inward: 0, outward: 0, sub_wt: 0, misc_qty: 0, note: "", misc: ""
          });
        }
        var nowTime = new Date().toTimeString().slice(0, 5);
        ledgerEntries.push({
          id: Date.now() + "_" + Math.random().toString(36).slice(2, 6),
          date: curDate,
          time: nowTime,
          name: cleanName,
          type: cleanType,
          qty: numQty,
          sub_wt: isNaN(numWt) ? 0 : numWt,
          note: cleanNote
        });
        saveLedger(activeGodown, curDate, ledgerEntries);
        recomputeDailyFromLedger();
        setS(dayKey(activeGodown, curDate), JSON.stringify(dailyRows));
        renderDaily();
        var msg = "Entry added: " + cleanType + " " + cleanName;
        setStatus(msg, false);
        if (statusElId) {
          var stEl = document.getElementById(statusElId);
          if (stEl) stEl.textContent = msg;
        }
        return true;
      }

      var btnDashQuickAdd = document.getElementById("btnDashQuickAdd");
      if (btnDashQuickAdd) {
        btnDashQuickAdd.addEventListener("click", function() {
          var qItem = document.getElementById("dashQuickItem");
          var qType = document.getElementById("dashQuickType");
          var qQty = document.getElementById("dashQuickQty");
          var qWt = document.getElementById("dashQuickWt");
          var qNote = document.getElementById("dashQuickNote");
          var ok = appendLedgerEntry(
            qItem ? qItem.value : "",
            qType ? qType.value : "OUT",
            qQty ? qQty.value : "",
            qWt ? qWt.value : "",
            qNote ? qNote.value : "",
            "dashQuickStatus"
          );
          if (ok) {
            if (qQty) qQty.value = "";
            if (qWt) qWt.value = "";
            if (qNote) qNote.value = "";
          }
        });
      }

      document.querySelectorAll(".ledger-filter").forEach(function(btn) {
        btn.addEventListener("click", function() {
          ledgerFilter = btn.getAttribute("data-filter") || "ALL";
          document.querySelectorAll(".ledger-filter").forEach(function(b) {
            b.className = "secondary ledger-filter" + (b === btn ? " active" : "");
          });
          renderLedger();
        });
      });

      ["availStockList", "dashTopStockList", "dashLowStockList"].forEach(function(listId) {
        var el = document.getElementById(listId);
        if (!el) return;
        el.addEventListener("click", function(e) {
          var card = e.target.closest ? e.target.closest(".avail-item") : null;
          if (!card) return;
          var name = card.getAttribute("data-name") || "";
          ["entryItem", "dashQuickItem"].forEach(function(id) {
            var sel = document.getElementById(id);
            if (sel && name) sel.value = name;
          });
        });
      });

      var btnAddEntry = document.getElementById("btnAddEntry");
      if (btnAddEntry) {
        btnAddEntry.addEventListener("click", function() {
          var itemEl = document.getElementById("entryItem");
          var typeEl = document.getElementById("entryType");
          var qtyEl = document.getElementById("entryQty");
          var wtEl = document.getElementById("entryWt");
          var noteEl = document.getElementById("entryNote");
          var ok = appendLedgerEntry(
            itemEl ? itemEl.value : "",
            typeEl ? typeEl.value : "OUT",
            qtyEl ? qtyEl.value : "",
            wtEl ? wtEl.value : "",
            noteEl ? noteEl.value : "",
            ""
          );
          if (ok) {
            if (qtyEl) qtyEl.value = "";
            if (wtEl) wtEl.value = "";
            if (noteEl) noteEl.value = "";
          }
        });
      }

      var ledgerBodyEl = document.getElementById("ledgerBody");
      if (ledgerBodyEl) {
        ledgerBodyEl.addEventListener("click", function(e) {
          if (e.target.className.indexOf("l-del") === -1) return;
          var idx = Number(e.target.getAttribute("data-i"));
          if (isNaN(idx) || !ledgerEntries[idx]) return;
          var curDate = getActiveDate();
          ledgerEntries.splice(idx, 1);
          saveLedger(activeGodown, curDate, ledgerEntries);
          recomputeDailyFromLedger();
          setS(dayKey(activeGodown, curDate), JSON.stringify(dailyRows));
          renderDaily();
          setStatus("Entry removed", false);
        });
      }

      var btnAddMaster = document.getElementById("btnAddMaster");
      if (btnAddMaster) {
        btnAddMaster.addEventListener("click", function() {
          if (role === "operator") { setStatus("403: Operator Item Master add nahi kar sakta", true); return; }
          var nameEl = document.getElementById("masterName");
          var name = normItemName(nameEl ? nameEl.value : "");
          if (!name) { setStatus("Item naam daalo", true); return; }
          var unitVal = masterUnitSel ? masterUnitSel.value : "pcs";
          var unit = normUnit(unitVal === "__custom__" ? (masterUnitCustom ? masterUnitCustom.value : "") : unitVal);
          if (!unit) { setStatus("Custom unit daalo", true); return; }
          var minEl = document.getElementById("masterMinStock");
          var minRaw = minEl ? minEl.value : "";
          var minStock = (minRaw !== "" && !isNaN(Number(minRaw))) ? Math.max(0, Number(minRaw)) : DEFAULT_MIN_STOCK;
          var noteEl = document.getElementById("masterNote");
          var note = noteEl ? String(noteEl.value || "").trim() : "";

          var stats = mergeMasterList([{ name: name, unit: unit, min_stock: minStock, sub_wt: 0, note: note }], true);
          if (nameEl) nameEl.value = "";
          if (noteEl) noteEl.value = "";
          if (minEl) minEl.value = "";
          if (masterUnitCustom) { masterUnitCustom.value = ""; masterUnitCustom.style.display = "none"; }
          if (masterUnitSel) masterUnitSel.value = "pcs";

          syncMasterToServer(activeGodown);
          if (stats.added > 0) {
            setStatus("Added to Master: " + name + " (" + unit + ", Min: " + minStock + ")", false);
          } else {
            setStatus("Duplicate skipped / updated existing: " + name + " (" + unit + ")", false);
          }
        });
      }

      var btnImportMasterExcel = document.getElementById("btnImportMasterExcel");
      var masterExcelFile = document.getElementById("masterExcelFile");
      if (btnImportMasterExcel && masterExcelFile) {
        btnImportMasterExcel.addEventListener("click", function() {
          if (role === "operator") { setStatus("403: Operator Master import nahi kar sakta", true); return; }
          var file = masterExcelFile.files && masterExcelFile.files[0];
          if (!file) { setStatus("Pehle Excel (.xlsx/.xls/.csv) file select karo", true); return; }

          var reader = new FileReader();
          reader.onload = function(ev) {
            var data = ev && ev.target ? ev.target.result : null;
            var parsed = [];
            try {
              if (window.XLSX) {
                var wb = window.XLSX.read(data, { type: "array" });
                var firstSheet = wb.SheetNames && wb.SheetNames[0];
                if (firstSheet) {
                  var sheetRows = window.XLSX.utils.sheet_to_json(wb.Sheets[firstSheet], { header: 1, defval: "" });
                  parsed = rowsToMasterPairs(sheetRows);
                }
              } else {
                var text = new TextDecoder("utf-8").decode(new Uint8Array(data));
                var csvRows = text.replace(/\\r\\n/g, "\\n").split("\\n").map(function(l) { return l.split(","); });
                parsed = rowsToMasterPairs(csvRows);
              }
            } catch (err) {
              setStatus("Excel parse error: " + (err && err.message ? err.message : "invalid file"), true);
              return;
            }

            if (!parsed.length) {
              setStatus("Excel mein valid Item + Unit rows nahi mile", true);
              return;
            }

            var stats = mergeMasterList(parsed, false);
            syncMasterToServer(activeGodown).then(function(res) {
              var cloudTag = (res && res.ok) ? " + Cloud synced" : " (local saved, cloud sync check karo)";
              setStatus("Excel imported: +" + stats.added + " new, " + stats.updated + " updated" + cloudTag, false);
            });
            masterExcelFile.value = "";
          };
          reader.readAsArrayBuffer(file);
        });
      }

      var masterBodyEl = document.getElementById("masterBody");
      if (masterBodyEl) {
        masterBodyEl.addEventListener("change", function(e) {
          if (role === "operator") return;
          var i = Number(e.target.getAttribute("data-i"));
          if (isNaN(i) || !masterItems[i]) return;
          if (e.target.className.indexOf("m-name") !== -1) masterItems[i].name = normItemName(e.target.value);
          if (e.target.className.indexOf("m-unit") !== -1) masterItems[i].unit = normUnit(e.target.value) || "pcs";
          if (e.target.className.indexOf("m-min") !== -1) {
            var mv = Number(e.target.value);
            masterItems[i].min_stock = (!isNaN(mv) && mv >= 0) ? mv : DEFAULT_MIN_STOCK;
          }
          if (e.target.className.indexOf("m-note") !== -1) masterItems[i].note = e.target.value;
          setS(MASTER_KEY, JSON.stringify(masterItems));
          renderDaily();
          syncMasterToServer(activeGodown);
        });

        masterBodyEl.addEventListener("click", function(e) {
          if (role === "operator" || e.target.className.indexOf("m-del") === -1) return;
          var i = Number(e.target.getAttribute("data-i"));
          masterItems.splice(i, 1);
          setS(MASTER_KEY, JSON.stringify(masterItems));
          renderMaster();
          renderKPIs();
          renderOverviewDashboard();
          syncMasterToServer(activeGodown);
        });
      }

      var dailyBodyEl = document.getElementById("dailyBody");
      if (dailyBodyEl) {
        dailyBodyEl.addEventListener("change", function(e) {
          var i = Number(e.target.getAttribute("data-i"));
          if (isNaN(i) || !dailyRows[i]) return;
          if (e.target.className.indexOf("d-open") !== -1) dailyRows[i].opening = parseFloat(e.target.value || 0);
          if (e.target.className.indexOf("d-in") !== -1) dailyRows[i].inward = parseFloat(e.target.value || 0);
          if (e.target.className.indexOf("d-out") !== -1) dailyRows[i].outward = parseFloat(e.target.value || 0);
          if (e.target.className.indexOf("d-misc") !== -1) {
            var mv = parseFloat(e.target.value || 0);
            dailyRows[i].misc_qty = isNaN(mv) ? 0 : mv;
          }
          if (e.target.className.indexOf("d-wt") !== -1) dailyRows[i].sub_wt = parseFloat(e.target.value || 0);
          if (e.target.className.indexOf("d-note") !== -1) dailyRows[i].note = e.target.value;
          setS(dayKey(activeGodown, getActiveDate()), JSON.stringify(dailyRows));
          renderDaily();
        });

        dailyBodyEl.addEventListener("click", function(e) {
          if (role === "operator" || e.target.className.indexOf("d-del") === -1) return;
          var i = Number(e.target.getAttribute("data-i"));
          dailyRows.splice(i, 1);
          setS(dayKey(activeGodown, getActiveDate()), JSON.stringify(dailyRows));
          renderDaily();
        });
      }

      var btnSyncMaster = document.getElementById("btnSyncMaster");
      if (btnSyncMaster) {
        btnSyncMaster.addEventListener("click", function() {
          refreshMasterFromServer(activeGodown).then(function() {
            var map = {};
            dailyRows.forEach(function(r) { map[itemKey(r.name)] = r; });
            dailyRows = masterItems.map(function(m) {
              var ms = (m.min_stock != null && !isNaN(Number(m.min_stock))) ? Number(m.min_stock) : DEFAULT_MIN_STOCK;
              var ex = map[itemKey(m.name)];
              if (ex) return Object.assign({}, ex, { min_stock: ms });
              return { name: m.name, unit: m.unit || "pcs", min_stock: ms, opening: 0, inward: 0, outward: 0, sub_wt: 0, misc_qty: 0, note: m.note || "", misc: "" };
            });
            recomputeDailyFromLedger();
            setS(dayKey(activeGodown, getActiveDate()), JSON.stringify(dailyRows));
            renderDaily();
            setStatus("Synced from Item Master (Cloud)", false);
          });
        });
      }

      var btnCarry = document.getElementById("btnCarry");
      if (btnCarry) {
        btnCarry.addEventListener("click", function() {
          var targetDate = getActiveDate();
          var prev = prevDay(activeGodown, targetDate);
          if (prev && prev.rows && prev.rows.length) {
            applyCarryFromRows(prev.rows, prev.date);
            return;
          }
          fetchLatestPrevDayFromServer(activeGodown, targetDate).then(function(srvPrev) {
            if (!srvPrev || !srvPrev.rows || !srvPrev.rows.length) {
              setStatus("Pichle saved din ka data nahi mila", true);
              return;
            }
            applyCarryFromRows(srvPrev.rows, srvPrev.date);
          });
        });
      }

      var btnSaveDate = document.getElementById("btnSaveDate");
      if (btnSaveDate) {
        btnSaveDate.addEventListener("click", function() {
          var btn = this;
          var targetDate = getActiveDate();
          var locked = isDayLocked(activeGodown, targetDate);
          var forceUnlock = false;
          if (locked) {
            if (role !== "admin") {
              setStatus("423: Day locked hai (" + targetDate + "). Sirf Admin force_unlock kar sakta hai.", true);
              return;
            }
            forceUnlock = window.confirm("Day " + targetDate + " locked hai. Force unlock karke save karna hai?");
            if (!forceUnlock) { setStatus("Save cancelled (day locked)", true); return; }
          }
          var miscMissingNote = dailyRows.some(function(r) {
            return parseMiscNum(r) !== 0 && !String(r.note || "").trim();
          });
          if (role === "operator" && miscMissingNote) {
            setStatus("Misc (+/-) non-zero hone par Note / reason zaroori hai", true);
            return;
          }
          var hasMiscEntry = ledgerEntries.some(function(e) {
            return String(e.type || "").toUpperCase() === "MISC" && Number(e.qty || 0) !== 0;
          });
          var miscReason = "";
          if (role === "operator" && (miscMissingNote || hasMiscEntry)) {
            miscReason = (window.prompt("MISC adjustment ke liye mandatory reason daalo:") || "").trim();
            if (!miscReason) { setStatus("MISC save ke liye reason zaroori hai", true); return; }
            dailyRows.forEach(function(r) { r.misc = miscReason; });
          }
          setS(dayKey(activeGodown, targetDate), JSON.stringify(dailyRows));
          saveLedger(activeGodown, targetDate, ledgerEntries);

          btn.disabled = true;
          btn.textContent = "Saving...";
          setStatus("Saving " + activeGodown + " (" + targetDate + ")...", false);

          var nextLocked = forceUnlock ? false : locked;
          syncDailyToServer(targetDate, nextLocked, forceUnlock, miscReason).then(function(res) {
            if (res && res.ok) {
              if (forceUnlock) setS(lockKey(activeGodown, targetDate), "0");
              renderKPIs();
              var t = new Date().toTimeString().slice(0, 8);
              var tag = (res.data && (res.data.storage || res.data.status)) ? (" [" + (res.data.storage || res.data.status) + "]") : "";
              setStatus("Saved to server: " + activeGodown + " (" + targetDate + ") @ " + t + tag, false);
            }
          }).finally(function() {
            btn.disabled = false;
            btn.textContent = "Save Date";
          });
        });
      }

      var btnLockDay = document.getElementById("btnLockDay");
      if (btnLockDay) {
        btnLockDay.addEventListener("click", function() {
          if (role !== "admin" && role !== "manager") { setStatus("403: Sirf Admin / Manager Day Lock kar sakta hai", true); return; }
          var targetDate = getActiveDate();
          setS(dayKey(activeGodown, targetDate), JSON.stringify(dailyRows));
          syncDailyToServer(targetDate, true, false, "").then(function(res) {
            if (res && res.ok) {
              setS(lockKey(activeGodown, targetDate), "1");
              renderKPIs();
              setStatus("Day LOCKED: " + activeGodown + " (" + targetDate + ")", false);
            }
          });
        });
      }

      var btnForceUnlock = document.getElementById("btnForceUnlock");
      if (btnForceUnlock) {
        btnForceUnlock.addEventListener("click", function() {
          if (role !== "admin") { setStatus("403: Sirf Admin Force Unlock kar sakta hai", true); return; }
          var targetDate = getActiveDate();
          if (!window.confirm("Force unlock " + activeGodown + " (" + targetDate + ")?")) return;
          setS(dayKey(activeGodown, targetDate), JSON.stringify(dailyRows));
          syncDailyToServer(targetDate, false, true, "").then(function(res) {
            if (res && res.ok) {
              setS(lockKey(activeGodown, targetDate), "0");
              renderKPIs();
              setStatus("Force UNLOCKED: " + activeGodown + " (" + targetDate + ")", false);
            }
          });
        });
      }

      var btnExportDaily = document.getElementById("btnExportDaily");
      if (btnExportDaily) {
        btnExportDaily.addEventListener("click", function() {
          var d = getDailyExportData();
          var lines = [d.headers.join(",")];
          d.rows.forEach(function(r) {
            lines.push('"' + r[0] + '",' + r[1] + ',"' + r[2] + '",' + r[3] + ',' + r[4] + ',' + r[5] + ',' + r[6] + ',' + r[7] + ',' + r[8] + ',"' + r[9] + '",' + r[10]);
          });
          downloadCSV("stock_" + activeGodown + "_" + getActiveDate() + ".csv", lines);
        });
      }

      var btnExportExcel = document.getElementById("btnExportExcel");
      if (btnExportExcel) {
        btnExportExcel.addEventListener("click", function() {
          var d = getDailyExportData();
          downloadExcel(
            "stock_" + activeGodown + "_" + getActiveDate() + ".xls",
            "SKJ StockDesk Daily - " + activeGodown + " (" + getActiveDate() + ")",
            d.headers, d.rows
          );
        });
      }

      var btnPrintDaily = document.getElementById("btnPrintDaily");
      if (btnPrintDaily) {
        btnPrintDaily.addEventListener("click", function() {
          var d = getDailyExportData();
          openPrintPreview(
            "Daily Register - " + activeGodown,
            "Date: " + getActiveDate() + " | Role: " + role.toUpperCase(),
            d.headers, d.rows
          );
        });
      }

      function bindReportExports(mode, csvId, xlsId, printId) {
        var csvBtn = document.getElementById(csvId);
        if (csvBtn) {
          csvBtn.addEventListener("click", function() {
            if (role === "operator") { setStatus("403: Export sirf Admin / Manager ke liye hai", true); return; }
            var d = getReportExportData(mode);
            if (!d.ok) { setStatus("400: " + d.error, true); return; }
            var lines = [d.headers.join(",")];
            d.rows.forEach(function(r) { lines.push('"' + r[0] + '","' + r[1] + '",' + r[2] + ',' + r[3] + ',' + r[4] + ',' + r[5] + ',' + r[6] + ',' + r[7] + ',' + r[8] + ',' + r[9] + ',' + r[10]); });
            downloadCSV("stock_" + activeGodown + "_" + mode + "_" + d.target + ".csv", lines);
          });
        }
        var xlsBtn = document.getElementById(xlsId);
        if (xlsBtn) {
          xlsBtn.addEventListener("click", function() {
            if (role === "operator") { setStatus("403: Export sirf Admin / Manager ke liye hai", true); return; }
            var d = getReportExportData(mode);
            if (!d.ok) { setStatus("400: " + d.error, true); return; }
            downloadExcel("stock_" + activeGodown + "_" + mode + "_" + d.target + ".xls", mode.toUpperCase() + " Report - " + activeGodown + " (" + d.label + ")", d.headers, d.rows);
          });
        }
        var printBtn = document.getElementById(printId);
        if (printBtn) {
          printBtn.addEventListener("click", function() {
            if (role === "operator") { setStatus("403: Print sirf Admin / Manager ke liye hai", true); return; }
            var d = getReportExportData(mode);
            if (!d.ok) { setStatus("400: " + d.error, true); return; }
            openPrintPreview(mode.toUpperCase() + " Report - " + activeGodown, "Range: " + d.label, d.headers, d.rows);
          });
        }
      }

      bindReportExports("monthly", "btnExportMonthly", "btnExcelMonthly", "btnPrintMonthly");
      bindReportExports("yearly", "btnExportYearly", "btnExcelYearly", "btnPrintYearly");
      bindReportExports("period", "btnExportPeriod", "btnExcelPeriod", "btnPrintPeriod");

      var btnRunPeriod = document.getElementById("btnRunPeriod");
      if (btnRunPeriod) btnRunPeriod.addEventListener("click", function() { renderReport("period"); });

      var btnPrintNow = document.getElementById("btnPrintNow");
      if (btnPrintNow) btnPrintNow.addEventListener("click", function() { window.print(); });

      var btnClosePrint = document.getElementById("btnClosePrint");
      if (btnClosePrint) {
        btnClosePrint.addEventListener("click", function() {
          var modal = document.getElementById("printModal");
          if (modal) { modal.className = "print-modal"; modal.setAttribute("aria-hidden", "true"); }
        });
      }

      var btnLogout = document.getElementById("btnLogout");
      if (btnLogout) {
        btnLogout.addEventListener("click", function() {
          fetch("/api/logout", { method: "POST", credentials: "same-origin", headers: authHeaders() })
            .catch(function() {})
            .finally(function() {
              delS("stock_token"); delS("stock_role"); delS("stock_godown"); delS("stock_user");
              document.cookie = "stock_token=; path=/; max-age=0; SameSite=Lax";
              document.cookie = "stock_role=; path=/; max-age=0; SameSite=Lax";
              document.cookie = "stock_godown=; path=/; max-age=0; SameSite=Lax";
              document.cookie = "stock_user=; path=/; max-age=0; SameSite=Lax";
              window.location.replace("/login");
            });
        });
      }

      if (godownSelect) {
        godownSelect.addEventListener("change", function() {
          var nextG = godownSelect.value;
          if (role !== "admin" && lockedGodown && nextG !== lockedGodown) {
            godownSelect.value = activeGodown;
            setStatus("403: Assigned godown locked hai (" + lockedGodown + ")", true);
            return;
          }
          activeGodown = nextG;
          setS("stock_godown", activeGodown);
          populateUserGodowns();
          lookupDateValue = "";
          lookupRowsByKey = {};
          var dCur = getActiveDate();
          dailyRows = loadDay(activeGodown, dCur);
          ledgerEntries = loadLedger(activeGodown, dCur);
          renderDaily();
          initReconDraftFromDaily();
          renderReconTable();
          refreshMasterFromServer(activeGodown).then(function() {
            refreshFromServer(activeGodown, dCur).then(function() {
              initReconDraftFromDaily();
              renderReconTable();
              refreshReconsFromServer();
            });
          });
        });
      }

      if (dateInput) {
        dateInput.addEventListener("change", function() {
          lookupDateValue = "";
          lookupRowsByKey = {};
          var dCur = getActiveDate();
          dailyRows = loadDay(activeGodown, dCur);
          ledgerEntries = loadLedger(activeGodown, dCur);
          renderDaily();
          initReconDraftFromDaily();
          renderReconTable();
          refreshFromServer(activeGodown, dCur).then(function() {
            initReconDraftFromDaily();
            renderReconTable();
            refreshReconsFromServer();
          });
        });
      }

      if (monthPicker) monthPicker.addEventListener("change", function() { renderReport("monthly"); });
      if (yearPicker) yearPicker.addEventListener("change", function() { renderReport("yearly"); });
      if (periodFromInput) periodFromInput.addEventListener("change", function() { renderReport("period"); });
      if (periodToInput) periodToInput.addEventListener("change", function() { renderReport("period"); });
      if (searchBox) searchBox.addEventListener("input", renderDaily);

      dashboardReady = true;
      renderMaster();
      renderDaily();
      initReconDraftFromDaily();
      renderReconTable();
      var initDate = getActiveDate();
      refreshGodownsFromServer().then(function() {
        return refreshMasterFromServer(activeGodown);
      }).then(function() {
        return refreshFromServer(activeGodown, initDate);
      }).then(function() {
        initReconDraftFromDaily();
        renderReconTable();
        refreshReconsFromServer();
      });
      setStatus("Ready (" + activeGodown + " | " + initDate + ")", false);
    })();
"""
