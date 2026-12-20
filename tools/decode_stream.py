# SPDX-License-Identifier: AGPL-3.0-or-later
import numpy as np, sys
def decode(c, R, skip=0):
    c = c[skip:]; b = c > 16.7
    ed = np.flatnonzero(b[1:] != b[:-1]) + 1
    lv = b[ed]; dur = np.diff(ed) / R * 1e6
    out = []   # (start_sample, kind, high_us, low_us)
    i = 0
    while i < len(dur) - 1 and not lv[i]: i += 1
    while i + 1 < len(dur):
        if lv[i] and not lv[i+1]:
            h, l = dur[i], dur[i+1]; out.append((ed[i] + skip, h, l)); i += 2
        else: i += 1
    return out
def classify(h, l):
    if l > 8: return "M" if h < 4.5 else "?"       # marker, or long idle
    if 2.2 < l < 3.6 and 4.6 < h < 6: return "0"
    if 4.6 < l < 6 and 4.6 < h < 6: return "1"
    return "?"
if __name__ == "__main__":
    d = np.load("captures/powerup.npz"); c, R = d["c1"], float(d["rate"])
    syms = decode(c, R, skip=int(R * 0.05))
    s = "".join(classify(h, l) for _, h, l in syms)
    print("symbols:", len(s), "unknown '?':", s.count("?"), "markers:", s.count("M"))
    # packets
    idx = [k for k, ch in enumerate(s) if ch == "M"]
    pk = []; 
    for a, b in zip(idx, idx[1:]):
        body = s[a+1:b]
        if len(body) == 35 and set(body) <= {"0", "1"} and body[:2] == "11":
            pk.append((syms[a][0] / R, int(body[2:11][::-1], 2), tuple(int(body[11+8*j:19+8*j][::-1], 2) for j in range(3))))
        else: pk.append((syms[a][0] / R, None, body))
    good = [p for p in pk if p[1] is not None]
    print("packets:", len(pk), "good:", len(good))
    # unusual symbols (non-packet content)
    odd = [p for p in pk if p[1] is None][:10]
    for t, _, body in odd: print(f"  odd @ {t:.4f}s len={len(body)}: {body[:60]}")
    # address sequence & gaps
    t = np.array([p[0] for p in good]); a = np.array([p[1] for p in good])
    dts = np.diff(t) * 1e6
    print("per-packet period us: median", np.median(dts), "min", dts.min(), "max", dts.max())
    big = np.flatnonzero(dts > 600)
    print("gaps > 600us:", len(big), [(round(t[i], 4), int(a[i]), int(a[i+1]), round(dts[i])) for i in big[:12]])
    print("first addresses:", a[:12].tolist(), "...", "address jumps:", int(np.count_nonzero(np.diff(a) != 1)))
    print("colors seen:", sorted({p[2] for p in good})[:6])
