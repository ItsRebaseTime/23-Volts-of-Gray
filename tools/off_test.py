# SPDX-License-Identifier: AGPL-3.0-or-later
import time, numpy as np, ad3, xled
x = xled.Xled(); snap = x.snapshot(); print("saved:", snap["led/mode"]["mode"], snap["led/out/brightness"], flush=True)
a = ad3.AD3()
def sample(tag, t0):
    t, c1, c2 = a.scope(rate=2e6, n=16384)
    out = []
    for c in (c1, c2):
        mid = (c.min() + c.max()) / 2; e = int(np.count_nonzero((c[1:] > mid) != (c[:-1] > mid))) if c.max() - c.min() > 2 else 0
        out.append(f"min {c.min():5.1f} max {c.max():5.1f} edges {e:4d}")
    print(f"{time.time()-t0:5.1f}s {tag:10s} CH1[{out[0]}]  CH2[{out[1]}]", flush=True)
try:
    t0 = time.time()
    for _ in range(2): sample("before", t0); time.sleep(0.2)
    print(">>> mode off", x.mode("off"), flush=True); t0 = time.time()
    for k in range(14): sample("mode=off", t0); time.sleep(0.5 if k < 6 else 1.5)
    print(">>> mode color black", flush=True)
    x.mode("color"); x.color(0, 0, 0); t0 = time.time()
    for k in range(4): sample("color=0,0,0", t0); time.sleep(0.5)
finally:
    m = snap["led/mode"]["mode"]; x.mode(m); c = snap["led/color"]; x.color(c["red"], c["green"], c["blue"]); x.mode(m); t0 = time.time()
    print(">>> restored", m, flush=True)
    for k in range(5): sample("restored", t0); time.sleep(0.4)
    a.close()
