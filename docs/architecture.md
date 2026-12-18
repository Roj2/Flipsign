# Architecture

```
Phone (browser on the FlipSign-001 hotspot)
   │  HTTP :5000
   ▼
Raspberry Pi 5B — pi/app.py (Flask, one process)
   ├── main thread       Flask routes and the web UI (HTML is inline in app.py)
   ├── mpv thread        starts mpv with OPEN.mp4 at boot if it isn't running
   ├── scheduler thread  checks the schedule every 5 s
   ├── mpv  ◀── JSON over /tmp/mpvsocket (loadfile … replace)
   └── UART /dev/serial0 115200 8N1 ──▶ ESP32 Serial2 (GPIO16 RX / GPIO17 TX)
                                          └── L298N IN1/IN2/ENA ──▶ motor
```

## Files on the Pi

Everything lives in `/home/raymond/flip-sign/` (constants at the top of `app.py`).

| Path | Purpose |
|---|---|
| `app.py` | This repo's `pi/app.py` |
| `venv/` | Python virtual environment (Bookworm refuses a system-wide `pip install`) |
| `OPEN.mp4`, `CLOSED.mp4` | The two videos. Names are exact and case-sensitive |
| `defaults/OPEN.mp4`, `defaults/CLOSED.mp4` | Factory copies that Reset restores |
| `schedule.json` | `{"open_time": "06:00", "close_time": "17:00", "enabled": true}` |
| `app.log` | stdout of the app, from the crontab entry |

## Open / close sequence

`action_open()` and `action_close()` run in their own thread so the request returns at once:

1. Send `OPEN\n` or `CLOSE\n` over UART. The ESP32 runs the motor for 2.9 s, then stops it.
2. Wait `MOTOR_DELAY` (2 s).
3. Tell mpv to load `OPEN.mp4` or `CLOSED.mp4`. If the IPC socket is missing, mpv is restarted.

The motor goes first so the screen changes while the sign is settling, not before it moves.

## Scheduler

A daemon thread reads `schedule.json` every 5 s. When the current HH:MM equals the open or close
time, and that action hasn't fired yet today, it fires it. Checking every 5 s instead of every 30 s
means a minute can't be skipped.

Saving a schedule clears the "fired today" markers, so a demo can set a time two minutes ahead
several times in a row.

The Pi gets its time from the phone (see `/sync-time`) because the hotspot has no internet for
NTP. An ML1220 battery on the Pi 5's J8 connector keeps it through power cuts.

## HTTP API

No authentication: anyone on the hotspot can call these (see the README's known limitations).
Responses are JSON `{"ok": bool, "status": "<message>"}` unless noted.

| Method & path | Does |
|---|---|
| `GET /` | The web UI |
| `GET /time` | Pi time: `{"time", "date", "full"}` |
| `POST /sync-time` | Body `{"datetime": "YYYY-MM-DD HH:MM:SS"}`. Runs `sudo date -s` (needs the sudoers entry in `deploy/`) |
| `GET /video?action=open\|close` | Switch the video only, motor untouched (demo mode) |
| `GET /action?cmd=open\|close` | Motor, then video 2 s later |
| `POST /schedule` | Body `{"open_time": "HH:MM", "close_time": "HH:MM"}`. Saves and clears today's fired markers |
| `POST /schedule/toggle` | Enables or disables the schedule. Returns `enabled` too |
| `POST /upload` | Multipart `file` and `slot` (`OPEN.mp4` or `CLOSED.mp4`). Saves it and plays it. 500 MB limit |
| `GET /reset?slot=OPEN.mp4\|CLOSED.mp4\|all` | Copies the factory default back and plays it |

## UART protocol (Pi → ESP32)

Plain text lines at 115200 baud.

| Command | ESP32 does |
|---|---|
| `OPEN` | Motor forward 2.9 s, then stop |
| `CLOSE` | Motor reverse 2.9 s, then stop |
| `STOP` | Stop the motor |
| `PING` | Replies `PONG` |

The sketch blocks during the 2.9 s run, so a command sent meanwhile waits until it finishes.
