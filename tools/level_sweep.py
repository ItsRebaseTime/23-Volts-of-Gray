# SPDX-License-Identifier: AGPL-3.0-or-later
import json, time, numpy as np, ad3, xled
from decode_pk import sym, packets
x = xled.Xled(); snap = x.snapshot(); print("saved:", json.dumps(snap["led/mode"]), flush=True)
a = ad3.AD3(); rows = []
try:
    x.mode("color")
    cases = [(0,0,0)] + [(v,0,0) for v in (1,2,4,16,64,128,254)] + [(0,v,0) for v in (1,16,128)] + [(0,0,v) for v in (1,16,128)] + [(1,1,1),(128,128,128),(255,255,255)]
    for rgb in cases:
        x.color(*rgb); time.sleep(1.2)
        t, c1, c2 = a.scope(rate=20e6, n=16384)
        pk = [p for p in packets(sym(c1, t[1])) + packets(sym(c2, t[1])) if len(p) == 35]
        hd = sorted({p[:11] for p in pk}); dat = sorted({p[11:] for p in pk})
        np.savez_compressed(f"captures/lvl_{rgb[0]}_{rgb[1]}_{rgb[2]}.npz", t=t, c1=c1, c2=c2)
        print(f"rgb={rgb!s:16s} data={[d[:8]+' '+d[8:16]+' '+d[16:] for d in dat]} hdr={hd}", flush=True)
finally:
    a.close(); x.mode(snap["led/mode"]["mode"]); c = snap["led/color"]; x.color(c["red"], c["green"], c["blue"]); print("restored")
