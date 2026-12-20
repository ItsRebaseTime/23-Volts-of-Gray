# SPDX-License-Identifier: AGPL-3.0-or-later
"""Stream CH1 continuously; wait for the rail to drop to ~0 V and come back; then keep 10 s from the rise."""
import ctypes as C, time, numpy as np, ad3
dwf = ad3.dwf
R, KEEP, WAIT = 5e6, 10.0, 600.0
a = ad3.AD3(); h = a.h
dwf.FDwfAnalogInReset(h)
dwf.FDwfAnalogInChannelEnableSet(h, C.c_int(-1), C.c_int(0))
dwf.FDwfAnalogInChannelEnableSet(h, C.c_int(0), C.c_int(1))
dwf.FDwfAnalogInChannelAttenuationSet(h, C.c_int(0), C.c_double(10.0))
dwf.FDwfAnalogInChannelRangeSet(h, C.c_int(0), C.c_double(50.0))
dwf.FDwfAnalogInAcquisitionModeSet(h, C.c_int(3))
dwf.FDwfAnalogInFrequencySet(h, C.c_double(R))
dwf.FDwfAnalogInRecordLengthSet(h, C.c_double(WAIT + KEEP + 5))
dwf.FDwfAnalogInTriggerSourceSet(h, C.c_ubyte(0))
dwf.FDwfAnalogInConfigure(h, C.c_int(0), C.c_int(1))
print("watching", flush=True)
state, rec, got, t0, n_all, skip, low = 0, [], 0, time.time(), 0, int(R * 0.2), 0
pre = np.zeros(0, np.float32); sts = C.c_ubyte(0); lost = 0
while time.time() - t0 < WAIT + KEEP:
    dwf.FDwfAnalogInStatus(h, C.c_int(1), C.byref(sts))
    av, lo, co = C.c_int(0), C.c_int(0), C.c_int(0)
    dwf.FDwfAnalogInStatusRecord(h, C.byref(av), C.byref(lo), C.byref(co)); lost += lo.value
    n = av.value
    if n <= 0: time.sleep(0.002); continue
    arr = (C.c_double * n)(); dwf.FDwfAnalogInStatusData(h, C.c_int(0), arr, C.c_int(n))
    x = np.frombuffer(arr, np.float64).astype(np.float32); n_all += n
    if n_all < skip: continue
    if state == 0:
        pre = np.concatenate([pre, x])[-int(R * 0.5):]
        low = low + x.size if x.max() < 1.0 else 0     # consecutive samples at ~0 V across chunks
        if low > 100000: state = 1; print(f"rail DROPPED at +{time.time()-t0:.1f}s", flush=True)
    elif state == 1:
        if x.max() > 5.0:
            state = 2; rec = [x]; got = x.size; print(f"rail RETURNED at +{time.time()-t0:.1f}s, recording {KEEP}s", flush=True)
    else:
        rec.append(x); got += x.size
        if got >= int(R * KEEP): break
a.close()
if state == 2:
    np.save("captures/powerup_gated_c1.npy", np.concatenate(rec)); print(f"saved {got} samples, lost {lost}", flush=True)
else: print("no power cycle seen", flush=True)
