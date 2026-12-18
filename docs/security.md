# Security

FlipSign is built for one shop, on a private Wi-Fi hotspot with no internet. That keeps it simple,
and it is also the main thing protecting it. Read this before reusing it anywhere else.

## Who can control the sign

**Anyone who joins the hotspot.** The control page has no login, no PIN and no per-device pairing.
Once a phone is on `FlipSign-001` it can:

- flip the sign and switch the videos,
- upload new OPEN and CLOSED videos, which play straight away,
- reset the videos to the factory copies,
- change or switch off the schedule,
- set the Pi's clock.

So the hotspot password is the only gate.

- Choose a strong password in `/etc/hostapd/hostapd.conf` (see [setup](setup.md#4-pi-hotspot)).
  Don't keep a default printed in a guide or on the box.
- Give it only to the people who run the shop, and change it when staff leave.
- Keep WPA2 (`wpa=2`). Never run the hotspot open.

The routes that change things include plain GET links (`/action`, `/video`, `/reset`). A link
opened on a phone that is on the hotspot can trigger them, so don't open links from strangers
while connected to the sign.

## The web app

| What | How it's handled |
|---|---|
| Server | Flask's built-in server on port 5000, listening on every interface, debug off. Fine for one hotspot; not for the internet |
| Uploads | Only `OPEN.mp4` and `CLOSED.mp4` can be written, whatever the upload is called, so a file can't be placed anywhere else. Uploads are capped at 500 MB |
| Upload contents | Not checked. mpv plays whatever was uploaded. Only trusted people should be on the hotspot |
| Clock | `/sync-time` passes the phone's time to `sudo date -s`. The value is passed as a single argument, never through a shell |
| Errors | Error messages go back to the page as text. They can show file paths on the Pi |

**Don't put FlipSign on the internet or a shared network as it is.** That includes port forwarding
on a router, joining the shop's main Wi-Fi with port 5000 open, or a tunnel. If it ever needs
remote access, add a login first and put it behind a proper reverse proxy with HTTPS.

## Passwordless sudo

The clock sync needs root to set the time, so `deploy/flipsign-date.sudoers` lets the app's user
run exactly one command without a password:

```
raymond ALL=(ALL) NOPASSWD: /bin/date
```

Keep it limited to `/bin/date`. Never widen it to `ALL`: then anyone who finds a way into the app
would have root on the Pi.

The worst someone on the hotspot can do with this is set a wrong time, which makes the schedule
fire at the wrong moment. Opening the page from a phone with the right time fixes it.

## The Pi

- Change the Pi user's password from anything simple, and turn SSH off if you don't use it
  (`sudo raspi-config` → Interface Options → SSH).
- Install updates now and then: `sudo apt update && sudo apt full-upgrade`. On the hotspot there is
  no internet, so plug in Ethernet or join another Wi-Fi to update.
- The UART link to the ESP32 has no authentication. Only the Pi is wired to it, so physical access
  to the box is required to send it commands. Keep the box closed.

## Electrical and physical safety

- Wire with the UPS switched off and unplugged.
- 12 V goes only to the L298N's +12V terminal. Never to a GPIO pin, the Pi or the ESP32.
- The ESP32 and the Pi's UART are 3.3 V logic. Don't connect 5 V signals to them.
- The L298N's 5 V regulator powers the ESP32. Keep the board's input at 12 V or less.
- The monitor turns by itself on a schedule. Mount it where it can't hit anyone, and keep fingers
  clear of the belt and pulleys.
- The motor stops on a timer, not a limit switch. If something blocks the monitor, the motor keeps
  pushing for the full 2.9 s.

## Reporting a problem

This is a personal project with no support promise. If you find a security problem, report it
privately: open the repo's **Security** tab and press **Report a vulnerability**
(<https://github.com/Roj2/Flipsign/security/advisories/new>). Please don't open a public issue
for it.
