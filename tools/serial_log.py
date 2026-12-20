# SPDX-License-Identifier: AGPL-3.0-or-later
import sys, time, serial
baud = int(sys.argv[1]); out = sys.argv[2]
s = serial.Serial(); s.port = "/dev/ttyUSB0"; s.baudrate = baud; s.timeout = 0.5
s.dtr = False; s.rts = False
s.open(); s.dtr = False; s.rts = False
t0 = time.time()
with open(out, "ab", buffering=0) as raw, open(out + ".txt", "a", buffering=1) as txt:
    print(f"logging {baud} baud -> {out}", flush=True)
    while True:
        try:
            d = s.read(4096)
        except Exception as e:
            txt.write(f"[{time.time()-t0:8.2f}] PORT ERROR {e}\n"); print("port error", e, flush=True); break
        if d:
            raw.write(d)
            for line in d.decode("latin-1").splitlines():
                txt.write(f"[{time.time()-t0:8.2f}] {line}\n")
