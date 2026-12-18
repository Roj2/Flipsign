# Setup

Starting from a fresh Raspberry Pi 5 and an ESP32 DevKit. The Pi user in these steps is `raymond`,
which is what `pi/app.py` expects. For another user, change the paths at the top of `app.py` and in
`deploy/`.

## 1. Pi: OS and packages

Flash **Raspberry Pi OS Bookworm (64-bit, with desktop)**. The desktop is needed: mpv draws on
`DISPLAY=:0`. Then:

```bash
sudo apt update && sudo apt install -y mpv hostapd dnsmasq
mkdir -p ~/flip-sign/defaults && cd ~/flip-sign
python3 -m venv venv
venv/bin/pip install -r requirements.txt     # copy pi/requirements.txt here first
```

Copy `pi/app.py` to `~/flip-sign/app.py`.

Bookworm notes:

- `pip install` outside a venv fails with "externally-managed-environment", hence the venv.
- `omxplayer` and `tvservice` are gone. Playback is mpv; check the display with `kmsprint`.

## 2. Pi: UART

```bash
sudo raspi-config    # Interface Options → Serial Port: login shell NO, hardware port YES
```

Then make sure `/boot/firmware/config.txt` has:

```
enable_uart=1
dtoverlay=uart0
```

The Pi 5 needs `dtoverlay=uart0` to put UART0 on GPIO14/15. Reboot, then check that
`/dev/serial0` exists. With the ESP32 wired and flashed (section 6), run:

```bash
~/flip-sign/venv/bin/python scripts/uart-ping.py     # expect: Got: b'PONG\r\n'
```

## 3. Pi: videos

Put two 1920×1080 H.264 MP4s in `~/flip-sign/` named exactly `OPEN.mp4` and `CLOSED.mp4`, and copy
both into `~/flip-sign/defaults/`. Those copies are what "Reset to default" restores.

Keep them 15–60 s long (they loop) and under about 100 MB. Audio isn't needed.

## 4. Pi: hotspot

The Pi's single `wlan0` can be either the hotspot or a client of the shop's router, not both. A USB
Wi-Fi dongle would allow both later.

1. Stop NetworkManager taking `wlan0`, in `/etc/NetworkManager/NetworkManager.conf`:

   ```ini
   [keyfile]
   unmanaged-devices=interface-name:wlan0
   ```

2. `/etc/hostapd/hostapd.conf`:

   ```ini
   interface=wlan0
   driver=nl80211
   ssid=FlipSign-001
   hw_mode=g
   channel=7
   wpa=2
   wpa_passphrase=<choose a password>
   wpa_key_mgmt=WPA-PSK
   rsn_pairwise=CCMP
   ```

   Anyone with this password can control the sign, so don't leave it at a shared default.

3. `/etc/dnsmasq.conf`:

   ```ini
   interface=wlan0
   dhcp-range=192.168.4.2,192.168.4.20,255.255.255.0,24h
   ```

   An `address=` line here made dnsmasq fail to start; leave it out.

4. `sudo systemctl unmask hostapd && sudo systemctl enable hostapd dnsmasq`

The static IP `192.168.4.1` doesn't survive a reboot on its own, so the crontab below adds it.

## 5. Pi: auto-start and clock sync

```bash
crontab -e          # paste deploy/crontab.example
sudo visudo -f /etc/sudoers.d/flipsign-date     # paste deploy/flipsign-date.sudoers
```

The sudoers rule lets the app run `sudo date` without a password, which `/sync-time` needs. It is
limited to `/bin/date`.

`app.py` starts mpv itself, so the crontab doesn't need a separate player line. An older setup also
started VLC from cron; remove that line if it's there, or two players fight over the screen.

Reboot. After about 15 s the monitor shows OPEN.mp4 and `FlipSign-001` appears on a phone.

## 6. ESP32: Arduino IDE

| Setting | Value |
|---|---|
| Arduino IDE | 2.3.8 or later |
| Boards Manager URL | `https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json` |
| Board package | **esp32** by Espressif Systems, 3.x (built with 3.3.7) |
| Board | ESP32 Dev Module |
| USB driver (Windows) | CP210x Universal Windows Driver from Silicon Labs |
| Serial monitor | 115200 baud |

To install the driver on Windows, unzip it, right-click `silabser.inf` and choose **Install**:

![Installing the CP210x driver from silabser.inf](images/cp210x-driver-install.png)

Open `esp32/flipsign_motor/flipsign_motor.ino`, pick the COM port and upload. The serial monitor
prints `[ESP32] Ready`.

The sketch uses `analogWrite()` for PWM, as core 3.x expects. Guides written for core 2.x use
`ledcSetup()`, which 3.x removed.
