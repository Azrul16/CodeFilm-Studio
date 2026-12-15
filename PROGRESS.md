# TechMotion Studio progress

## Inspection
- Cleanup update: the user authorized removal of the obsolete CodeFilm implementation. Its unused source files were removed, old dependency/source folders moved into ignored `.cache/legacy`, and the active web UI flattened into `web/`. Recursive deletion was blocked by automatic approval review without a detailed reason, so these cached backups still occupy disk space.
- The original authored Internet-history pipeline was replaced under the later cleanup authorization. User inputs, media and exports are preserved.
- Windows 10 Pro, about 7.7 GiB physical RAM; inspection showed less than 1 GiB free. D: has about 89 GiB free.
- Existing Node 24.17.0, FFmpeg/FFprobe, project Python 3.11.16 and local fonts are available. No system dependencies were modified.
- Git working tree was clean before implementation.

## Verified implementation
- Milestone 1: isolated `.venv`, copied project-local Python 3.11.16, portable Node 22.16.0 downloaded with publisher SHA256, local FFmpeg/FFprobe, Remotion 4.0.414 and local Chromium. Actual 720p and QHD landscape/portrait silent smoke MP4s verified with FFprobe in `output/smoke/`.
- Milestone 2: FastAPI/SQLite/vanilla UI, project creation, script and validated audio upload, durable job queue, SSE, registered downloads, cancel/retry. API tests pass. Desktop/mobile Chromium checks passed with no page errors or horizontal overflow; screenshots in `output/review/`.
- Milestone 3: FFmpeg preparation and mix, CPU INT8 Faster Whisper base, script alignment, approximate fallback, caption grouping, SRT/VTT, burned captions. A locally synthesized original English recording (5.828 seconds) was actually transcribed with word times; alignment matched all fixture tokens. Bengali recognition quality remains unverified.
- Milestone 4: 24 registered graphics templates, six themes, independent portrait/landscape composition, frame-based animation and local fonts. Every template rendered in both orientations; all 48 repeated random-access frame comparisons matched exactly. Measured title/caption bounds passed for these fixtures. Full editorial review of every possible input/layout remains outside these checks.
- Milestone 5: structured Ollama adapter, strict count/title/label/topic validation, bounded repair and deterministic fallback. Both local Qwen3 models passed real structured inference. The production 1.7B adapter passed without rule fallback on the final English DNS fixture.
- Milestone 6: complete API → durable queue → audio → recognition → alignment → local AI → storyboard → Remotion → NVENC → quality pipeline passed for both QHD orientations. Latest evidence: `output/e2e-1440.json`, project `13872129fad344fca3a68597a924149c`. Full narration, H.264/yuv420p, AAC/48kHz, 30 FPS, duration and full-decode checks passed. Browser playback also passed.
- Milestone 7: optional Wikipedia provider, extraction, robots checks, public-address pinning, source cache and offline fallback. Live research returned two DNS sources; rebinding tests passed. Research does not yet provide rigorous automated factual inconsistency detection.
- Milestone 8: procedural Three.js processor and SVG fallback implemented; actual 3D rendering visually reviewed and deterministic frame comparison passed. Full 100-component library is not complete; the catalog marks the remaining targets as planned.
- Milestone 9: owned-process lifecycle and portable setup scripts implemented; full fresh-machine setup verification pending. Checkpoints, quality report, thumbnail and publishing metadata implemented.

## Tests and issues
- Console launcher: rebuilt `CodeFilm Studio.exe` from `launcher.py`. It handshakes before spawning descendants and uses a Windows Job Object with kill-on-close. Tests passed for Ctrl+Break and abrupt console-owner termination; server, Ollama and worker all stopped, while an unrelated process survived. Literal window-X automation was unavailable in the hidden test console; the explicit Windows close-event handler and kernel job cover that path.
- Algorithm update: unique-anchor/LIS matching plus bounded local diff and indexed occurrence fallback replaces unbounded global matching on repetitive input. Sentence indexing removes repeated whole-script scans. Ambiguous fallback regions are explicitly marked approximate. Caption lookup uses O(log C) binary search and O(1) extra space; shared audio/source hashes are calculated once for both output formats.
- On a synthetic 4,000-repeated-token case, matching took about 0.003 seconds versus 1.79 seconds for the prior unbounded SequenceMatcher. Both matched 4,000 tokens; ambiguity remains recorded. This is a pathological-case benchmark, not a blanket rendering-speed claim.
- After cleanup/optimization: 36 Python tests passing; 7 Vitest tests passing; TypeScript check passing; pip check passing. Console startup/shutdown was retested after removing the legacy code.
- Cleaned-layout regression passed: actual dual 720p production with the new alignment and caption algorithms, browser playback, responsive width, and console-owned shutdown. Evidence: `logs/cleaned-e2e.log`, project `22eae690b5fe4d7eae7f65353012ebf8`. The unrelated sentinel process survived both shutdown tests. The application was left stopped for the next EXE launch.
- Initial QHD pipeline correctly rejected Remotion's yuvj420p output. Final explicit range/pixel conversion fixed it; subsequent full pipeline passed.
- Initial Whisper model download omitted tokenizer/config due CLI argument syntax. Explicit file download corrected it; subsequent transcription passed.
- NVENC diagnostic initially used a frame smaller than this encoder supports. Corrected it to 640×360. Both the CPU and NVENC paths have now produced validated final outputs; latest QHD and 720p outputs used NVENC.
- Existing CodeFilm implementation and user assets preserved. No global package installs or system configuration changes.
- Standalone Ollama 0.9.0, Qwen3 1.7B and 4B are installed locally. Both models passed actual structured inference checks. The 1.7B production adapter also passed strict count/title/labels/topic grounding validation; raw responses and reports are retained in `output/live-director/`. Publisher SHA256 for the historical Ollama archive was not available through rate-limited GitHub metadata; the official HTTPS URL and local checksum are recorded.
- Repeat setup with `-SkipModels -SkipSmoke` passed on this machine; native stop/start and desktop/mobile browser checks passed. A clean-machine installation remains unverified.
- Optional live Wikipedia research returned two DNS sources. Transport-level numeric public-address pinning and DNS-rebinding tests were added and passed.
- Final cancellation stopped an actual active render after 19 frames; retry reused the audio checkpoint and produced validated 720p outputs in both orientations. Evidence: `output/recovery-test.json`, project `31f7e8dfa89e445b8e2b95a91aed214f`. Final grounded-AI QHD run and final component comparisons also passed.
- Visual review exposed empty headings/under-specified diagrams in early model output. Validation now rejects those, enforces exact scene count through the generation schema, and rejects introduced named technologies or ungrounded chart values. A subsequent live model response produced two coherent DNS scenes with full labels.
- Initial Ollama startup created identity keys under the default user `.ollama` folder. Future starts override only the standalone child's USERPROFILE/APPDATA to project-local locations; local copies were staged. Automatic approval review blocked removal of the two session-created original identity files outside the project and supplied no additional reason. They remain untouched; no existing unrelated installation was changed.

## Remaining acceptance work
- Independent fresh-machine setup verification and continued editorial/source review beyond local assistance. The catalog, long-text/theme sweeps and technical scene expansion are completed in the follow-up below.
- Broader Bengali speech-quality testing across speakers and technical vocabulary; long-video stress and audiovisual review.
- The two default-home identity files noted above remain because automatic approval review blocked their cleanup. Future runtime identity files are project-local.


## Evidence-led faceless editing and audio repair - 2026-12-15

- Diagnosed the user's failed AAC production: compressed metadata estimated 136.169512 seconds, while decoded narration contains 136.789333 seconds. The correct 30 FPS timeline is 4104 frames / 136.8 seconds. Duration and A/V checks remain strict; small legacy visual shortfalls hold the last frame, preserving all narration.
- Added measured two-pass loudness normalization, adaptive denoise strength, voice EQ/compression, de-essing, sparse scene-triggered SFX, narration ducking and the user-confirmed short outro. Tests cover exact audio duration and measured loudness/peak behavior.
- Added licensed Commons image discovery/download, topic relevance filters, raster-only ingestion, source excerpts, per-image attribution, hashes and reference-only claim status. Labeled AI-generated imagery is excluded after source review caught a synthetic server picture. These references do not establish every narration claim automatically.
- Added separately composed landscape/portrait documentary exports with bounded four-second image intermediates, local Bengali libass captions last, cached shots and an exported layer timeline. Original media and exports stay local. Three-second samples in both formats rendered and their Bangla title/source layouts were inspected.
- Tested the actual Bengali recording. Whisper base transliterated it; small INT8 produced corrupted text and a float32 trial was stopped after excessive runtime. Local Bengali CTC recognition produced readable Bengali, with about 70% script-token alignment on this recording. This is alignment coverage, not a word-error-rate benchmark; low-confidence timing stays marked approximate. The model is loaded once and processes overlapping bounded windows sequentially.
- Current backend checks: 44 passed. Renderer: seven tests and TypeScript checks passed. A first Vitest invocation from the repository root failed path resolution; invoking it from renderer/ passed.
- Full updated recording completed in project `3f9bfa4bc32f4738803433f032666a0e`, job `5ad77677b62d4abfae0aa87bd06299b4`. Both `youtube_1440.mp4` (2560x1440) and `facebook_1440.mp4` (1440x2560) passed every technical check: 4104 frames at 30 FPS, 136.8-second video, 136.789333-second full audio, -14.0 LUFS and -1.5 dBTP. Twelve licensed reference images, 25 scenes and 16 audio cues are recorded in the project artifacts.
- Portrait Remotion preflight initially found long-caption overflow. Added long-word wrapping. Documentary preview images now come directly from the finished MP4, so their caption/source layout matches the delivered video. Actual landscape/portrait frames were inspected. Backend render source changes invalidate cached exports.
- Final checks: 44 backend tests, seven renderer tests and TypeScript passed; targeted browser playback, eight timeline tracks, source links and mobile layout passed without page errors. Console shutdown checks stop owned server/worker/model processes and preserve an unrelated sentinel.


## Completion follow-up

- Implemented the remaining 76 graphics in six focused modules: cinematic fundamentals, programming, AI, infrastructure, hardware and information graphics. The schema and renderer now share 100 IDs. The initial all-component sweep passed 400 actual still renders (100 x two orientations x deterministic repeat); new long-label/theme sweeps are running after additional wrapping fixes.
- Added procedural Three.js smartphone, laptop and desktop geometry with SVG fallbacks; these are real geometry, not downloaded device images.
- Added local claim/reference review with conservative contextual quantity flags and a list of uncertain captions. It does not certify facts or rewrite the original script. Added a scene component picker using validated properties.
- Documentary editing now alternates licensed image shots with real animated technical cutaways. Batch ranges share one browser per orientation. Source attribution and captions are applied last; preview frames come from the delivered MP4.
- Added explicit English/Bengali spoken technology aliases to alignment. Alias matches aid scene anchors but remain approximate and cannot create exact word timings. On the supplied recording, weighted alignment rose from about 70% to 74%; this is not a recognition word-error-rate score.
- Public FLEURS Bengali sample access was attempted for wider speech validation. Its viewer rejects the scan as too large and the legacy script locations were unavailable. No new recognition-accuracy claim is made without actual additional recordings.
- The theme/layout matrix, hybrid and mechanical stress, updated supplied-recording exports and final browser/regression checks are complete. Publishing status is recorded in the final delivery.


### Follow-up validation evidence

- `output/layout-matrix/report.json`: 1,200 long-label/theme/orientation cases passed. The tighter portrait safe area exposed overflow in four legacy card graphics; replacing their pixel-dependent HTML grids with responsive SVG cards fixed it. The 100-case portrait follow-up and 48 card/theme/orientation checks passed in `report-cinematic-tech-facebook.json` and `report-None-None.json`.
- `output/stress/report.json`: 720-second synthetic-tone MP4 passed all technical checks, including 21,600 frames, full decode, timestamps and zero A/V duration difference. It used a real 8-second hybrid image/animation composition repeated through the container pipeline. Elapsed time was 79.5 seconds, observed summed owned private-memory peak about 890 MiB. This is not a full 12-minute ASR/planning benchmark or a claim about total machine/GPU memory.
- Catalog fixtures were visually inspected, including Three.js smartphone, server rack, load balancer and embeddings. A local browsable gallery is generated by `scripts/catalog_gallery.py`.
- Current regression suite passed 50 backend tests before the final hybrid/picker additions; final totals and user export validation will be recorded after completion.


### Final delivery on 2026-12-15

- Final user project: `3f9bfa4bc32f4738803433f032666a0e`; completed job `6c184805a74143c38a60e025133f7d6d`. Both QHD exports passed every technical check. Video duration 136.8 seconds / 4104 frames; audio 136.789333 seconds; loudness -14.0 LUFS and measured AAC true peak -1.6 dBTP.
- Final timeline: 32 licensed-image shots, 14 animated technical cutaways, 36 caption groups, enhanced continuous narration, 15 scene SFX and the confirmed short outro. Full narration and original inputs remain intact. Older passed exports are archived locally.
- Visual review caught an unsuitable legacy fallback that made ordinary narration words into flowchart nodes. Abstract narration now uses title/reference transitions, while device/server/IP narration gets a meaningful network schematic. Only affected segments needed rerendering; the validated technical clips were reused.
- 55 backend tests, eight renderer tests, TypeScript, dependency consistency, targeted mobile UI, 100-option graphic picker, source/caption review and BOTH video players passed. Browser playback originally checked after only 700 ms; a transient startup stall was fixed in the test by waiting for actual playhead advancement within a bounded eight-second deadline, retaining the real playback requirement.
- Final landscape and portrait frames were visually reviewed. Font scanning now uses the font-only renderer directory, eliminating attempts to parse license text as fonts. Progress reports actual technical-range frames in its own stage.
- A literal window-close probe posted WM_CLOSE successfully but the console did not close in this desktop context within 20 seconds. It is NOT counted as passing. Ctrl+Break and forced owner termination verify the Windows Job Object shutdown path and preserve an unrelated sentinel; the literal X interaction still needs independent desktop confirmation.
- Independent fresh-Windows installation and broader multi-speaker Bengali accuracy remain unverified. Factual review is conservative assistance with topic references, never automatic certification. Legacy backup deletion and the previously noted outside-project identity cleanup remain blocked by automatic approval review, which supplied no detailed reason.
