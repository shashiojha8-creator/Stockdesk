from __future__ import annotations

import html
import os
import re

from ui_theme import LOGIN_CSS


def _safe_env(key: str, default: str = "") -> str:
    try:
        raw = os.environ.get(key, default)
        if raw is None:
            return default
        return str(raw).strip()
    except Exception:
        return default


def _build_contact_links() -> str:
    try:
        email = _safe_env("STOCKDESK_SUPPORT_EMAIL", "")
        wa_raw = _safe_env("STOCKDESK_SUPPORT_WHATSAPP", "")
        wa_digits = re.sub(r"\D+", "", wa_raw)

        links: list[str] = []
        if email and "@" in email and "." in email.split("@")[-1] and len(email) <= 120:
            safe_email = html.escape(email, quote=True)
            links.append(f'<a href="mailto:{safe_email}">Email</a>')

        if 8 <= len(wa_digits) <= 15:
            safe_wa = html.escape(wa_digits, quote=True)
            links.append(
                f'<a href="https://wa.me/{safe_wa}" target="_blank" rel="noopener">WhatsApp</a>'
            )

        if not links:
            return '<div class="contact-links"><span>Support info not set</span></div>'
        return '<div class="contact-links">' + " · ".join(links) + "</div>"
    except Exception:
        return '<div class="contact-links"><span>Support info not set</span></div>'


COMPANY_NAME = html.escape(
    _safe_env("STOCKDESK_COMPANY_NAME", "SKJ StockDesk Enterprise") or "SKJ StockDesk Enterprise",
    quote=True,
)
BRAND_MENTION = html.escape(
    _safe_env("STOCKDESK_BRAND_MENTION", "SKJ (SKJ Academy)") or "SKJ (SKJ Academy)",
    quote=True,
)
CONTACT_LINKS_HTML = _build_contact_links()

login_html_str = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>SKJ - Login</title>
  <style>{LOGIN_CSS}</style>
  <style>
    .pw-wrap {{
      position: relative;
      display: flex;
      align-items: center;
      width: 100%;
    }}
    .pw-wrap input {{
      width: 100%;
      padding-right: 44px;
      box-sizing: border-box;
    }}
    .pw-toggle {{
      position: absolute;
      right: 8px;
      top: 50%;
      transform: translateY(-50%);
      background: transparent;
      border: 0;
      color: inherit;
      opacity: 0.78;
      cursor: pointer;
      font-size: 15px;
      line-height: 1;
      padding: 4px 6px;
      border-radius: 6px;
    }}
    .pw-toggle:hover {{
      opacity: 1;
    }}
  </style>
</head>
<body>
  <form class="card" id="loginForm">
    <div class="brand-mark">SKJ</div>
    <div class="company-sub">{COMPANY_NAME}</div>
    <span class="tag">Admin / Manager / Operator Login</span>

    <label for="godown">Godown</label>
    <select id="godown" name="godown">
      <option value="Dhanbad">Dhanbad</option>
      <option value="Guwahati">Guwahati</option>
      <option value="Bokaro">Bokaro</option>
    </select>

    <label for="username">Username</label>
    <input id="username" name="username" type="text" required autocomplete="username" />

    <label for="password">Password</label>
    <div class="pw-wrap">
      <input id="password" name="password" type="password" required autocomplete="current-password" />
      <button type="button" class="pw-toggle" id="togglePasswordBtn" aria-label="Show password" aria-pressed="false" title="Show password">👁</button>
    </div>

    <button type="submit">Login</button>
    <div class="msg" id="msg"></div>
  </form>

  <div class="contact-dock">
    <div class="contact-pop" id="contactPop" role="dialog" aria-label="Contact Us">
      <div class="contact-brand">{BRAND_MENTION}</div>
      {CONTACT_LINKS_HTML}
    </div>
    <button type="button" class="contact-toggle" id="contactBtn" aria-expanded="false" aria-controls="contactPop">
      Contact Us
    </button>
  </div>

  <script>
    (function() {{
      var godownEl = document.getElementById("godown");
      try {{
        var savedGodown = localStorage.getItem("stock_godown");
        if (savedGodown && Array.prototype.some.call(godownEl.options, function(o) {{ return o.value === savedGodown; }})) {{
          godownEl.value = savedGodown;
        }}
      }} catch (e) {{}}

      var passwordEl = document.getElementById("password");
      var togglePasswordBtn = document.getElementById("togglePasswordBtn");
      if (passwordEl && togglePasswordBtn) {{
        togglePasswordBtn.addEventListener("click", function() {{
          var isHidden = passwordEl.type === "password";
          passwordEl.type = isHidden ? "text" : "password";
          togglePasswordBtn.setAttribute("aria-pressed", isHidden ? "true" : "false");
          togglePasswordBtn.setAttribute("aria-label", isHidden ? "Hide password" : "Show password");
          togglePasswordBtn.setAttribute("title", isHidden ? "Hide password" : "Show password");
          togglePasswordBtn.textContent = isHidden ? "🙈" : "👁";
        }});
      }}

      var contactBtn = document.getElementById("contactBtn");
      var contactPop = document.getElementById("contactPop");
      if (contactBtn && contactPop) {{
        try {{
          contactBtn.addEventListener("click", function(ev) {{
            ev.stopPropagation();
            var isOpen = contactPop.classList.toggle("open");
            contactBtn.setAttribute("aria-expanded", isOpen ? "true" : "false");
          }});
          document.addEventListener("click", function(ev) {{
            if (!contactPop.contains(ev.target) && ev.target !== contactBtn) {{
              contactPop.classList.remove("open");
              contactBtn.setAttribute("aria-expanded", "false");
            }}
          }});
        }} catch (err) {{}}
      }}

      document.getElementById("loginForm").addEventListener("submit", function(e) {{
        e.preventDefault();
        var msg = document.getElementById("msg");
        msg.textContent = "";
        var godown = godownEl.value;
        var payload = {{
          username: document.getElementById("username").value.trim(),
          password: document.getElementById("password").value,
          godown: godown
        }};
        fetch("/api/login", {{
          method: "POST",
          credentials: "same-origin",
          headers: {{ "Content-Type": "application/json" }},
          body: JSON.stringify(payload)
        }}).then(function(res) {{
          return res.json().then(function(data) {{ return {{ ok: res.ok, data: data }}; }});
        }}).then(function(out) {{
          if (!out.ok) {{
            msg.textContent = (out.data && out.data.detail) || "Invalid credentials";
            return;
          }}
          var token = out.data && out.data.token ? String(out.data.token) : "";
          var role = out.data && out.data.role ? String(out.data.role).toLowerCase() : "";
          var activeGodown = (out.data && out.data.godown) ? String(out.data.godown) : godown;
          try {{
            if (token) localStorage.setItem("stock_token", token);
            else localStorage.removeItem("stock_token");
            localStorage.setItem("stock_godown", activeGodown);
            if (role) localStorage.setItem("stock_role", role);
            else localStorage.removeItem("stock_role");
          }} catch (err) {{}}
          if (token) {{
            document.cookie = "stock_token=" + encodeURIComponent(token) + "; path=/; SameSite=Lax";
          }}
          document.cookie = "stock_godown=" + encodeURIComponent(activeGodown) + "; path=/; SameSite=Lax";
          if (role) {{
            document.cookie = "stock_role=" + encodeURIComponent(role) + "; path=/; SameSite=Lax";
          }}
          var nextUrl = (out.data && (out.data.redirect || out.data.next)) || "/dashboard";
          window.location.replace(nextUrl);
        }}).catch(function() {{
          msg.textContent = "Server reachable nahi hai";
        }});
      }});
    }})();
  </script>
</body>
</html>"""
