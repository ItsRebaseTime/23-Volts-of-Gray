# SPDX-License-Identifier: AGPL-3.0-or-later
import json, time, numpy as np, ad3, xled

def pulses(c, dt):
    lo, hi = np.percentile(c, 5), np.percentile(c, 95); b = c > (lo + hi) / 2
    ed = np.flatnonzero(b[1:] != b[:-1]) + 1
    if len(ed) < 3: return ""
    lv = b[ed]; dur = np.diff(ed) * dt * 1e6; out = []
    # walk H then L pairs
    i = 0
    while i < len(dur) - 1 and not lv[i]: i += 1
    while i + 1 < len(dur):
        if lv[i] and not lv[i + 1]:
            h, l = dur[i], dur[i + 1]
            out.append("M" if l > 8 else ("s" if l < 4 else "L"))
            i += 2
        else: i += 1
    return "".join(out)

x = xled.Xled()
snap = x.snapshot(); print("saved state:", json.dumps(snap))
a = ad3.AD3(); res = {}
try:
    x.mode("color")
    for name, rgb in (("black", (0, 0, 0)), ("red", (255, 0, 0)), ("green", (0, 255, 0)),
                      ("blue", (0, 0, 255)), ("white", (255, 255, 255))):
        x.color(*rgb); time.sleep(1.5)
        t, c1, c2 = a.scope(rate=20e6, n=16384)
        np.savez_compressed(f"captures/color_{name}.npz", t=t, c1=c1, c2=c2)
        p1, p2 = pulses(c1, t[1]), pulses(c2, t[1])
        print(f"{name:6s} CH1 {p1}\n       CH2 {p2}")
finally:
    a.close()
    m = snap["led/mode"].get("mode", "off"); x.mode(m)
    col = snap["led/color"]
    if "red" in col: x.color(col["red"], col["green"], col["blue"])
    print("restored mode:", m)
