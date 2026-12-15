# Verification

## Noise cancellation and voice enhancement update

Updated the moved installation at D:/CodeFilm Studio. Added independent browser presets for noise reduction and voice enhancement, with narration processing before transcription and SFX mixing. Rebuilt the console EXE. Four new audio tests cover bypass, invalid inputs, source preservation, duration/sample count, all enhancement presets, peak bounds, and synthetic background reduction. Balanced denoising reduced the synthetic background by 11.39 dB; voice energy remained present. This measurement is specific to the test signal, not a promise for arbitrary recordings. Subjective voice quality was not listened to.

The compiled EXE integration test checks the browser controls, a real narration excerpt, speech alignment after cleanup, final mastering with SFX disabled, reviewed output dimensions/FPS/audio, and deletion of temporary processed audio/video on shutdown. Test results are under outputs/voice-processing-verification/.

## Version 2 browser app and EXE

Verified on 9 December 2026:

- Compiled `CodeFilm Studio.exe`, a console-enabled Windows launcher/server (~12 MB), using PyInstaller 6.22.0 and Python 3.11.16. The browser UI and renderer/assets remain in the app folder.
- Copied and inventoried all 179 global-theme files (573,875,891 bytes), including 24 WAV SFX. Their manifest includes SHA-256 hashes. Runtime code uses the copy in assets/global-theme.
- Installed a dedicated local speech runtime and the multilingual Whisper base model. Tested speech timestamps with an actual 10-second excerpt of the user's narration plus the supplied script. The log reported the word match ratio and interpolated-word limitation. A five-second 640x360 30 FPS output included script-corrected burned captions, bundled SFX with ducking, enhanced VFX, and successful automated review.
- Tested supplied SRT timing and a separate five-second sample. Audio peak measured by the review was -1.0 dB; output had 150 frames, correct dimensions/FPS/duration, and an audio stream. Subjective sound was not listened to.
- Browser checks passed on desktop and 390px viewport: no page errors or horizontal overflow; live logs, completed review, save control, actual video playback, and HTTP byte-range seeking worked. Inspected the desktop screenshot and contact-sheet output.
- Explicit Save produced a permanent MP4 plus SRT/review sidecars. Compiled-EXE normal shutdown deleted its temporary workspace and left the saved output intact.
- Abruptly killed the compiled owner during an active render. The detached watcher deleted its session, the Windows job object stopped render descendants, and the previously saved file and original recording survived with unchanged hashes. API requests without the session token were rejected. See outputs/v2-verification/exe-lifecycle-result.json.
- Eight original Node validation/render tests and five new Python script/caption/planning tests pass.

Automated output review covers full decoding, dimensions, FPS, duration, stream presence, black spans, still spans, silence, peak volume, and a sampled contact sheet. It is not semantic or subjective editorial review. Auto scene planning matches filenames and script groups; its choices require playback review.

## Version 1 baseline

Verified locally on 9 December 2026 with Node 24.17, FFmpeg 9.0.2, Python/Tkinter 8.6, and an NVIDIA RTX 3050 Laptop GPU.

- Eight automated tests pass, covering path handling (spaces, Unicode, apostrophes), supplied image loading, invalid inputs, exact/fit timing, terminal CSV END cues, project initialization from another working directory, CPU rendering, parallel segment joins, overwrite protection, duration, audio presence, and a 640×360 60 FPS sample with automatic encoder selection.
- Hidden-window desktop checks pass: load/save, size presets, background process events, actual PNG preview loading, cancellation, and preservation of an existing output during a cancelled render.
- Original app film template exported a two-second 1280×720 30 FPS sample beginning at 207.4 seconds, with two NVIDIA workers. The exported file contains 60 frames and matching narration; a decoded frame was visually checked.
- The supplied kit's real assets/storyboard/beat_plan.csv imports all 13 beats, handles its END cue, and produces a preview. Its timings remain provisional and are flagged as such.
- Local setup checks verify the Canvas renderer, bundled fonts, FFmpeg, and FFprobe. Successful render reports verify video dimensions, frame count, audio stream presence, and duration.

The original completed film and original project were preserved. No full five-minute re-render was needed to verify this tool. Subjective sound quality was not listened to in these checks. Generic template output was visually inspected through kit and image previews; new topics still need an appropriate timed storyboard and a human playback review.

Re-run `npm test` and `python tests/gui_smoke.py` from this directory. Test artifacts are kept under outputs/.

## Simplified workflow, presenter, and exact-duration repair

The browser has only five input settings: audio, script, 1080p/2K, portrait/landscape, and Off/Low/Medium/Strong noise cancellation. Backend settings enforce 30 FPS and the permanent global assets, regardless of extra legacy fields. Voice enhancement, SFX/VFX, captions, and the supplied presenter are automatic. The presenter ZIP was inspected and safely extracted (254 files); its supplied transparent PNG mouth frames are driven by narration activity. Portrait uses a dedicated stacked scene layout, with reserved presenter/caption space.

The reported 309.220457 -> 309.140917 master mismatch is reproduced in a regression test. Generated PCM files now receive a streaming, sample-accurate tail correction; existing samples are preserved. Larger unexpected mismatches are rejected. Strict exact validation is retained. Five new workflow tests cover that regression, trim/fail behavior, all four output dimensions, fixed FPS, noise labels, and the five-field form. All 14 Python and eight Node tests pass.

The actual complete 309.22-second narration was analyzed and mixed with 54 SFX cues. The repair added 3,818 tail samples, after which strict validation passed and a 2K/30 FPS preview with the supplied presenter proceeded to rendering. Final browser/portrait export checks are recorded below after completion.

Final checks passed: a reviewed 2560x1440/30 FPS landscape preview after processing the complete 309.22-second recording, and a reviewed 1080x1920/30 FPS portrait preview. Browser automation confirmed exactly the five requested input settings, live logs/review, playback, no page errors, and no horizontal overflow at 390px width. Inspected both layout frames and browser screenshots. The full-audio mix retained strict timing after the +3818-sample correction. A short-clip SFX padding stall found during QA was corrected by bounding padding to the target duration and covered by a timed regression test. All 15 Python tests and eight Node tests pass. Closing the compiled app removed its unsaved processed audio, presenter activity, and videos. The final landscape content viewport is clipped to its reserved region to prevent neighboring scenes from bleeding behind the presenter. Character motion is audio-activity-driven, not phoneme-perfect. Subjective audio was measured, not listened to.

## Lecture animation update ? 2026-12-09

Rebuilt root CodeFilm Studio.exe. Ten Node tests and sixteen Python tests pass. New tests cover seekable animated output in both orientations, pose changes, subtitle opt-out, and semantic visual planning. Rendered a 25-second landscape test across five visual types; sampled frames reviewed directly. Replaced missing font symbols with native vector paths after inspection. Packaged EXE browser workflow passed 2560?1440 and 1080?1920 at 30 FPS, playable output, exactly five inputs, mobile overflow check, and no page errors. Both configurations confirmed lectureMotion=true and burnCaptions=false. Server shutdown deleted the temporary session. Reports are in outputs/lecture-verification and outputs/simple-verification. Source references and access limitations are documented in README.md.

## Technology research and asset collection ? 2026-12-09

Rebuilt the root EXE with automatic technology research enabled. Downloaded available documentation, logos, source references, terms, and diagrams for 17 technologies detected in the supplied script; 28 catalogue entries are supported. Publisher-hosted assets are preferred; Devicon sources are identified as community assets. Twenty Python tests and eleven Node tests pass, including name disambiguation, cached/offline collection, active-SVG rejection, actual reference-code extraction, and rendered logo/diagram inclusion. Packaged browser exports passed 2K landscape and 1080p portrait at 30 FPS, playback, five-input UI, and mobile overflow checks. Saved a controlled test export and verified MP4/SRT/review/sources/credits files. Shutdown deleted the unsaved session while preserving the saved test and permanent asset cache. Evidence: outputs/research-verification/verification.json and download.log.

## Non-Whisper Bangla ASR and speech edits ? 2026-12-09

Selected AI4Bharat IndicConformer 600M Bengali through the Docglasses-AI int8 ONNX export, running with sherpa-onnx 2.0.3 on local CPU. English uses the NeMo Conformer export, so neither current speech path uses Whisper. Short synthetic Bengali fixture matched all 15 reference words; a separate 16.6-second public Bengali speech clip and an English fixture produced ordered, audio-derived word times. A repeated-utterance 245.34-second Bengali fixture completed recognition, 2K sample rendering, and technical review. Global LCS corrected the greedy matcher regression on repeated examples: revised anchors matched 97.29% of that fixture script. The original user recording was unavailable after the closed session, so these are controlled fixtures rather than a claim about the original audio.

Packaged EXE speech workflow verified a Bengali repeated-word fixture: 100% script match; one 0.264-second repeated-attempt edit; exact audio duration changed from 8.112s to 7.848s; video scenes, presenter activity, mixing, and validation used the new duration. Portrait playback and 2K landscape browser exports passed. Save produced MP4, SRT, transcript text/JSON, match report, edit report, sources, and credits. Shutdown deleted the temporary session and kept the saved test. Bengali glyph shaping was inspected in a rendered portrait frame. Twenty-nine Python tests and eleven Node tests pass. Evidence: outputs/bangla-verification/verification.json, conformer-result.json, long-match.json, server.log, and browser.log.

Model comparison is limited to these fixtures; no universal best-model or dialect accuracy claim is made. Cleanup preserves uncertain material and remains approximate speech editing, not speech synthesis. Unused experimental Whisper model folders were left in place following an automatic cleanup rejection.


## Internet Origins cinematic production ? 10 December 2026

Full 245.34-second source processed and saved as a 2560?1440, 30 FPS film. All 52 final-export beat samples, 52 portrait samples and 51 transition strips inspected; 102 camera continuity checks passed. Full decode/technical review passed. Packaged browser plan gate, playback and five-field/mobile UI passed. 33 Python plus 13 Node tests passed. See REVIEW.md for evidence and limits. Graceful shutdown deleted the temporary session, preserved the saved film, and confirmed the original AAC SHA256 unchanged.
