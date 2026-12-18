# FlipSign

**A shop sign that flips itself.** A Raspberry Pi 5 plays a full-screen OPEN or CLOSED video on a
15.6" monitor, and an ESP32 turns a motor that physically flips the sign. It follows an open/close
schedule on its own, and the owner can flip it, change the schedule or upload new branded videos
from a phone, over the sign's own Wi-Fi hotspot. No internet needed.

Built for small shops: sari-sari stores, mini-marts, barbershops, small clinics, anything with
regular hours.

## Personal project & disclaimer

This is a **prototype**, built around one setup (a Raspberry Pi 5B 2GB, an ESP32 DevKit, one
JGB37-520 motor). It is not a finished product and has no support guarantees. You're welcome to
read it, fork it or borrow from it, at your own risk.

> Provided **as-is, without warranty of any kind** (see [LICENSE](./LICENSE)). It drives a 12 V
> motor. Wire it with the power off, and keep fingers clear of the belt and pivot when testing.

## What it does

- 🪧 **OPEN / CLOSED in one tap.** The motor flips the sign first, then the screen switches video
  2 s later, so the two land together.
- ⏰ **Schedule.** Set open and close times (default 6:00 AM and 5:00 PM). The Pi checks every 5 s,
  fires each one once a day, and can be switched off.
- 🎬 **Seamless video.** mpv loops the video full screen and switches over its IPC socket, so there
  is no desktop flash between OPEN and CLOSED.
- 📱 **Upload from a phone.** Replace OPEN.mp4 or CLOSED.mp4 (up to 500 MB) with a progress bar, and
  reset either one, or both, to the factory defaults.
- 🎞️ **Video-only demo mode.** Switch the screen without moving the motor, for showing the sign
  off the bench.
- 🕐 **Clock sync.** The Pi has no internet on the hotspot, so the page sends the phone's time to
  the Pi when it opens.
- 📶 **Own hotspot.** The Pi broadcasts `FlipSign-001`; the phone joins it and opens
  `http://192.168.4.1:5000`.

## How it works

```
Phone ──Wi-Fi (FlipSign-001)──▶ Raspberry Pi 5B
                                ├─ Flask app :5000 (pi/app.py)
                                │    ├─ mpv ──HDMI──▶ 15.6" monitor (OPEN.mp4 / CLOSED.mp4)
                                │    ├─ scheduler thread (every 5 s)
                                │    └─ UART /dev/serial0 115200 ──▶ ESP32
                                └─ hostapd + dnsmasq (hotspot, 192.168.4.1)
ESP32 ── GPIO25/26/27 ──▶ L298N ──▶ 12 V gear motor ──GT2 belt──▶ sign pivot
```

- **Pi** — Python, Flask and pyserial in one file, `pi/app.py`, started from cron at boot.
- **ESP32** — an Arduino sketch, `esp32/flipsign_motor/`, that runs the motor for 2.9 s on `OPEN` or
  `CLOSE` and answers `PING` with `PONG`.

## Status

| Part | State |
|---|---|
| Pi software, hotspot, video playback | ✅ working |
| Web app: video control, upload, reset, schedule, clock sync | ✅ working |
| UART Pi ↔ ESP32 (PING/PONG) | ✅ working |
| Motor through the L298N, from the web app | ✅ working on the bench |
| Limit switches (stop the motor at the end positions) | ⏳ not wired yet; the motor runs on a 2.9 s timer |
| Belt, pivot, frame and enclosure | ⏳ not built yet |
| Power-cycle and 24-hour soak test | ⏳ not run yet |

## Repository layout

| Path | What's in it |
|---|---|
| `pi/app.py` | The Flask app: web UI, mpv control, UART, scheduler |
| `esp32/flipsign_motor/` | ESP32 motor sketch |
| `deploy/` | Crontab and sudoers entries used on the Pi |
| `scripts/uart-ping.py` | Checks the Pi ↔ ESP32 wiring |
| `docs/` | Guides below, plus the interactive circuit diagram `circuit.html` |

## Docs

| Doc | What's in it |
|---|---|
| [Hardware](docs/hardware.md) | Parts list, ESP32 / L298N / Pi pinout, wiring notes |
| [Setup](docs/setup.md) | Pi OS, UART, hotspot, the app, auto-start, ESP32 in Arduino IDE |
| [Architecture](docs/architecture.md) | Files on the Pi, HTTP API, the open/close sequence, scheduler |
| [User guide](docs/user-guide.md) | For the shop owner: connecting, flipping, uploading, troubleshooting |
| [Circuit diagram](docs/circuit.html) | Interactive wiring diagram, open it in a browser |

## Known limitations

- **No login.** Anyone who joins the hotspot can flip the sign, upload videos and set the Pi's
  clock. The hotspot password is the only gate, so change the default.
- Paths are fixed to `/home/raymond/flip-sign`. Using another user means editing the constants at
  the top of `pi/app.py`.
- The motor stops on a timer, not at a limit switch, so a slipping belt can leave the sign short.

## License

[MIT](./LICENSE)
