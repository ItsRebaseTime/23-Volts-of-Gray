#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Draw the UNTESTED draft driver stage (one output channel) to docs/hardware/driver-channel.svg.
Needs: pip install schemdraw   Run from the repo root."""
import schemdraw
import schemdraw.elements as e

d = schemdraw.Drawing(unit=3, fontsize=11)
d.config(lw=1.5, bgcolor='white')
RAIL, GND, LY = 9.0, -1.0, 3.0
XR = 20.2                                     # right end of the rails


def T(x, y, s, ha='left'):
    """Free text label at (x, y)."""
    global d
    d += e.Label().at((x, y)).label(s, halign=ha, valign='center')


def W(*pts):
    """Polyline of wires through the given points."""
    global d
    for a, b in zip(pts, pts[1:]):
        d += e.Line().at(a).to(b)


def dot(x, y):
    global d
    d += e.Dot().at((x, y))


# rails
d += e.Dot(open=True).at((0, RAIL)); T(-0.2, RAIL, '+24 V (fused)', 'right')
W((0, RAIL), (XR, RAIL))
W((0, GND), (XR, GND))
d += e.Ground().at((0, GND))

# Q1: high-side P-MOSFET (gate left, source up, drain down)
GY = 6.2
q1 = e.PFet().reverse().at((10, GY)).anchor('gate')
d += q1
sx = q1.source.x
W(q1.source, (sx, RAIL)); dot(sx, RAIL)
W(q1.drain, (sx, LY)); dot(sx, LY)
T(sx + 0.4, 7.8, 'Q1\nP-MOSFET\n40 V+, <50 mΩ')

# gate net G
GX = 7.0
W(q1.gate, (GX, GY)); dot(GX, GY)
d += e.Resistor().at((GX, RAIL)).to((GX, GY)); dot(GX, RAIL)
T(GX - 0.45, 7.6, 'R1 270 Ω\n(1 W)', 'right')
DY = 3.6
d += e.Zener().at((GX, DY)).to((GX, GY))
T(GX + 0.7, 4.9, 'Dz 12 V')
d += e.Capacitor().at((GX - 2.4, GY)).to((GX - 2.4, DY))
T(GX - 2.85, 4.9, 'Cs 1 nF', 'right')
W((GX, GY), (GX - 2.4, GY)); W((GX, DY), (GX - 2.4, DY)); dot(GX, DY)
m2 = e.NFet().theta(0).reverse().at((GX, DY)).anchor('drain')
d += m2
W(m2.source, (m2.source.x, GND)); dot(m2.source.x, GND)
T(GX + 0.5, 1.3, 'M2\nlogic-level\nN-MOSFET')

# DATA goes straight to M2; R3 keeps Q1 off while the ESP32 pin floats (reset, boot)
gy = DY - 2.1
W((0.6, gy), (m2.gate.x - 0.0, gy)); T(0.4, gy, 'DATA 3.3 V', 'right')
W((m2.gate.x, gy), m2.gate); dot(m2.gate.x - 0.0, gy)
d += e.Resistor().at((m2.gate.x - 1.3, gy)).to((m2.gate.x - 1.3, GND)); dot(m2.gate.x - 1.3, gy); dot(m2.gate.x - 1.3, GND)
T(m2.gate.x - 1.65, 0.7, 'R3 100 k\n(pull-down)', 'right')

# regulator box (shared between both channels)
rx0, rx1, ry0, ry1 = 14.8, 17.6, 5.0, 7.0
W((rx0, ry0), (rx1, ry0), (rx1, ry1), (rx0, ry1), (rx0, ry0))
T((rx0 + rx1) / 2, 6.0, '24 V → 10.5 V\nbuck, EN pin', 'center')
vx = rx0 + 0.7
W((vx, RAIL), (vx, ry1)); dot(vx, RAIL); T(vx + 0.2, 7.9, 'VIN')
W((rx0, 6.0), (rx0 - 0.9, 6.0)); T(rx0 - 1.0, 6.0, 'EN 3.3 V', 'right')
gx = rx1 - 0.7
W((gx, ry0), (gx, 4.4)); d += e.Ground().at((gx, 4.4))
# D1: regulator rail to LINE (diode-OR with Q1)
d += e.Schottky().at((vx, ry0)).to((vx, LY))
T(vx + 0.45, 3.5, 'D1 Schottky')
T(vx + 0.2, 4.7, '10.5 V')
# Cout: local reservoir that supplies the load step when D1 takes over from Q1
W((vx, 4.7), (vx - 1.5, 4.7)); dot(vx, 4.7)
d += e.Capacitor().at((vx - 1.5, 4.7)).to((vx - 1.5, 3.7)); d += e.Ground().at((vx - 1.5, 3.7))
T(vx - 2.0, 4.2, 'Cout\n47 µF + 1 µF', 'right')
dot(vx, LY)
W((sx, LY), (19.4, LY))

# bleed resistor, TVS, connector
d += e.Resistor().at((12.0, LY)).to((12.0, GND)); dot(12.0, LY); dot(12.0, GND)
T(12.35, 1.0, 'R2 10 k\n(bleed)')
d += e.Zener().at((18.4, GND)).to((18.4, LY)); dot(18.4, LY); dot(18.4, GND)
T(18.0, 1.0, 'TVS\n30 V', 'right')
d += e.Dot(open=True).at((19.4, LY)); T(19.9, LY, 'LINE\n→ LED string (+)')
d += e.Dot(open=True).at((19.4, GND)); T(19.9, GND, 'LED string\nreturn (−)')
W((18.4, GND), (19.4, GND))

d.save('docs/hardware/driver-channel.svg')
print('written')
