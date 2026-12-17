# External licenses and attribution

TechMotion's procedural graphics, synthetic test script, and procedural tones are original project content. Existing CodeFilm assets remain in place; TechMotion's rendering pipeline does not use stock footage or existing video clips.

| Dependency / resource | License / upstream |
|---|---|
| Remotion 4.0.414 and matching packages | [Remotion license](https://github.com/remotion-dev/remotion/blob/v4.0.414/LICENSE.md). Free for individuals and eligible organizations of up to three people; larger organizations need their own license. No license purchase is required for this personal local installation. |
| React / React DOM | MIT, https://github.com/facebook/react |
| HyperFrames 0.10.46 | Apache-2.0 as declared by the pinned npm package, https://github.com/heygen-com/hyperframes |
| GSAP 3.15.0 | [Standard no-charge license](https://gsap.com/standard-license/), as declared by the package. Copied runtime JavaScript retains its original license banner. |
| video-use 0.1.0 | MIT, pinned browser-use/video-use commit `43cfc566833548093455c9d4a46bd69913b7e552`; full text retained at `.runtime/video-use/LICENSE`. |
| PySceneDetect / OpenCV headless | BSD-3-Clause / Apache-2.0; installed distribution notices. |
| Pillow / librosa / SoundFile / noisereduce | MIT-CMU / ISC / BSD-3-Clause / MIT; installed distribution notices. |
| Matplotlib / yt-dlp | Matplotlib license / Unlicense; installed distribution notices. |
| Three.js | MIT, https://github.com/mrdoob/three.js |
| Shiki | MIT, https://github.com/shikijs/shiki |
| FastAPI / Uvicorn / Pydantic / HTTPX | MIT or BSD-3-Clause; see each installed package's metadata |
| Faster Whisper / CTranslate2 | MIT, https://github.com/SYSTRAN/faster-whisper and https://github.com/OpenNMT/CTranslate2 |
| Whisper base weights | MIT, https://huggingface.co/Systran/faster-whisper-base |
| Qwen3 4B / 1.7B | Apache-2.0, https://ollama.com/library/qwen3 |
| Ollama | MIT, https://github.com/ollama/ollama; bundled GPU libraries have their own notices |
| FFmpeg | Build-dependent LGPL/GPL. This installation copies the existing Gyan build; run `.runtime/ffmpeg/ffmpeg.exe -L` for its exact notices. Redistribution must satisfy that build's license and source obligations. |
| Chrome Headless Shell | Chromium BSD-style and third-party notices in `.runtime/chromium/LICENSE.headless_shell` |
| Portable Node.js | MIT plus bundled notices in `.runtime/node/LICENSE` |
| Python | PSF license, `.runtime/python/LICENSE.txt` |
| uv (fresh setup only) | MIT/Apache-2.0, https://github.com/astral-sh/uv |
| Inter | SIL OFL, `assets/fonts/LICENSE-inter.txt` |
| Noto Sans Bengali | SIL OFL, `assets/fonts/LICENSE-noto-sans-bengali.txt` |
| JetBrains Mono | SIL OFL, `assets/fonts/LICENSE-jetbrains-mono.txt` |
| Other copied local fonts | Corresponding `assets/fonts/LICENSE-*.txt`; not all copied fonts are used by TechMotion |
| Wikipedia references | CC BY-SA and source-specific licenses. Research results remain references, never downloaded footage. Source URLs are retained per project. |

The English test recording was synthesized locally with the installed Windows Speech voice for development testing. It is not a reference recording for Bengali quality. No voice cloning or uploaded external narration is used.

Package versions are recorded in `requirements.lock.txt` and `renderer/package-lock.json`. Installed distributions retain their license texts. Local runtime download receipts record official source URLs and hashes under `.cache/downloads/` where available. HTTPS transport and a locally recorded hash do not substitute for a publisher checksum; receipts distinguish the two.

Windows itself may maintain process, security, crash, font or filesystem metadata outside the project. TechMotion's configurable dependency/model/cache/output paths are project-local; perfect operating-system filesystem isolation is not claimed.


Bengali recognition uses AI4Bharat IndicConformer with the MIT-licensed per-language int8 export from [Gowtham-Docglasses-AI](https://huggingface.co/Gowtham-Docglasses-AI/indic-conformer-600m-sherpa-onnx-int8), pinned to `9fa6d9a76a863c4449935086f56155d3bc3994c1`. sherpa-onnx is Apache-2.0. Model weights remain ignored local files.

Downloaded Commons reference images have individual public-domain, CC0, CC BY or CC BY-SA terms. Full image URLs, authors, licenses, license links and retrieval hashes are saved in each project's `output/image-credits.json`. Review applicable attribution/share-alike terms before publishing. Procedural sound effects and the short outro are synthesized locally by this application.

The original procedural instrumental score is generated locally by `backend/music.py`; no external song is bundled. RNNoise's original Xiph model is installed from the pinned `richardpl/arnndn-models` commit `0fda24c46d78f0207d820bb970fbe85c1971b39c` (`std.rnnn`), with BSD-3-Clause terms retained in `models/audio/LICENSE-rnnoise.txt`. Its pinned SHA-256 is `6b8943dc4a9b6b24425873992a44f29c0577503276456af46a8854774faeb294`, measured from that pinned download; this is not a separately published publisher checksum.
