"""CodeFilm Studio local browser host and Windows console lifecycle owner."""
import ctypes
from ctypes import wintypes
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
import re
import secrets
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from urllib.parse import parse_qs, unquote, urlparse
import uuid
import webbrowser

ROOT = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
SESSION_BASE = Path(tempfile.gettempdir()).resolve() / "CodeFilmStudio-v2" / "sessions"
NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0


def cleanup_session(directory):
    target = Path(directory).resolve()
    if target.parent != SESSION_BASE.resolve() or not re.fullmatch(r"[a-f0-9]{32}", target.name):
        raise ValueError("Refusing cleanup outside a CodeFilm temporary session.")
    if not (target / "owner.json").is_file():
        return
    for attempt in range(30):
        try:
            shutil.rmtree(target)
            return
        except FileNotFoundError:
            return
        except OSError:
            time.sleep(.2)


def watch_owner(pid, directory):
    if os.name == "nt":
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        handle = kernel.OpenProcess(0x100000, False, pid)
        if handle:
            kernel.WaitForSingleObject(handle, 0xFFFFFFFF)
            kernel.CloseHandle(handle)
    else:
        while True:
            try: os.kill(pid, 0)
            except OSError: break
            time.sleep(.5)
    cleanup_session(directory)


class ChildJob:
    """Kernel closes this handle if the console is killed: all assigned children die."""
    def __init__(self):
        self.handle = None
        if os.name != "nt": return
        class Basic(ctypes.Structure):
            _fields_ = [("PerProcessUserTimeLimit", ctypes.c_longlong), ("PerJobUserTimeLimit", ctypes.c_longlong), ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t), ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD), ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD), ("SchedulingClass", wintypes.DWORD)]
        class IO(ctypes.Structure):
            _fields_ = [(name, ctypes.c_ulonglong) for name in ["ReadOperationCount", "WriteOperationCount", "OtherOperationCount", "ReadTransferCount", "WriteTransferCount", "OtherTransferCount"]]
        class Extended(ctypes.Structure):
            _fields_ = [("BasicLimitInformation", Basic), ("IoInfo", IO), ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t), ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
        self.kernel.CreateJobObjectW.restype = wintypes.HANDLE
        self.kernel.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        self.kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        self.kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        self.handle = self.kernel.CreateJobObjectW(None, None)
        info = Extended(); info.BasicLimitInformation.LimitFlags = 0x2000
        if not self.handle or not self.kernel.SetInformationJobObject(self.handle, 9, ctypes.byref(info), ctypes.sizeof(info)):
            raise ctypes.WinError(ctypes.get_last_error())

    def assign(self, process):
        if self.handle and not self.kernel.AssignProcessToJobObject(self.handle, wintypes.HANDLE(int(process._handle))):
            process.kill()
            raise ctypes.WinError(ctypes.get_last_error())

    def close(self):
        if self.handle:
            self.kernel.CloseHandle(self.handle)
            self.handle = None


def picker(kind, suggested="film.mp4"):
    import tkinter as tk
    from tkinter import filedialog
    window = tk.Tk(); window.withdraw(); window.attributes("-topmost", True)
    if kind == "folder": result = filedialog.askdirectory(title="Choose project-specific assets")
    elif kind == "save": result = filedialog.asksaveasfilename(title="Save reviewed video permanently", initialfile=suggested, defaultextension=".mp4", filetypes=[("MP4 video", "*.mp4")])
    elif kind == "storyboard": result = filedialog.askopenfilename(title="Choose project storyboard", filetypes=[("Storyboard JSON or CSV", "*.json *.csv")])
    elif kind == "music": result = filedialog.askopenfilename(title="Choose optional background music", filetypes=[("Audio", "*.wav *.mp3 *.aac *.m4a *.flac *.ogg")])
    else: result = filedialog.askopenfilename(title="Choose narration", filetypes=[("Audio", "*.wav *.mp3 *.aac *.m4a *.flac *.ogg *.mp4")])
    window.destroy()
    print(json.dumps({"path": result}), flush=True)


def simple_settings(body):
    resolution = str(body.get("resolution", "2k")).lower()
    orientation = body.get("orientation", "landscape")
    if resolution not in ["1080p", "2k"]:
        raise ValueError("Resolution must be 1080p or 2k.")
    if orientation not in ["landscape", "portrait"]:
        raise ValueError("Orientation must be landscape or portrait.")
    noise = body.get("noiseReduction", "medium")
    mapping = {"off": "off", "low": "light", "medium": "balanced", "strong": "strong"}
    if noise not in mapping:
        raise ValueError("Noise cancellation must be off, low, medium, or strong.")
    width, height = (1920, 1080) if resolution == "1080p" else (2560, 1440)
    if orientation == "portrait": width, height = height, width
    return {"width": width, "height": height, "fps": 30, "noiseReduction": mapping[noise]}


class Studio:
    def __init__(self):
        SESSION_BASE.mkdir(parents=True, exist_ok=True)
        self.session = SESSION_BASE / uuid.uuid4().hex
        self.session.mkdir()
        (self.session / "owner.json").write_text(json.dumps({"pid": os.getpid(), "created": time.time()}), encoding="utf-8")
        self.token = secrets.token_urlsafe(32)
        self.jobs = {}
        self.lock = threading.Lock()
        self.child_job = ChildJob()
        self.node = shutil.which("node")
        self.python = ROOT / "tools/runtime/Scripts/python.exe" if os.name == "nt" else ROOT / "tools/runtime/bin/python"
        self.last_defaults = {}
        try:
            self.last_defaults = json.loads((ROOT / "project.json").read_text(encoding="utf-8-sig"))
            for key in ["audio", "kit", "storyboard"]:
                if self.last_defaults.get(key): self.last_defaults[key] = str((ROOT / self.last_defaults[key]).resolve())
        except (OSError, ValueError): pass
        self.start_watcher()

    def self_command(self, *args):
        return ([sys.executable] if getattr(sys, "frozen", False) else [sys.executable, str(ROOT / "app.py")]) + list(args)

    def start_watcher(self):
        # The watchdog does not join child_job or inherit the console. It survives
        # console closure long enough to remove only this session's owned files.
        subprocess.Popen(self.self_command("--watch", str(os.getpid()), str(self.session)), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NO_WINDOW, close_fds=True)

    def pick(self, kind, suggested="film.mp4"):
        if kind not in ["folder", "save", "audio", "music", "storyboard"]: raise ValueError("Unknown picker type.")
        process = subprocess.Popen(self.self_command("--pick", kind, suggested), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
        self.child_job.assign(process)
        out, error = process.communicate()
        if process.returncode: raise RuntimeError(error[-1500:])
        return json.loads(out)["path"]

    def state(self):
        recipes = json.loads((ROOT / "assets/global-theme/_design_recipes.json").read_text(encoding="utf-8-sig"))
        files = list((ROOT / "assets/global-theme/16x9_widescreen").glob("*.png"))
        themes = [{"id": key, "name": value["name"], "palette": value.get("palette", {}), "reference": next(("16x9_widescreen/" + f.name for f in files if f.name.startswith(key + "__")), None)} for key, value in recipes["directions"].items() if any(f.name.startswith(key + "__") for f in files)]
        with self.lock:
            jobs = [self.public(job) for job in self.jobs.values()]
        speech_files=['models/bengali-indicconformer/indicconformer-bn.int8.onnx','models/bengali-indicconformer/indicconformer-tokens.txt','models/conformer-english/en/model.int8.onnx','models/conformer-english/en/tokens.txt']
        return {"defaults": self.last_defaults, "themes": themes, "sfxCount": len(list((ROOT / "assets/global-theme/sound_effects").glob("*.wav"))), "speechReady": all((ROOT / file).is_file() for file in speech_files) and self.python.exists(), "nodeReady": bool(self.node), "ffmpegReady": bool(shutil.which("ffmpeg") and shutil.which("ffprobe")), "jobs": jobs, "temporary": True}

    def public(self, job):
        return {k: job.get(k) for k in ["id", "name", "status", "progress", "events", "review", "saved", "captionMode", "duration", "error", "plan"]}

    def event(self, job, event):
        with self.lock:
            event = {"time": time.strftime("%H:%M:%S"), **event}
            job["events"].append(event)
            job["events"] = job["events"][-1500:]
            if event.get("event") == "progress": job["progress"] = event.get("percent", 0)
        message = event.get("message") or event.get("event")
        if event.get("event") != "progress": print(f"[{job['id'][:6]}] {message}", flush=True)

    def command(self, job, args):
        if job.get("cancelled"): raise RuntimeError("Cancelled")
        process = subprocess.Popen([str(a) for a in args], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", creationflags=NO_WINDOW, env={**os.environ, "PYTHONIOENCODING": "utf-8", "HF_HUB_OFFLINE": "1"})
        self.child_job.assign(process)
        job["process"] = process
        for line in process.stdout:
            try: event = json.loads(line)
            except ValueError: event = {"event": "log", "message": line.rstrip()}
            self.event(job, event)
        code = process.wait()
        job["process"] = None
        if job.get("cancelled"): raise RuntimeError("Cancelled")
        if code: raise RuntimeError(f"{Path(str(args[0])).name} failed. See the preceding log entries.")

    def start(self, body):
        if not self.node or not shutil.which("ffmpeg") or not shutil.which("ffprobe"): raise ValueError("Node.js, FFmpeg, and FFprobe are required. Check setup first.")
        if not self.python.exists(): raise ValueError("Local media runtime missing. Run SetupSpeech.cmd.")
        with self.lock:
            if any(j["status"] in ["preparing", "plan_ready", "rendering", "reviewing"] for j in self.jobs.values()): raise ValueError("A job is already running. Cancel it or wait before starting another.")
            job_id = uuid.uuid4().hex
            folder = self.session / job_id; folder.mkdir()
            job = {"id": job_id, "folder": folder, "name": Path(str(body.get("audio") or "My film")).stem[:100], "status": "preparing", "events": [], "progress": 0, "saved": None, "cancelled": False, "process": None, "planApproved": threading.Event()}
            self.jobs[job_id] = job
        threading.Thread(target=self.pipeline, args=(job, body), daemon=True).start()
        return {"id": job_id}

    def pipeline(self, job, body):
        try:
            audio = Path(body.get("audio", "")).expanduser().resolve()
            if not audio.is_file(): raise ValueError("Choose an existing audio recording.")
            kit = str(ROOT / "assets/global-theme")
            mode = "auto"
            script = str(body.get("script") or "").strip()[:1000000]
            if not script:
                raise ValueError("Add the narration script before rendering.")
            caption_mode = "srt" if "-->" in script else "speech"
            options = simple_settings(body)
            noise = options["noiseReduction"]
            enhancement = "natural"
            state = self.state()
            theme = next(t for t in state["themes"] if t["id"] == "d02_vercel_blueprint_cobalt")
            probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type", "-of", "json", str(audio)], capture_output=True, text=True, encoding="utf-8", creationflags=NO_WINDOW, check=True)
            info = json.loads(probe.stdout)
            if not any(s["codec_type"] == "audio" for s in info.get("streams", [])): raise ValueError("Selected input has no audio stream.")
            duration = float(info["format"]["duration"])
            if not (0 < duration < 86400): raise ValueError("Choose a recording shorter than 24 hours.")
            from cinematic_planner import internet_plan
            internet_plan(script,audio,duration)
            job["duration"] = duration
            c = {"name": job["name"], "audio": str(audio), "kit": kit,
                 "template": "storyboard", "sceneMode": "auto", "storyboard": "", "timing": "exact",
                 "duration": duration, "width": options["width"], "height": options["height"], "fps": 30,
                 "workers": 1, "quality": 18, "encoder": "auto", "output": str(job["folder"] / "video.mp4"),
                 "overwrite": False, "captionMode": caption_mode, "script": script, "language": "", "captions": "",
                 "speechBackend": "conformer", "themeTokens": theme["palette"],
                 "sfx": "balanced", "vfx": "enhanced", "music": "", "grain": True, "vignette": True,
                 "glow": True, "beatFlash": True, "captionHighlight": True, "useGlobalTheme": True,
                 "presenterEnabled": True, "lectureMotion": False, "cinematicWorld": True, "technologyResearch": True, "speechCleanup": False, "burnCaptions": False, "beatFlash": False, "noiseReduction": noise, "voiceEnhancement": enhancement}
            # Validate bounded settings before speech analysis allocates resources.
            if any(c[k] < 240 or c[k] > 7680 or c[k] % 2 for k in ["width", "height"]): raise ValueError("Dimensions must be even integers from 240 to 7680.")
            if not (1 <= c["fps"] <= 120 and 1 <= c["workers"] <= 4 and 14 <= c["quality"] <= 30): raise ValueError("FPS, workers, or quality is outside the supported range.")
            if mode == "auto" and not c["script"].strip() and caption_mode != "speech": raise ValueError("Auto scenes need a script or local speech recognition.")
            if c["music"] and not Path(c["music"]).is_file(): raise ValueError("Background music file not found.")
            c.update(noiseReduction=noise, voiceEnhancement=enhancement)
            job["inputs"] = [str(audio), c["storyboard"], c["music"]]
            job["captionMode"] = caption_mode
            config = job["folder"] / "project.json"
            config.write_text(json.dumps(c, ensure_ascii=False, indent=2), encoding="utf-8")
            job["config"] = config
            self.event(job, {"event": "preparing", "message": f"Temporary workspace created. Theme: {theme['name']}. Input narration: {duration:.2f}s."})
            self.command(job, [self.python, ROOT / "media_pipeline.py", config])
            c=json.loads(config.read_text(encoding='utf8'))
            duration=c['duration'];job['duration']=duration
            self.command(job, [self.node, ROOT / "src/cli.mjs", "validate", config])
            board=json.loads(Path(c['storyboard']).read_text(encoding='utf8'))
            job['plan']={'duration':duration,'beats':[{k:b.get(k) for k in ['start','end','narration','visual','text','camera']} for b in board['beats']]}
            job['status']='plan_ready'
            self.event(job,{'event':'plan_ready','message':'Review the complete visual plan before rendering. No video frames have been exported. The recording will keep its full duration.'})
            while not job['planApproved'].wait(.25):
                if job.get('cancelled'):raise RuntimeError('Cancelled')
            if job.get('cancelled'):raise RuntimeError('Cancelled')
            job['status']='preparing'
            self.event(job,{'event':'plan_approved','message':'Visual plan approved. Mixing only action-specific effects, then rendering the continuous environment.'})
            cues = job["folder"] / "sfx-cues.json"
            self.command(job, [self.node, ROOT / "src/media-plan.mjs", config, cues])
            if c["sfx"] != "off" or c["music"] or noise != "off" or enhancement != "off":
                self.command(job, [self.python, ROOT / "media_pipeline.py", "mix", config, cues])
            job["status"] = "rendering"
            args = [self.node, ROOT / "src/cli.mjs", "render", config]
            clip_start = 0.0
            clip_duration = duration
            if body.get("sample"):
                requested = 5.0
                clip_duration = min(requested, duration - clip_start)
                if not (0 <= clip_start < duration and 0 < clip_duration <= 60): raise ValueError("Sample must be inside the recording and at most 60 seconds long.")
                args = [self.node, ROOT / "src/cli.mjs", "sample", config, "--start", str(clip_start), "--seconds", str(clip_duration), "--output", job["folder"] / "video.mp4"]
            self.command(job, args)
            job["status"] = "reviewing"
            expected = job["folder"] / "expected.json"
            expected.write_text(json.dumps({"width": c["width"], "height": c["height"], "fps": c["fps"], "duration": clip_duration}), encoding="utf-8")
            self.command(job, [self.python, ROOT / "review_output.py", job["folder"] / "video.mp4", expected, job["folder"]])
            job["review"] = json.loads((job["folder"] / "review.json").read_text())
            job['review']['storyboardSourceSha256']=board.get('sourceSha256')
            job['review']['rendererRevision']=c.get('rendererRevision')
            (job['folder']/'review.json').write_text(json.dumps(job['review'],indent=2),encoding='utf8')
            if body.get("sample"):
                # Sidecar captions match the exported section, not the whole source.
                from media_pipeline import srt_time
                groups = json.loads((job["folder"] / "captions.json").read_text(encoding="utf-8"))["segments"]
                groups = [g for g in groups if g["end"] > clip_start and g["start"] < clip_start + clip_duration]
                (job["folder"] / "captions.srt").write_text("\n\n".join(f"{i+1}\n{srt_time(max(0,g['start']-clip_start))} --> {srt_time(min(clip_duration,g['end']-clip_start))}\n{' '.join(w['text'] for w in g['words'])}" for i, g in enumerate(groups)), encoding="utf-8")
            job["status"] = "ready"; job["progress"] = 100
            self.event(job, {"event": "ready", "message": "Preview and technical review ready. Nothing is saved permanently until you click Save video."})
        except Exception as exc:
            job["status"] = "cancelled" if job.get("cancelled") else "failed"
            job["error"] = str(exc)
            self.event(job, {"event": "error", "message": str(exc)})

    def cancel(self, job_id):
        job = self.jobs[job_id]
        if job["status"] not in ["preparing", "plan_ready", "rendering", "reviewing"]: return
        job["cancelled"] = True
        process = job.get("process")
        if process and process.poll() is None:
            if os.name == "nt": subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], capture_output=True, creationflags=NO_WINDOW)
            else: process.terminate()
        self.event(job, {"event": "cancel", "message": "Cancellation requested."})

    def save(self, job_id, destination=None):
        job = self.jobs[job_id]
        if job["status"] != "ready": raise ValueError("Wait for rendering and review to finish before saving.")
        filename = re.sub(r'[^\w .-]', '', job['name']).strip() or 'film'
        destination = destination or self.pick("save", filename + ".mp4")
        if not destination: return {"cancelled": True}
        target = Path(destination).expanduser().resolve()
        if target.suffix.lower() != ".mp4": raise ValueError("Choose an .mp4 filename.")
        if target == SESSION_BASE or SESSION_BASE in target.parents: raise ValueError("Save outside the temporary workspace so the file survives app closure.")
        if str(target).lower() in [p.lower() for p in job.get("inputs", []) if p]: raise ValueError("Do not overwrite an input recording, storyboard, or music file.")
        target.parent.mkdir(parents=True, exist_ok=True)
        # Unique staging file in the destination folder prevents partial saved MP4s.
        staged = target.parent / (".codefilm-save-" + uuid.uuid4().hex + ".mp4")
        try:
            shutil.copyfile(job["folder"] / "video.mp4", staged)
            os.replace(staged, target)
        finally:
            if staged.exists(): staged.unlink()
        for source, suffix in [("captions.srt", ".srt"), ("review.json", ".review.json"), ("research.json", ".sources.json"), ("credits.txt", ".credits.txt"), ("transcript.txt", ".transcript.txt"), ("transcript.json", ".transcript.json"), ("script-match.json", ".script-match.json"), ("speech-edits.json", ".edits.json"), ("storyboard.md", ".storyboard.md")]:
            p = job["folder"] / source
            if p.exists(): shutil.copyfile(p, target.with_suffix(suffix))
        job["saved"] = str(target)
        self.event(job, {"event": "saved", "message": "Saved permanently: " + str(target)})
        return {"path": str(target)}

    def close(self):
        self.child_job.close()
        cleanup_session(self.session)


def serve(open_browser=True, info_file=None):
    studio = Studio()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_): pass

        def reply(self, data, status=200):
            content = json.dumps(data, ensure_ascii=True).encode()
            self.send_response(status); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(content))); self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(content)

        def authorized(self, query):
            return secrets.compare_digest(self.headers.get("Authorization", "").removeprefix("Bearer ") or query.get("token", [""])[0], studio.token)

        def file(self, filename):
            filename = Path(filename)
            if not filename.is_file(): return self.reply({"error": "File not found"}, 404)
            size = filename.stat().st_size; start = 0; end = size - 1
            range_header = self.headers.get("Range")
            partial = False
            if range_header:
                match = re.fullmatch(r"bytes=(\d+)-(\d*)", range_header)
                if not match: return self.reply({"error": "Unsupported range"}, 416)
                start = int(match[1]); end = min(size - 1, int(match[2])) if match[2] else size - 1; partial = True
                if start > end: return self.reply({"error": "Range outside file"}, 416)
            self.send_response(206 if partial else 200)
            self.send_header("Content-Type", mimetypes.guess_type(str(filename))[0] or "application/octet-stream")
            self.send_header("Accept-Ranges", "bytes"); self.send_header("Content-Length", str(end - start + 1)); self.send_header("Cache-Control", "no-store")
            if partial: self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.end_headers()
            try:
                with filename.open("rb") as handle:
                    handle.seek(start); remaining = end - start + 1
                    while remaining:
                        chunk = handle.read(min(256 * 1024, remaining))
                        if not chunk: break
                        self.wfile.write(chunk); remaining -= len(chunk)
            except (BrokenPipeError, ConnectionResetError): pass

        def do_GET(self):
            parsed = urlparse(self.path); query = parse_qs(parsed.query); route = unquote(parsed.path)
            if route.startswith(("/api/", "/media/", "/theme/")) and not self.authorized(query): return self.reply({"error": "Session authorization required"}, 403)
            if route == "/api/state": return self.reply(studio.state())
            if route.startswith("/media/"):
                parts = route.strip("/").split("/")
                if len(parts) != 3 or parts[1] not in studio.jobs or parts[2] not in ["video.mp4", "contact.jpg", "review.json", "captions.srt"]: return self.reply({"error": "Not found"}, 404)
                return self.file(studio.jobs[parts[1]]["folder"] / parts[2])
            if route.startswith("/theme/"):
                base = (ROOT / "assets/global-theme").resolve(); candidate = (base / route.removeprefix("/theme/")).resolve()
                if base not in candidate.parents: return self.reply({"error": "Not found"}, 404)
                return self.file(candidate)
            if route.startswith("/fonts/"):
                return self.file(ROOT / "assets/fonts" / Path(route).name)
            static = {"/": "index.html", "/app.js": "app.js", "/style.css": "style.css"}
            if route in static: return self.file(ROOT / "web" / static[route])
            return self.reply({"error": "Not found"}, 404)

        def do_POST(self):
            parsed = urlparse(self.path); query = parse_qs(parsed.query)
            if not self.authorized(query): return self.reply({"error": "Session authorization required"}, 403)
            origin = self.headers.get("Origin")
            if origin and origin != f"http://127.0.0.1:{self.server.server_port}": return self.reply({"error": "Unexpected origin"}, 403)
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if parsed.path == "/api/upload":
                    if not (0 < size <= 1024 ** 3): raise ValueError("Choose an audio file smaller than 1 GB.")
                    suffix = Path(query.get("name", ["audio.wav"])[0]).suffix.lower()
                    if suffix not in [".wav", ".aac", ".mp3", ".m4a", ".flac", ".ogg", ".mp4"]: raise ValueError("Unsupported audio file type.")
                    uploads = studio.session / "uploads"; uploads.mkdir(exist_ok=True)
                    target = uploads / (uuid.uuid4().hex + suffix)
                    with target.open("wb") as handle:
                        remaining = size
                        while remaining:
                            chunk = self.rfile.read(min(256 * 1024, remaining))
                            if not chunk: raise ValueError("Upload ended early.")
                            handle.write(chunk); remaining -= len(chunk)
                    return self.reply({"path": str(target)})
                if size > 2 * 1024 * 1024: raise ValueError("Request too large.")
                body = json.loads(self.rfile.read(size) or b"{}")
                if parsed.path == "/api/pick": return self.reply({"path": studio.pick(body.get("kind", "audio"))})
                if parsed.path == "/api/start": return self.reply(studio.start(body))
                if parsed.path == '/api/approve-plan':
                    job=studio.jobs[body['id']]
                    if job['status']!='plan_ready':raise ValueError('This job is not waiting for visual-plan review.')
                    job['planApproved'].set()
                    return self.reply({'ok':True})
                if parsed.path == "/api/cancel": studio.cancel(body["id"]); return self.reply({"ok": True})
                if parsed.path == "/api/save": return self.reply(studio.save(body["id"], body.get("destination")))
                if parsed.path == "/api/shutdown":
                    self.reply({"ok": True}); threading.Thread(target=self.server.shutdown, daemon=True).start(); return
                return self.reply({"error": "Unknown action"}, 404)
            except Exception as exc: return self.reply({"error": str(exc)}, 400)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    url = f"http://127.0.0.1:{server.server_port}/#{studio.token}"
    if info_file: Path(info_file).write_text(json.dumps({"port": server.server_port, "token": studio.token, "session": str(studio.session), "pid": os.getpid()}), encoding="utf-8")
    print("\nCodeFilm Studio\nLocal browser workspace is ready.\nClose this console to stop the app and delete unsaved previews.\nSaved videos and original assets are preserved.\n", flush=True)
    print(f"Browser address: http://127.0.0.1:{server.server_port}/ (use the automatically opened session tab)", flush=True)
    if open_browser: webbrowser.open(url)
    try: server.serve_forever(poll_interval=.25)
    except KeyboardInterrupt: pass
    finally:
        server.server_close(); studio.close()
        print("Temporary workspace removed. Goodbye.", flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--watch": watch_owner(int(sys.argv[2]), sys.argv[3])
    elif len(sys.argv) > 1 and sys.argv[1] == "--pick": picker(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "film.mp4")
    else:
        try:
            info = sys.argv[sys.argv.index("--session-info") + 1] if "--session-info" in sys.argv else None
            serve("--no-browser" not in sys.argv, info)
        except Exception as exc:
            print("CodeFilm Studio could not start: " + str(exc), flush=True)
            if "--no-browser" not in sys.argv: input("Press Enter to close…")
            sys.exit(1)
