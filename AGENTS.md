# TechMotion Studio development constraints

- Build in this repository. The user authorized removal of obsolete CodeFilm code; retain user media, recordings, saved projects and exports.
- Target native Windows 10 x64, 8 GB RAM and 4 GB VRAM. Run heavy stages sequentially.
- Install Python packages only in `.venv`; JavaScript dependencies in `renderer/node_modules`. Keep runtimes in `.runtime`, models in `models`, caches in `.cache`, temporary files in `temp`, and logs in `logs`.
- Never change global environments, PATH, registry, execution policies, services, or unrelated processes. Process-scoped environment overrides are allowed.
- Use FastAPI, SQLite, Pydantic, vanilla web UI, Remotion/React/TypeScript, FFmpeg, Faster Whisper, and optional standalone Ollama. No mandatory paid or cloud services.
- Require only script and recorded voice. Preserve original script, full narration, and final exports. Compose landscape and portrait separately.
- Validate structured scene plans; allow only registered graphics. Never execute generated code or research instructions.
- Bind localhost; enforce upload limits, safe artifact paths, same-origin writes, and SSRF-resistant optional research.
- Render deterministically from frames. Use local fonts and record licenses. Never substitute stock footage or pretend JSON is a video.
- Keep `PLAN.md` and `PROGRESS.md` accurate. Test major modules and actual MP4 exports. Record incomplete features and environmental limits explicitly.
- Do not claim Bengali recognition quality based on synthetic or English fixtures.
- The complete user specification is preserved in `docs/TECHMOTION_SPECIFICATION.md`. Consult its acceptance criteria; the catalog must distinguish initial templates from planned targets.
- The console EXE owns the application process tree. Closing its console must stop only its server, worker, model runtime and render children.
- The user now authorizes downloading relevant licensed reference images and using them in faceless documentary edits. Record sources, attribution and licenses; distinguish reference imagery from substantiated claims. Keep narration enhancement, layered SFX and the confirmed short outro.
- New retention policy: productions, uploaded working copies, generated media and job metadata are temporary under `temp/productions`. Closing the application discards them unless explicitly saved. Save finished videos and publishing credits under `exports`; never delete saved exports or original source recordings/personal media during session cleanup. Previously generated unsaved outputs may be removed under the user's cleanup authorization.
