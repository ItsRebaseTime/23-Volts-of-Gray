# SPDX-License-Identifier: AGPL-3.0-or-later
"""Minimal Analog Discovery 3 helper (ctypes over libdwf). Passive: scope inputs only."""
import ctypes as C, os, time
import numpy as np
os.environ.setdefault("LD_LIBRARY_PATH", "/usr/lib/digilent/adept")
dwf = C.cdll.LoadLibrary("libdwf.so")

class AD3:
    def __init__(self):
        self.h = C.c_int(0)
        dwf.FDwfDeviceOpen(C.c_int(-1), C.byref(self.h))
        if self.h.value == 0:
            e = C.create_string_buffer(512); dwf.FDwfGetLastErrorMsg(e)
            raise RuntimeError("open failed: " + e.value.decode())
    def close(self): dwf.FDwfDeviceCloseAll()
    def scope(self, rate=10e6, n=16384, atten=10.0, vrange=50.0, trig=None, timeout=5.0, atten2=None, vrange2=None):
        """Capture both channels. trig=(ch, level_V, 'rise'|'fall') or None (immediate).
        vrange is the full-scale span in volts as seen at the probe tip."""
        h = self.h
        if not getattr(self, '_inited', False):
            dwf.FDwfAnalogInReset(h); self._inited = True
        dwf.FDwfAnalogInChannelEnableSet(h, C.c_int(-1), C.c_int(1))
        dwf.FDwfAnalogInChannelAttenuationSet(h, C.c_int(-1), C.c_double(atten))
        dwf.FDwfAnalogInChannelRangeSet(h, C.c_int(-1), C.c_double(vrange))
        dwf.FDwfAnalogInChannelOffsetSet(h, C.c_int(-1), C.c_double(0))
        if atten2 is not None:
            dwf.FDwfAnalogInChannelAttenuationSet(h, C.c_int(1), C.c_double(atten2))
            dwf.FDwfAnalogInChannelRangeSet(h, C.c_int(1), C.c_double(vrange2 or 5.0))
        dwf.FDwfAnalogInAcquisitionModeSet(h, C.c_int(0))  # single
        dwf.FDwfAnalogInFrequencySet(h, C.c_double(rate))
        dwf.FDwfAnalogInBufferSizeSet(h, C.c_int(n))
        _n = C.c_int(0); dwf.FDwfAnalogInBufferSizeGet(h, C.byref(_n)); n = _n.value  # actual size
        _r = C.c_double(0); dwf.FDwfAnalogInFrequencyGet(h, C.byref(_r)); rate = _r.value
        if trig:
            ch, lvl, edge = trig
            dwf.FDwfAnalogInTriggerSourceSet(h, C.c_ubyte(2))  # trigsrcDetectorAnalogIn
            dwf.FDwfAnalogInTriggerChannelSet(h, C.c_int(ch))
            dwf.FDwfAnalogInTriggerTypeSet(h, C.c_int(0))
            dwf.FDwfAnalogInTriggerLevelSet(h, C.c_double(lvl))
            dwf.FDwfAnalogInTriggerConditionSet(h, C.c_int(0 if edge == "rise" else 1))
            dwf.FDwfAnalogInTriggerPositionSet(h, C.c_double(n / rate / 2))
            dwf.FDwfAnalogInTriggerAutoTimeoutSet(h, C.c_double(timeout))
        else:
            dwf.FDwfAnalogInTriggerAutoTimeoutSet(h, C.c_double(0))
        dwf.FDwfAnalogInConfigure(h, C.c_int(1), C.c_int(0))   # apply settings, do not start yet
        time.sleep(0.25)                                      # let the input relays settle
        dwf.FDwfAnalogInConfigure(h, C.c_int(1), C.c_int(1))
        sts = C.c_ubyte(0); t0 = time.time()
        while time.time() - t0 < timeout + 5:
            dwf.FDwfAnalogInStatus(h, C.c_int(1), C.byref(sts))
            if sts.value == 2: break
            time.sleep(0.005)
        else:
            raise TimeoutError("no capture")
        out = []
        for ch in (0, 1):
            a = (C.c_double * n)()
            dwf.FDwfAnalogInStatusData(h, C.c_int(ch), a, C.c_int(n))
            out.append(np.frombuffer(a, dtype=np.float64).copy())
        return np.arange(n) / rate, out[0], out[1]
