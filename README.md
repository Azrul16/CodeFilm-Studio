# CodeFilm Studio

Start **CodeFilm Studio.exe**. It opens a console and the local browser workspace. Keep the EXE beside the app folders.

## Current cinematic production

This build contains an authored, 52-beat production for the supplied Internet-history recording in `personal-projects/9 Dec, 15.29_.aac` and the exact Bangla script in `assets/story-worlds/internet-origins/script.txt`.

One continuous physical network environment joins a globe, vintage terminals, email, a protocol bridge, a CERN-era workstation, linked documents, Internet/Web infrastructure, modern phones, fibre, and an undersea route. Canvas draws the objects, lighting, cameras, and effects. Geographic geometry uses public-domain Natural Earth data. The supplied presenter is a small guide. No stock footage or generated video is used.

The previous keyword-selected layouts and first-four-word headings are not used. Visible wording comes from the authored plan, not uncorrected recognition. Changed audio must be retimed; unrelated scripts need their own authored visual plans. Unsupported inputs are rejected rather than assigned random diagrams. This is a reviewed production system, not perfect automatic filmmaking for arbitrary scripts.

## Five inputs and plan review

1. Audio recording.
2. Narration script.
3. Resolution: 1080p or 2K/1440p.
4. Orientation: landscape or portrait.
5. Noise cancellation: Off, Low, Medium, or Strong.

All video is 30 FPS. Landscape sizes are 1920x1080 and 2560x1440; portrait sizes reverse those dimensions.

Start a preview or full video. The app analyzes speech, checks the reviewed recording/script, and shows every line, primary visual, permitted text, and camera movement. **Approve plan and render** starts mixing and export. Cancel is available while waiting. No video is exported before plan review.

This cinematic mode retains the complete recording, including pauses. Voice enhancement and selected noise reduction run locally. Automatic speech cuts are disabled because they would require retiming the approved film. Speech-edit utilities remain available separately. Subtitles are not burned into the movie; SRT and transcript sidecars can be saved.

## Timing and motion

The source is 245.342113 seconds. At 30 FPS the last video frame rounds to a frame boundary; the voiceover is not stretched. Bengali and English recognition passes refined the letter/acronym cues. CTC boundaries remain estimates, not phoneme-perfect human alignment.

Camera transforms remain continuous at all 51 internal narration boundaries. Hold drift anticipates the next physical location. Temporal motion blur, small deterministic handheld movement, grain, and vignette are restrained. Completed stations retain their state after the camera leaves. Ten selected actions receive theme-library effects, ducked under narration.

## Permanent assets and local speech

The permanent theme is in `assets/global-theme/`. Presenter artwork and lecture sprites are in `assets/presenter_talking_character_kit/` and `assets/presenter-lecture/`. The film contract and map geometry are in `assets/story-worlds/internet-origins/`.

Bengali recognition uses [AI4Bharat IndicConformer 600M via the Docglasses-AI ONNX export](https://huggingface.co/Docglasses-AI/indic-conformer-600m-sherpa-onnx-int8) on local CPU. English uses a [NeMo Conformer export](https://huggingface.co/parismitaglobalsolutions/indicconformer-sherpa-onnx). Neither current path uses Whisper. Progress appears per 20-second window, with a heartbeat during long operations.

Public technology references are cached in `assets/technology-library/`. Their licences and source links are retained. This film uses narrative objects rather than unrelated logos or code fragments.

## Temporary output and Save

Renders, uploads, processed audio, and per-job reports occupy an owned temporary session. Closing the console stops the app and deletes unsaved session files. Closing only the browser tab leaves it running.

**Save video** writes the MP4 and available subtitle, transcript, source/credit, technical-review, and visual-plan files to the chosen permanent destination. Original recordings, saved exports, and permanent assets remain intact.

## Checks and setup

The app checks full decoding, dimensions, FPS, frame count, timing, audio, and black/still spans. These checks cannot establish perfect storytelling or recognition; review the film before saving.

Setup.cmd installs Node dependencies; SetupSpeech.cmd installs local speech models and runtime dependencies. Initial downloads need internet. Rendering uses local Node Canvas and FFmpeg/FFprobe, with NVIDIA encoding when available and CPU fallback. No paid generation API is required. BuildEXE.cmd rebuilds the launcher after running instances are closed.

Run `npm.cmd test` and `tools/runtime/Scripts/python.exe -m unittest discover -s tests -p test_*.py`. Legacy CLI details remain in LEGACY_CLI.md. See VERIFICATION.md for evidence and scope.
