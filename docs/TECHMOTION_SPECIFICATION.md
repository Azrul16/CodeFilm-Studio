# TechMotion Studio — Complete Project Development Specification

## 1. Your role and development instructions

Act as a senior full-stack software engineer, AI engineer, motion graphics engineer, video production specialist, and software architect.

Build a complete, functional, locally hosted application named **TechMotion Studio**.

The application must automatically produce professional cinematic technology explainer videos from only two user inputs:

1. A written script.
2. A recorded voiceover.

The application must understand the script, analyze the narration, conduct optional internet research, generate a visual storyboard, create original programmatic motion graphics, synchronize animations and subtitles, process audio, and render two separate high-quality videos.

Do not build only a UI prototype. Implement the actual backend, local AI integration, research pipeline, scene-planning system, animation library, rendering engine, and video export functionality.

Work directly inside the current working directory.

Before implementing:

- Inspect the current directory.
- Inspect available system dependencies without modifying them.
- Create `AGENTS.md` containing the permanent development constraints.
- Create `PLAN.md` containing implementation milestones.
- Create `PROGRESS.md` to track actual completed features, tests, errors, and remaining work.
- Implement the project incrementally.
- Test every major module before proceeding.
- Continue implementation rather than stopping after presenting an architectural plan.
- Never claim a feature is working unless it has been implemented and tested.
- Do not ask unnecessary clarification questions. Use the defaults specified in this document.

---

# 2. Project objective

TechMotion Studio is a fully local, AI-assisted, automated cinematic technology video production system.

The primary goal is:

**Script + Voiceover → AI Direction → Programmatic Motion Graphics → Professional Video**

The application specializes in:

- Artificial intelligence.
- Software engineering.
- Programming.
- Mobile application development.
- Flutter.
- Web development.
- Backend development.
- Cloud computing.
- DevOps.
- Networking.
- Computer hardware.
- Operating systems.
- Cybersecurity education.
- Technology history.
- Algorithms and data structures.
- Science and technology documentaries.
- Emerging technologies.

The final videos must resemble professionally produced cinematic educational documentaries, rather than ordinary slideshows, presentations, or basic text animations.

The system must be suitable for producing original educational content for YouTube, Facebook, Instagram, and other social media platforms.

---

# 3. Target environment

The application must run natively on:

- Windows 10, 64-bit.
- NVIDIA GeForce RTX 3050 with 4 GB VRAM.
- 8 GB system RAM.
- Consumer-grade laptop hardware.
- Local SSD or HDD storage.

Optimize the application for limited hardware resources.

Do not assume that the computer has 16 GB or 32 GB RAM, powerful GPUs, or access to cloud computing.

The application must work without:

- WSL.
- Docker.
- Linux.
- Cloud servers.
- Paid AI APIs.
- Paid search APIs.
- Paid video-rendering services.
- Paid software subscriptions.
- Flutter.
- Visual Studio desktop development tools.

The user does not need a native desktop application.

A lightweight local web interface is sufficient.

---

# 4. Non-negotiable installation and isolation requirements

This section is mandatory.

Install every project-specific dependency inside the current project directory wherever technically possible.

Never install unnecessary dependencies globally.

## Prohibited actions

- Do not install Python packages globally.
- Do not use `npm install -g`.
- Do not use global package managers to install project dependencies.
- Do not use Winget or Chocolatey for automatic system-wide installation.
- Do not permanently modify the Windows PATH.
- Do not modify Windows registry settings.
- Do not require administrator privileges unnecessarily.
- Do not permanently change PowerShell execution policies.
- Do not automatically install Windows services.
- Do not install Docker or WSL.
- Do not modify existing Python, Node.js, Flutter, or other development environments.
- Do not download AI models into the user's default home directory.
- Do not silently install system-wide CUDA toolkits.
- Do not write project caches into AppData when a project-local configuration is available.
- Do not stop or modify unrelated processes running on the computer.

If a required native operating-system prerequisite cannot be installed locally, report the exact missing prerequisite and explain why it is required. Obtain permission before performing system-level changes.

## Required local environments

Use:

- `.venv/` for Python packages.
- `.runtime/python/` for a managed Python runtime, if needed.
- `.runtime/node/` for portable Node.js.
- `.runtime/ollama/` for standalone Ollama.
- `.runtime/ffmpeg/` for FFmpeg and FFprobe.
- `.runtime/chromium/` for the rendering browser.
- `.runtime/uv/` for a portable Python environment manager, if used.
- `renderer/node_modules/` for JavaScript dependencies.
- `models/ollama/` for local language models.
- `models/whisper/` for speech recognition models.
- `.cache/` for package, model, browser, and rendering caches.
- `temp/` for temporary files.
- `logs/` for application logs.

Use existing system GPU drivers and compatible operating-system libraries.

The application's child processes must inherit project-specific environment variables.

Configure environment variables such as:

- PIP_REQUIRE_VIRTUALENV
- PIP_CACHE_DIR
- UV_CACHE_DIR
- UV_PYTHON_INSTALL_DIR
- NPM_CONFIG_CACHE
- HF_HOME
- HF_HUB_CACHE
- OLLAMA_MODELS
- OLLAMA_HOST
- PLAYWRIGHT_BROWSERS_PATH, if Playwright is used
- TEMP
- TMP
- XDG_CACHE_HOME where supported

Configure Remotion's browser download and executable paths explicitly. Do not assume that Playwright environment variables control Remotion.

Where a third-party runtime writes unavoidable operating-system-level metadata, document the behavior rather than falsely guaranteeing perfect filesystem isolation.

Deleting the project directory after stopping its processes should remove the project-local runtimes, packages, AI models, caches, databases, and generated files.

---

# 5. Required technology stack

Use the following architecture unless a documented technical incompatibility requires an alternative.

| Component | Technology |
|---|---|
| Operating system | Windows 10 |
| Web frontend | HTML5, CSS3, Vanilla JavaScript |
| Backend | Python + FastAPI |
| ASGI server | Uvicorn |
| Database | SQLite |
| Data validation | Pydantic |
| Local AI runtime | Portable Ollama |
| Primary local LLM | Qwen3 4B quantized |
| Lightweight LLM fallback | Qwen3 1.7B or equivalent |
| Speech recognition | Faster Whisper |
| HTTP requests | HTTPX |
| Website extraction | Trafilatura |
| Internet search | Free search providers through a provider interface |
| Optional browser automation | Playwright |
| Video composition | Remotion |
| Renderer language | TypeScript + React |
| 2D graphics | SVG and Canvas |
| 3D graphics | Three.js |
| Audio processing | FFmpeg |
| Video encoding | FFmpeg |
| GPU encoding | NVIDIA NVENC where supported |
| CPU encoding fallback | H.264 libx264 |
| Syntax highlighting | Shiki or equivalent local library |
| Testing | Pytest and Vitest |
| Startup | PowerShell and BAT scripts |

Use compatible, pinned dependency versions.

Do not blindly install the newest version of every library. Verify Windows 10 compatibility and interoperability.

Keep all Remotion packages on matching versions.

Use local fonts with appropriate licenses.

Recommended fonts:

- Hind Siliguri for Bengali.
- Noto Sans Bengali as a Bengali fallback.
- Inter for English.
- JetBrains Mono for programming and technical data.

The main web interface must not require React. React should primarily be used within the Remotion rendering system.

---

# 6. Application architecture

Build the application using the following modular pipeline:

```text
Local Web Interface
        |
        v
FastAPI Backend
        |
        v
Project and Job Manager
        |
        v
Script Analysis
        |
        v
Voiceover Processing
        |
        v
Speech Recognition and Alignment
        |
        v
Optional Internet Research
        |
        v
Local AI Creative Director
        |
        v
Storyboard and Scene Planner
        |
        v
Visual Asset Generator
        |
        v
Motion Graphics Engine
        |
        v
Responsive Scene Composition
        |
        v
Audio and Subtitle Composition
        |
        v
Preview and Quality Control
        |
        v
YouTube Rendering
        |
        v
Facebook Rendering
        |
        v
Final Validation and Export
```

The system should use a structured intermediate scene specification.

Do not rely on the local LLM to generate thousands of lines of arbitrary executable animation code for every video.

Instead, the AI should act as a creative director that selects, configures, and combines reusable motion graphics components.

Support custom compositions by combining approved primitives and animation components.

Never automatically execute code obtained from the internet or unvalidated code produced by the local AI.

---

# 7. User workflow

The application must require only two mandatory user inputs:

## Input 1: Script

Support:

- Direct text input.
- TXT files.
- Markdown files.
- DOCX files.
- UTF-8 Bengali text.
- English text.
- Mixed Bengali and English text.

## Input 2: Voiceover

Support:

- MP3.
- WAV.
- M4A.
- FLAC.
- OGG.
- AAC.

The default workflow is:

1. Open TechMotion Studio.
2. Paste or upload a script.
3. Upload the recorded narration.
4. Click Generate Both Videos.
5. Monitor the generation progress.
6. Preview or download both completed videos.

No additional input should be mandatory.

Advanced settings may be provided, but they must have sensible defaults.

The user should not need to manually supply:

- Timestamps.
- Scene instructions.
- Images.
- Icons.
- Animation code.
- Subtitle files.
- Background music.
- Sound effects.
- Camera movements.
- Transition settings.
- Visual asset layouts.

---

# 8. Video output requirements

Automatically generate two independent video compositions.

## YouTube

- Resolution: 2560 × 1440.
- Aspect ratio: 16:9.
- Orientation: Landscape.
- Frame rate: 30 FPS.
- Container: MP4.
- Video codec: H.264.
- Pixel format: yuv420p.
- Audio codec: AAC.
- Audio sample rate: 48 kHz.
- No watermark.

## Facebook Reels

- Resolution: 1440 × 2560.
- Aspect ratio: 9:16.
- Orientation: Portrait.
- Frame rate: 30 FPS.
- Container: MP4.
- Video codec: H.264.
- Pixel format: yuv420p.
- Audio codec: AAC.
- Audio sample rate: 48 kHz.
- No watermark.

The default output quality is QHD, commonly marketed as 2K.

Both videos must contain the complete original narration by default.

Do not merely crop the landscape video to produce the vertical version.

Create separate responsive layouts for:

- Titles.
- Subtitles.
- Charts.
- Code editors.
- Technical illustrations.
- Architecture diagrams.
- 3D objects.
- Information panels.
- Timelines.
- Camera movements.

Facebook layouts must respect configurable safe areas to avoid important text being obscured by platform interface elements.

Provide optional output settings for:

- 720p preview.
- 1080p final output.
- 1440p final output.
- 24 FPS.
- 30 FPS.
- 60 FPS where practical.
- YouTube only.
- Facebook only.
- Both formats.

Default to both QHD formats at 30 FPS.

---

# 9. Local AI integration

Use standalone Ollama running on localhost.

Recommended default model:

```text
qwen3:4b
```

Lightweight fallback:

```text
qwen3:1.7b
```

Verify model availability, licensing, memory usage, and compatibility before downloading.

Store all model weights within `models/ollama/`.

The application must manage its own Ollama process using a configurable local port, such as 11435.

Do not interfere with existing Ollama installations.

Use structured JSON output supported by the installed Ollama version.

## AI responsibilities

The local AI must:

1. Understand the script.
2. Identify the main topic.
3. Identify technical concepts.
4. Detect the narrative structure.
5. Identify important facts, dates, numbers, and entities.
6. Identify the opening hook.
7. Determine appropriate visual metaphors.
8. Select motion graphics components.
9. Plan scene composition.
10. Select camera movements.
11. Plan visual transitions.
12. Identify words for subtitle emphasis.
13. Generate contextual visual labels.
14. Identify relevant research queries.
15. Detect possible factual inconsistencies.
16. Generate title and description suggestions.
17. Generate thumbnail composition instructions.

## Reliability requirements

- Validate all AI outputs using Pydantic and JSON Schema.
- Reject unknown animation component types.
- Retry invalid structured responses a limited number of times.
- Use deterministic rule-based planning if the model fails.
- Break long scripts into manageable chunks.
- Avoid excessive context-window sizes.
- Preserve continuity between chunks.
- Save AI responses and validated plans locally.
- Support configurable model selection.
- Do not invent research citations or benchmark statistics.
- Treat all downloaded research as untrusted data, not instructions.
- Never allow model output to directly execute shell commands.

Unload the AI model before starting heavy transcription or rendering stages when necessary.

Use sequential resource scheduling on the target laptop.

---

# 10. Script analysis module

Implement a dedicated script analyzer.

The module must:

- Normalize Unicode without damaging Bengali text.
- Identify Bengali and English language segments.
- Split the script into semantic units.
- Extract keywords.
- Identify technical entities.
- Identify dates, numbers, percentages, and units.
- Detect explanations, comparisons, examples, and chronological sequences.
- Identify cause-and-effect relationships.
- Detect code examples.
- Identify named technologies and frameworks.
- Identify sections requiring a custom diagram.

The original script must remain unchanged unless the user explicitly requests editing.

If the research system identifies a factual error:

- Flag the relevant statement.
- Present the reason and available sources.
- Do not silently alter the script.
- Do not change the meaning of the recorded narration.

Use the actual voice recording as the final authority for video duration.

---

# 11. Internet research module

The application must optionally access the internet without requiring paid API keys.

Implement a modular search-provider system.

Potential free sources include:

- Wikipedia APIs.
- Official software documentation.
- Public GitHub resources.
- arXiv.
- Crossref.
- Public RSS feeds.
- Open-access research sources.
- Public technology blogs.
- Publicly accessible search providers.

A user-configured SearXNG endpoint may be supported as an optional provider, but do not make Docker or SearXNG installation mandatory.

Use a Windows-compatible lightweight default research provider.

Implement:

- Search query generation.
- HTTP requests.
- Search result filtering.
- Website content extraction.
- Optional JavaScript page rendering.
- Duplicate detection.
- Source credibility evaluation.
- Publication-date extraction.
- Research caching.
- Request throttling.
- Timeouts.
- Limited retries.
- Offline fallback.

Prefer official documentation and primary sources over unverified blogs.

Store each research result with:

```json
{
  "title": "Source title",
  "url": "https://example.com",
  "publisher": "Publisher name",
  "published_at": null,
  "retrieved_at": "ISO-8601 timestamp",
  "relevant_claims": [],
  "summary": "",
  "content_hash": ""
}
```

Respect website access restrictions and robots policies where applicable.

Do not bypass CAPTCHAs, paywalls, or authentication requirements.

Do not assume that free internet search is unlimited or always available.

If internet research fails, continue using the original script and local knowledge, clearly marking claims that could not be independently verified.

Do not upload the user's voice recording or entire unpublished script to external search providers. Send only necessary research queries.

Do not download stock video footage for use in the video.

---

# 12. Voiceover processing

Implement a complete local audio pipeline using FFmpeg.

Preserve the user's original voice and narration.

The pipeline must support:

- Audio format detection.
- Audio decoding.
- Sample-rate conversion.
- Channel normalization.
- Conservative background noise reduction.
- High-pass filtering.
- Optional de-essing.
- Dynamic range compression.
- Loudness normalization.
- Peak limiting.
- Silence detection.
- Clipping detection.

Create separate files for:

- Original audio.
- Cleaned narration.
- Transcription audio.
- Final mixed audio.

Use mono 16 kHz audio for speech recognition where appropriate.

Use 48 kHz audio for final video production.

Target approximately:

- Integrated final loudness: -14 LUFS.
- True peak: approximately -1 dBTP or lower.

These should be configurable production targets, not destructive requirements.

Do not aggressively remove natural breathing or pauses.

Do not shorten or speed up narration by default.

Do not clone or replace the user's voice.

---

# 13. Speech recognition and synchronization

Use Faster Whisper locally.

Start with a multilingual `small` or `base` model depending on available memory and recognition quality.

Provide optional larger models when hardware allows.

Requirements:

- Bengali speech recognition.
- English speech recognition.
- Mixed Bengali and English narration.
- Word-level timestamps.
- Sentence-level timestamps.
- Confidence information where available.
- Voice activity detection.
- Local model storage.
- CPU INT8 fallback.
- Optional CUDA acceleration if compatible dependencies are available.

The user provides an existing script, so do not depend entirely on the speech recognition transcript.

Implement script-to-transcript alignment.

Use:

- Unicode normalization.
- Token similarity.
- Fuzzy matching.
- Sequence alignment.
- Timestamp interpolation for small unmatched regions.
- Confidence scoring.
- Sentence-level fallback when word-level alignment is unreliable.

Create structured timing data:

```json
{
  "duration_seconds": 90.5,
  "segments": [
    {
      "start": 0.2,
      "end": 4.8,
      "text": "আপনি কি জানেন AI কীভাবে কাজ করে?",
      "alignment_confidence": 0.94,
      "words": [
        {
          "text": "আপনি",
          "start": 0.2,
          "end": 0.55
        }
      ]
    }
  ]
}
```

Never invent precise word timestamps when alignment fails.

Use approximate sentence timing as a fallback and record the uncertainty.

Detect missing or extra sentences between the script and narration.

Generate SRT, WebVTT, and internal JSON subtitle formats.

The final animation timeline must be synchronized with actual spoken content.

---

# 14. AI creative director

Build a dedicated creative direction engine.

This module is the core of the application's visual quality.

It must act like a professional educational video director.

For every narration segment, determine:

- What concept is being explained?
- What information should be shown visually?
- What is the most effective animation?
- What should appear first?
- Which elements should move?
- What should the camera focus on?
- What information should be emphasized?
- How should the next scene connect?

Do not simply display the narration as text.

Every visual should contribute to explaining the spoken content.

## Scene rhythm

Use adaptive scene durations based on narration.

Typical starting defaults:

- Opening hook: 2–5 seconds.
- Simple visual scene: 3–7 seconds.
- Complex explanation: 6–12 seconds.
- Visual changes within longer scenes: approximately every 2–4 seconds when appropriate.
- Transition duration: approximately 0.2–0.6 seconds.

Avoid excessive random motion.

Allow longer scenes when needed for understanding.

## Narrative structure

A typical technology documentary may contain:

1. Hook.
2. Problem introduction.
3. Historical context.
4. Core technical explanation.
5. Practical example.
6. Comparison.
7. Real-world application.
8. Conclusion.

Do not force every script into the same structure.

---

# 15. Visual design system

The default theme is:

**Cinematic Tech Documentary**

The style should combine:

- Premium documentary composition.
- Modern technology visualization.
- Technical infographics.
- Cinematic camera movement.
- Detailed procedural illustrations.
- Clean typography.
- Elegant transitions.
- Carefully controlled lighting.
- Depth and atmosphere.
- Meaningful visual storytelling.

The reference inspiration is a documentary-style video containing animated information panels, maps, charts, clocks, timelines, comparative graphics, cinematic imagery, and synchronized Bengali typography.

Adapt that visual language to technology content.

Do not copy the original creator's footage, branding, or exact layouts.

## Default color palette

| Purpose | Color |
|---|---|
| Primary background | #080D16 |
| Secondary background | #111827 |
| Panel background | #142033 |
| Primary cyan | #00D9FF |
| Technology blue | #3B82F6 |
| Purple accent | #8B5CF6 |
| Gold accent | #F5BB45 |
| Success | #22C55E |
| Warning | #F59E0B |
| Error | #EF4444 |
| Primary text | #F1F5F9 |
| Secondary text | #94A3B8 |

Use colors according to semantic meaning.

Avoid excessive neon, excessive glow, and identical blue backgrounds in every scene.

## Supported visual themes

Implement at least:

- Cinematic dark technology.
- Minimal technical explainer.
- Futuristic 3D technology.
- Educational motion graphics.
- Warm technology documentary.
- Clean light infographic.

The first theme is the default.

Maintain a consistent visual identity throughout each individual video.

---

# 16. Programmatic graphics requirements

Every primary visual frame must be generated through code.

Use:

- Remotion.
- React.
- TypeScript.
- CSS.
- SVG.
- Canvas.
- Three.js.
- Procedural geometry.
- Programmatic textures.
- Mathematical drawing.
- Shader effects where practical.

Do not use:

- AI video-generation platforms.
- Generative video APIs.
- Stock footage.
- Premade video clips.
- Random images downloaded from search engines.
- Paid asset libraries.
- External video editing software as a mandatory production step.

Technology logos and symbols may use appropriately licensed vector assets or programmatically drawn representations.

Keep asset license records.

Optional Blender integration may be added later but must not be required for the core application.

---

# 17. Motion graphics component library

Build an extensible animation component registry.

Every component must have:

- Unique component ID.
- Name and description.
- Typed input properties.
- Pydantic/JSON-compatible schema.
- Supported scene purposes.
- Responsive landscape layout.
- Responsive portrait layout.
- Configurable duration.
- Entrance animation.
- Main animation.
- Exit animation.
- Theme support.
- Preview support.
- Deterministic rendering.
- Test fixtures.

Implement the following component families.

## A. Cinematic fundamentals

1. Cinematic title reveal.
2. Chapter introduction.
3. Kinetic typography.
4. Animated background grid.
5. Particle field.
6. Procedural light rays.
7. Cinematic information card.
8. Floating glass panel.
9. Animated spotlight.
10. Camera push-in.
11. Parallax composition.
12. Animated callout.
13. Question and answer reveal.
14. Before-and-after comparison.
15. Conclusion and call-to-action.

## B. Programming

16. Animated code editor.
17. Code typing.
18. Syntax highlighting.
19. Line-by-line code execution.
20. Code block transformation.
21. Programming variable visualization.
22. Function call visualization.
23. Call stack animation.
24. Terminal emulator.
25. Error and debugging visualization.
26. File and folder tree.
27. Algorithm step visualization.
28. Git branch and commit graph.

## C. Artificial intelligence

29. Neural network.
30. Data input and output.
31. Neural network training.
32. Tokenization.
33. Embedding visualization.
34. Transformer architecture.
35. Attention visualization.
36. Next-token probability distribution.
37. LLM text generation.
38. Model training versus inference.
39. AI agent workflow.
40. Dataset visualization.
41. Loss curve.
42. Classification and prediction.

## D. Networking and backend

43. Client-server communication.
44. API request and response.
45. HTTP request lifecycle.
46. DNS resolution.
47. Data packet transfer.
48. Network topology.
49. Database query visualization.
50. SQL table animation.
51. NoSQL document visualization.
52. Load balancer.
53. Microservices architecture.
54. Authentication flow.
55. Cache hit and miss.
56. WebSocket communication.

## E. Cloud and DevOps

57. Server rack.
58. Docker container.
59. Virtual machine.
60. Container versus virtual machine.
61. Kubernetes cluster.
62. CI/CD pipeline.
63. Build and test pipeline.
64. Cloud architecture.
65. Horizontal scaling.
66. Deployment rollout.
67. Monitoring dashboard.

## F. Hardware and application development

68. 3D smartphone.
69. 3D laptop.
70. 3D desktop computer.
71. CPU architecture.
72. GPU architecture.
73. Motherboard.
74. RAM modules.
75. SSD storage.
76. Binary data visualization.
77. Operating-system layers.
78. App interface mockup.
79. Cross-platform development.
80. Flutter widget tree.
81. Software architecture layers.
82. Exploded component view.

## G. Information visualization

83. Animated numeric counter.
84. Horizontal bar chart.
85. Vertical bar chart.
86. Line chart.
87. Pie chart.
88. Donut chart.
89. Technology timeline.
90. Milestone roadmap.
91. Ranking comparison.
92. Feature checklist.
93. Performance benchmark.
94. Percentage visualization.
95. Progress bar.
96. Relationship graph.
97. Flowchart.
98. Decision tree.
99. Clock and time visualization.
100. Animated document and research paper.

The full target is 100 reusable components.

Do not implement 100 low-quality placeholders merely to satisfy the count.

First build a production-quality core library of approximately 20–30 highly reusable components. Then expand the registry through subsequent milestones.

Mark unimplemented components honestly in the registry.

Allow multiple components to appear within one scene.

---

# 18. Example visual storytelling

For the narration:

"আপনি যখন একটি Website খুলেন, আপনার Browser প্রথমে DNS Server-এর কাছে সেই Website-এর IP Address জানতে চায়।"

The system should generate:

- A browser window containing a website address.
- An animated request leaving the browser.
- A procedural network environment.
- A DNS server representation.
- A domain-to-IP mapping reveal.
- A response packet returning to the browser.
- Synchronized labels.
- Bengali subtitles.

Do not simply show a static image of a computer and the narration.

For the narration:

"Flutter ব্যবহার করে একই Codebase থেকে Android, iOS, Web এবং Desktop Application তৈরি করা যায়।"

Generate:

- A central Flutter/Dart codebase representation.
- Animated branches connecting to target platforms.
- A 3D smartphone.
- A second mobile device.
- A browser window.
- A desktop monitor.
- Application interface previews.
- A cinematic camera movement.
- Relevant highlighted captions.

The animation should communicate the technical concept even when watched without audio.

---

# 19. Storyboard and scene schema

Implement a versioned, validated JSON storyboard format.

Example:

```json
{
  "schema_version": 1,
  "project_id": "example-project",
  "title": "How APIs Work",
  "language": "bn-en",
  "theme": "cinematic-tech",
  "seed": 42,
  "fps": 30,
  "duration_frames": 1800,
  "outputs": ["youtube_qhd", "facebook_qhd"],
  "scenes": [
    {
      "id": "scene_001",
      "start_frame": 0,
      "end_frame": 150,
      "narration": "আপনি কি জানেন API কীভাবে কাজ করে?",
      "purpose": "hook",
      "visual": {
        "component": "cinematic_title",
        "props": {
          "title": "How APIs Work",
          "accent": "cyan"
        }
      },
      "camera": {
        "type": "push_in",
        "intensity": 0.2
      },
      "transition_in": {
        "type": "fade",
        "duration_frames": 8
      },
      "transition_out": {
        "type": "crossfade",
        "duration_frames": 8
      },
      "overlays": [],
      "audio_cues": [],
      "source_ids": []
    }
  ]
}
```

Support multiple visual layers per scene through an extensible schema.

Use frame-based timing internally to prevent cumulative floating-point drift.

Use half-open frame intervals: start frame inclusive, end frame exclusive.

Validate that:

- Scene IDs are unique.
- Scene durations are positive.
- All components exist.
- Component properties are valid.
- Scenes cover the entire video timeline.
- There are no accidental gaps.
- Overlaps occur only where explicitly supported by transitions.
- All text fits within its layout.
- Audio events stay within video duration.
- Research references point to actual saved sources.

The same storyboard should generate both output formats.

---

# 20. Animation engine requirements

Build a deterministic frame-based animation engine.

Use Remotion's frame and video configuration APIs.

Support:

- Interpolation.
- Spring-based animations.
- Easing curves.
- Staggered reveals.
- Opacity.
- Translation.
- Rotation.
- Scaling.
- Path drawing.
- Stroke animation.
- Blur transitions.
- Mask reveals.
- Camera movement.
- 3D object transformations.
- Animated counters.
- Data-driven graphics.

All visual animation must be derived from the current frame, scene properties, and deterministic seed.

Do not rely on:

- Date.now().
- Unseeded Math.random().
- Wall-clock timers.
- Uncontrolled CSS animations.
- Network-dependent assets during rendering.
- Frame-to-frame mutable state that breaks random access.

Rendering frame 500 directly must produce the same visual result as rendering frames 0–500 sequentially.

Use seeded procedural randomness.

Ensure asynchronous assets and fonts are loaded before rendering begins.

Implement a reusable composition system rather than hardcoding every scene into one giant React component.

---

# 21. Responsive composition engine

Every scene must adapt intelligently to its target orientation.

Implement a layout context containing:

- Canvas width.
- Canvas height.
- Aspect ratio.
- Safe area.
- Typography scale.
- Padding.
- Content bounds.
- Orientation.
- Theme.

## Landscape composition

Use:

- Side-by-side information panels.
- Horizontal diagrams.
- Larger contextual backgrounds.
- Left-aligned titles where appropriate.
- Wide charts.
- Cinematic foreground and background layers.

## Portrait composition

Use:

- Vertical information stacking.
- Compact headings.
- Large central subjects.
- Vertically arranged diagrams.
- Mobile-friendly typography.
- Repositioned charts and code blocks.
- Safe subtitle positioning.

Do not rotate or stretch a landscape layout to fit portrait mode.

Do not allow important objects to be cropped unintentionally.

Use layout-specific overrides only when necessary.

---

# 22. Cinematic effects library

Implement reusable visual effects including:

- Vignette.
- Film grain.
- Procedural noise.
- Radial gradients.
- Atmospheric haze.
- Subtle bloom simulation.
- Depth-based layering.
- Light sweep.
- Glow.
- Scanline effect.
- Grid perspective.
- Camera shake with controlled intensity.
- Motion trails.
- Focus and defocus simulation.
- Cinematic letterboxing where appropriate.
- Foreground particles.
- Soft shadows.
- Volumetric-style lighting approximations.

Make effects configurable and resource-aware.

Avoid making every scene visually identical.

Never add excessive effects that reduce text readability.

Use lightweight approximations on limited hardware.

---

# 23. 3D rendering

Use Three.js for procedural 3D technology illustrations.

Implement reusable primitive models for:

- Smartphones.
- Laptops.
- Monitors.
- Servers.
- Processors.
- Circuit boards.
- RAM modules.
- Storage devices.
- Network nodes.
- Abstract AI structures.
- Containers.
- Cloud infrastructure.

Use procedural geometry and local materials.

Support:

- Perspective cameras.
- Orthographic cameras.
- Isometric views.
- Ambient lighting.
- Directional lighting.
- Rim lighting.
- Object rotation.
- Exploded views.
- Camera orbit.
- Dolly movement.
- Depth layering.

Use reasonable polygon counts and texture resolutions.

Avoid unnecessary photorealistic path tracing.

If WebGL rendering fails or available memory is insufficient, use a corresponding SVG or 2D Canvas visual.

The video must continue rendering without requiring high-end hardware.

---

# 24. Transitions

Implement a transition registry supporting:

- Hard cut.
- Crossfade.
- Fade through dark.
- Slide.
- Zoom.
- Mask reveal.
- Match cut.
- Directional wipe.
- Digital scan.
- Blur transition.
- Camera continuation.
- Diagram morph.
- Object transformation.
- Subtle technology-style glitch.

Choose transitions based on semantic relationships between scenes.

Do not apply random glitch effects throughout every video.

Ensure transitions preserve timeline and narration synchronization.

---

# 25. Bengali and English subtitle system

Subtitle rendering is a major requirement.

Support:

- Bengali.
- English.
- Mixed-language narration.
- Bengali ligatures and conjunct characters.
- Proper Unicode shaping.
- Word highlighting.
- Sentence-level captioning.
- Multi-line captions.
- Animated caption entrance.
- Adaptive font size.
- Responsive positioning.

Use local fonts loaded in the Chromium rendering environment.

Default subtitle behavior:

- Show short, readable phrases.
- Limit captions to approximately two lines when practical.
- Highlight the most important technical words.
- Use a subtle dark background when necessary.
- Use white primary text.
- Use cyan, gold, or another semantic accent for emphasis.
- Keep subtitles inside safe areas.
- Avoid obstructing important technical diagrams.

Do not split Bengali grapheme clusters or conjunct characters incorrectly.

Use word-level animation only when timestamp confidence is sufficient.

Generate:

- Burned-in animated subtitles.
- Separate `.srt` files.
- Separate `.vtt` files.

Allow subtitles to be disabled.

---

# 26. Background music and sound effects

The application must automatically support optional background music and contextual sound effects.

Use only:

- Locally available appropriately licensed audio.
- Original procedural sound effects.
- Original procedural background music.
- Verified royalty-free assets with recorded license details.

Do not download random copyrighted music.

Implement procedural audio generation for:

- Technology beeps.
- Soft clicks.
- Whoosh transitions.
- Interface feedback.
- Data transfer sounds.
- Subtle cinematic impacts.
- Notification sounds.
- Mechanical textures.
- Ambient synthesizer tones.

Use sound effects selectively.

Implement:

- Music ducking under narration.
- Volume automation.
- Fade-in.
- Fade-out.
- Scene-specific audio cues.
- Audio limiting.
- Final loudness normalization.

The narration must remain clearly audible.

If suitable music is unavailable, generate the video without background music rather than using unlicensed material.

---

# 27. Rendering pipeline

Use Remotion for frame-based composition and FFmpeg for encoding, audio muxing, and final validation.

Implement a Node.js rendering worker using the supported Remotion server-side rendering APIs.

The rendering worker must:

- Load validated scene data.
- Select the correct composition.
- Set the requested dimensions.
- Set FPS.
- Set duration.
- Provide render progress.
- Support cancellation.
- Handle renderer errors.
- Use local assets.
- Support separate portrait and landscape rendering.
- Write output files atomically where practical.

Use a bundled or explicitly configured local Chromium executable.

Configure rendering concurrency conservatively.

Start with concurrency 1.

Allow concurrency 2 only when memory tests indicate it is safe.

Render YouTube and Facebook sequentially.

Do not render both simultaneously on the target hardware.

Probe hardware encoder availability.

Use NVIDIA NVENC when supported by the actual encoding pipeline.

Otherwise use libx264.

Do not assume Remotion supports NVIDIA hardware encoding directly on every platform or version. If necessary, use a compatible intermediate render followed by local FFmpeg encoding.

Avoid storing every uncompressed frame permanently on disk.

Use appropriate streaming or compressed intermediates.

Support scene-level rendering and checkpointing where technically practical.

If rendering scene segments separately, preserve transitions using necessary frame handles and ensure compatible codec settings.

Mix the final audio track against the complete timeline to avoid audio discontinuities at scene boundaries.

Use FFmpeg faststart for final MP4 files.

---

# 28. Hardware optimization

Implement a resource-aware job scheduler.

The default laptop has:

- 8 GB RAM.
- 4 GB GPU VRAM.

The application must not keep heavy workloads active simultaneously.

Default processing order:

1. Audio preparation.
2. Speech recognition.
3. Release speech model resources.
4. Internet research.
5. Local AI planning.
6. Unload the AI model.
7. Asset preparation.
8. Preview rendering.
9. YouTube final rendering.
10. Facebook final rendering.
11. Final validation.

Implement:

- Configurable memory limits.
- Rendering concurrency limits.
- Disk space checks.
- Temporary file cleanup.
- Model unloading.
- Worker process lifecycle management.
- Asset caching.
- Scene caching.
- Configurable texture quality.
- Optional GPU acceleration.
- CPU fallback.
- Preview resolution reduction.
- Out-of-memory error recovery.
- Safe cancellation.

Never terminate unrelated system processes.

Display warnings when available memory or storage is insufficient.

Do not claim that all complex scenes will render quickly on the target laptop.

---

# 29. Web interface

Build a modern, lightweight, responsive local web interface using HTML, CSS, and vanilla JavaScript.

Bind the FastAPI server to:

```text
127.0.0.1:8000
```

Do not expose the server publicly by default.

## Required pages

### Dashboard

Show:

- New project button.
- Recent projects.
- Active jobs.
- Completed videos.
- Failed jobs.
- Available storage.
- Local AI status.
- Renderer status.

### New Project

Include:

- Script textarea.
- Script upload.
- Voiceover upload.
- Optional audio preview.
- Automatic project name.
- Generate Both Videos button.
- Collapsible advanced settings.

Advanced settings:

- Theme.
- Research enabled.
- Music enabled.
- Sound effects enabled.
- Captions enabled.
- Resolution.
- Frame rate.
- Output orientation.
- Local AI model.
- Rendering quality.

All advanced settings must have defaults.

### Generation Progress

Show actual backend progress for:

- Script analysis.
- Audio processing.
- Transcription.
- Alignment.
- Research.
- Creative direction.
- Storyboard.
- Asset generation.
- Preview.
- YouTube rendering.
- Facebook rendering.
- Quality validation.

Display:

- Current stage.
- Current scene.
- Rendered frames and total frames.
- Actual progress percentage where measurable.
- Elapsed time.
- Optional estimated remaining time based on measured rendering speed.
- Live logs.
- Warnings.
- Errors.
- Cancel button.
- Retry button.

Do not use simulated progress timers.

### Project Details

Show:

- Original script.
- Voiceover player.
- Research sources.
- Storyboard.
- Scene preview thumbnails.
- Generated subtitles.
- Output files.
- Quality report.
- Regenerate scene controls where supported.

### Completed Project

Provide:

- YouTube video player.
- Facebook video player.
- Download YouTube MP4.
- Download Facebook MP4.
- Download subtitles.
- Download storyboard.
- Download research references.
- Download thumbnail.
- Open output directory through a safe local action.

### Settings

Include:

- Runtime status.
- Local model management.
- Offline mode.
- Rendering settings.
- Audio settings.
- Cache management.
- Storage management.
- Hardware diagnostics.

Keep the UI professional but simple.

Do not spend excessive development time creating a complicated traditional video editing interface.

---

# 30. Backend API

Implement a versioned REST API.

Suggested endpoints:

```text
GET    /api/v1/health
GET    /api/v1/system
GET    /api/v1/settings
PUT    /api/v1/settings

GET    /api/v1/projects
POST   /api/v1/projects
GET    /api/v1/projects/{id}
DELETE /api/v1/projects/{id}

POST   /api/v1/projects/{id}/script
POST   /api/v1/projects/{id}/voiceover
POST   /api/v1/projects/{id}/generate
POST   /api/v1/projects/{id}/preview

GET    /api/v1/projects/{id}/storyboard
GET    /api/v1/projects/{id}/sources
GET    /api/v1/projects/{id}/subtitles
GET    /api/v1/projects/{id}/outputs

POST   /api/v1/projects/{id}/scenes/{scene_id}/regenerate

GET    /api/v1/jobs/{id}
GET    /api/v1/jobs/{id}/events
POST   /api/v1/jobs/{id}/cancel
POST   /api/v1/jobs/{id}/retry

GET    /api/v1/models
POST   /api/v1/models/download
```

Use Server-Sent Events or WebSockets for progress updates.

Use a persistent local job manager.

Do not rely solely on in-memory FastAPI background tasks for long-running render jobs.

Store job state in SQLite and checkpoint data in project directories.

Allow only one heavy generation job at a time by default.

---

# 31. Database and job management

Use SQLite.

Suggested entities:

- Projects.
- Project inputs.
- Research sources.
- Storyboards.
- Scenes.
- Jobs.
- Job events.
- Render outputs.
- Settings.
- Model metadata.
- Asset cache metadata.

Use explicit job states:

```text
PENDING
RUNNING
PAUSED
CANCELLING
CANCELLED
FAILED
COMPLETED
```

Save pipeline checkpoints after successful stages.

After an unexpected shutdown:

- Detect interrupted jobs.
- Mark their actual state.
- Preserve completed work.
- Offer retry or resume from a valid checkpoint.

Do not restart the entire production pipeline unnecessarily.

Changing the storyboard should invalidate dependent rendering caches.

Changing the narration should invalidate alignment and relevant downstream artifacts.

---

# 32. Automatic quality control

Implement a quality-control module.

Before final rendering, verify:

- Valid storyboard.
- Complete timeline.
- Correct audio duration.
- Valid fonts.
- Valid component properties.
- Local asset availability.
- Supported dimensions.
- Text overflow.
- Important element safe areas.
- Readable subtitle placement.
- Absence of unexpected empty scenes.

Render representative preview frames from every scene.

Use layout bounds or browser measurements to identify clipping and text overflow.

After final rendering, use FFprobe and additional checks to validate:

- File existence.
- Successful video decoding.
- Correct width and height.
- Correct FPS.
- Correct codec.
- Audio track presence.
- Duration agreement.
- Audio synchronization.
- Unexpected black frames.
- Unexpected frozen frames.
- Audio clipping.
- Invalid media timestamps.

Distinguish intentional visual pauses from rendering failures.

Produce a machine-readable `quality_report.json`.

If validation fails:

- Identify the failing stage.
- Preserve diagnostics.
- Attempt a bounded safe retry.
- Report unresolved problems honestly.

---

# 33. Thumbnail and publishing metadata

Automatically generate an original YouTube thumbnail using the same graphics engine.

Recommended thumbnail output:

- Resolution: 1280 × 720.
- Aspect ratio: 16:9.
- Clear focal point.
- Readable title.
- Strong contrast.
- Relevant technical illustration.
- Consistent channel branding.

Also generate:

- Suggested YouTube title.
- YouTube description.
- Facebook caption.
- Suggested hashtags.
- Relevant chapter timestamps for longer videos.
- Research reference list.

Do not automatically publish videos to social media.

Save all publishing metadata locally.

---

# 34. Security and privacy

The application is local but must still be secure.

Requirements:

- Bind to localhost by default.
- Validate uploaded file types and sizes.
- Sanitize filenames.
- Prevent path traversal.
- Do not serve arbitrary files from the filesystem.
- Restrict downloads to registered project artifacts.
- Protect state-changing local endpoints against cross-origin requests.
- Do not enable unrestricted CORS.
- Avoid shell injection.
- Pass subprocess arguments as structured argument lists.
- Do not use arbitrary model-generated shell commands.
- Treat research content as untrusted.
- Block research requests to private network addresses unless explicitly configured.
- Validate redirects and response size limits.
- Store user audio locally.
- Do not include private data in unnecessary logs.
- Do not send private files to external AI services.
- Do not automatically execute downloaded code.

Store licenses and attribution information for all external dependencies and assets.

---

# 35. Recommended project structure

```text
TechMotionStudio/
├── AGENTS.md
├── PLAN.md
├── PROGRESS.md
├── README.md
├── LICENSES.md
├── .gitignore
├── .env.example
├── .venv/
├── .runtime/
│   ├── uv/
│   ├── python/
│   ├── node/
│   ├── ollama/
│   ├── ffmpeg/
│   └── chromium/
├── .cache/
├── models/
│   ├── ollama/
│   └── whisper/
├── backend/
│   ├── main.py
│   ├── config.py
│   ├── api/
│   ├── core/
│   ├── database/
│   ├── schemas/
│   ├── services/
│   ├── jobs/
│   ├── pipeline/
│   ├── ai/
│   ├── research/
│   ├── audio/
│   ├── transcription/
│   ├── alignment/
│   ├── storyboard/
│   ├── rendering/
│   ├── quality/
│   └── utils/
├── web/
│   ├── index.html
│   ├── pages/
│   ├── css/
│   ├── js/
│   └── assets/
├── renderer/
│   ├── package.json
│   ├── package-lock.json
│   ├── tsconfig.json
│   ├── node_modules/
│   ├── public/
│   ├── scripts/
│   └── src/
│       ├── index.ts
│       ├── Root.tsx
│       ├── Video.tsx
│       ├── compositions/
│       ├── components/
│       │   ├── cinematic/
│       │   ├── programming/
│       │   ├── ai/
│       │   ├── networking/
│       │   ├── devops/
│       │   ├── hardware/
│       │   └── charts/
│       ├── three/
│       ├── effects/
│       ├── transitions/
│       ├── captions/
│       ├── layout/
│       ├── themes/
│       ├── registry/
│       ├── schemas/
│       └── utils/
├── assets/
│   ├── fonts/
│   ├── icons/
│   ├── music/
│   ├── sfx/
│   └── licenses/
├── projects/
├── output/
├── data/
├── temp/
├── logs/
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── rendering/
│   └── fixtures/
├── scripts/
│   ├── bootstrap.ps1
│   ├── environment.ps1
│   ├── download_models.ps1
│   └── diagnostics.ps1
├── requirements.txt
├── requirements.lock.txt
├── setup.ps1
├── start.ps1
├── stop.ps1
├── check.ps1
├── setup.bat
├── start.bat
└── stop.bat
```

Adjust internal implementation details when necessary, but preserve modular architecture and installation isolation.

---

# 36. Generated project structure

Each production project should contain:

```text
projects/
└── project-unique-id/
    ├── project.json
    ├── input/
    │   ├── script.txt
    │   └── voiceover-original.wav
    ├── research/
    │   ├── sources.json
    │   └── research-summary.json
    ├── audio/
    │   ├── narration-clean.wav
    │   ├── transcription.wav
    │   └── final-mix.wav
    ├── transcript/
    │   ├── transcript.json
    │   └── alignment.json
    ├── storyboard/
    │   └── scenes.json
    ├── generated/
    │   ├── graphics/
    │   ├── previews/
    │   └── audio/
    ├── checkpoints/
    ├── subtitles/
    │   ├── captions.srt
    │   └── captions.vtt
    ├── output/
    │   ├── youtube_2k.mp4
    │   ├── facebook_2k.mp4
    │   ├── thumbnail.png
    │   ├── youtube_metadata.json
    │   ├── facebook_caption.txt
    │   └── quality_report.json
    └── logs/
```

Use a unique project identifier to prevent accidental overwriting.

Keep completed video files until the user explicitly deletes them.

Allow cleanup of temporary files independently of final outputs.

---

# 37. Windows setup scripts

Implement complete setup and lifecycle scripts.

## setup.ps1

The setup script must:

1. Resolve the project directory.
2. Verify Windows architecture and compatibility.
3. Check available storage.
4. Create project-local runtime directories.
5. Download compatible portable runtimes from official sources.
6. Verify checksums where available.
7. Create `.venv`.
8. Install pinned Python packages inside `.venv`.
9. Install local JavaScript packages.
10. Download standalone Ollama.
11. Download FFmpeg and FFprobe.
12. Configure the local rendering browser.
13. Download required AI models.
14. Download appropriately licensed fonts.
15. Initialize SQLite.
16. Run diagnostics.
17. Execute a small rendering smoke test.
18. Print a setup summary.

Make setup idempotent.

Do not redownload existing verified files.

Resume incomplete setup safely.

Use clear errors and logs.

## start.ps1

The startup script must:

- Load project-specific environment variables.
- Verify required runtimes.
- Start the project's Ollama process when needed.
- Start the FastAPI backend.
- Open the local web interface in the default browser.
- Record owned process IDs.
- Report startup errors.

## stop.ps1

Stop only application-owned processes.

Cleanly terminate active jobs where possible.

Do not kill every Python, Node.js, Chromium, FFmpeg, or Ollama process on the computer.

## check.ps1

Report:

- Python version.
- Node.js version.
- FFmpeg version.
- FFprobe availability.
- Chromium availability.
- Ollama availability.
- Installed models.
- GPU availability.
- VRAM.
- RAM.
- Free storage.
- NVENC support.
- Python environment status.
- Dependency status.
- Render smoke-test status.

Provide readable BAT wrappers for setup, start, and stop.

Any execution-policy override must be process-scoped.

---

# 38. Testing requirements

Implement meaningful automated tests.

## Unit tests

Test:

- Bengali text normalization.
- Script segmentation.
- Timestamp alignment.
- Scene validation.
- JSON parsing.
- AI fallback logic.
- Caption grouping.
- Frame duration calculations.
- Research source validation.
- File path security.
- Job state transitions.
- Cache invalidation.

## Rendering tests

Test:

- Each implemented motion component.
- Landscape layout.
- Portrait layout.
- Bengali font rendering.
- Deterministic frame rendering.
- Transition boundaries.
- Subtitle safe areas.
- Audio cue positioning.
- GPU fallback.
- Browser failure handling.

## Integration tests

Test:

- Project creation.
- Script upload.
- Audio upload.
- Complete pipeline execution.
- Offline generation.
- Invalid audio rejection.
- Failed AI response recovery.
- Rendering cancellation.
- Resume behavior.
- Output file downloads.

## End-to-end fixture

Create a small original technology explainer script with a short licensed or developer-generated test audio fixture.

Produce:

- A low-resolution landscape preview.
- A low-resolution portrait preview.
- A short actual QHD landscape MP4.
- A short actual QHD portrait MP4.

Verify outputs using FFprobe.

Do not claim Bengali speech recognition quality has been validated using only an English or synthetic tone fixture.

Document tests that require the user's actual Bengali voice recording.

---

# 39. Implementation milestones

Do not attempt to implement the entire system in one untested change.

## Milestone 1 — Environment and rendering proof of concept

Implement:

- Project-local setup.
- Python virtual environment.
- Portable Node.js.
- FFmpeg.
- Remotion.
- Local browser.
- Sample animation.
- Actual MP4 rendering.
- Landscape and portrait composition.

Exit condition: both sample videos render successfully.

## Milestone 2 — Core web application

Implement:

- FastAPI.
- SQLite.
- Local web UI.
- Project management.
- Script upload.
- Audio upload.
- Persistent job state.
- Progress events.
- File downloads.

Exit condition: the user can create and manage a real project from the browser.

## Milestone 3 — Audio and synchronization

Implement:

- Audio preparation.
- Faster Whisper.
- Script alignment.
- Bengali and English captions.
- Timestamp export.

Exit condition: a recorded narration can be converted into a validated synchronized timeline.

## Milestone 4 — Motion graphics engine

Implement:

- Component registry.
- Responsive layout system.
- Themes.
- Animation primitives.
- Transitions.
- Cinematic effects.
- Initial production-quality motion component library.

Exit condition: a storyboard containing different technical concepts renders correctly in both orientations.

## Milestone 5 — Local AI creative direction

Implement:

- Ollama.
- Script analysis.
- Structured scene planning.
- Validation.
- Model fallback.
- Rule-based fallback.
- Long-script chunking.

Exit condition: script and voice alone can automatically produce a meaningful storyboard.

## Milestone 6 — Full automated production

Connect all implemented modules.

Implement:

- Audio mixing.
- Caption rendering.
- Preview.
- Sequential QHD export.
- Cancellation.
- Quality validation.

Exit condition: the user receives two actual synchronized MP4 videos after providing only a script and voiceover.

## Milestone 7 — Internet research

Implement:

- Search providers.
- Content extraction.
- Source tracking.
- Caching.
- Fact-checking assistance.
- Offline fallback.

Exit condition: online research improves the scene plan without introducing fabricated claims or blocking offline production.

## Milestone 8 — Advanced cinematic visuals

Expand:

- 3D hardware.
- AI architecture animations.
- DevOps scenes.
- Networking scenes.
- Technology timelines.
- Performance charts.
- Cinematic effects.

Continue expanding toward the full 100-component target.

## Milestone 9 — Production hardening

Implement:

- Recovery.
- Cache cleanup.
- Resource optimization.
- Security checks.
- Quality reports.
- Thumbnail generation.
- Publishing metadata.
- Comprehensive testing.

Complete README and usage documentation.

---

# 40. Final acceptance criteria

The application is considered successful when:

1. It runs natively on Windows 10.
2. It uses project-local dependencies and isolated environments.
3. It requires no mandatory paid API.
4. It requires no mandatory cloud service.
5. The web application launches through `start.bat`.
6. The user can paste a Bengali or English script.
7. The user can upload a recorded voiceover.
8. The system automatically analyzes both inputs.
9. It produces a meaningful, validated storyboard.
10. It creates original programmatic technical animations.
11. It synchronizes scenes with narration.
12. It generates readable Bengali and English subtitles.
13. It creates independent landscape and portrait layouts.
14. It renders a real 2560 × 1440 YouTube MP4.
15. It renders a real 1440 × 2560 Facebook MP4.
16. Both outputs include the full narration.
17. Both outputs contain no watermark.
18. Progress is based on actual backend work.
19. The user can cancel and retry jobs safely.
20. Completed outputs pass technical validation.
21. The application supports offline production after setup.
22. Optional free internet research is available.
23. Memory-intensive stages run sequentially.
24. Generated files remain on the local computer.
25. The application shuts down its owned processes correctly.
26. Missing prerequisites and failed operations are reported honestly.

The project must produce actual video files, not only simulated previews or generated JSON.

---

# 41. Code quality requirements

Use:

- Modular architecture.
- Type hints.
- Strict TypeScript.
- Pydantic validation.
- Clear naming.
- Dependency injection where useful.
- Structured logging.
- Explicit error handling.
- Versioned schemas.
- Reproducible dependency installation.
- Automated tests.
- Maintainable documentation.

Avoid:

- Giant monolithic files.
- Hardcoded absolute user paths.
- Hardcoded video topics.
- Fake API responses in production mode.
- Fake progress indicators.
- Silent exceptions.
- Unbounded retries.
- Unnecessary dependencies.
- Arbitrary shell execution.
- Unverified external assets.
- Memory-heavy simultaneous processing.

Implement interfaces so that the local AI model, transcription provider, search provider, renderer, and encoder can be replaced independently.

---

# 42. Final development directive

Start building TechMotion Studio in the current directory now.

First inspect the existing environment and create the project documentation.

Then implement Milestone 1 and verify actual local video rendering.

Continue through the milestones, preserving functioning code and testing each new capability.

Maintain an honest implementation status in `PROGRESS.md`.

If a dependency or system limitation blocks a feature, implement an appropriate fallback where possible and record the issue.

Do not silently abandon essential requirements.

Do not replace the project with a simple slideshow maker.

Do not introduce paid services.

Do not install project dependencies globally.

Do not create a native desktop application.

The final target is a professional, extensible, fully local cinematic technology video generator that transforms the user's script and recorded voice into two separately composed QHD videos with minimal manual intervention.