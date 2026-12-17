# TechMotion Studio

Double-click **CodeFilm Studio.exe**. It opens a console, starts the web app, and opens http://127.0.0.1:8000.

**Close the console or press Ctrl+C to stop the application.** Its server, worker, Ollama and rendering children stop together. Unsaved productions are deleted. The browser tab may remain open and show that the application stopped.

Paste/upload a Bengali or English script, upload narration, and choose **Generate both videos**. Defaults: independent 2560x1440 and 1440x2560 MP4s, 30 FPS, complete narration and captions. Everything runs locally; no paid API is required.

Productions are temporary. Choose **Save videos** before closing to keep finished MP4s and publishing credits in `exports/`. Download links also let your browser save individual files. Closing the application deletes unsaved productions, uploaded working copies, intermediate audio/video, previews, research and job metadata. Original files you selected remain untouched. Saved exports appear under **Saved videos** after restarting.

A separate cleanup watcher handles forced console closure; interrupted cleanup is retried before a new session starts. Installed runtimes, dependencies, models, fonts, application preferences and saved exports remain available for offline use. Old source recordings retained under `projects/*/input` are separate from new temporary productions.

## Setup

The installed editing toolchain and usable commands are documented in [Local video tools](docs/LOCAL_VIDEO_TOOLS.md). Node.js is pinned to 22.24.0. Remotion remains the default; HyperFrames is available as an experimental schematic renderer.

- `setup.bat`: install project-local dependencies and models.
- `start.bat`: alternative console launcher.
- `stop.bat`: stop owned processes if needed.
- `BuildEXE.cmd`: rebuild the small console EXE.
- `check.ps1`: runtime and GPU diagnostics.

Close the application before setup or rebuilding. Keep the EXE beside `.venv`, `.runtime`, `backend`, `renderer`, `web`, `assets/fonts` and `models`.

## Development

```powershell
.venv\Scripts\python.exe -m pytest tests/techmotion -q
.runtime\node\npm.cmd --prefix renderer run typecheck
.runtime\node\npm.cmd --prefix renderer test
.venv\Scripts\python.exe scripts/test_launcher.py break
.venv\Scripts\python.exe scripts/test_launcher.py terminate
```

Current scope: 100 registered graphics, local Whisper/Qwen3, automatic Bengali CTC recognition, licensed reference-image searches, session jobs and retries. The graphics cover all 100 catalog targets; fresh-machine validation and broader speech-quality review remain open. See [PROGRESS.md](PROGRESS.md) and [LICENSES.md](LICENSES.md).

Unused legacy folders are backed up in ignored `.cache/legacy` because automatic approval review blocked recursive deletion without a detailed reason. They are not used by the app. Personal media and saved exports remain in their original folders and are ignored by Git.


Faceless documentary mode searches Wikimedia Commons for relevant licensed images, downloads them locally, and records image credits plus available primary-source excerpts. Labeled AI-generated imagery is excluded. Review the source links: an image alone does not verify a narration claim. Offline mode reuses cached images.

Audio defaults include local RNNoise reduction, a podcast voice preset, de-essing, an original instrumental music bed, animation-timed sound effects, voice ducking and a short outro. Natural voice and mix-level controls are also available. Compare the level-matched reference, enhanced narration and final mix in the project view. The full voice recording stays continuous.

Both visual modes use registered Remotion animations throughout. The animation timeline can include one brief, fixed-position reference-image inset for the entire video. Source and reference text stays outside the rendered picture, in downloadable credit/research files. Motion mode omits images. See [editing direction and research](docs/EDITING_DIRECTION.md).

Auto speech recognition uses the local Bengali IndicConformer model for Bengali scripts and Whisper base for English. Explicit Whisper base/small remains available. Bengali technical English terms and uncertain caption timings need review. Exact decoded PCM timing controls video length, avoiding inaccurate AAC duration estimates.


The scene cards include a graphic picker with validated properties. Numeric graphics require supplied values; they cannot fabricate benchmarks. A local review report flags contextual quantity differences, missing references and approximate caption groups. These are editorial review aids, not automatic factual certification. The render catalog is available after validation at `output/components/index.html`.
