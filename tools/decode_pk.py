# SPDX-License-Identifier: AGPL-3.0-or-later
import numpy as np, sys
def sym(c, dt):
    lo, hi = np.percentile(c, 5), np.percentile(c, 95); b = c > (lo + hi) / 2
    ed = np.flatnonzero(b[1:] != b[:-1]) + 1
    lv = b[ed]; dur = np.diff(ed) * dt * 1e6; out = []; i = 0
    while i < len(dur) - 1 and not lv[i]: i += 1
    while i + 1 < len(dur):
        if lv[i] and not lv[i + 1]: out.append("M" if dur[i+1] > 8 else ("0" if dur[i+1] < 4 else "1")); i += 2
        else: i += 1
    return "".join(out)
def packets(s):
    parts = s.split("M")[1:-1]   # drop partial first/last
    return parts
if __name__ == "__main__":
    for name in ("black", "red", "green", "blue", "white"):
        d = np.load(f"captures/color_{name}.npz"); dt = d["t"][1]
        for ch in ("c1", "c2"):
            pk = packets(sym(d[ch], dt))
            print(f"{name:6s} {ch} len={[len(p) for p in pk]}")
            for p in pk: print("        ", p)
