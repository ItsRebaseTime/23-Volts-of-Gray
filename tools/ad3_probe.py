# SPDX-License-Identifier: AGPL-3.0-or-later
import ctypes as C, sys
d = C.cdll.LoadLibrary("libdwf.so")
v = C.create_string_buffer(32); d.FDwfGetVersion(v); print("dwf", v.value.decode())
n = C.c_int(); d.FDwfEnum(C.c_int(0), C.byref(n)); print("devices:", n.value)
for i in range(n.value):
    s = C.create_string_buffer(64)
    d.FDwfEnumDeviceName(i, s); print(i, s.value.decode(), end=" ")
    d.FDwfEnumSN(i, s); print("SN", s.value.decode())
