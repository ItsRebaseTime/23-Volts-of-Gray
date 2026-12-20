# SPDX-License-Identifier: AGPL-3.0-or-later
"""Local xled API client for the user's own controller. Changes light state only (never firmware).
Documented flow: POST /login {challenge} -> token; POST /verify with the token; then token header."""
import base64, json, os, urllib.request

HOST = os.environ.get("XLED_HOST")  # address of your own controller; no default on purpose

class Xled:
    def __init__(self, host=HOST):
        if not host: raise SystemExit("set XLED_HOST to your controller's address")
        self.base = f"http://{host}/xled/v1"
        r = self._req("login", {"challenge": base64.b64encode(os.urandom(32)).decode()})
        self.tok = r["authentication_token"]
        self._req("verify", {})
    def _req(self, path, body=None, method=None):
        h = {"Content-Type": "application/json"}
        if getattr(self, "tok", None): h["X-Auth-Token"] = self.tok
        data = json.dumps(body).encode() if body is not None else None
        rq = urllib.request.Request(f"{self.base}/{path}", data=data, headers=h,
                                    method=method or ("POST" if body is not None else "GET"))
        with urllib.request.urlopen(rq, timeout=8) as f:
            return json.loads(f.read())
    def get(self, p): return self._req(p)
    def mode(self, m): return self._req("led/mode", {"mode": m})
    def color(self, r, g, b): return self._req("led/color", {"red": r, "green": g, "blue": b})
    def brightness(self, pct):
        return self._req("led/out/brightness", {"mode": "enabled", "type": "A", "value": pct})
    def snapshot(self):
        return {k: self.get(k) for k in ("led/mode", "led/color", "led/out/brightness")}
