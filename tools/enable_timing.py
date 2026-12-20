# SPDX-License-Identifier: AGPL-3.0-or-later
import ctypes as C, threading, time, numpy as np, ad3, xled
dwf = ad3.dwf; R, SECS = 2e6, 8.0
x = xled.Xled(); snap = x.snapshot(); mode0 = snap["led/mode"]["mode"]
a = ad3.AD3(); h = a.h
dwf.FDwfAnalogInReset(h)
dwf.FDwfAnalogInChannelEnableSet(h, C.c_int(-1), C.c_int(1))
dwf.FDwfAnalogInChannelAttenuationSet(h, C.c_int(0), C.c_double(10.0)); dwf.FDwfAnalogInChannelRangeSet(h, C.c_int(0), C.c_double(50.0))
dwf.FDwfAnalogInChannelAttenuationSet(h, C.c_int(1), C.c_double(1.0));  dwf.FDwfAnalogInChannelRangeSet(h, C.c_int(1), C.c_double(10.0))
dwf.FDwfAnalogInAcquisitionModeSet(h, C.c_int(3)); dwf.FDwfAnalogInFrequencySet(h, C.c_double(R))
dwf.FDwfAnalogInRecordLengthSet(h, C.c_double(SECS)); dwf.FDwfAnalogInTriggerSourceSet(h, C.c_ubyte(0))
dwf.FDwfAnalogInConfigure(h, C.c_int(1), C.c_int(0)); time.sleep(0.4)       # settle relays
total = int(R * SECS); buf = [np.zeros(total, np.float32) for _ in range(2)]; got = 0; lost = 0; marks = {}
def driver():
    time.sleep(1.5); marks["off"] = got; x.mode("off")
    time.sleep(3.5); marks["on"] = got; x.mode(mode0)
threading.Thread(target=driver, daemon=True).start()
dwf.FDwfAnalogInConfigure(h, C.c_int(0), C.c_int(1)); sts = C.c_ubyte(0); t0 = time.time()
while got < total and time.time() - t0 < SECS + 15:
    dwf.FDwfAnalogInStatus(h, C.c_int(1), C.byref(sts))
    av, lo, co = C.c_int(0), C.c_int(0), C.c_int(0); dwf.FDwfAnalogInStatusRecord(h, C.byref(av), C.byref(lo), C.byref(co)); lost += lo.value
    n = min(av.value, total - got)
    if n > 0:
        for ch in (0, 1):
            arr = (C.c_double * n)(); dwf.FDwfAnalogInStatusData(h, C.c_int(ch), arr, C.c_int(n)); buf[ch][got:got + n] = np.frombuffer(arr, np.float64)
        got += n
    else: time.sleep(0.002)
a.close(); x.mode(mode0)
np.savez_compressed("captures/enable_timing.npz", c1=buf[0][:got], c2=buf[1][:got], rate=R, off=marks.get("off", -1), on=marks.get("on", -1), lost=lost)
print(f"got {got} lost {lost} marks {marks} restored {mode0}")
