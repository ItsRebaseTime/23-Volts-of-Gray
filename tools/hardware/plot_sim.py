#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Run docs/hardware/driver-channel.cir in ngspice and plot DATA, gate and LINE to docs/hardware/driver-sim.png.
Needs ngspice and matplotlib. Run from the repo root."""
import os, subprocess, tempfile
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

src = open("docs/hardware/driver-channel.cir").read().replace(".endc", "wrdata {out} v(dat) v(g) v(line)\n.endc")
with tempfile.TemporaryDirectory() as td:
    out = os.path.join(td, "w.dat")
    cir = os.path.join(td, "t.cir")
    open(cir, "w").write(src.replace("{out}", out))
    subprocess.run(["ngspice", "-b", cir], check=True, capture_output=True)
    rows = [list(map(float, l.split())) for l in open(out)]
t = [r[0] * 1e6 for r in rows]
fig, ax = plt.subplots(3, 1, sharex=True, figsize=(9, 6))
for a, col, lab in zip(ax, (1, 3, 5), ("DATA (pin, 3.3 V)", "Q1 gate", "LINE (to LED string)")):
    a.plot(t, [r[col] for r in rows], lw=1.2); a.set_ylabel(lab + " [V]"); a.grid(alpha=.3)
ax[0].set_title("UNTESTED draft: simulated with generic models and an assumed load (bit 0, bit 1, marker)")
ax[2].axhline(16.5, color="gray", ls=":", lw=1); ax[2].set_xlabel("time [µs]"); ax[2].set_xlim(8, 50)
fig.tight_layout(); fig.savefig("docs/hardware/driver-sim.png", dpi=130)
print("ok")
