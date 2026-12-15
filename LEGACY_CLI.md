# CodeFilm Studio

A local desktop tool and command-line renderer for narrated motion films. It uses JavaScript Canvas for visuals and FFmpeg for MP4 encoding. There are no API keys, subscriptions, cloud uploads, or paid generation services in this tool. Installing dependencies once requires internet access; rendering does not.

## Start here

On this computer, setup is already complete. **Double-click `Launch.cmd`** to open the desktop interface.

1. Select your voiceover recording.
2. Choose a template (details below).
3. Select a kit and/or storyboard if using Storyboard mode.
4. Set resolution, FPS, and an MP4 output filename.
5. Click **Validate**, then **Preview frame** or **5s sample**.
6. Click **Save & render MP4**.

The provided `project.json` points to the original recording and kit using paths relative to this folder. It defaults to 2560 × 1440, 30 FPS, automatic encoding, and one worker. Output goes into this tool’s `outputs` folder, separately from the completed original film. Existing MP4s are protected unless overwrite is enabled. The narration is retained and encoded as AAC; this tool does not trim stumbles, add a soundtrack, or mix the previous film’s effects.

**For a new topic, open `examples/new-topic.project.json`, choose your recording, and edit `examples/storyboard.json`.** A random audio file and an asset directory alone do not define meaningful scenes or word-level timing.

## Templates and timing

| Mode | What it does | Kit use |
| --- | --- | --- |
| `app-evolution` | Reuses the original app-development film, its continuous camera, and its specific visual cues. | The artwork is procedural; kit files are not used. |
| `storyboard` | Builds one continuous drafting surface from your timed title, metric, code, device, network, and image scenes. | Loads the storyboard and any referenced image assets from the kit. |

`fit` scales the supplied beat times proportionally to the complete audio duration. `exact` requires the audio and storyboard durations to agree within one output frame and preserves the supplied cue times. Neither mode transcribes narration, invents a storyboard, or aligns individual spoken words automatically. For precise synchronization, edit the beat timestamps to match the recording.

The kit search order is `storyboard.json`, `assets/storyboard/storyboard.json`, then `assets/storyboard/beat_plan.csv`. An explicitly chosen storyboard takes precedence. The included historical kit CSV uses provisional times; imported timings must be reviewed. A terminal CSV `END` uses the audio duration when it comes after the last beat start. For shorter recordings, the last provisional interval is estimated from the preceding interval before fitting to the audio. The CSV importer uses available single code-screen references; it does not load stock clips or the kit’s pre-rendered motion clips.

## Storyboard format

```json
{
  "title": "A new story",
  "duration": 12,
  "beats": [
    { "start": 0, "end": 4, "kind": "title", "text": "One idea", "accent": "#0055FF" },
    { "start": 4, "end": 8, "kind": "device", "text": "Every screen", "device": "phone" },
    { "start": 8, "end": 12, "kind": "image", "text": "Your reference", "asset": "photos/reference.png" }
  ]
}
```

Beat times are seconds, start at zero, and must be contiguous and non-overlapping. `duration` matches the last end time. Headline text is separate from optional `narration` notes; narration notes are never drawn or spoken. Keep headlines short and review a frame from every beat.

| Kind | Additional fields |
| --- | --- |
| `title` | `text`, optional `accent` |
| `metric` | numeric `value`, optional `suffix`, plus a short `text` label |
| `device` | `device`: `phone`, `desktop`, or `web` |
| `code` | `code`: 1–8 strings; `highlight`: zero-based line index |
| `network` | `labels`: 2–6 short strings |
| `image` | `asset`: supplied PNG, JPEG, WebP, or SVG file path |

Image paths are relative to the selected kit folder, or to the storyboard file’s folder when no kit is selected. Absolute paths are also supported. Images appear as printed references on the drafting surface. A changing aspect ratio fits the artwork inside the selected frame without stretching it; portrait output may have substantial empty space because the current templates were composed for widescreen.

## Configuration and CLI

Configuration paths are relative to the project JSON file. The desktop interface saves absolute paths when you edit a project. `ffmpeg` and `ffprobe` may optionally be set to executable paths if they are not on PATH. Unknown configuration keys are preserved by the desktop interface.

```powershell
npm run doctor
node src/cli.mjs init my-project.json
node src/cli.mjs validate project.json
node src/cli.mjs preview project.json --time 20 --overwrite
node src/cli.mjs sample project.json --start 20 --seconds 5
node src/cli.mjs render project.json
```

`preview` writes a still at approximately half the requested dimensions to `outputs/preview.png`. Use `--output another.png` to choose a destination. `sample` uses the current preview timestamp in the desktop interface and adds `-sample` to the MP4 filename; it preserves the original animation time and the matching section of narration. Sample clips can last up to 60 seconds from the CLI. Render/sample support `--output path.mp4` and `--overwrite`. Commands emit one JSON event per line for progress and integration with other applications.

## Quality, encoding, and output

- Even dimensions between 240 and 7680 pixels; integer FPS from 1 to 120.
- Encoder `auto` tests NVIDIA NVENC at the requested format, then falls back to CPU H.264. Explicit `nvidia` reports an error if unavailable. `cpu` uses libx264.
- Quality values range from 14 to 30; lower means higher quality and larger files. Default: 18. GPU and CPU values are quality targets, not identical bitrates.
- One worker is the conservative default. Two or three workers can improve speed on computers with sufficient CPU, RAM, and GPU encoder capacity. More workers are not always faster.
- Audio duration determines the timeline. Video length rounds up to a complete frame, so the container can be up to one frame longer than the audio. Audio is padded only at the end if the input’s decoded duration is shorter than its container duration.
- The final file is published only after encoding, audio muxing, resolution/frame-count/duration checks, and stream verification pass. A `.render.json` report is saved beside it.
- Intermediate files stay in a `.codefilm-work-*` folder if an operation fails or is cancelled, to support recovery and diagnostics. Successful jobs remove their own work folder.

The application does not listen to or semantically review the result. Check the preview, synchronization, readability, and final playback yourself before publishing.

## Install on another computer

Required: **Node.js 22+**, **FFmpeg and FFprobe on PATH**, and **Python 3 with Tkinter** for the optional desktop interface. The CLI only requires Node and FFmpeg. Then run `Setup.cmd`, or `npm ci` followed by `npm run doctor`. NVIDIA hardware is optional. No HyperFrames installation, coding assistant, or Python packages are required to render with this standalone tool.

Fonts are bundled under their accompanying license files in `assets/fonts`. `@napi-rs/canvas` and FFmpeg have their own licenses; review those before redistributing their binaries. Your computer and electricity costs still apply.

## Files

`studio.py` contains the desktop interface. `src/` contains configuration, storyboard loading, scenes, rendering, and CLI code. `templates/app-evolution/` contains the original film’s artwork and timing. `examples/` contains the reusable storyboard starter. `tests/` contains end-to-end render and validation tests (`npm test`); small test artifacts are kept in `outputs/test project …`.
