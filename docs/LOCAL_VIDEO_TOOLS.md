# Local video editing tools

Installed and exercised on Windows 10 x64, 2026-12-16. Python packages are in `.venv`, JavaScript packages in `renderer/node_modules`, and portable tools/source in `.runtime`. The process environment selects the project tools; no global PATH or system package installation is required.

| Tool | Installed version | Verification |
|---|---|---|
| Node.js / npm | 22.24.0 / 10.9.9 | Both rendering engines run with the updated project runtime; official Node archive checksum verified. |
| FFmpeg / FFprobe | 9.0.2 | Actual H.264/AAC encoding, full decoding, stream/timing checks, audio processing and caption muxing. |
| Faster Whisper | 1.1.1 | Offline base-model inference produced 12 timed words from the English development fixture. Base/small weights remain local. |
| Remotion | 4.0.414 | Actual QHD landscape and portrait exports passed all 13 technical checks on the new Node runtime. |
| HyperFrames | 0.10.46 | CLI checks, snapshots, real MP4s, pipeline audio/captions, browser playback, Save and shutdown exercised. Both QHD layouts passed technical validation; repeated snapshots matched exactly. |
| video-use | 0.1.0 | Local source pinned to `43cfc566833548093455c9d4a46bd69913b7e552`; actual grading, filmstrip/waveform and two-segment extract/concat exports decoded successfully. |
| PySceneDetect / headless OpenCV | 0.7.4 / 4.13.0.92 | Decoded a 60-frame fixture and detected its known red/blue cut at frame 30. |
| Pillow | 13.0.0 | Created and read an actual frame contact sheet; video-use filmstrip also inspected. |
| librosa / SoundFile | 0.11.0 / 0.14.0 | PCM audio round-trip and finite RMS analysis. librosa is pinned to a Python 3.11-compatible release. |
| noisereduce | 3.0.3 | Processed a deterministic noisy fixture, preserved its sample count and reduced its noise-only section. |
| Matplotlib | 3.11.2 | Headless audio diagnostic plotting. |
| yt-dlp | 2026.12.12 | CLI version invocation; network/provider-specific downloads were not exercised. |

These tests establish working installation and specific operations, not subjective editing quality or Bengali recognition accuracy. The application continues to use its RNNoise/podcast chain for narration; the extra analysis libraries are also available for manual editing work.

## Install or reproduce

Run from the repository root:

```powershell
.venv\Scripts\python.exe scripts/install_video_tools.py
.venv\Scripts\python.exe scripts/install_hyperframes.py
```

The standard `setup.bat` installs the locked Python/JavaScript packages and project-local video-use source too. Git is required to fetch the pinned video-use source. Existing local modifications to that source are not reset automatically. Model downloads are handled by the existing setup/model installer. Clean-machine setup remains unverified on an independent Windows installation.

## Use the local helpers

```powershell
# Filmstrip and waveform. End-of-file seeks are clamped safely.
.venv\Scripts\python.exe scripts/video_use.py timeline "clip.mp4" 0 10 -o temp/productions/edit/timeline.png

# Explicit color correction; original input remains untouched.
.venv\Scripts\python.exe scripts/video_use.py grade "clip.mp4" -o temp/productions/edit/graded.mp4 --filter "eq=contrast=1.03:saturation=0.98"

# Local, offline word timestamps. No cloud upload.
.venv\Scripts\python.exe scripts/video_use.py transcribe "voice.wav" temp/productions/edit/transcript.json --model base

# Render an approved edit decision list; this does not decide cuts for you.
.venv\Scripts\python.exe scripts/video_use.py render temp/productions/edit/edl.json -o temp/productions/edit/final.mp4 --no-subtitles
```

The project wrapper preserves original inputs, selects local FFmpeg, and uses local Whisper instead of the upstream ElevenLabs Scribe helper. The upstream cloud transcriber is neither configured nor verified; no paid key is required for these local workflows. The original skill is already discoverable by the agent, while its project-local helper installation makes the workspace self-contained.

Generated working files belong under `temp/productions`. App startup/shutdown clears unsaved temporary work. Save finished application videos with **Save videos** to retain them in `exports`; preserve manual exports explicitly before closing. Do not run standalone helper jobs while closing the application, because its temporary-work cleanup can remove their work directory.

## HyperFrames scope

Choose **Renderer → HyperFrames (experimental schematics)** in production settings. This is a genuine local HTML/GSAP adapter, separate from visual direction. It uses local fonts/assets, a fixed image inset, registered graphic IDs and frame-derived timing. Captions and the enhanced narration/music/SFX mix are applied by the existing final FFmpeg stage.

The initial adapter maps 15 registered IDs to a shared schematic layout; it is not a port of all 100 detailed Remotion graphics. Unsupported graphics/overlays fail explicitly with an instruction to choose Remotion. The exact supported and planned IDs are in `renderer/contracts/hyperframes.json`. Remotion remains the default and provides the complete catalog. HyperFrames frame counts are checked before publishing; a fractional 31-frame test and software-rendered repeated stills also passed.

## Re-run verification

```powershell
.venv\Scripts\python.exe scripts/verify_video_tools.py --speech
.venv\Scripts\python.exe scripts/verify_renderers.py --resolution 1440
.venv\Scripts\python.exe -m pytest tests/techmotion -q
.venv\Scripts\python.exe scripts/test_launcher.py terminate --render --hyperframes
```

Run heavy commands sequentially. Reports and media are temporary, not committed to Git. Application lifecycle tests confirm unsaved-file/metadata cleanup and preservation of explicitly saved videos; they do not establish literal window-X behavior on every Windows desktop host.
