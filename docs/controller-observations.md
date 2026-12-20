# Controller observations (model TWS600STP, firmware 2.11.0)

Sources: a passive UART log at 115200 baud, read-only `GET /xled/v1/gestalt` on the author's own controller, and
the eFuse summary read through the chip's normal serial bootloader. Nothing here comes from disassembly or
decryption of vendor firmware. Device identifiers (serial number, UUID, MAC address, Wi-Fi details, network
addresses) are intentionally left out.

## Hardware
- ESP32-D0WD-V3 rev 3.0, 8 MB flash (JEDEC ID 0x204017), ESP-IDF v3.3.6 (as printed at boot).
- Flash encryption and secure boot v1 are enabled and the key blocks are read-protected (eFuse summary).
  A flash read over the serial bootloader therefore returns ciphertext only.
- GPIOs configured as outputs at boot (log): 4, 5, 16, 18, 19, 21, 22, 23. Inputs: 34, 35.
  See [protocol.md](protocol.md) for what each output does.

## LED parameters printed at boot (log)
| Field | Value |
|---|---|
| number_of_leds / max_supported_leds | 600 / 600 |
| output 1 / output 2 | start 0 size 300 / start 300 size 300 (outputs 3 and 4 size 0) |
| led_color_profile | RGB |
| bytes_per_led | 3 |
| led_type / leddrv / wire_type | 19 / 5 / 1 |
| hardware_version / product_version | 308 / 552 |
| fw_family | M |
| i2s_sample_rate | 7250 |
| t0h, t0l, t1h, t1l | 4000, 4000, 4000, 6500 |
| tendh, tendl | 2000, 11500 |
| clone_mask / led_id / max_brightness | 2 / 0 / 255 |

- The six timing values are **nanoseconds**. The oscilloscope confirmed them: they match the logic-level pulse
  widths on the data GPIOs exactly (4.0 / 4.0 / 4.0 / 6.5 / 2.0 / 11.5 microseconds).
- `/gestalt` reports `frame_rate` 8.75 fps and `measured_frame_rate` about 9.8 fps for 600 LEDs.
  The scope measured 9.85 fps.
- The meaning of `i2s_sample_rate`, `leddrv`, `led_type` and `clone_mask` is not known.
