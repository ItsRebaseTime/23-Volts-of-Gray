# SPDX-License-Identifier: AGPL-3.0-or-later
import numpy as np, ad3
a = ad3.AD3()
for vr in (50.0, 100.0, 50.0):
    res = []
    for k in range(14):
        t, c1, c2 = a.scope(rate=20e6, n=16384, atten=10.0, vrange=vr, atten2=1.0, vrange2=10.0)
        res.append(round(float(c1.max()), 1))
    print(f"CH1 range {vr:5.0f} V: max over 14 runs = {res}")
a.close()
