from __future__ import annotations

from ui_theme import LOGIN_CSS

COMPANY_NAME = "SKJ StockDesk Enterprise"

login_html_str = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>SKJ - Login</title>
  <style>{LOGIN_CSS}</style>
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
    <input id="password" name="password" type="password" required autocomplete="current-password" />

    <button type="submit">Login</button>
    <div class="msg" id="msg"></div>
  </form>
  <script>
    (function() {{
      var godownEl = document.getElementById("godown");
      try {{
        var savedGodown = localStorage.getItem("stock_godown");
        if (savedGodown && Array.prototype.some.call(godownEl.options, function(o) {{ return o.value === savedGodown; }})) {{
          godownEl.value = savedGodown;
        }}
      }} catch (e) {{}}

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
