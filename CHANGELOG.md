# Changelog

All notable changes to FlipSign are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versions follow
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Versions up to 1.0.0 were rebuilt from the dated copies of `app.py` kept during the prototype
(`app.py.v1` to `app.py.v7`, then `app.py`). Each one is tagged in git.

## [Unreleased]

### Added

- README, hardware, setup, architecture and user guides, the crontab entries and this changelog.
- A wiring diagram and a drawing of how the motor turns the monitor, drawn from the built sign.
- Photos of the finished sign, the enclosure and the wiring, and screenshots of the control page.
- A security guide: who can control the sign, the hotspot password, the sudo rule and safe wiring.
- How the sign is powered: one mini UPS on the mains, with the ESP32 running off the L298N's 5 V.

### Security

- Errors no longer send Python's error text to the phone. The control page shows a short message
  and the details go to the Pi's log instead.
- Uploading or restoring a video builds the file name from the two allowed names, never from the
  request. The old check was already safe, but GitHub's code scanning could not tell.

### Removed

- The old interactive circuit page. Its wiring was out of date and some of it was wrong: it put
  12 V on the Pi's and the ESP32's 5 V pins, and used the wrong UART pins.

## [1.0.0] - 2026-05-10

### Fixed

- Saving a schedule lets it fire again the same day. Before, a time that had already fired today
  was skipped, so a second demo with a new time two minutes ahead did nothing.

### Added

- The ESP32 motor sketch: runs the motor 2.9 s on `OPEN` or `CLOSE`, answers `PING` with `PONG`.

## [0.7.0] - 2026-05-10

### Fixed

- The schedule checks every 5 s instead of every 30 s, and compares times in minutes, so it can no
  longer miss its minute.

## [0.6.0] - 2026-05-10

### Added

- Clock sync: the page shows the Pi's time next to the phone's and sets the Pi's clock from the
  phone when it opens. The hotspot has no internet, so the Pi can't use NTP.
- `/time` and `/sync-time`, and the sudoers rule that lets the app run `date`.
- A UART check script that sends `PING` to the ESP32.

## [0.5.0] - 2026-05-10

### Added

- Video-only demo buttons that switch the screen without moving the motor.

### Changed

- The page is split into Section 1 (video) and Section 2 (sign control).

### Removed

- `/control`, replaced by `/video` and `/action`.

## [0.4.0] - 2026-05-10

### Added

- Motor control: OPEN NOW and CLOSE NOW send `OPEN` or `CLOSE` to the ESP32 over UART, then switch
  the video 2 s later.
- A schedule with open and close times (default 6:00 and 17:00), saved to `schedule.json`, that can
  be switched off.

## [0.3.0] - 2026-05-10

### Added

- Reset OPEN, CLOSED or both videos to the factory copies in `defaults/`.

## [0.2.0] - 2026-05-10

### Changed

- Playback moved from VLC to mpv, controlled over its IPC socket. Switching videos no longer
  restarts the player, so the desktop doesn't flash between them.
- An uploaded video plays straight away.

### Added

- Upload progress bar, a Now Playing line, and a 500 MB upload limit.

## [0.1.0] - 2026-04-10

### Added

- A Flask page on the Pi with OPEN and CLOSED buttons that play the matching video full screen in
  VLC, and an upload form to replace either video.

[Unreleased]: https://github.com/Roj2/Flipsign/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/Roj2/Flipsign/compare/v0.7.0...v1.0.0
[0.7.0]: https://github.com/Roj2/Flipsign/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/Roj2/Flipsign/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/Roj2/Flipsign/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/Roj2/Flipsign/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/Roj2/Flipsign/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/Roj2/Flipsign/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/Roj2/Flipsign/releases/tag/v0.1.0
