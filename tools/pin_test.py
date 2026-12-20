# SPDX-License-Identifier: AGPL-3.0-or-later
import sys, time, numpy as np, ad3, xled
pin = sys.argv[1]
x = xled.Xled(); snap = x.snapshot(); a = ad3.AD3()
def st(c):
    mid = (c.min() + c.max()) / 2; e = int(np.count_nonzero((c[1:] > mid) != (c[:-1] > mid))) if np.ptp(c) > 0.8 else 0
    return f"min {c.min():5.2f} mean {c.mean():5.2f} max {c.max():5.2f} edges {e:5d}"
def sample(tag, t0, rate=2e6):
    t, c1, c2 = a.scope(rate=rate, n=16384, atten2=1.0, vrange2=10.0)
    print(f"{time.time()-t0:5.1f}s {tag:8s} LEDline[{st(c1)}]  {pin}[{st(c2)}]", flush=True); return t, c1, c2
try:
    t0 = time.time()
    for _ in range(3): sample("on", t0); time.sleep(0.3)
    # fast steady-state capture for data correlation
    t, c1, c2 = a.scope(rate=20e6, n=16384, atten2=1.0, vrange2=10.0)
    np.savez_compressed(f"captures/pin_{pin}_steady.npz", t=t, c1=c1, c2=c2)
    print(">>> off", x.mode("off"), flush=True); t0 = time.time()
    for k in range(10): sample("off", t0); time.sleep(0.3 if k < 6 else 1.0)
    print(">>> on", x.mode(snap["led/mode"]["mode"]), flush=True); t0 = time.time()
    for k in range(8): sample("on-again", t0); time.sleep(0.25)
finally:
    m = snap["led/mode"]["mode"]; x.mode(m); a.close(); print("restored", m)
