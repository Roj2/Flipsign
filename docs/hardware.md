# Hardware

The interactive wiring diagram is in [circuit.html](circuit.html). Download it and open it in a
browser.

## Parts

### Computing and display

| Part | Spec |
|---|---|
| Raspberry Pi 5B | 2 GB, Raspberry Pi OS Bookworm 64-bit |
| microSD | 32 GB, Class 10 A1 |
| Pi power supply | 5 V 5 A USB-C (27 W), the official one |
| HDMI cable | Micro-HDMI to HDMI (the Pi 5 has micro-HDMI) |
| ESP32 | ESP32-WROOM-32 DevKit, 38-pin, USB-C, CP2102 USB chip |
| Monitor | RTK M0156-KS 15.6" IPS, 1920×1080 @ 60 Hz, HDMI |
| RTC battery (recommended) | ML1220 with JST lead, for the Pi 5's J8 connector |

### Motor and drive

| Part | Spec |
|---|---|
| DC gear motor | JGB37-520, 12 V, 60 RPM |
| Motor driver | L298N dual H-bridge, 2 A per channel, with heatsink |
| Pulleys and belt | GT2 kit 60T (8 mm bore) + 20T (6.35 mm bore), 610 mm belt |
| Shaft adapter | 8 mm to 20 mm bore, for the large pulley |
| Pivot shaft | 20 mm stainless rod, 50 cm |
| Bearings | 2× UCP204 pillow block, 20 mm bore |
| Limit switches | 2× KW12-3 micro switch with lever |

### Power and enclosure

| Part | Spec |
|---|---|
| Main supply | 12 V 5 A (60 W) |
| Buck converters | LM2596, 12 V → 5 V, 3 A |
| Frame | 25×25 mm aluminium angle, corner brackets, 20 mm shaft collars |
| Enclosure | ABS project box, about 200×150 mm |
| Misc | Dupont jumpers, M3/M4 screws, zip ties, heat shrink |

## Wiring

> The ESP32 is 3.3 V logic. Never put a 5 V signal on its pins. The Pi's UART is 3.3 V too, so the
> two connect directly.

### Pi ↔ ESP32 (UART)

| Pi 5 | Wire | ESP32 |
|---|---|---|
| GPIO14 TXD (pin 8) | orange | GPIO16 (Serial2 RX) |
| GPIO15 RXD (pin 10) | purple | GPIO17 (Serial2 TX) |
| GND | grey | GND |

The sketch uses `Serial2` on GPIO16/17 and keeps the USB `Serial` port for debug messages. Earlier
notes wired the Pi to TX0/RX0 (GPIO1/3); that clashes with the USB port, so use 16/17.

### ESP32 → L298N

| ESP32 | L298N | Function |
|---|---|---|
| GPIO25 | IN1 | Direction A |
| GPIO26 | IN2 | Direction B |
| GPIO27 | ENA | Speed (PWM, `analogWrite` 200 of 255) |
| GND | GND | Common ground with the 12 V supply |

On the DevKit V1 these are pins 9, 10 and 11 from the top on the right side.

### L298N → motor and power

| L298N | Connects to |
|---|---|
| +12V | 12 V supply + |
| GND | 12 V supply − and ESP32 GND |
| 5V out | Not used |
| OUT1 | Motor **red** (M+) |
| OUT2 | Motor **white** (M−) |

> On the JGB37-520 the black wire is the encoder's ground, not the motor's. M− is white.

### Limit switches (planned)

| Switch | ESP32 | Purpose |
|---|---|---|
| OPEN position | GPIO34 | Stop the motor when the sign is fully open |
| CLOSED position | GPIO35 | Stop the motor when the sign is fully closed |

GPIO34 and 35 are input-only and have no internal pull-ups, so each switch needs an external
pull-up resistor. The current sketch doesn't read them yet; it stops the motor after 2.9 s.

### Pi 5 RTC battery

Plug the ML1220's JST lead into **J8** on the Pi 5. It keeps the clock running through power cuts,
so the schedule still fires on time when the phone hasn't synced the clock yet.

GPIO21/22 on the ESP32 were reserved for a DS3231 RTC. It isn't used: the schedule runs on the Pi.
