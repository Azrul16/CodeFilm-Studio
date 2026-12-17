# TechMotion Studio implementation plan

## Continuous world camera, review mode, presets, and QA - 2026-12-16

Added continuous world spatial waypoints and Catmull-Rom / quintic smootherstep camera choreography (`renderer/src/camera.ts`, `renderer/src/Video.tsx`) while keeping reference image insets pixel-stable. Fixed the malformed theme `<select>` HTML in `web/index.html` and added quality presets (`draft`, `standard`, `cinematic`, `ultra`), `camera_intensity`, `review_mode` (`awaiting_approval` pause + `PUT /storyboard` + `POST /approve`), additional output presets (`square`, `ultrawide`, `2160p`), optional reference image / custom music uploads, and pre-render QA auto-correction (`backend/qa.py`). Verified all 82 backend tests, 11 renderer tests, TypeScript checks, Remotion/HyperFrames MP4 renders, Square 1080x1080 render, EXE launcher/browser/Ctrl+Break checks, and a full 720p E2E production run.

## Rendering integration and editing utilities - 2026-12-16

Updated the project Node runtime/setup pin to 22.24.0. Added a genuine, optional HyperFrames HTML/GSAP adapter with explicit schematic coverage and unsupported-graphic errors; Remotion retains its complete catalog. Repaired invalid FFmpeg output/filter calls and scene-transition timing gaps in the unfinished rendering work. Installed the local video-use source plus scene detection, frame/image tools, audio analysis/noise reduction and download utilities, with pinned requirements and reproducible installation scripts.

Verified actual QHD MP4s from both engines, precise fractional frame counts, deterministic HyperFrames stills, offline Whisper, local helper grading/filmstrip/EDL rendering, application browser playback, Save and forced-console cleanup. Final backend and packaging regression checks are being recorded in PROGRESS.md. The previously blocked one-time old-folder cleanup remains outstanding; it was not retried as part of tool installation.

## Temporary production and explicit saving - 2026-12-16

Implemented production work under `temp/productions`, atomic Save videos bundles under `exports`, and deletion of unsaved media plus SQLite job/artifact metadata after the owned process tree stops. An independent watcher handles forced owner termination; startup retries abandoned cleanup. Actual MP4 render/save/browser playback passes. Ctrl+Break and forced-owner tests delete temporary media and metadata, preserve saved MP4 hashes, and leave an unrelated process running. All 65 backend tests pass. Original source recordings and personal media remain untouched.

Old-folder cleanup is blocked: automatic approval review rejected removal of the legacy `outputs`, generated legacy project folders, unused legacy model copies and installer/package caches with only "blocked by policy" and no detailed reason. These targets remain on disk; no alternate deletion method was used. The new temporary-production policy works independently of this outstanding cleanup.

1. Inspect dependencies, isolate runtimes, establish Remotion rendering, export landscape and portrait proof videos.
2. Add FastAPI, SQLite projects/jobs, local UI, uploads, progress and downloads.
3. Add FFmpeg audio preparation, local Faster Whisper, script alignment and captions.
4. Implement validated graphics registry, responsive composition, themes and deterministic animation.
5. Integrate structured Ollama direction with bounded retries, chunking and deterministic fallback.
6. Connect production pipeline, previews, sequential QHD outputs, cancellation and media validation.
7. Add optional free research, extraction, source cache and offline fallback.
8. Expand technical graphics with tested implementations; keep the 100-component target separate from delivered components.
9. Harden recovery/security, lifecycle scripts, quality reports, thumbnails, metadata and documentation.

Each milestone requires tests and evidence in PROGRESS.md. The user subsequently authorized replacing obsolete CodeFilm code with the single current application.

## Verified delivery on 2026-12-15

The local production pipeline is operational with 24 initial templates. Both QHD orientations, local inference, English recognition/alignment, live research, actual frame cancellation and checkpoint recovery have been exercised. All 33 backend tests, six renderer tests, TypeScript checks, component render comparisons and browser playback checks passed. See PROGRESS.md for exact evidence and limitations.

At the initial delivery, the 100-component library, broader Bengali recognition review, clean-machine installation, long-film stress and stronger factual review remained open. The completion follow-up below records the subsequent library, review and mechanical stress work. The application should not be described as fully satisfying every item in the original specification yet.

## Simplification and console ownership

- Removed obsolete source and launch paths; cached legacy dependency backups remain because recursive deletion was blocked by automatic review.
- Rebuilt the existing EXE as a small console owner, backed by a Windows Job Object.
- Replaced repeated sentence scans with indexes, long ambiguous matching with bounded work, and per-frame caption scans with binary search.
- Verified Python/TypeScript tests and independent-process preservation on launcher shutdown. A cleaned-layout end-to-end render and browser test provides the final regression check.


## Current follow-up

Implemented exact PCM duration handling, enhanced narration/layered SFX/outro, licensed reference images, documentary rendering, source credits and layer inspection. Actual Bengali recognition has been exercised; broader accuracy review remains open. The user's complete recording has now been exported at QHD in both orientations, inspected through actual rendered frames, and passed all technical checks. See PROGRESS.md for the project/job identifiers and remaining broader acceptance work.


## Completion follow-up - 2026-12-15

- Completed implementations for all 100 catalog IDs, including procedural devices and specialized technical scenes.
- Passed 1,200 long-text renders across all six themes and both orientations. Follow-up portrait safe-area and card-layout regression sweeps are recorded separately after the final layout adjustment.
- Completed local source/claim review, uncertain-caption inspection, scene graphic selection and spoken Bengali technical aliases.
- Passed a 12-minute mechanical export/full-decode/timing stress test with synthetic audio; this does not establish long-recording speech accuracy.
- The supplied recording has been regenerated with 32 image shots and 14 animated cutaways; both QHD exports and browser players passed.
- Independent clean-Windows setup verification and broader human speech/factual review remain external acceptance checks; no such result is claimed from this machine.


The preceding completion record describes the December 15 implementation. Independent clean-machine, literal window-X interaction and broader human editorial/speech review remain unverified external checks. The blocked legacy cleanup remains documented rather than bypassed.

## Completed revision - 2026-12-16

- Replace image-led documentary shots with full-duration registered animations and a persistent timeline rail.
- Permit one contextual, contained image inset per video, with fixed geometry and opacity-only fades; keep credits outside the picture.
- Add local RNNoise, podcast/natural voice presets, level-matched reference playback, original instrumental music, ducking and animation-timed effects.
- Verify both layouts, image stability, audio duration preservation, complete MP4 exports, playback and process ownership before recording completion.

Completed in production job `3b5da3b5a43e4a85aa68e04154bcebd9`. Both QHD exports passed all 13 technical checks and browser playback. Regression: 59 backend tests, eight renderer tests, TypeScript, six audio players and mobile page bounds pass. Previous exports remain in output history. Bengali caption timing and subjective editorial/vocal quality still require human review; no competitive quality benchmark is claimed.
