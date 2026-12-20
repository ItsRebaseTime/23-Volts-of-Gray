# Twinkly TWS600STP: powerline LED protocol (from capture)

All of this comes from Analog Discovery 3 captures on the two LED outputs of the author's own controller
(10x probes, ground at the 24 V supply negative, LEDs connected), with colors set through the
controller's local API. Source of each claim is "capture". Nothing is from firmware disassembly.
Raw capture data is not committed (see the README). Decoder: `tools/decode_pk.py`.

## Physical layer (capture, high confidence)
- Each LED output wire idles at about **23.2 V** (rail) and is pulled down to about **10.1 V** for data.
  The swing is about 13 V. It does not go to 0 V.
- Both outputs carry the same kind of stream concurrently, each of 300 LEDs.
- Time resolution used: 50 ns (20 MS/s). Values below are +-0.1 us.

## Symbols (capture, high confidence)
Each symbol is a HIGH time followed by a LOW (about 10 V) time:

| Symbol | HIGH | LOW |
|---|---|---|
| bit `0` | 5.2 us | 2.8 us |
| bit `1` | 5.2 us | 5.2 us |
| marker `M` | 3.2 us | 10.3 us |

## Packet (capture, high confidence)
One marker, then 35 bits:

| Bits | Field |
|---|---|
| 2 | start, always `11` |
| 9 | LED address 1..300, **LSB first** |
| 8 | red, **LSB first**, linear 0..255 |
| 8 | green, LSB first |
| 8 | blue, LSB first |

Verified on 50 packets: start bits always `11`, data equal to the requested RGB in every case,
and consecutive packets have consecutive addresses. Values tested include 0, 1, 2, 4, 16, 64, 128, 254 and 255.

Correction from the 6 s stream capture: the address field runs **1..300**, not 0..299.
Per-packet period is about 338 us (321 us min), so 300 packets are about 101.5 ms.

## Frame structure (6 s record at 5 MS/s, 59 frames, medium confidence)
- A frame is 300 LED packets (addresses 1..300 in order) plus one extra packet at the start.
  Frame period is about 101.5 ms, about 9.85 fps, which matches the controller's reported 9.8 fps.
- Frame start: the first start bit of the first packet is stretched. Its HIGH lasts **70 to 76 us**
  instead of 5.2 us (LOW is still 5.2 us). Treat this as a frame sync or latch.
- The extra packet alternates between two forms on every other frame:
  - Form B: the normal address-1 packet with the stretched start bit, carrying the real RGB for LED 1.
  - Form A: a packet with a stretched first start bit, second start bit `0`, a constant 9-bit field and
    24 data bits that never change. Read LSB first this is address field 31 and bytes AA 5A A9.
    Meaning unknown (probably a command or sync word). It appears in every other frame, followed by
    the normal address-1 packet.
- Both outputs transmit the same packet rate. In earlier captures output 2 trailed output 1 by about two packets.

## Power-up (gated record at 5 MS/s after a 24 V power cycle, CH1 only, medium confidence)
- After the supply returns, the line sits at about 0 V for about 70 ms, then at about 9.8 V (the "low" level)
  for about 40 ms, then data starts about 0.12 s after the return. No other phase was seen.
- The first symbol has a 1.7 ms HIGH, then normal packets follow at once: same symbols, same 35-bit packets.
  There is **no address-assignment or enumeration phase on the line**, so LED addresses 1..300 are
  already stored in the LEDs and WLED can stream packets straight away.
- The frame-sync pulse (stretched first start bit) is about 130 to 150 us in the first 1.2 s after
  power-up, then about 70 to 83 us. Frame period is about 92 to 98 ms at first, about 101.5 ms later.
  The exact sync length is probably not critical, but this is not tested.
- The effect that was running (colors) was visible in the data as it ramped up after power-up.
- One short burst of irregular symbols about 1.78 to 1.82 s after the return was not examined. It may be a capture glitch.

## Power control (API off/on test, no power cycling, high confidence)
- Setting the LED mode to `off` through the local API: the data stream continues for about 1 s, then both outputs
  drop to 0 V (within 1.6 s) and stay there. The LED power is switched off by the controller.
- Setting the mode back to a color (even black, 0,0,0): the line first sits at about 9.8 V with no data,
  then the 23 V / 10 V data stream is back within about 0.5 s. Black keeps power on and sends all-zero packets.
- Both outputs behave identically, so they may share one enable or two enables driven together.
- This is consistent with a power enable pin on the ESP32 (not yet identified).

## ESP32 side: GPIO22 (probe on the module pin, 1x, with the LED line on channel 1; high confidence)
- GPIO22 is a **data output**. It swings 0 to 3.25 V and carries the same packets as the LED line (the capture
  matched address 235 on both, edge counts equal), but with logic-level timing taken straight from the
  controller's factory parameters (boot log, ns):

  | Symbol | HIGH | LOW | factory parameters |
  |---|---|---|---|
  | bit 0 | 4.0 us | 4.0 us | `t0h` 4000, `t0l` 4000 |
  | bit 1 | 4.0 us | 6.5 us | `t1h` 4000, `t1l` 6500 |
  | marker | 2.0 us | 11.5 us | `tendh` 2000, `tendl` 11500 |

- The LED line is the same waveform, same polarity, with the HIGH time stretched by about 1.2 us
  (4.0 to 5.2, 2.0 to 3.2) and the LOW shortened by the same amount. That is the delay of the power stage.
- Packets seen on GPIO22 and on the probed LED line had the same address but different RGB and different times,
  so GPIO22 drives the **other** output from the one channel 1 was on (unconfirmed; effect mode gives different
  colors per output).
- When the mode is `off`, GPIO22 keeps sending for about 1 s, then idles **high (3.2 V)** as the line drops to 0 V.
  So GPIO22 is not the power-enable pin.
- Note: probe 2 lost contact intermittently (one sample in about ten read flat 0 V).

## ESP32 side: GPIO23 (high confidence)
- GPIO23 is the data output for the **same output as the LED line probed on channel 1**. Edge counts matched exactly in
  every working sample (for example 1907 vs 1907, 1793 vs 1793). Symbol timing is identical to GPIO22
  (4.0/4.0, 4.0/6.5, 2.0/11.5 us).
- Delay GPIO to line, fixed with no jitter at 20 MS/s: **rising edge +100 ns, falling edge +1.4 us**.
  Same polarity: GPIO high gives line 23 V, GPIO low gives line about 10 V.
- Idle level of both GPIO22 and GPIO23 is **high (3.2 V)** when the LEDs are off and the line is at 0 V.
- So GPIO22 and GPIO23 are the two data outputs, one per LED output (300 LEDs each).
  The falling-edge delay explains why the line's low time is 1.2 to 1.4 us shorter than the GPIO's.
- Still unknown: which of the two is "output 1" and which wire pair on the board each one drives.

## ESP32 side: GPIO19 = LED power enable (high confidence; clean 2 MS/s recording of line + pin, 0 lost samples)
- GPIO19 is high (3.22 V) while the LEDs are powered and low (0 V) when off. Active high.
- **Off:** after the `off` API command the controller keeps sending data for about 1.2 to 1.3 s (command to
  enable fall measured 1269 ms, host-side +-20 ms), then GPIO19 falls. The LED line goes from data to 0 V
  in under 0.2 ms after GPIO19 falls (one short -2.3 V undershoot sample). The last data edge is at the
  same instant as the enable fall. GPIO22/23 then idle high.
- **On:** GPIO19 rises about 106 ms after the command. The line jumps to about 9.8 V at the same instant
  (within 10 us) with no data. The first data edge comes exactly **50 ms** (49.98 ms) after GPIO19 rises.
- So the line has a gated base level of about 10 V (enable high), and data switches it to about 23 V.
- GPIO18 is constant high and GPIO21 constant low through the off/on test, so neither is part of the power switching.
  The author suspects they drive the status RGB LED (18 = blue on, 21 = another color off). Unconfirmed.
- GPIO4, 5, 16, 18 are constant high and 21 constant low in every state; none of them is part of the power switching. All eight outputs listed in the boot log are now probed.

## Pin map so far (controller TWS600STP, ESP32 module pins)
| GPIO | Function |
|---|---|
| 22 | data, one LED output (300 LEDs), 3.3 V, idles high |
| 23 | data, the other LED output (300 LEDs), 3.3 V, idles high |
| 19 | LED power enable, active high |
| 21 | constant low (unused or held low). Hypothesis from the author: another color of the status RGB LED, currently off |
| 4 | constant high (3.23 V in all states, solid contact). Not part of the LED power switching |
| 16 | constant high (3.21 V, tiny dips to 3.13 V on some samples). Not part of the LED power switching |
| 5 | constant high (3.23 V in all states, solid contact). Not part of the LED power switching. GPIO5 is also an ESP32 boot strapping pin. Possibly another status LED channel |
| 18 | constant high (3.23 V in all states). Hypothesis from the author: status RGB LED, blue channel (the blue LED is on). Not yet confirmed by changing the LED state |

## Instrument note
Early captures sometimes read the LED line about 11x too small because the AD3 starts acquiring before the
input relays settle. Fixed with a 0.25 s settle delay in `tools/ad3.py`. Decoding was unaffected (relative thresholds),
but absolute voltages carry about 2% uncertainty (23.3 V at range 50 V, 23.8 V at range 100 V).

## Not yet known
- Whether the sync length matters to the LEDs, and what the fixed `AA 5A A9` packet is for.
- Whether there is a frame gap or sync between the 300 packets, and its length.
- Whether LEDs ever send data back, and any checksum (none seen in the 11 header bits).
- White channel: the controller reports RGB only (3 bytes per LED), so no white byte was seen.
- Output stage topology (how 23 V to 10 V is produced) needs the PCB.
- Behaviour when the effect is running (rates, whether addresses are always sent in order).
