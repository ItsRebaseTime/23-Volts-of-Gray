# Standalone LED driver stage (UNTESTED draft)

> **Status: unverified draft.** This circuit was designed from *measured behaviour* of the original controller's
> output (see [protocol.md](../protocol.md)). It is **not** a copy of the original circuit, which has not been traced,
> and it has **not been built or tested on real LEDs**. It was only checked in a circuit simulator with generic
> models and an assumed load. Expect to tune it. Build it first on a **current-limited bench supply** with a
> sacrificial section of the string, never straight onto your only copy of the LEDs.

For people who have the LED string but no working controller: an ESP32 (running a future WLED bus type, or any
code that produces the symbol timing) cannot drive the string directly, because the data is carried as voltage
swings on the **24 V supply wire** of the 2-wire string. This stage turns a 3.3 V logic signal into that swing.

## Contents

1. [What the stage must do](#what-the-stage-must-do)
2. [Block diagram](#block-diagram)
3. [Schematic (one output channel)](#schematic-one-output-channel)
4. [How it works](#how-it-works)
5. [Parts, as specifications](#parts-as-specifications)
6. [Simulation results](#simulation-results)
7. [Two outputs](#two-outputs)
8. [Bring-up procedure](#bring-up-procedure)
9. [Unknowns and risks](#unknowns-and-risks)

## What the stage must do

All numbers are measured on the original controller's LED output with an oscilloscope (details in
[protocol.md](../protocol.md)).

| Quantity | Target | Note |
|---|---|---|
| LINE high | about 23.2 V | essentially the supply voltage |
| LINE low | about 10.1 V | the line never drops to 0 V while the string is on |
| LINE when disabled | 0 V within 0.2 ms | the original removes power completely when the LEDs are "off" |
| Rise | about 0.1 µs behind the logic edge | fast edge |
| Fall | about 1.4 µs behind the logic edge | slow, passive discharge into the load |
| Line high / low widths | bit 0: 5.2 / 2.8 µs, bit 1: 5.2 / 5.2 µs, marker: 3.2 / 10.3 µs | what the LEDs actually see |
| Logic (pin) widths that give the above | bit 0: 4.0 / 4.0 µs, bit 1: 4.0 / 6.5 µs, marker: 2.0 / 11.5 µs | the high time is stretched by about 1.2 µs by the slow fall |
| Enable | LINE power rises about 50 ms before the first data edge | |

The **line** timing is what matters to the LEDs, not the pin timing. If your stage has a different fall delay, change
the pin timing (the WLED bus type should expose the six values) until the *line* widths match the table.

## Block diagram

![diagram](../diagrams/driver-1.png)

<details><summary>Mermaid source</summary>

```mermaid
flowchart LR
    ESP["ESP32<br/>3.3 V logic"] -- "DATA" --> LS["Level shifter<br/>M2 + 12 V zener"]
    ESP -- "ENABLE" --> REG
    LS -- "gate drive<br/>(12 V swing below 24 V)" --> Q1["Q1<br/>high-side P-MOSFET"]
    PSU["24 V supply"] --> Q1
    PSU --> REG["Buck regulator<br/>24 V to 10.5 V<br/>with enable"]
    Q1 -- "23-24 V when data is high" --> LINE(("LINE"))
    REG -- "10.5 V through D1" --> LINE
    LINE --> LEDS["LED string<br/>(2 wires)"]
    LEDS --> RET["Return = supply ground"]
```

</details>

## Schematic (one output channel)

![Driver stage, one channel](driver-channel.svg)

Source: [../../tools/hardware/gen_schematic.py](../../tools/hardware/gen_schematic.py) (draws the SVG with
[schemdraw](https://schemdraw.readthedocs.io/)). A raster copy is in [driver-channel.png](driver-channel.png).
There is no gate chip: DATA drives M2 directly and ENABLE drives only the regulator's enable pin.

## How it works

- **LINE high.** The logic signal turns M2 on. M2 pulls the bottom of the 12 V zener to ground, so the gate of Q1
  sits about 12 V below the 24 V rail and Q1 turns on, connecting LINE to the supply. The 1 nF capacitor across the
  zener passes the fast edge so the gate falls quickly; the zener then holds it at about 12 V (inside the gate
  voltage limits of common P-MOSFETs).
- **LINE low.** M2 turns off, R1 pulls the gate back up to 24 V and Q1 turns off. LINE then falls by discharging
  into the string. When it reaches the regulator voltage minus the Schottky drop, D1 takes over and holds LINE at
  about 10 V. This is why the original's fall is slow and the rise is fast, and R1 together with the gate
  capacitance of Q1 sets the extra delay of the fall (a smaller R1 shortens the stretch).
- **The regulator is always running during data.** Its enable pin is a slow on/off for the whole output, used once at
  power-up and power-down. Nothing toggles it per bit: D1 switches between the two levels by itself, because it
  conducts only when Q1 is off and LINE has fallen to the regulator level. Cout supplies the fast load step.
- **Power off.** `ENABLE` low disables the regulator. With DATA also held low (firmware must do this whenever the
  output is off), M2 and Q1 are off, and R2 and the string discharge LINE. R3 keeps M2 off while the ESP32 pin
  floats during reset and boot, so Q1 cannot switch on by accident. The result is 0 V on the line, which matches the original's "off" state.
  (Sending black, all-zero data, is a different state: the line stays powered.)
  If you do not need a true off state you can tie the regulator enable permanently on, but then LINE idles at
  about 10 V and the string stays powered.
- **Start-up.** Raise `ENABLE`, wait about 50 ms, then start sending frames.

## Parts, as specifications

Values are deliberately given as specifications. Part choice depends on what you can buy and on the current your
string draws, which is **not yet known** (see below).

| Ref | Specification | Why |
|---|---|---|
| Q1 | P-channel MOSFET, Vds at least 40 V, Rds(on) below 50 mΩ at Vgs = -10 V, Vgs max at least ±15 V, in a package that can carry the string current | high-side switch to the 24 V rail |
| M2 | N-channel logic-level MOSFET, Vds at least 40 V, threshold below 2 V | level shifter (the drain sits at 24 V when off) |
| Dz | 12 V zener, 0.5 W | limits the gate drive of Q1 |
| Cs | 1 nF, 50 V ceramic | passes the gate edge around the zener |
| R1 | 270 Ω, 1 W | gate pull-up and sets the fall stretch (about 0.27 W average dissipation in the simulation) |
| D1 | Schottky diode, at least 40 V, rated above the string's low-level current | feeds the 10 V low level into LINE |
| Regulator | buck converter or module, 24 V in, adjustable around 10.5 V out, **with an enable pin that accepts 3.3 V logic (check the datasheet; otherwise add a small transistor)**, rated for at least twice the string current | sets LINE low; adjust so LINE reads about 10.1 V at the output |
| Cout | about 47 µF low-ESR (electrolytic or polymer, 25 V) in parallel with 1 µF ceramic, right at D1's anode | the regulator's control loop is far too slow to follow the microsecond load step when D1 takes over from Q1, so this capacitor supplies it |
| R2 | 10 kΩ | bleed so LINE reaches 0 V when disabled |
| TVS | about 30 V unidirectional | clamps spikes on LINE |
| R3 | 100 kΩ | pull-down on M2's gate, keeps Q1 off while the ESP32 pin floats |
| Fuse | in series with the 24 V input, sized to the supply | protection |

Layout notes: keep the Q1 / M2 / R1 loop small, put a bulk capacitor and a 100 nF ceramic across the 24 V input
near Q1, and keep the LINE and return wires twisted as a pair.

## Simulation results

Netlist: [driver-channel.cir](driver-channel.cir) (ngspice). Plot generator:
[../../tools/hardware/plot_sim.py](../../tools/hardware/plot_sim.py).

![Simulated waveforms](driver-sim.png)

With generic MOSFET models and an **assumed** load (200 Ω in parallel with 10 nF, which are placeholders, not
measurements) the simulation gave:

| Quantity | Simulated | Target |
|---|---|---|
| LINE high | 24.0 V | about 23.2 V (the simulated supply is exactly 24 V and the switch drop is small) |
| LINE low | 10.2 V | about 10.1 V |
| Gate low level of Q1 | 12.3 V | about 12 V |
| Bit 0 line high time (pin high 4.0 µs) | 5.2 µs | 5.2 µs |
| Bit 1 line high time (pin high 4.0 µs) | 5.2 µs | 5.2 µs |
| Marker line high time (pin high 2.0 µs) | 3.2 µs | 3.2 µs |

Widths are measured where the line crosses 16.5 V. R1 was tuned in the simulation to make the fall stretch match,
so the agreement with the targets only shows that the topology *can* reach the right shape. It says nothing about
a real string, whose current and capacitance decide the real fall. The disabled state and start-up were **not**
simulated, and the regulator is modelled as an ideal voltage source, so Cout and the regulator's own response were
not simulated either.

## Two outputs

The original has two independent outputs (two strings of 300 LEDs). Build the channel above twice. The two channels
can share the regulator (rate it for both strings), the fuse and the 24 V input; each needs its own Q1, M2, R1,
Dz, Cs, D1, R2, R3 and TVS, and its own DATA signal. One shared ENABLE is enough.

## Bring-up procedure

1. Build the stage without the LED string. Use a **current-limited bench supply** (start at 24 V, 100 mA limit).
2. With ENABLE low, check that LINE is 0 V. With ENABLE high and DATA low, LINE should sit at the low level
   (about 10 V). With DATA high, LINE should jump to about the supply voltage.
3. Put a scope on LINE (10x probe, ground at the supply negative) and a 3.3 V square wave on DATA. Compare the
   high and low widths to the table above and tune the pin timing (or R1) until the line widths match.
4. **Measure the original string current** if you can (for example the supply current of a working installation
   in a steady colour), then size the regulator, D1, Q1 and the fuse from it with a margin.
5. Connect a short test section if the string is cut; otherwise the full string with the current limit raised
   step by step. Send the protocol's frames: a marker, then 35 bits per packet, as in
   [protocol.md](../protocol.md).
6. Watch the temperature of Q1, R1 and the regulator during a long run at full white.

## Unknowns and risks

- **String current** is unknown. The regulator, D1, Q1 and the fuse cannot be finally sized without it.
- **Timing tolerance** of the LEDs is unknown. The original timing is the only known good reference.
- **Original topology** is unknown. The original has about a dozen MOSFETs near its connectors, which suggests a
  different (possibly better) arrangement, for example a push-pull stage. This draft is the simplest circuit
  found that matches the measured behaviour.
- **Edge ringing and EMC** on long wires are not modelled.
- **Frame sync and the fixed extra packet** (see the open questions in the README) may matter to real LEDs.
- The first power-on of an untested stage can destroy LEDs. Use the current limit.
- This is a hobby design provided as is, without warranty, under the repository licence. Mains-powered supplies
  and 24 V wiring are your responsibility.
