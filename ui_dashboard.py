from __future__ import annotations

from ui_dashboard_ops import DASHBOARD_SCRIPT
from ui_theme import DASHBOARD_CSS

stock_html_str = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>SKJ StockDesk - Dashboard</title>
  <style>{DASHBOARD_CSS}</style>
  <script src="https://cdn.jsdelivr.net/npm/xlsx@0.18.5/dist/xlsx.full.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
</head>
<body data-role="operator">
  <div class="container">
    <div class="err-banner" id="statusBanner">JS booting...</div>

    <div class="topbar">
      <div class="topbar-head">
        <div class="topbar-brand">
          <h2 style="margin:0;">SKJ StockDesk</h2>
          <span class="role-badge" id="userBadge">User: -</span>
          <span class="role-badge" id="roleBadge">Role: OPERATOR</span>
        </div>

        <div class="topbar-utility">
          <button type="button" class="secondary" id="btnThemeToggle" title="Switch theme">Dark Theme</button>
          <span class="topbar-sep" aria-hidden="true"></span>
          <button type="button" class="danger" id="btnLogout">Logout</button>
        </div>
      </div>

      <div class="topbar-actions">
        <div class="ctrl-group controls">
          <label>Godown: <select id="godownSelect"></select></label>
          <label>Date: <input type="date" id="stockDate" /></label>
          <input type="text" id="searchBox" placeholder="Search item..." />
        </div>

        <div class="ctrl-group controls">
          <button type="button" class="warn" id="btnCarry">Carry Prev Closing</button>
          <button type="button" id="btnSaveDate">Save Date</button>
          <button type="button" class="secondary mgr-admin-only" id="btnLockDay">Lock Day</button>
          <button type="button" class="danger admin-only" id="btnForceUnlock">Force Unlock</button>
        </div>

        <div class="ctrl-group controls">
          <button type="button" class="secondary" id="btnExportDaily">Export CSV</button>
          <button type="button" class="secondary" id="btnExportExcel">Export Excel</button>
          <button type="button" class="secondary" id="btnPrintDaily">Print Preview</button>
        </div>
      </div>
    </div>

    <div class="nav-zones" aria-label="Workspace sections">
      <div class="nav-zone nav-zone-primary">
        <span class="nav-label">Overview</span>
        <div class="tabs">
          <button type="button" class="secondary tab active" data-tab="dashboard">Dashboard</button>
        </div>
      </div>

      <div class="nav-zone nav-zone-ops">
        <span class="nav-label">Register &amp; Reports</span>
        <div class="tabs">
          <button type="button" class="secondary tab" data-tab="daily">Daily Register</button>
          <button type="button" class="secondary tab mgr-admin-only" data-tab="monthly">Monthly Report</button>
          <button type="button" class="secondary tab mgr-admin-only" data-tab="yearly">Yearly Report</button>
          <button type="button" class="secondary tab mgr-admin-only" data-tab="period">Period Report</button>
        </div>
      </div>

      <div class="nav-zone nav-zone-side">
        <span class="nav-label">Setup &amp; Audit</span>
        <div class="tabs">
          <button type="button" class="secondary tab mgr-admin-only" data-tab="master">Item Master</button>
          <button type="button" class="secondary tab nav-audit" data-tab="recon">Physical Tally</button>
          <button type="button" class="secondary tab admin-only" data-tab="users">Users</button>
        </div>
      </div>
    </div>

    <div class="summary" id="kpiRow"></div>

    <div class="panel active" id="panel-dashboard">
      <div class="chart-grid">
        <div class="chart-card">
          <div class="aside-head">
            <strong>IN / OUT Flow (Today)</strong>
            <span class="hint">Live</span>
          </div>
          <div style="position:relative;height:215px;width:100%;">
            <canvas id="dashFlowChart"></canvas>
          </div>
        </div>
        <div class="chart-card">
          <div class="aside-head">
            <strong>Top Stock Volume</strong>
            <span class="hint">Adjusted</span>
          </div>
          <div style="position:relative;height:215px;width:100%;">
            <canvas id="dashVolumeChart"></canvas>
          </div>
        </div>
      </div>

      <div class="chart-grid">
        <div class="chart-card">
          <div class="aside-head">
            <strong>Low &amp; Out-of-Stock Alerts</strong>
            <span class="hint" id="dashAlertCount">0 alerts</span>
          </div>
          <div class="avail-list" id="dashLowStockList"></div>
        </div>
        <div class="chart-card">
          <div class="aside-head">
            <strong>Top Stock Snapshot</strong>
            <span class="hint" id="dashTopCount">0 items</span>
          </div>
          <div class="avail-list" id="dashTopStockList"></div>
        </div>
      </div>

      <div class="chart-grid">
        <div class="chart-card">
          <div class="aside-head">
            <strong>Recent Entries (Today)</strong>
            <button type="button" class="secondary" id="btnDashGoDaily" style="padding:4px 9px;font-size:0.78rem;">Open Register</button>
          </div>
          <div class="table-wrap">
            <table style="min-width:540px;">
              <thead>
                <tr>
                  <th style="width:72px">Time</th>
                  <th>Item</th>
                  <th style="width:94px">Type</th>
                  <th class="num" style="width:82px">Qty</th>
                  <th>Party / Bill / Note</th>
                </tr>
              </thead>
              <tbody id="dashRecentBody"></tbody>
            </table>
          </div>
        </div>

        <div class="chart-card">
          <strong style="display:block;margin-bottom:4px;">Quick Entry</strong>
          <div class="entry-row">
            <select id="dashQuickItem" style="flex:1;min-width:150px;"></select>
            <select id="dashQuickType" style="width:128px;">
              <option value="OUT">OUT (-)</option>
              <option value="IN">IN (+)</option>
              <option value="PURCHASE">PURCHASE (+)</option>
              <option value="SALE">SALE (-)</option>
              <option value="MISC">MISC (+/-)</option>
            </select>
          </div>
          <div class="entry-row" style="margin-top:8px;">
            <input type="number" id="dashQuickQty" step="0.01" placeholder="Qty" style="width:95px;" />
            <input type="number" id="dashQuickWt" step="0.001" placeholder="Wt (kg)" style="width:95px;" />
            <input type="text" id="dashQuickParty" placeholder="Party name" style="flex:1;min-width:120px;" />
            <input type="text" id="dashQuickBill" placeholder="Bill no" style="width:105px;" />
          </div>
          <div class="entry-row" style="margin-top:8px;">
            <input type="number" id="dashQuickRate" step="0.01" placeholder="Rate (opt)" style="width:105px;" />
            <input type="number" id="dashQuickAmount" step="0.01" placeholder="Amount (opt)" style="width:115px;" />
            <input type="text" id="dashQuickNote" placeholder="Note" style="flex:1;min-width:120px;" />
          </div>
          <div class="add-row" style="margin-top:10px;align-items:center;">
            <button type="button" id="btnDashQuickAdd">+ Add Entry</button>
            <span class="hint" id="dashQuickStatus" style="margin:0;"></span>
          </div>
        </div>
      </div>
    </div>

    <div class="panel" id="panel-daily">
      <div class="desk-grid">
        <aside class="stock-aside">
          <div class="aside-head">
            <strong>Available Stock</strong>
            <span class="hint" id="availCount">0 items</span>
          </div>
          <div class="avail-lookup" style="display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin:6px 0 8px;">
            <input type="date" id="availLookupDate" title="Particular date stock lookup" style="flex:1;min-width:130px;" />
            <button type="button" class="secondary" id="btnAvailLookup" style="padding:4px 8px;">Check</button>
            <button type="button" class="secondary" id="btnAvailReset" style="padding:4px 8px;">Reset</button>
          </div>
          <div class="hint" id="availLookupStatus" style="margin-bottom:6px;">Showing Current Stock + Selected Date</div>
          <div class="avail-list" id="availStockList"></div>
        </aside>

        <div class="desk-main">
          <div class="entry-card">
            <div class="entry-row">
              <select id="entryItem" style="flex:1;min-width:150px;"></select>
              <select id="entryType" style="width:130px;">
                <option value="OUT">OUT (-)</option>
                <option value="IN">IN (+)</option>
                <option value="PURCHASE">PURCHASE (+)</option>
                <option value="SALE">SALE (-)</option>
                <option value="MISC">MISC (+/-)</option>
              </select>
              <input type="number" id="entryQty" step="0.01" placeholder="Qty" style="width:95px;" />
              <input type="number" id="entryWt" step="0.001" placeholder="Wt (kg)" style="width:95px;" />
              <input type="text" id="entryParty" placeholder="Party name" style="flex:1;min-width:130px;" />
              <input type="text" id="entryBill" placeholder="Bill no" style="width:105px;" />
            </div>
            <div class="entry-row" style="margin-top:8px;">
              <input type="number" id="entryRate" step="0.01" placeholder="Rate (opt)" style="width:110px;" />
              <input type="number" id="entryAmount" step="0.01" placeholder="Amount (opt)" style="width:120px;" />
              <input type="text" id="entryNote" placeholder="Note" style="flex:1;min-width:150px;" />
              <button type="button" id="btnAddEntry">+ Add Entry</button>
            </div>
          </div>

          <div class="entry-card" id="partyLedgerCard" style="margin-bottom:12px;">
            <div class="entry-row" style="align-items:center;gap:8px;flex-wrap:wrap;">
              <input type="text" id="partySearchInput" placeholder="Party / bill / note search..." style="flex:1;min-width:180px;" />
              <select id="partyScopeSelect" style="width:125px;">
                <option value="day">Day</option>
                <option value="custom">Custom Period</option>
                <option value="overall" selected>Overall</option>
              </select>
              <input type="date" id="partyFromDate" style="display:none;width:142px;" />
              <input type="date" id="partyToDate" style="display:none;width:142px;" />
              <button type="button" id="btnPartySearch">Search Party</button>
              <button type="button" class="secondary" id="btnPartyClear">Clear</button>
              <button type="button" class="secondary" id="btnPartyExportCsv">Export CSV</button>
            </div>
            <div class="hint" id="partySummary" style="margin-top:8px;">Party ledger idle — party / bill / note se search karo (Day / Custom / Overall).</div>
            <div id="partyItemsStrip" style="display:flex;gap:6px;flex-wrap:wrap;margin-top:6px;"></div>
            <div class="table-wrap" id="partyResultWrap" style="display:none;margin-top:8px;">
              <table>
                <thead>
                  <tr>
                    <th style="width:96px">Date</th>
                    <th style="width:68px">Time</th>
                    <th>Item</th>
                    <th style="width:96px">Type</th>
                    <th class="num" style="width:82px">Qty</th>
                    <th class="num" style="width:82px">Wt (kg)</th>
                    <th>Party / Bill</th>
                    <th style="width:175px">Rate / Amount</th>
                    <th>Note</th>
                  </tr>
                </thead>
                <tbody id="partyLedgerBody"></tbody>
              </table>
            </div>
          </div>

          <div class="controls" style="justify-content:space-between;margin-bottom:8px;">
            <div class="tabs" style="margin:0;">
              <button type="button" class="secondary ledger-filter active" data-filter="ALL">All Entries</button>
              <button type="button" class="secondary ledger-filter" data-filter="PURCHASE">Purchase (+)</button>
              <button type="button" class="secondary ledger-filter" data-filter="SALE">Sale (-)</button>
              <button type="button" class="secondary ledger-filter" data-filter="IN">Inward Ledger</button>
              <button type="button" class="secondary ledger-filter" data-filter="OUT">Outward Ledger</button>
              <button type="button" class="secondary ledger-filter" data-filter="MISC">Misc Ledger</button>
            </div>
            <span class="hint" id="ledgerSummary" style="margin:0;">IN: 0.00 | OUT: 0.00 | MISC: 0.00</span>
          </div>

          <div class="table-wrap" style="margin-bottom:14px;">
            <table>
              <thead>
                <tr>
                  <th style="width:74px">Time</th>
                  <th>Item</th>
                  <th style="width:96px">Type</th>
                  <th class="num" style="width:84px">Qty</th>
                  <th class="num" style="width:84px">Wt (kg)</th>
                  <th class="num" style="width:96px">Avail After</th>
                  <th>Party / Bill</th>
                  <th style="width:175px">Rate / Amount</th>
                  <th>Note</th>
                  <th style="width:58px">Del</th>
                </tr>
              </thead>
              <tbody id="ledgerBody"></tbody>
            </table>
          </div>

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
                  <th style="width:95px">Misc (+/-)</th>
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
            <span class="hint" style="margin:0;align-self:center;">PURCHASE/IN stock badhate hain, SALE/OUT ghataate hain; calculation ek hi ledger se hoti hai.</span>
          </div>
        </div>
      </div>
    </div>

    <div class="panel" id="panel-recon">
      <div class="entry-card" style="margin-bottom:12px;">
        <div class="entry-row" style="align-items:center;gap:8px;flex-wrap:wrap;">
          <input type="text" id="reconNote" placeholder="Godown count note / batch ref..." style="flex:1;min-width:200px;" />
          <button type="button" id="btnReconSavePending">Save as Pending</button>
          <select id="reconStatusFilter" style="width:145px;">
            <option value="">All Status</option>
            <option value="pending">Pending</option>
            <option value="draft">Draft</option>
            <option value="approved">Approved</option>
            <option value="rejected">Rejected</option>
          </select>
        </div>
        <div class="hint" style="margin-top:6px;">
          Physical count sirf tally ke liye hai. Pending save se ledger nahi badlega; Admin Approve ke baad hi MISC_ADJ (ya Flag Only) apply hoga.
        </div>
      </div>

      <div class="table-wrap" style="margin-bottom:14px;">
        <table>
          <thead>
            <tr>
              <th>Item Name</th>
              <th class="num" style="width:105px">Web Closing</th>
              <th class="num" style="width:115px">Physical Qty</th>
              <th class="num" style="width:105px">Diff</th>
              <th style="width:145px">Resolution</th>
              <th style="min-width:170px">Reason</th>
              <th style="width:80px">Unit</th>
            </tr>
          </thead>
          <tbody id="reconBody"></tbody>
        </table>
      </div>

      <div class="entry-card">
        <strong style="display:block;margin-bottom:8px;">Pending / Recent Reconciliations</strong>
        <div id="reconQueue"></div>
      </div>
    </div>

    <div class="panel" id="panel-master">
      <div class="add-row mgr-admin-only" style="margin-top:0;margin-bottom:10px;">
        <input type="text" id="masterName" placeholder="Item name (e.g. Zinc Ingot, Tape)" style="flex:1;min-width:180px;" />
        <select id="masterUnit" style="width:120px;">
          <option value="pcs">pcs</option>
          <option value="kg">kg</option>
          <option value="bag">bag</option>
          <option value="roll">roll</option>
          <option value="box">box</option>
          <option value="ltr">ltr</option>
          <option value="pair">pair</option>
          <option value="mtr">mtr</option>
          <option value="set">set</option>
          <option value="sheet">sheet</option>
          <option value="__custom__">Other / Custom</option>
        </select>
        <input type="text" id="masterUnitCustom" placeholder="Custom unit" style="width:115px;display:none;" />
        <input type="number" id="masterMinStock" step="0.01" min="0" placeholder="Min Stock (10)" style="width:125px;" />
        <input type="text" id="masterNote" placeholder="Default note / wt" style="width:160px;" />
        <button type="button" id="btnAddMaster">+ Add To Master</button>
      </div>
      <div class="controls mgr-admin-only" style="margin-bottom:12px;">
        <input type="file" id="masterExcelFile" accept=".xlsx,.xls,.csv" style="max-width:270px;" />
        <button type="button" class="secondary" id="btnImportMasterExcel">Import Excel (Item + Unit)</button>
        <span class="hint" style="margin:0;">Columns: Item / Name, Unit (auto strip &amp; case-insensitive dedupe)</span>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th style="width:52px">S.l</th>
              <th>Item Name</th>
              <th style="width:110px">Unit</th>
              <th style="width:105px">Min Stock</th>
              <th>Default Note</th>
              <th style="width:70px">Action</th>
            </tr>
          </thead>
          <tbody id="masterBody"></tbody>
        </table>
      </div>
    </div>

    <div class="panel admin-only" id="panel-users">
      <div class="entry-card" style="margin-bottom:12px;">
        <strong style="display:block;margin-bottom:8px;">Add New User (Admin Only)</strong>
        <div class="entry-row" style="gap:8px;flex-wrap:wrap;align-items:center;">
          <input type="text" id="usrNewName" placeholder="Username (e.g. ravi_op)" style="width:180px;" />
          <input type="password" id="usrNewPass" placeholder="Password (min 6 chars)" style="width:190px;" />
          <select id="usrNewRole" style="width:130px;">
            <option value="operator">Operator</option>
            <option value="manager">Manager</option>
            <option value="admin">Admin</option>
          </select>
          <select id="usrNewGodown" style="width:140px;"></select>
          <button type="button" id="btnUserAdd">+ Add User</button>
          <button type="button" class="secondary" id="btnUserRefresh">Refresh</button>
        </div>
        <div class="hint" id="userMgmtStatus" style="margin-top:8px;">Manage roles, reset passwords, or disable users without deleting audit history.</div>
      </div>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Username</th>
              <th style="width:120px">Role</th>
              <th style="width:140px">Godown</th>
              <th style="width:100px">Status</th>
              <th style="width:260px">Actions</th>
            </tr>
          </thead>
          <tbody id="usersBody"></tbody>
        </table>
      </div>
    </div>

    <div class="panel" id="panel-monthly">
      <div class="controls" style="margin-bottom:10px;">
        <label>Month: <input type="month" id="monthPicker" /></label>
        <button type="button" class="secondary mgr-admin-only" id="btnExportMonthly">Export Monthly CSV</button>
        <button type="button" class="secondary mgr-admin-only" id="btnExcelMonthly">Export Excel</button>
        <button type="button" class="secondary mgr-admin-only" id="btnPrintMonthly">Print Preview</button>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Godown</th><th>Item</th><th>Unit</th>
              <th class="num">Opening</th><th class="num">Inward</th>
              <th class="num">Outward</th><th class="num">Sub-Wt (kg)</th>
              <th class="num">Misc (+/-)</th><th class="num">Closing</th>
              <th class="num">Adjusted</th><th class="num">Days</th>
            </tr>
          </thead>
          <tbody id="monthlyBody"></tbody>
        </table>
      </div>
    </div>

    <div class="panel" id="panel-yearly">
      <div class="controls" style="margin-bottom:10px;">
        <label>Year: <input type="number" id="yearPicker" min="2020" max="2099" style="width:100px;" /></label>
        <button type="button" class="secondary mgr-admin-only" id="btnExportYearly">Export Yearly CSV</button>
        <button type="button" class="secondary mgr-admin-only" id="btnExcelYearly">Export Excel</button>
        <button type="button" class="secondary mgr-admin-only" id="btnPrintYearly">Print Preview</button>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Godown</th><th>Item</th><th>Unit</th>
              <th class="num">Opening</th><th class="num">Inward</th>
              <th class="num">Outward</th><th class="num">Sub-Wt (kg)</th>
              <th class="num">Misc (+/-)</th><th class="num">Closing</th>
              <th class="num">Adjusted</th><th class="num">Days</th>
            </tr>
          </thead>
          <tbody id="yearlyBody"></tbody>
        </table>
      </div>
    </div>

    <div class="panel" id="panel-period">
      <div class="controls" style="margin-bottom:10px;">
        <label>From: <input type="date" id="periodFrom" /></label>
        <label>To: <input type="date" id="periodTo" /></label>
        <button type="button" id="btnRunPeriod">Run Period</button>
        <button type="button" class="secondary mgr-admin-only" id="btnExportPeriod">Export Period CSV</button>
        <button type="button" class="secondary mgr-admin-only" id="btnExcelPeriod">Export Excel</button>
        <button type="button" class="secondary mgr-admin-only" id="btnPrintPeriod">Print Preview</button>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Godown</th><th>Item</th><th>Unit</th>
              <th class="num">Opening</th><th class="num">Inward</th>
              <th class="num">Outward</th><th class="num">Sub-Wt (kg)</th>
              <th class="num">Misc (+/-)</th><th class="num">Closing</th>
              <th class="num">Adjusted</th><th class="num">Days</th>
            </tr>
          </thead>
          <tbody id="periodBody"></tbody>
        </table>
      </div>
    </div>
  </div>

  <div class="print-modal" id="printModal" aria-hidden="true">
    <div class="print-sheet">
      <div class="print-head no-print">
        <div>
          <strong id="printTitle">Print Preview</strong>
          <div class="hint" id="printMeta" style="margin:0;"></div>
        </div>
        <div class="controls">
          <button type="button" id="btnPrintNow">Print</button>
          <button type="button" class="secondary" id="btnClosePrint">Close</button>
        </div>
      </div>
      <div class="table-wrap" id="printBody"></div>
    </div>
  </div>

  <script>{DASHBOARD_SCRIPT}</script>
</body>
</html>"""
