# User guide

For the shop owner. The sign works on its own once it's plugged in; this page covers changing
things from your phone.

You don't need internet. The sign makes its own Wi-Fi network for your phone.

## Every day

- At the **open time** (6:00 AM unless you change it) the sign flips to OPEN and plays your OPEN
  video.
- At the **close time** (5:00 PM unless you change it) it flips to CLOSED and plays your CLOSED video.

## Connect your phone

1. Plug the sign in and wait about 30 seconds.
2. On your phone, go to **Settings → Wi-Fi** and join **FlipSign-001** with the password you were
   given.
3. The phone says "Connected, no internet". That's normal.
4. Open the browser and go to **192.168.4.1:5000**.

![The FlipSign Control page: clock sync and video controls on the left, sign control and schedule on the right](images/web-app.webp)

Opening the page also sets the sign's clock from your phone (there is a **Sync Time from Phone** button too), so keep your phone's time correct.

## Flip it now

![The control page on a phone, after tapping OPEN NOW](images/bench-demo.webp)

Under **Manual Control**, tap **OPEN NOW** or **CLOSE NOW**. The screen turns, and the video changes
about 2 seconds later. The schedule still runs at its next time.

**Video Only — Demo Control** (Play OPEN, Play CLOSED) changes the screen without moving the sign. Use it to show the videos.

## Change the open and close times

Under **Schedule**, set the two times and tap **Save Schedule**. Use the button under it to turn the schedule off on
days the shop is closed.

## Upload your own video

1. Under **Upload Video**, choose whether to replace the OPEN or the CLOSED video.
2. Pick the MP4 from your phone and tap **Upload Video**. Wait for the bar to finish.
3. The new video plays straight away.

Best results: MP4, 1920×1080, 15–60 seconds, under 100 MB.

To undo, use **Reset to Default Video** for one video or both.

## Troubleshooting

| Problem | Try |
|---|---|
| FlipSign-001 isn't in the Wi-Fi list | Check the sign is on, wait 30 s, turn your phone's Wi-Fi off and on |
| 192.168.4.1:5000 won't open | Make sure you're on FlipSign-001, not your home Wi-Fi |
| It flipped at the wrong time | Open the page once so the clock syncs, then check the schedule |
| The screen is black | Check the HDMI cable and the monitor's power, then unplug the sign and plug it back in |
| An upload failed | Use an MP4 under 100 MB, or a shorter clip |
| The screen doesn't turn | Check the UPS is on and its 12 V lead is plugged in, and that nothing blocks the screen |

## Looking after it

| How often | What |
|---|---|
| Weekly | Belt should have a little give, not slack or tight |
| Monthly | Wipe the screen with a dry cloth; check for loose wires |
| Every 6 months | Motor should run quietly and not get hot |
| Yearly | Replace the clock battery (ML1220) if the time drifts after power cuts |
