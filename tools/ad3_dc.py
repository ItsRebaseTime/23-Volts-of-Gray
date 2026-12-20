# SPDX-License-Identifier: AGPL-3.0-or-later
import numpy as np, ad3, time
a = ad3.AD3()
for rate, n in ((1e6, 16384), (20e6, 16384)):
    t, c1, c2 = a.scope(rate=rate, n=n)
    print(f"rate {rate/1e6:g} MS/s, window {n/rate*1e3:.2f} ms")
    for i, c in enumerate((c1, c2), 1):
        print(f"  CH{i}: mean {c.mean():+8.3f} V  min {c.min():+8.3f}  max {c.max():+8.3f}  pp {np.ptp(c):.3f}  std {c.std():.3f}")
    d = c1 - c2
    print(f"  CH1-CH2: mean {d.mean():+8.3f} V  min {d.min():+8.3f}  max {d.max():+8.3f}")
a.close()
