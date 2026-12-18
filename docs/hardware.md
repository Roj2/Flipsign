# Hardware

![The finished sign showing OPEN, and after a flip showing CLOSED](images/sign-open-closed.webp)

The sign is a 15.6" monitor hanging from an arm on a monitor pole. A gear motor on top of the pole
turns the monitor on its shaft through a GT2 belt, and the screen switches between the OPEN and
CLOSED videos. Everything else sits in one weatherproof box next to it.

![How the motor turns the monitor](images/mechanism.svg)

## Parts (as built)

| Part | What was used |
|---|---|
| Computer | Raspberry Pi 5, 2 GB, with the active cooler, Raspberry Pi OS Bookworm 64-bit |
| microSD | Lexar 32 GB |
| Motor controller | ESP32 DevKit, 38-pin, USB-C (ESP-WROOM-32, CP2102 USB chip) |
| Motor driver | L298N dual H-bridge module |
| Motor | JGB37-520 gear motor, 12 V, 60 RPM, with encoder (encoder not used) |
| Drive | GT2 timing pulleys, 20T on the motor and 60T on the monitor shaft, 610 mm GT2 belt |
| Display | 15.6" portable monitor, 1920×1080 IPS, mini-HDMI and USB-C |
| Stand | Monitor pole with a clamp-on arm; the monitor hangs from a vertical shaft at the arm's end |
| Power | BAVIN PC1083 mini DC UPS on the 220 V mains (DC 12 V, DC 5 V and USB 5 V out; 10,400 mAh battery). The only supply |
| Enclosure | ZJW IP65 junction box, 255×200×80 mm |
| Wiring | Dupont jumpers, a barrel-plug pigtail for the 12 V, a barrel-to-USB-C lead for the Pi, a cut USB-C cable for the ESP32 |

The UPS is there on purpose instead of a plain supply with several outputs: it is the emergency
power system. When the mains drops, its battery keeps the Pi, the ESP32 and the motor running, so
the sign stays up, the clock keeps time and the schedule still fires. It is also the only power
supply: one plug into the wall, no other power bricks.

## Wiring

![FlipSign wiring](images/wiring.svg)

> The ESP32 is 3.3 V logic and so is the Pi's UART, so the two connect directly. Never put 12 V or
> 5 V on a GPIO pin.

### Pi ↔ ESP32 (UART)

| Pi 5 | Wire | ESP32 |
|---|---|---|
| pin 8, GPIO14 TXD | orange | GPIO16 (Serial2 RX) |
| pin 10, GPIO15 RXD | purple | GPIO17 (Serial2 TX) |
| pin 6, GND | grey | GND |

![Grey, orange and purple jumpers on the Pi's pins 6, 8 and 10](images/pi-uart-header.webp)

![The same three jumpers on the ESP32: GND, G16 and G17](images/esp32-uart-pins.webp)

The sketch uses `Serial2` on GPIO16/17 and keeps the USB `Serial` port for debug messages. Older
notes and the first circuit drawing used TX0/RX0 (GPIO1/3); those pins are shared with the USB
port, so use 16/17.

### ESP32 → L298N → motor

| ESP32 | L298N | Function |
|---|---|---|
| GPIO25 | IN1 | Direction A |
| GPIO26 | IN2 | Direction B |
| GPIO27 | ENA | Speed (PWM, `analogWrite` 200 of 255) |
| GND | GND terminal | Common ground |

| L298N | Connects to |
|---|---|
| +12V terminal | UPS DC 12 V (+) |
| GND terminal | UPS DC 12 V (−) and ESP32 GND |
| +5V terminal | ESP32 power, through the cut USB-C cable (see Power) |
| OUT1 | Motor **red** (M+) |
| OUT2 | Motor **white** (M−) |

Take the jumper cap off ENA so the ESP32's PWM sets the speed.

> On the JGB37-520 the black wire belongs to the encoder, not the motor. M− is white. The encoder's
> other wires (yellow, green, blue) stay unconnected.

![L298N with the three control jumpers, the 12 V pigtail and the ESP32 ground](images/l298n-wiring.webp)

### Power

Everything runs off the UPS, which is the only thing plugged into the wall.

| From | To |
|---|---|
| UPS DC 12 V barrel | L298N +12V / GND |
| UPS DC 5 V barrel | Pi 5 USB-C, through a barrel-to-USB-C lead |
| UPS USB 5 V (2 A) | Monitor USB-C power |
| L298N +5V terminal | ESP32 USB-C, through a white USB-C cable cut open: its 5 V wire on +5V, its ground on GND |

The ESP32 draws very little, so the L298N's on-board 5 V regulator powers it from the motor's
12 V. That leaves the UPS's USB port free for the monitor, which takes its picture from the Pi's
micro-HDMI 0. Keep the 5V-enable jumper on the L298N in place: it turns that regulator on, and
it's only safe with 12 V or less on the +12V terminal.

Two limits to know about:

- The Pi 5 wants 5 V 5 A. On a smaller 5 V supply it runs, but it limits its USB ports and may
  warn about under-voltage. If it reboots under load, use the official 27 W supply.
- The UPS's 12 V output is rated about 1 A on this model. That is enough to turn the monitor, but a
  heavier sign or a stalled motor can trip it.

![Inside the box: UPS, ESP32, L298N and Pi 5](images/enclosure.webp)

## Motor timing

The motor runs for 2.9 s on OPEN and 2.9 s in reverse on CLOSE, at PWM 200. That time was tuned on
the built sign. With a different
belt, pulley or monitor, change `MOTOR_TIMEOUT` in the sketch until one run turns the monitor
exactly as far as you want.

There are no limit switches: the motor stops on time, not on position. The ESP32's GPIO34 and 35
are free for them; both are input-only with no internal pull-ups, so each switch needs an external
pull-up resistor.

## Pi 5 clock battery (optional)

An ML1220 battery on the Pi 5's **J8** connector keeps the clock through a full power loss. With
the UPS it's rarely needed, and the page sets the clock from the phone anyway.
