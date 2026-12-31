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
      function applyTheme(nextTheme) {
        var t = nextTheme === "dark" ? "dark" : "light";
        document.body.setAttribute("data-theme", t);
        setS(THEME_KEY, t);
        if (btnTheme) btnTheme.textContent = t === "dark" ? "Light Theme" : "Dark Theme";
      }
      applyTheme(getS(THEME_KEY) || "light");
      if (btnTheme) {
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
      var UNITS = ["pcs","kg","bag","roll","box","ltr","pair","mtr","set","sheet"];
      var GODOWNS_KEY = "sk_godowns_v6";
      var MASTER_KEY = "sk_master_v6";
      var PREFIX = "sk_daily_v6_";
      var LEDGER_PREFIX = "sk_ledger_v6_";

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
      var searchBox = document.getElementById("searchBox");

      godownSelect.innerHTML = godowns.map(function(g) { return '<option value="' + g + '">' + g + '</option>'; }).join("");
      godownSelect.value = activeGodown;
      if (role === "operator") godownSelect.disabled = true;

      var today = new Date().toISOString().slice(0, 10);
      dateInput.value = today;
      monthPicker.value = today.slice(0, 7);
      yearPicker.value = today.slice(0, 4);

      function getMinStock(name, rowObj) {
        if (rowObj && rowObj.min_stock != null && rowObj.min_stock !== "" && !isNaN(Number(rowObj.min_stock))) {
          return Math.max(0, Number(rowObj.min_stock));
        }
        var target = String(name || "").trim().toLowerCase();
        for (var i = 0; i < masterItems.length; i++) {
          if (String(masterItems[i].name || "").trim().toLowerCase() === target) {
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
      function buildFromMaster(prevRows) {
        var map = {};
        (prevRows || []).forEach(function(r) { map[String(r.name || "").trim().toLowerCase()] = r; });
        return masterItems.map(function(m) {
          var p = map[String(m.name || "").trim().toLowerCase()];
          var ms = (m.min_stock != null && !isNaN(Number(m.min_stock))) ? Number(m.min_stock) : DEFAULT_MIN_STOCK;
          return { name: m.name, unit: m.unit || "pcs", min_stock: ms, opening: p ? calcAdjusted(p) : 0, inward: 0, outward: 0, sub_wt: 0, misc_qty: 0, note: m.note || "", misc: "" };
        });
      }
      function loadDay(g, target) {
        var raw = getS(dayKey(g, target));
        if (raw) {
          try {
            var rows = JSON.parse(raw) || [];
            return rows.map(function(r) {
              return Object.assign({ misc_qty: parseMiscNum(r), misc: r.misc || "" }, r);
            });
          } catch (e) {}
        }
        var p = prevDay(g, target);
        return buildFromMaster(p ? p.rows : []);
      }
      function loadLedger(g, d) {
        try {
          var arr = JSON.parse(getS(ledgerKey(g, d))) || [];
          return Array.isArray(arr) ? arr : [];
        } catch (e) { return []; }
      }
      function saveLedger(g, d, arr) {
        setS(ledgerKey(g, d), JSON.stringify(arr || []));
      }

      var dailyRows = loadDay(activeGodown, dateInput.value);
      var ledgerEntries = loadLedger(activeGodown, dateInput.value);
      var ledgerFilter = "ALL"; // ALL | IN | OUT | MISC

      function recomputeDailyFromLedger() {
        var byName = {};
        ledgerEntries.forEach(function(e) {
          var k = String(e.name || "").trim().toLowerCase();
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
        dailyRows = dailyRows.map(function(r) {
          var k = String(r.name || "").trim().toLowerCase();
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

      function renderKPIs() {
        var inSum = 0, outSum = 0, wtSum = 0, miscSum = 0, neg = 0, low = 0;
        dailyRows.forEach(function(r) {
          inSum += Number(r.inward || 0);
          outSum += Number(r.outward || 0);
          wtSum += Number(r.sub_wt || 0);
          miscSum += parseMiscNum(r);
          var adj = calcAdjusted(r);
          if (adj <= 0) neg++;
          else if (adj <= getMinStock(r.name, r)) low++;
        });
        var lockTag = isDayLocked(activeGodown, dateInput.value) ? "LOCKED" : "OPEN";
        var miscSign = miscSum > 0 ? "+" : "";
        document.getElementById("kpiRow").innerHTML =
          '<div class="kpi"><small>Godown</small><strong>' + activeGodown + '</strong></div>' +
          '<div class="kpi"><small>Master Items</small><strong>' + masterItems.length + '</strong></div>' +
          '<div class="kpi"><small>Inward</small><strong>' + inSum.toFixed(2) + '</strong></div>' +
          '<div class="kpi"><small>Outward</small><strong>' + outSum.toFixed(2) + '</strong></div>' +
          '<div class="kpi"><small>Misc (+/-)</small><strong>' + miscSign + miscSum.toFixed(2) + '</strong></div>' +
          '<div class="kpi"><small>Low / Out</small><strong style="color:' + (neg ? "#dc2626" : (low ? "#b45309" : "#15803d")) + '">' + low + ' / ' + neg + '</strong></div>' +
          '<div class="kpi"><small>Status</small><strong>' + lockTag + '</strong></div>';
      }

      function renderEntrySelect() {
        var sel = document.getElementById("entryItem");
        if (!sel) return;
        var prevVal = sel.value;
        var names = dailyRows.map(function(r) { return r.name; });
        if (!names.length) {
          sel.innerHTML = '<option value="">-- Item Master mein item add karo --</option>';
          return;
        }
        sel.innerHTML = names.map(function(n) { return '<option value="' + n + '">' + n + '</option>'; }).join("");
        if (prevVal && names.indexOf(prevVal) !== -1) sel.value = prevVal;
      }

      function renderAvailableStock() {
        var q = (searchBox.value || "").toLowerCase();
        var list = document.getElementById("availStockList");
        var cnt = document.getElementById("availCount");
        if (!list) return;
        var filtered = dailyRows.filter(function(r) {
          return !q || String(r.name || "").toLowerCase().indexOf(q) !== -1;
        });
        if (cnt) cnt.textContent = filtered.length + " items";
        if (!filtered.length) {
          list.innerHTML = '<div class="hint">No matching stock</div>';
          return;
        }
        list.innerHTML = filtered.map(function(r) {
          var avail = calcAdjusted(r);
          var minS = getMinStock(r.name, r);
          var cls = stockStatusClass(avail, r.name, r);
          return '<div class="avail-item ' + cls + '" data-name="' + r.name + '" title="Min Stock: ' + minS + '">' +
            '<div><span class="st-dot ' + cls + '"></span><strong>' + r.name + '</strong><br><small style="color:var(--muted);">' + (r.unit || "pcs") + ' | Min: ' + minS + '</small></div>' +
            '<strong class="st-qty ' + cls + '">' + avail.toFixed(2) + '</strong>' +
          '</div>';
        }).join("");
      }

      function renderLedger() {
        var tbody = document.getElementById("ledgerBody");
        var sumEl = document.getElementById("ledgerSummary");
        if (!tbody) return;

        var running = {};
        dailyRows.forEach(function(r) { running[String(r.name).toLowerCase()] = Number(r.opening || 0); });

        var inTotal = 0, outTotal = 0, miscTotal = 0, shown = 0;
        var rowsHtml = [];

        ledgerEntries.forEach(function(e, idx) {
          var k = String(e.name || "").toLowerCase();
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
              '<td>' + (e.time || "-") + '</td>' +
              '<td>' + e.name + '</td>' +
              '<td>' + badge + '</td>' +
              '<td class="num">' + qty.toFixed(2) + '</td>' +
              '<td class="num">' + Number(e.sub_wt || 0).toFixed(3) + '</td>' +
              '<td class="num closing ' + cls + '">' + running[k].toFixed(2) + '</td>' +
              '<td>' + (e.note || "") + '</td>' +
              '<td><button type="button" class="danger l-del" data-i="' + idx + '">X</button></td>' +
            '</tr>'
          );
        });

        if (sumEl) {
          sumEl.textContent = "IN: " + inTotal.toFixed(2) + " | OUT: " + outTotal.toFixed(2) + " | MISC: " + miscTotal.toFixed(2);
        }

        if (!shown) {
          tbody.innerHTML = '<tr><td colspan="8" style="text-align:center;color:#6b7280;">Is filter (' + ledgerFilter + ') mein aaj ki koi entry nahi hai.</td></tr>';
          return;
        }
        tbody.innerHTML = rowsHtml.join("");
      }

      function renderDaily() {
        var q = (searchBox.value || "").toLowerCase();
        var tbody = document.getElementById("dailyBody");
        if (!dailyRows.length) {
          tbody.innerHTML = '<tr><td colspan="11" style="text-align:center;color:#6b7280;">Item Master khali hai. Admin "Item Master" tab mein items add kare.</td></tr>';
          renderKPIs();
          renderEntrySelect();
          renderAvailableStock();
          renderLedger();
          return;
        }
        var html = "";
        dailyRows.forEach(function(r, i) {
          if (q && String(r.name).toLowerCase().indexOf(q) === -1) return;
          var mVal = parseMiscNum(r);
          var adj = calcAdjusted(r);
          var minS = getMinStock(r.name, r);
          var cls = stockStatusClass(adj, r.name, r);
          html += '<tr>' +
            '<td>' + (i + 1) + '</td>' +
            '<td>' + r.name + '</td>' +
            '<td>' + (r.unit || "pcs") + '</td>' +
            '<td><input class="num d-open" data-i="' + i + '" type="number" step="0.01" value="' + r.opening + '" /></td>' +
            '<td><input class="num d-in" data-i="' + i + '" type="number" step="0.01" value="' + r.inward + '" /></td>' +
            '<td><input class="num d-out" data-i="' + i + '" type="number" step="0.01" value="' + r.outward + '" /></td>' +
            '<td><input class="num d-misc" data-i="' + i + '" type="number" step="0.01" value="' + mVal + '" /></td>' +
            '<td><input class="num d-wt" data-i="' + i + '" type="number" step="0.001" value="' + (r.sub_wt || 0) + '" /></td>' +
            '<td><input class="d-note" data-i="' + i + '" value="' + (r.note || "") + '" /></td>' +
            '<td class="num closing ' + cls + '" title="Base: ' + calcClosing(r) + ' | Misc: ' + mVal + ' | Min: ' + minS + '">' + adj + '</td>' +
            '<td><button type="button" class="danger d-del admin-only" data-i="' + i + '">X</button></td>' +
          '</tr>';
        });
        tbody.innerHTML = html || '<tr><td colspan="11" style="text-align:center;color:#6b7280;">Search se match nahi hua.</td></tr>';
        renderKPIs();
        renderEntrySelect();
        renderAvailableStock();
        renderLedger();
      }

      function renderMaster() {
        var tbody = document.getElementById("masterBody");
        if (!masterItems.length) {
          tbody.innerHTML = '<tr><td colspan="6" style="text-align:center;color:#6b7280;">Abhi koi item nahi hai. Upar se items add karte jao.</td></tr>';
          return;
        }
        var html = "";
        masterItems.forEach(function(m, i) {
          var ms = (m.min_stock != null && !isNaN(Number(m.min_stock))) ? Number(m.min_stock) : DEFAULT_MIN_STOCK;
          html += '<tr>' +
            '<td>' + (i + 1) + '</td>' +
            '<td><input class="m-name" data-i="' + i + '" value="' + m.name + '" /></td>' +
            '<td><input class="m-unit" data-i="' + i + '" value="' + (m.unit || "pcs") + '" /></td>' +
            '<td><input class="num m-min" data-i="' + i + '" type="number" step="0.01" min="0" value="' + ms + '" /></td>' +
            '<td><input class="m-note" data-i="' + i + '" value="' + (m.note || "") + '" /></td>' +
            '<td><button type="button" class="danger m-del admin-only" data-i="' + i + '">X</button></td>' +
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
            var closing = calcClosing(r);
            var miscVal = parseMiscNum(r);
            var adj = calcAdjusted(r);
            if (!map[k]) {
              map[k] = {
                godown: activeGodown,
                name: r.name,
                unit: r.unit || "pcs",
                opening: Number(r.opening || 0),
                inward: 0,
                outward: 0,
                sub_wt: 0,
                misc_sum: 0,
                closing: closing,
                adjusted: adj,
                days: 0
              };
            }
            map[k].inward += Number(r.inward || 0);
            map[k].outward += Number(r.outward || 0);
            map[k].sub_wt += Number(r.sub_wt || 0);
            map[k].misc_sum = Number((map[k].misc_sum + miscVal).toFixed(3));
            map[k].closing = closing;
            map[k].adjusted = adj;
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
          tbody.innerHTML = '<tr><td colspan="11" style="text-align:center;color:#6b7280;">No saved data for ' + target + '</td></tr>';
          return;
        }
        tbody.innerHTML = data.map(function(r) {
          var miscSign = r.misc_sum > 0 ? "+" : "";
          return '<tr><td>' + r.godown + '</td><td>' + r.name + '</td><td>' + r.unit + '</td>' +
            '<td class="num">' + r.opening.toFixed(2) + '</td><td class="num">' + r.inward.toFixed(2) + '</td>' +
            '<td class="num">' + r.outward.toFixed(2) + '</td><td class="num">' + r.sub_wt.toFixed(3) + '</td>' +
            '<td class="num">' + miscSign + r.misc_sum.toFixed(2) + '</td>' +
            '<td class="num closing ' + (r.closing < 0 ? "neg" : "") + '">' + r.closing.toFixed(2) + '</td>' +
            '<td class="num closing ' + (r.adjusted < 0 ? "neg" : "") + '">' + r.adjusted.toFixed(2) + '</td>' +
            '<td class="num">' + r.days + '</td></tr>';
        }).join("");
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
        var isM = mode === "monthly";
        var target = isM ? monthPicker.value : String(yearPicker.value);
        var data = aggregate(function(d) { return isM ? d.indexOf(target) === 0 : d.indexOf(target + "-") === 0; });
        var headers = ["Godown","Item","Unit","Opening","Inward","Outward","SubWt_kg","Misc_Sum","Closing","Adjusted","Days"];
        var rows = data.map(function(r) {
          return [r.godown, r.name, r.unit, r.opening, r.inward, r.outward, r.sub_wt, r.misc_sum, r.closing, r.adjusted, r.days];
        });
        return { target: target, headers: headers, rows: rows };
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

      // Custom unit toggle in Item Master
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
          var mode = btn.getAttribute("data-tab");
          if ((mode === "monthly" || mode === "yearly") && role === "operator") {
            setStatus("403: Reports sirf Admin / Manager ke liye hain", true);
            return;
          }
          document.querySelectorAll(".tab").forEach(function(b) { b.className = "secondary tab" + (b === btn ? " active" : ""); });
          document.querySelectorAll(".panel").forEach(function(p) { p.className = "panel" + (p.id === "panel-" + mode ? " active" : ""); });
          if (mode === "monthly") renderReport("monthly");
          if (mode === "yearly") renderReport("yearly");
          setStatus("Ready (" + activeGodown + " | " + mode + ")", false);
        });
      });

      document.querySelectorAll(".ledger-filter").forEach(function(btn) {
        btn.addEventListener("click", function() {
          ledgerFilter = btn.getAttribute("data-filter") || "ALL";
          document.querySelectorAll(".ledger-filter").forEach(function(b) {
            b.className = "secondary ledger-filter" + (b === btn ? " active" : "");
          });
          renderLedger();
        });
      });

      var availListEl = document.getElementById("availStockList");
      if (availListEl) {
        availListEl.addEventListener("click", function(e) {
          var card = e.target.closest ? e.target.closest(".avail-item") : null;
          if (!card) return;
          var sel = document.getElementById("entryItem");
          if (sel) sel.value = card.getAttribute("data-name") || "";
        });
      }

      var btnAddEntry = document.getElementById("btnAddEntry");
      if (btnAddEntry) {
        btnAddEntry.addEventListener("click", function() {
          if (isDayLocked(activeGodown, dateInput.value) && role !== "admin") {
            setStatus("423: Day locked hai (" + dateInput.value + ")", true);
            return;
          }
          var name = (document.getElementById("entryItem").value || "").trim();
          var type = document.getElementById("entryType").value || "OUT";
          var qty = parseFloat(document.getElementById("entryQty").value || "0");
          var wt = parseFloat(document.getElementById("entryWt").value || "0");
          var note = (document.getElementById("entryNote").value || "").trim();
          if (!name || isNaN(qty) || qty === 0) {
            setStatus("Item aur non-zero Qty daalo", true);
            return;
          }
          var nowTime = new Date().toTimeString().slice(0, 5);
          ledgerEntries.push({
            id: Date.now() + "_" + Math.random().toString(36).slice(2, 6),
            time: nowTime,
            name: name,
            type: type,
            qty: qty,
            sub_wt: isNaN(wt) ? 0 : wt,
            note: note
          });
          saveLedger(activeGodown, dateInput.value, ledgerEntries);
          recomputeDailyFromLedger();
          setS(dayKey(activeGodown, dateInput.value), JSON.stringify(dailyRows));
          document.getElementById("entryQty").value = "";
          document.getElementById("entryWt").value = "";
          document.getElementById("entryNote").value = "";
          renderDaily();
          setStatus("Entry added: " + type + " " + name, false);
        });
      }

      var ledgerBodyEl = document.getElementById("ledgerBody");
      if (ledgerBodyEl) {
        ledgerBodyEl.addEventListener("click", function(e) {
          if (e.target.className.indexOf("l-del") === -1) return;
          var idx = Number(e.target.getAttribute("data-i"));
          if (isNaN(idx) || !ledgerEntries[idx]) return;
          ledgerEntries.splice(idx, 1);
          saveLedger(activeGodown, dateInput.value, ledgerEntries);
          recomputeDailyFromLedger();
          setS(dayKey(activeGodown, dateInput.value), JSON.stringify(dailyRows));
          renderDaily();
          setStatus("Entry removed", false);
        });
      }

      document.getElementById("btnAddMaster").addEventListener("click", function() {
        if (role !== "admin") { setStatus("403: Sirf Admin Item Master add kar sakta hai", true); return; }
        var nameEl = document.getElementById("masterName");
        var name = nameEl.value.trim();
        if (!name) { setStatus("Item naam daalo", true); return; }
        var unitVal = document.getElementById("masterUnit").value;
        var unit = unitVal === "__custom__" ? (document.getElementById("masterUnitCustom").value || "").trim() : unitVal;
        if (!unit) { setStatus("Custom unit daalo", true); return; }
        var minRaw = document.getElementById("masterMinStock").value;
        var minStock = (minRaw !== "" && !isNaN(Number(minRaw))) ? Math.max(0, Number(minRaw)) : DEFAULT_MIN_STOCK;
        var note = document.getElementById("masterNote").value.trim();

        masterItems.push({ name: name, unit: unit, min_stock: minStock, note: note });
        setS(MASTER_KEY, JSON.stringify(masterItems));
        nameEl.value = "";
        document.getElementById("masterNote").value = "";
        document.getElementById("masterMinStock").value = "";
        if (masterUnitCustom) { masterUnitCustom.value = ""; masterUnitCustom.style.display = "none"; }
        if (masterUnitSel) masterUnitSel.value = "pcs";

        renderMaster();
        var exists = dailyRows.some(function(r) { return String(r.name).toLowerCase() === name.toLowerCase(); });
        if (!exists) dailyRows.push({ name: name, unit: unit, min_stock: minStock, opening: 0, inward: 0, outward: 0, sub_wt: 0, misc_qty: 0, note: note, misc: "" });
        renderDaily();
        setStatus("Added to Master: " + name + " (" + unit + ", Min: " + minStock + ")", false);
      });

      document.getElementById("masterBody").addEventListener("change", function(e) {
        if (role !== "admin") return;
        var i = Number(e.target.getAttribute("data-i"));
        if (isNaN(i) || !masterItems[i]) return;
        if (e.target.className.indexOf("m-name") !== -1) masterItems[i].name = e.target.value.trim();
        if (e.target.className.indexOf("m-unit") !== -1) masterItems[i].unit = e.target.value.trim() || "pcs";
        if (e.target.className.indexOf("m-min") !== -1) {
          var mv = Number(e.target.value);
          masterItems[i].min_stock = (!isNaN(mv) && mv >= 0) ? mv : DEFAULT_MIN_STOCK;
        }
        if (e.target.className.indexOf("m-note") !== -1) masterItems[i].note = e.target.value;
        setS(MASTER_KEY, JSON.stringify(masterItems));
        renderDaily();
      });

      document.getElementById("masterBody").addEventListener("click", function(e) {
        if (role !== "admin" || e.target.className.indexOf("m-del") === -1) return;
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
        if (e.target.className.indexOf("d-misc") !== -1) {
          var mv = parseFloat(e.target.value || 0);
          dailyRows[i].misc_qty = isNaN(mv) ? 0 : mv;
        }
        if (e.target.className.indexOf("d-wt") !== -1) dailyRows[i].sub_wt = parseFloat(e.target.value || 0);
        if (e.target.className.indexOf("d-note") !== -1) dailyRows[i].note = e.target.value;
        setS(dayKey(activeGodown, dateInput.value), JSON.stringify(dailyRows));
        renderDaily();
      });

      document.getElementById("dailyBody").addEventListener("click", function(e) {
        if (role !== "admin" || e.target.className.indexOf("d-del") === -1) return;
        var i = Number(e.target.getAttribute("data-i"));
        dailyRows.splice(i, 1);
        setS(dayKey(activeGodown, dateInput.value), JSON.stringify(dailyRows));
        renderDaily();
      });

      document.getElementById("btnSyncMaster").addEventListener("click", function() {
        var map = {};
        dailyRows.forEach(function(r) { map[String(r.name).toLowerCase()] = r; });
        dailyRows = masterItems.map(function(m) {
          var ms = (m.min_stock != null && !isNaN(Number(m.min_stock))) ? Number(m.min_stock) : DEFAULT_MIN_STOCK;
          var ex = map[String(m.name).toLowerCase()];
          if (ex) return Object.assign({}, ex, { min_stock: ms });
          return { name: m.name, unit: m.unit || "pcs", min_stock: ms, opening: 0, inward: 0, outward: 0, sub_wt: 0, misc_qty: 0, note: m.note || "", misc: "" };
        });
        recomputeDailyFromLedger();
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
          return p ? Object.assign({}, r, { opening: calcAdjusted(p) }) : r;
        });
        recomputeDailyFromLedger();
        setS(dayKey(activeGodown, dateInput.value), JSON.stringify(dailyRows));
        renderDaily();
        setStatus("Carried closing from " + prev.date, false);
      });

      document.getElementById("btnSaveDate").addEventListener("click", function() {
        var btn = this;
        var targetDate = dateInput.value;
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
        var miscReason = "";
        if (role === "operator") {
          miscReason = (window.prompt("Operator entry ke liye mandatory misc reason daalo:") || "").trim();
          if (!miscReason) { setStatus("Operator save ke liye misc reason zaroori hai", true); return; }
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

      var btnLockDay = document.getElementById("btnLockDay");
      if (btnLockDay) {
        btnLockDay.addEventListener("click", function() {
          if (role !== "admin" && role !== "manager") { setStatus("403: Sirf Admin / Manager Day Lock kar sakta hai", true); return; }
          var targetDate = dateInput.value;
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
          var targetDate = dateInput.value;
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

      document.getElementById("btnExportDaily").addEventListener("click", function() {
        var d = getDailyExportData();
        var lines = [d.headers.join(",")];
        d.rows.forEach(function(r) {
          lines.push('"' + r[0] + '",' + r[1] + ',"' + r[2] + '",' + r[3] + ',' + r[4] + ',' + r[5] + ',' + r[6] + ',' + r[7] + ',' + r[8] + ',"' + r[9] + '",' + r[10]);
        });
        downloadCSV("stock_" + activeGodown + "_" + dateInput.value + ".csv", lines);
      });

      var btnExportExcel = document.getElementById("btnExportExcel");
      if (btnExportExcel) {
        btnExportExcel.addEventListener("click", function() {
          var d = getDailyExportData();
          downloadExcel(
            "stock_" + activeGodown + "_" + dateInput.value + ".xls",
            "SKJ StockDesk Daily - " + activeGodown + " (" + dateInput.value + ")",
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
            "Date: " + dateInput.value + " | Role: " + role.toUpperCase(),
            d.headers, d.rows
          );
        });
      }

      document.getElementById("btnExportMonthly").addEventListener("click", function() {
        if (role === "operator") { setStatus("403: Export sirf Admin / Manager ke liye hai", true); return; }
        var d = getReportExportData("monthly");
        var lines = [d.headers.join(",")];
        d.rows.forEach(function(r) { lines.push('"' + r[0] + '","' + r[1] + '",' + r[2] + ',' + r[3] + ',' + r[4] + ',' + r[5] + ',' + r[6] + ',' + r[7] + ',' + r[8] + ',' + r[9] + ',' + r[10]); });
        downloadCSV("stock_" + activeGodown + "_monthly_" + d.target + ".csv", lines);
      });

      var btnExcelMonthly = document.getElementById("btnExcelMonthly");
      if (btnExcelMonthly) {
        btnExcelMonthly.addEventListener("click", function() {
          if (role === "operator") { setStatus("403: Export sirf Admin / Manager ke liye hai", true); return; }
          var d = getReportExportData("monthly");
          downloadExcel("stock_" + activeGodown + "_monthly_" + d.target + ".xls", "Monthly Report - " + activeGodown + " (" + d.target + ")", d.headers, d.rows);
        });
      }

      var btnPrintMonthly = document.getElementById("btnPrintMonthly");
      if (btnPrintMonthly) {
        btnPrintMonthly.addEventListener("click", function() {
          if (role === "operator") { setStatus("403: Print sirf Admin / Manager ke liye hai", true); return; }
          var d = getReportExportData("monthly");
          openPrintPreview("Monthly Report - " + activeGodown, "Month: " + d.target, d.headers, d.rows);
        });
      }

      document.getElementById("btnExportYearly").addEventListener("click", function() {
        if (role === "operator") { setStatus("403: Export sirf Admin / Manager ke liye hai", true); return; }
        var d = getReportExportData("yearly");
        var lines = [d.headers.join(",")];
        d.rows.forEach(function(r) { lines.push('"' + r[0] + '","' + r[1] + '",' + r[2] + ',' + r[3] + ',' + r[4] + ',' + r[5] + ',' + r[6] + ',' + r[7] + ',' + r[8] + ',' + r[9] + ',' + r[10]); });
        downloadCSV("stock_" + activeGodown + "_yearly_" + d.target + ".csv", lines);
      });

      var btnExcelYearly = document.getElementById("btnExcelYearly");
      if (btnExcelYearly) {
        btnExcelYearly.addEventListener("click", function() {
          if (role === "operator") { setStatus("403: Export sirf Admin / Manager ke liye hai", true); return; }
          var d = getReportExportData("yearly");
          downloadExcel("stock_" + activeGodown + "_yearly_" + d.target + ".xls", "Yearly Report - " + activeGodown + " (" + d.target + ")", d.headers, d.rows);
        });
      }

      var btnPrintYearly = document.getElementById("btnPrintYearly");
      if (btnPrintYearly) {
        btnPrintYearly.addEventListener("click", function() {
          if (role === "operator") { setStatus("403: Print sirf Admin / Manager ke liye hai", true); return; }
          var d = getReportExportData("yearly");
          openPrintPreview("Yearly Report - " + activeGodown, "Year: " + d.target, d.headers, d.rows);
        });
      }

      var btnPrintNow = document.getElementById("btnPrintNow");
      if (btnPrintNow) btnPrintNow.addEventListener("click", function() { window.print(); });

      var btnClosePrint = document.getElementById("btnClosePrint");
      if (btnClosePrint) {
        btnClosePrint.addEventListener("click", function() {
          var modal = document.getElementById("printModal");
          if (modal) { modal.className = "print-modal"; modal.setAttribute("aria-hidden", "true"); }
        });
      }

      document.getElementById("btnLogout").addEventListener("click", function() {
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

      godownSelect.addEventListener("change", function() {
        var nextG = godownSelect.value;
        if (role !== "admin" && lockedGodown && nextG !== lockedGodown) {
          godownSelect.value = activeGodown;
          setStatus("403: Assigned godown locked hai (" + lockedGodown + ")", true);
          return;
        }
        activeGodown = nextG;
        setS("stock_godown", activeGodown);
        dailyRows = loadDay(activeGodown, dateInput.value);
        ledgerEntries = loadLedger(activeGodown, dateInput.value);
        renderDaily();
      });
      dateInput.addEventListener("change", function() {
        dailyRows = loadDay(activeGodown, dateInput.value);
        ledgerEntries = loadLedger(activeGodown, dateInput.value);
        renderDaily();
      });
      monthPicker.addEventListener("change", function() { renderReport("monthly"); });
      yearPicker.addEventListener("change", function() { renderReport("yearly"); });
      searchBox.addEventListener("input", renderDaily);

      renderMaster();
      renderDaily();
      setStatus("Ready (" + activeGodown + " | " + dateInput.value + ")", false);
    })();
"""
