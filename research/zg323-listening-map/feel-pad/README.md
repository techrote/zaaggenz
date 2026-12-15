# Zaaggenz Feel Pad

A quick **first-listen performance**, not a replacement for the Listening Map.
Let the mix play and use one hand to improvise a trace:

- **Right:** groove is pulling you in. **Up:** you’re enjoying what you hear.
  High-left can mean “love this texture, but I've lost the beat”; low-right
  can mean “still dancing but not loving it.”
- **Second finger:** spreading adds a separate perceived-impact signal,
  including hits you don't enjoy. The first finger keeps its original axes.
  Lifting the second finger leaves impact unscored; lifting the first ends
  the gesture, even if the second is still touching.
- **Tap the pulse you feel** with your free thumb, with or without a
  simultaneous trace. No suggested subdivision, click, or BPM label.
- **Fake-out**, **Beat’s back**, **Texture hit** mark events independently.
  No gesture means unknown, not a zero. No sound is changed by the pad.

For a first trial, take a 2–3 minute excerpt with a break and a return. Do a
single eyes-mostly-off-screen pass. Replay with the Listening Map only if you
want to distinguish melody/texture, or add written notes. Compare strong
“beat’s back” or “lost groove but enjoyed it” passages against the onset and
spectral maps, rather than assuming the gesture is an objective beat label.
Try plotting 1-second binned medians over a spectrogram, preserving gaps.
Never infer the perceived onset from tap time alone: human reaction lag,
audio output latency, and deliberate anticipation are all in the measurement.

## USB trial (no app install, no LAN server)

1. On the PC with the tablet attached, open this folder. Run
   `python bridge.py --out first-listen.jsonl`. Choose a new filename per
   session; an existing file won't be overwritten.
2. Run `adb devices`, identify the Samsung tablet and make sure it says
   `device`. With that serial, run
   `adb -s SERIAL reverse --no-rebind tcp:8766 tcp:8766`.
   [Android reverse-port documentation](https://developer.android.com/develop/ui/views/layout/webapps/access-local-server).
3. On the tablet, open **http://127.0.0.1:8766/** in Waterfox, pick the audio
   from tablet storage, arm capture, and play. Audio plays on the tablet.
   Gesture packets only go to the local USB receiver. No device-wide touch
   logging, microphone capture, browser account, port forwarding on your
   router, or model credentials.
4. A local reader on the PC can follow the log with
   `Get-Content .\first-listen.jsonl -Wait` (PowerShell) or
   `tail -f first-listen.jsonl`. This is the monitoring interface, no agent
   session needs to be started for capture.
5. Disarm and wait for **USB saved** before closing. Stop the bridge with
   Ctrl+C, then `adb -s SERIAL reverse --remove tcp:8766`. To reconnect after
   a USB drop, restore the reverse mapping to the **same running receiver**
   without reloading the page. The retry buffer is RAM-only (~2.5 min at
   20 Hz on a continuous hold, less with extra events), not a backup.
   A receiver restart needs a new output file and a page reload.

Bridge and page must stay together. This USB version is separate from the
single-file offline slider build. If Waterfox tries HTTPS-only, allow HTTP
only for this explicit loopback URL, not a global setting change. Pair the
log and its mix yourself: the bridge receives file size and duration, not a
filename, fingerprint, audio content, or other files. Keep recordings local
unless you choose to hand off the log.

## Stream contract v1

NDJSON. `session` identifies the open page, `take` increments at each arm,
`seq` is ordered within that page, and `t_ms` is the rounded audio playhead
(not wall clock). A seek can go backward. Do not sort or interpolate across
`end` boundaries. Write samples at roughly 20 Hz while a gesture is down,
plus on touch transitions. Samples and tags are observations, not commands:

```json
{"v":1,"session":"00000000000000000000000000000001","seq":9,"take":1,"t_ms":45250,"type":"sample","groove":0.78,"enjoyment":0.87,"impact":0.61,"contacts":2}
```

Other events are `arm`, `begin`, `end` (reason), `disarm`, `pulse`, and `marker`
(tag). `impact:null` means unscored. Marker buttons are permitted while
armed when paused, for pinpoint tagging. Active samples end on pause,
buffer stall, seek, blur, or hidden page; touch again to start a gesture.
The `end:t_ms` around a seek can already reflect the new playhead. Use the
last sample for the old segment's endpoint. The bridge flushes accepted
events for readers, rejects foreign origins, and suppresses retransmission
duplicates while it is running. It does not merge annotations automatically.

## Test

From this folder run `python test_gesture.py` with Playwright and Chromium
available (override browser binary with `CHROMIUM_EXECUTABLE`). It exercises
a synthetic local WAV, Chromium mobile touch inputs and loopback, plus
validation and refusal of unrelated requests. Secondary-only lift uses a
synthetic PointerEvent; check both lift orders, local audio routing, and USB
reconnect on the physical Tab Active before collecting real data.
