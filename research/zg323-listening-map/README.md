# Zaaggenz Listening Map

An offline, DAW-style qualitative rating pilot for [#323](https://github.com/techrote/zaaggenz/issues/323), separate from the [PCM and nested-pulse analysis](https://github.com/techrote/zaaggenz/pull/324). It is a listening notebook, not a replacement for Compose or an empirical claim. No server, build step, lab accounts, tracking, remote resources or audio upload. No engine, defaults or programme-gate changes.

## Run on the tablet

1. Download [Zaaggenz-Listening-Map.html](Zaaggenz-Listening-Map.html) as a **file**, and copy it and an authorized local MP3 or WAV into the tablet's storage (not Git).
2. Open the saved HTML in a JavaScript-capable browser, not a file manager's inert preview. Use **Choose local audio** to pick the music and **Play**. Playback and ratings run on-device, so only the browser's own audio permissions, codecs and Android output routing apply.
3. After the mix, export **JSON** for the audit and **CSV** for plotting and comparisons. Export before beginning a different mix. The prototype keeps a single current session; selecting a different source prompts before replacing it. Browser-local stores can be disabled for local files or removed by clearing browsing data; the app warns on write failure. Reopen the same filename and file size to reattach the saved session in the same browser. JSON is a backup/research record, not currently an import format.

The controls are deliberately light: one native browser media element and one-second alignment for the resolved lanes. No JS audio decoding, streaming service, FFT or waveform precomputation on the tablet. Timecode jump accepts seconds, `mm:ss` or `hh:mm:ss`; the scrubbing bar, ±1 s and ±10 s buttons, and the clickable map/notes all seek through that same media clock. A physical Galaxy Tab / Waterfox and speaker/headphone routing were **not tested** by this change. If Android opens an HTML viewer without scripting, open it in a browser instead; a native wrapper is a future fallback if local-file handling proves unreliable.

## Automation modes

| Mode | Behavior |
| --- | --- |
| Read | Shows saved ratings while playing or scrubbing; cannot write lanes. |
| Fill gaps (default) | Writes values only to unrated seconds in armed lanes. An untouched slider is explicitly unrated, not neutral. |
| Overwrite armed | Only manually armed lanes write over visited seconds with a deliberately chosen slider value; unarmed lanes keep reading. Switching into this mode starts disarmed. |
| Latch | A lane begins writing when touched during playback and keeps the last value after release. Pause or seek clears the latches. Other lanes remain read-only until touched. |
| Touch | A lane writes only during the pointer contact in playback; release, cancel, pause and seek return it to reading. This is a one-second rating grid, not sample-accurate DAW automation. |

Capture can be switched off independently of playback. Local notes and event tags use the actual media timestamp in milliseconds and survive overwrites. The map leaves unknown seconds blank and can jump to notes. Ratings are the listener's four independent axes: groove, melody enjoyment, synth texture enjoyment, bass impact. There is no combined “goodness” score. Keep one track, source edition and setup consistent across a pass; normal listening changes, seeks and rewrites are visible in the audit, not mistaken for continuous fresh listening.

## Data and privacy

JSON `zaaggenz-listening-v1`: track name/length/duration, session timestamps, axis definitions, resolved one-second samples and append-only event rows with `media_ms,pass,event,groove,melody,texture,bass,detail`. A new pass marks a seek, mode change or capture discontinuity; null means unrated. CSV contains the resolved samples plus timestamped comments/markers; comments that look like spreadsheet formulas are escaped in CSV. File names and personal comments stay local unless the listener explicitly exports and shares them. Compare to the existing PCM analysis by source identity and media time, not wall time. Allow for human response lag; correlation with a spectral feature isn't proof that the feature caused the rating.

## Verification

`test_automation.py` makes a temporary 65-minute synthetic WAV and runs a mobile-sized Chromium context with network disabled. It checks actual local audio duration/playhead, Fill/Read/Manual Overwrite/Latch/Touch, post-release and post-seek protection, notes, JSON/CSV, reload/resume, layout overflow and zero HTTP requests. Install Python Playwright and Chromium on an engineering machine, then run:

```sh
python -m pip install playwright
python -m playwright install chromium
python test_automation.py
```

Alternatively set `CHROMIUM_EXECUTABLE` to an already installed compatible browser. No calls to an API or actual copyrighted audio are needed. Manual device gate: open the downloaded file on the tablet in airplane mode, play an actual local MP3 to its usual output, scrub and write/rewrite a short passage in the three automation modes, export then reopen the same file. Pause, check autosave and keep the export outside the browser.
