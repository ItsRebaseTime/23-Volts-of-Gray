# 23 Volts of Gray

Reverse-engineering the powerline LED protocol of a Twinkly Pro controller, so that its 2-wire LEDs can one day be
driven by [WLED](https://kno.wled.ge).

> **Status: research notes and measurement tools.** The signal format, timing and power sequencing are decoded.
> The power stage between the ESP32 and the LEDs is not documented yet, and the WLED bus type is not written yet.

## Contents

1. [Disclaimer](#disclaimer)
2. [Summary](#summary)
3. [Background and goal](#background-and-goal)
4. [Hardware under test](#hardware-under-test)
5. [What was done, and why](#what-was-done-and-why)
6. [Findings](#findings)
7. [Reproducing the measurements](#reproducing-the-measurements)
8. [Repository layout](#repository-layout)
9. [Open questions and roadmap](#open-questions-and-roadmap)
10. [Safety](#safety)
11. [License](#license)

## Disclaimer

- This is an independent, unofficial hobby project. It is **not affiliated with, endorsed by or connected to**
  Twinkly or its owners. "Twinkly" and any other product or company names are trademarks of their respective owners
  and are used here only to say which product was studied.
- All measurements were made on hardware owned by the author, for the purpose of making it work with open-source
  software.
- The project works only from signals that can be observed from outside the device (voltages, serial log output and
  the controller's local API). **This repository contains no vendor firmware, no flash images, no application
  packages, no keys or credentials and no device identifiers**, and it will not accept any.
- Everything is provided as is, without warranty. You use it at your own risk. See [Safety](#safety).

## Summary

| Question | Answer | Confidence |
|---|---|---|
| What does the LED line look like? | About 23 V when high and about 10 V when low. It never goes to 0 V while on. | High |
| How is a bit coded? | By the length of the low time after a fixed 5.2 µs high time (2.8 µs = 0, 5.2 µs = 1). | High |
| What is in a packet? | One packet per LED: 2 start bits, a 9-bit address (1 to 300), then 8-bit R, G, B. All LSB first. | High |
| How long is a frame? | About 101.5 ms (9.85 fps) for 300 LEDs per output. Both outputs run in parallel. | High |
| Is there a setup phase? | No. Frames start 50 ms after the power enable goes high. The LEDs keep their addresses. | Medium |
| Which ESP32 pins matter? | GPIO22 and GPIO23 (data, one per output) and GPIO19 (power enable). | High |
| How are the two voltage levels made? | Not known yet. Needs the board's power stage. A draft circuit that reproduces the measured levels and edges in simulation is in [docs/hardware/](docs/hardware/driver-schematic.md) (untested on real LEDs). | n/a |

## Background and goal

Twinkly Pro lights use two wires per LED string, with no separate data wire: the data rides on the power line. The
goal is to understand that signal well enough to produce it from a normal ESP32 running WLED, which has
effects, segments, 2D mapping and a large ecosystem, instead of the original app only.

The controller cannot simply be reflashed. Its ESP32 has flash encryption and secure boot enabled, so custom
firmware would not boot on it. That led to the approach used here: treat the controller as a black box and measure
what it does.

![diagram](docs/diagrams/readme-1.png)

<details><summary>Mermaid source</summary>

```mermaid
flowchart LR
    A[Read chip and eFuse state<br/>read-only] --> B{Flash readable?}
    B -- "No: encrypted, secure boot on" --> C[Black-box approach]
    C --> D[Serial boot log<br/>LED parameters]
    C --> E[Local HTTP API<br/>LED count and format]
    C --> F[Oscilloscope on the LED outputs]
    F --> G[Known colors<br/>decode the bits]
    G --> H[On / off / power-up sequences]
    H --> I[Probe ESP32 pins<br/>find data and enable]
    I --> J[WLED bus type<br/>planned]
```

</details>

## Hardware under test

| Item | Detail |
|---|---|
| Controller | Twinkly Pro, model TWS600STP, firmware 2.11.0 |
| LEDs | 600 RGB (2 outputs of 300), 2-wire, powered at 24 V |
| Controller MCU | ESP32-D0WD-V3 rev 3.0, 8 MB flash |
| Bench | Digilent Analog Discovery 3 with 10x / 1x probes, a USB-UART adapter, a PC |

Only one unit was measured. Other models and firmware versions may differ.

## What was done, and why

1. **Identified the chip, read-only.** The chip ID and eFuse summary were read through the ESP32's normal serial
   bootloader. *Why:* to find out whether the firmware could be studied directly. It cannot: flash encryption and
   secure boot are on, and the key blocks are read-protected, so a flash read only returns ciphertext.
2. **Kept a private backup of the raw flash.** Two full reads were compared byte for byte. *Why:* so the original
   state can always be restored if an experiment ever goes wrong. The backup is device-specific and encrypted, and
   is **not** part of this repository (`dump/` is git-ignored).
3. **Watched the serial boot log.** *Why:* the controller prints its own LED parameters at boot, including the six
   timing values later confirmed on the oscilloscope. See [docs/controller-observations.md](docs/controller-observations.md).
4. **Queried the controller's local API (read-only calls plus on/off and color commands).** *Why:* to learn the LED
   count and pixel format, and to be able to set known colors while measuring. The API is documented by the
   community at [xled-docs](https://xled-docs.readthedocs.io/).
5. **Probed the two LED outputs with the oscilloscope.** *Why:* the data is on the power line, so the only way to
   see it is to measure it. Probes were set to 10x with grounds on the supply negative.
6. **Swept known colors and levels, then decoded.** *Why:* setting a known color and seeing which bits change is the
   quickest way to learn the packet layout. Values such as 1, 2, 4, 16, 64, 128, 254 and 255 per channel, and
   all-zero and all-one frames, gave the bit order and the address field.
7. **Recorded the power-up and the on/off transitions.** *Why:* to learn whether the LEDs need a setup sequence and
   how the power is switched.
8. **Probed the ESP32 pins one at a time while toggling the LEDs on and off.** *Why:* to find which pins are the
   data lines and which one gates the LED power. The pin that changes when the LED power does is the enable.
9. **Checked the instrument.** *Why:* early captures sometimes read the line about 11 times too small. The cause
   was the scope starting before its input relays had settled. It is fixed in [tools/ad3.py](tools/ad3.py)
   with a settle delay. Decoding was never affected, since it uses relative thresholds.

## Findings

The full details with confidence levels are in [docs/protocol.md](docs/protocol.md). Timings below are
measured, with about 0.1 µs uncertainty.

### Signal levels and symbols

Data is a series of symbols. Each symbol is a high time followed by a low time. On the ESP32 pin the signal is 3.3 V
logic. On the LED line it is about 23 V (high) and about 10 V (low), with the same polarity and about 1.3 µs of
extra delay on the falling edge.

| Symbol | ESP32 pin high / low | LED line high / low | Boot-log parameters (ns) |
|---|---|---|---|
| bit 0 | 4.0 µs / 4.0 µs | 5.2 µs / 2.8 µs | `t0h` 4000, `t0l` 4000 |
| bit 1 | 4.0 µs / 6.5 µs | 5.2 µs / 5.2 µs | `t1h` 4000, `t1l` 6500 |
| marker | 2.0 µs / 11.5 µs | 3.2 µs / 10.3 µs | `tendh` 2000, `tendl` 11500 |

The charts below show one symbol each. The time axis units are **tenths of a microsecond** (the number 40 means
4.0 µs). The ESP32 pin rises 0.1 µs before the line and falls about 1.4 µs before it.

![diagram](docs/diagrams/readme-2.png)

<details><summary>Mermaid source</summary>

```mermaid
gantt
    title Bit 0 (axis in tenths of a microsecond)
    dateFormat x
    axisFormat %L
    section ESP32 pin (3.3 V)
    HIGH 4.0 us :active, g0h, 0, 40ms
    LOW 4.0 us  :done, g0l, after g0h, 40ms
    section LED line (23 V and 10 V)
    HIGH 5.2 us :active, l0h, 1, 52ms
    LOW 2.8 us  :done, l0l, after l0h, 28ms
```

</details>

![diagram](docs/diagrams/readme-3.png)

<details><summary>Mermaid source</summary>

```mermaid
gantt
    title Bit 1 (axis in tenths of a microsecond)
    dateFormat x
    axisFormat %L
    section ESP32 pin (3.3 V)
    HIGH 4.0 us :active, g1h, 0, 40ms
    LOW 6.5 us  :done, g1l, after g1h, 65ms
    section LED line (23 V and 10 V)
    HIGH 5.2 us :active, l1h, 1, 52ms
    LOW 5.2 us  :done, l1l, after l1h, 52ms
```

</details>

![diagram](docs/diagrams/readme-4.png)

<details><summary>Mermaid source</summary>

```mermaid
gantt
    title Marker (axis in tenths of a microsecond)
    dateFormat x
    axisFormat %L
    section ESP32 pin (3.3 V)
    HIGH 2.0 us  :active, gmh, 0, 20ms
    LOW 11.5 us  :done, gml, after gmh, 115ms
    section LED line (23 V and 10 V)
    HIGH 3.2 us  :active, lmh, 1, 32ms
    LOW 10.3 us  :done, lml, after lmh, 103ms
```

</details>

### Packet

Each LED gets one packet: a marker followed by 35 bits. Every field is sent **least significant bit first**.

![diagram](docs/diagrams/readme-5.png)

<details><summary>Mermaid source</summary>

```mermaid
flowchart LR
    M["marker<br/>3.2 / 10.3 µs"] --> S["start<br/>2 bits<br/>always 11"]
    S --> A["address<br/>9 bits<br/>1 to 300"]
    A --> R["red<br/>8 bits"]
    R --> G["green<br/>8 bits"]
    G --> B["blue<br/>8 bits"]
    B --> N["next marker"]
```

</details>

| Value sent | Bits on the wire (first to last) |
|---|---|
| 0 | `00000000` |
| 1 | `10000000` |
| 2 | `01000000` |
| 128 | `00000001` |
| 255 | `11111111` |

The colors are linear 8-bit values. No checksum was seen in the header bits. About 335 µs per packet, so 300 LEDs
take about 100 ms.

### Frame

Both outputs transmit their own 300 packets in parallel. A frame starts with a stretched first start bit, with the
line held high for about 70 to 83 µs instead of 5.2 µs (about 130 to 150 µs in the first 1.2 s after power-up).
In every other frame an extra fixed packet precedes address 1. Its meaning is not known.

![diagram](docs/diagrams/readme-6.png)

<details><summary>Mermaid source</summary>

```mermaid
flowchart LR
    SYNC["frame start<br/>first start bit stretched to 70 - 83 µs"] --> P1["packet address 1"]
    P1 --> P2["packet address 2"]
    P2 --> DOTS["..."]
    DOTS --> P300["packet address 300"]
    P300 --> SYNC
    X["every other frame:<br/>one extra fixed packet"] -.-> SYNC
```

</details>

### Power sequencing

The ESP32 pin GPIO19 is the LED power enable (active high). Turning on and off through the controller's API gives
this sequence (the timings are host-side, with about 20 ms uncertainty, except where noted):

![diagram](docs/diagrams/readme-7.png)

<details><summary>Mermaid source</summary>

```mermaid
sequenceDiagram
    participant API as Command (on or off)
    participant MCU as ESP32
    participant EN as GPIO19 (enable)
    participant L as LED line
    Note over API,L: Turn on
    API->>MCU: on
    MCU->>EN: high, after about 106 ms
    EN->>L: line steps to about 10 V (no data)
    Note over EN,L: exactly 50 ms
    MCU->>L: first frame starts, 23 V and 10 V pulses
    Note over API,L: Turn off
    API->>MCU: off
    MCU->>L: frames continue for about 1.2 s
    MCU->>EN: low
    EN->>L: line drops to 0 V in under 0.2 ms
```

</details>

Setting black (0, 0, 0) is different from off: the power stays on and the controller keeps sending all-zero frames.

### Which ESP32 pins do what

| GPIO | Function | How it was found |
|---|---|---|
| 22 | Data for one LED output (300 LEDs), idle high | Edges match one output, timing matches the boot log |
| 23 | Data for the other LED output (300 LEDs), idle high | Edge counts equal the probed line, with fixed delays of +100 ns rising and +1.4 µs falling |
| 19 | LED power enable, active high | Changes level exactly when the line goes to 0 V and back |
| 4, 5, 16, 18 | Constant high in every state | No change during on / off tests |
| 21 | Constant low in every state | No change during on / off tests |

Pins 18 and 21 might drive a status LED. That is an untested guess.

### What is between the ESP32 and the LEDs

![diagram](docs/diagrams/readme-8.png)

<details><summary>Mermaid source</summary>

```mermaid
flowchart LR
    PSU["24 V supply"] --> STAGE
    G22["GPIO22 data"] --> STAGE
    G23["GPIO23 data"] --> STAGE
    G19["GPIO19 enable"] --> STAGE
    STAGE["Power stage<br/>(MOSFETs, not yet documented)<br/>makes the 23 V and 10 V levels"] --> O1["LED output 1<br/>300 LEDs"]
    STAGE --> O2["LED output 2<br/>300 LEDs"]
```

</details>

Its behavior is known from outside: a base level of about 10 V while the enable is high, with the data pin
switching the line up to about 23 V, with the delays given above. Its parts and topology are not known.

## Reproducing the measurements

Needs: Python 3 with `numpy`, a Digilent Analog Discovery 3 with the WaveForms runtime installed (it provides
`libdwf`), a USB-UART adapter for the serial log, and your own controller. Everything below is passive or changes
only the LED on/off state and color.

```sh
# from the repository root; raw captures are written to captures/ (git-ignored)
mkdir -p captures
# libdwf needs its Adept runtime on the loader path (this is the Arch package location; yours may differ)
export LD_LIBRARY_PATH=/usr/lib/digilent/adept
python3 tools/ad3_probe.py                         # is the instrument found
XLED_HOST=<controller address> python3 tools/color_sweep.py   # known colors, decode packets
XLED_HOST=<controller address> python3 tools/pin_test.py GPIO23   # off/on test with a pin on channel 2
```

| Tool | Purpose |
|---|---|
| [tools/ad3.py](tools/ad3.py) | Small `libdwf` wrapper for scope captures, with the relay settle delay |
| [tools/xled.py](tools/xled.py) | Minimal client for the controller's local API (state changes only) |
| [tools/decode_pk.py](tools/decode_pk.py), [tools/decode_stream.py](tools/decode_stream.py) | Turn captures into symbols and packets |
| [tools/color_sweep.py](tools/color_sweep.py), [tools/level_sweep.py](tools/level_sweep.py) | Set known colors while capturing and decode them |
| [tools/pin_test.py](tools/pin_test.py) | Off/on test with channel 1 on the LED line and channel 2 on an ESP32 pin |
| [tools/enable_timing.py](tools/enable_timing.py) | Record line and enable around an off/on cycle |
| [tools/powerup_gated.py](tools/powerup_gated.py) | Wait for a power cycle on the line and record the start-up |
| [tools/serial_log.py](tools/serial_log.py) | Passive serial logger (never writes to the port) |

## Repository layout

```
README.md             this file
LICENSE               GNU AGPL-3.0
docs/protocol.md      full protocol notes with confidence levels
docs/controller-observations.md   hardware and boot-log facts
docs/hardware/        untested draft driver stage for a standalone ESP32: schematic, SPICE netlist, simulation
tools/                measurement and decoding scripts
tools/hardware/       scripts that draw the schematic and plot the simulation
dump/                 (git-ignored) private flash backups
captures/             (git-ignored) raw scope captures, large
private/              (git-ignored) logs and other private working files
```

`dump/`, `captures/` and `private/` are listed in `.gitignore` on purpose. They hold device-specific data, large
raw files, or third-party material that does not belong in a public repository.

## Open questions and roadmap

### RGBW strings

- [ ] Capture the LED line of an RGBW string running on its original controller (probes on the LED wires, ground to the supply ground).
  - [ ] Known colors: pure red, green, blue and white, plus black.
  - [ ] A few brightness steps of one channel, to find the bit positions.
  - [ ] Power-up and power-down sequences.
- [ ] Decode the packets and compare them with the RGB format (35 bits: 2 start bits, 9-bit address, R, G, B).
  - [ ] Packet length, position of the white byte, address width.
  - [ ] Symbol timing (bit 0, bit 1, marker, frame sync).
  - [ ] Whether the extra packet seen every other frame on the RGB string is also present.
- [ ] Add the findings to [docs/protocol.md](docs/protocol.md).
- [ ] Extend the WLED bus type for white (new type, 4-byte pixel layout, longer packet) only after the capture confirms the format.

### RGB strings and the WLED bus type

- [x] Add a native WLED bus type that produces the symbol timing above (RMT peripheral, configurable enable pin with the
      50 ms start-up delay). Checked on an RGB string with a scope: color order, power-up gap (about 53 ms with a 50 ms
      relay delay), frame sync, packet decoding and the turn-off drop. The LEDs behave as with the original controller.
- [ ] Last frames before the power drops on turn-off (do the LEDs go dark first?).
- [ ] Find out what the fixed extra packet in every other frame is for, and whether the exact sync length matters.
- [ ] Long-run stability and behavior under Wi-Fi load.
- [ ] Check that all 300 LEDs on both strings light correctly, including the far ends.
- [ ] Settings page: hide the parallel and bit-bang driver choices for this type.
- [ ] Document the power stage (part numbers and topology) from the board.
- [ ] Check other Twinkly Pro models, longer strings and other firmware versions.

### Driver stage for users without the controller

- [x] Draft a compatible power stage for a standalone ESP32 board: [docs/hardware/driver-schematic.md](docs/hardware/driver-schematic.md)
      (simulated only, **untested** on real LEDs).
- [ ] Build and test that stage on a current-limited supply, measure the string current and the LEDs' timing tolerance.

## Safety

The LED line carries **24 V** and the data swings about 13 V. Use proper probes, keep a common ground, never clip a
probe ground onto an LED output wire (the outputs are driven, so a ground clip can short them), and power down
before changing wiring. Do not write to the controller's flash unless you can restore it.

## License

Copyright (C) 2026 ItsRebaseTime and contributors. Licensed under the
[GNU Affero General Public License, version 3 or later](LICENSE).
