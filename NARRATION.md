# Drive narration

Spoken, one-line captions of what openpilot is deciding and noticing while it drives — "Lead car slowing. I'm
slowing down.", "Stop sign. Stopping.", "Car cutting in. Making room.", "Curve ahead. Easing off.", "Light's
green. Going.", and so on. It also greets you at engage ("Good morning. Ready when you are.") and can say the
time on the quarter hour. **View-and-voice only: nothing here steers, brakes, or changes how the car drives.**

This is a trimmed port of the drive narrator from `eyezenheim2/openpilot` onto this `sp-honda-dev` tree. The two
branches share the openpilot-1.0 base and the same `mici` UI, so the port drops straight in.

## What it says

Driven by the driving model, the radar, and the car's own signals (no internet):

- **Longitudinal** — slowing down / slowing to match / stopping / full stop made / speeding up / going / easing off
- **Lead car** — slowing / stopped / pulling away / moving / waiting for the lead car / closing the gap / keeping up / more room / less room
- **Cut-ins & merges** — "Car cutting in", "Car merging in" (from the lead's path geometry)
- **Road** — curve ahead, lane lines faded (following the road), speed limit slowing to match
- **Stops** — model-planned stops ("Stopping ahead"), stop signs ("Stop sign. Stopping."), green light
- **Set speed / personality** — "Set to 65. Speeding up.", follow-distance changes
- **Driver** — "Eyes on the road, please." (before openpilot's own distraction alert), lane-change nudge prompt
- **Greeting + time** — a time-of-day greeting at engage and, optionally, the time on the quarter hour and at park
- **Experimental/Chill mode** — said at the greeting and when you toggle the mode on the road

Openpilot's own alerts always win: a caption hides, and the voice goes quiet, under any alert.

## What was intentionally left out of the port

The upstream narrator also does weather, live 511 traffic/incidents, potholes, a speed-lock border, a "chestnut"
big-model status readout, fingerprint/camera-reset status, and a two-way "hey comma" voice assistant. **None of
that is ported** — those depend on modules this tree doesn't have (`narration_live`, `narration_weather`,
`potholes`, `dashcam/*`, `speed_lock`, `sunnypilot.models`, `voice/*`). The greeting's weather line is dropped too,
since weather is the only greeting piece that needs the internet.

## Files

New:
- `openpilot/selfdrive/ui/narration_text.py` — the wording table and clip logic (verbatim from upstream; pure Python)
- `openpilot/selfdrive/ui/audio_routing.py` — `NarrationPlayer`, trimmed to just narration playback (no USB routing)
- `openpilot/selfdrive/ui/mici/onroad/drive_narrator.py` — the widget + decision logic, trimmed to the above
- `openpilot/selfdrive/assets/sounds/narration/chime.wav` — the placeholder chime
- `tools/narration/make_clips.py` — renders the voice clips on the comma with Piper

Changed:
- `openpilot/selfdrive/ui/ui_state.py` — subscribe `customReservedRawData1/2` (stop signs); add a `started_frame` property
- `openpilot/selfdrive/ui/soundd.py` — mix `DriveNarrationSay` into the output, never over an alert
- `openpilot/selfdrive/ui/mici/onroad/augmented_road_view.py` — create and render the narrator
- `openpilot/common/params_keys.h` — register the `DriveNarration*` params

## How it works

The UI widget (`drive_narrator.py`) reads the driving state from the UI's `SubMaster`, decides a caption, and writes
the caption plus the clips to speak to the `DriveNarrationSay` param. `soundd` reads that param and mixes the
pre-rendered clips into its audio output, below any alert. The clips are plain mono 16-bit wavs under
`selfdrive/assets/sounds/narration/<voice>/`.

Until the clips are rendered, every line plays the **chime** instead, so it's never silent; once rendered, the words
play with no restart.

## Settings

Settings → **narration** (microphone icon) has a toggle for each kind of line, so you can turn any of them on or off:

- **drive narration** — master on/off
- **speak aloud** — voice on/off (off: captions still show, silently)
- **greeting at startup**, **say the time**
- **lead car**, **following distance**, **cut-ins and merges**, **curves**, **speed limit**,
  **stop signs and lights**, **set speed changes**, **lane lines faded**, **eyes on the road**,
  **lane-change nudge**, **mode changes**
- **voice** — pick voice A–D

Turning a line off drops it entirely (not spoken and not shown). Everything is **on by default** (seeded at first UI
start in `ui_state.py`). The backing params are the `DriveNarration*` keys in `common/params_keys.h`; you can also set
them with `Params` over SSH. `DriveNarrationVolume` (0–100, default 80) has no on-screen control yet.

To render the voice on the comma (online, ~80 MB one-time Piper download):

```
cd /data/openpilot && python3 tools/narration/make_clips.py
```

## Not yet verified on hardware

This was ported and checked for syntax, imports, and logic, but **not run on a comma**. The decision logic
(`NarratorLogic`) is unchanged from the upstream, tested version. Before relying on it, flash it to a device and
confirm: the clips render, lines play through `soundd`, captions draw in the onroad view, and nothing talks over an
openpilot alert.

A couple of notes for tuning:
- The greeting uses the **device's local time** (`datetime.now().astimezone()`); if the comma runs on UTC, set its
  timezone or pin `GREETING_TZ` in `drive_narrator.py`.
- Stop-sign narration needs `honda_objectd` (or a YOLO `stopsignd`) publishing to `customReservedRawData1/2`; without
  it, model-planned stops ("Stopping ahead") still narrate, but "Stop sign" won't.
