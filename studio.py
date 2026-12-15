"""CodeFilm Studio: standard-library desktop UI for the local Node renderer."""
import json
import math
import os
from pathlib import Path
import queue
import shutil
import subprocess
import sys
import threading
import tempfile
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

ROOT = Path(__file__).resolve().parent


class Studio:
    def __init__(self, window):
        self.window = window
        self.window.title("CodeFilm Studio")
        self.window.geometry("1160x790")
        self.window.minsize(1000, 730)
        self.events = queue.Queue()
        self.process = None
        self.running = False
        self.cancelled = False
        self.project_file = ROOT / "project.json"
        self.extra = {}
        self.image = None
        self.widgets = []
        self.action_buttons = []
        self.vars = {key: tk.StringVar() for key in ["name", "audio", "kit", "template", "storyboard", "timing", "width", "height", "fps", "encoder", "quality", "workers", "output", "previewTime"]}
        self.overwrite = tk.BooleanVar(value=False)
        self.status = tk.StringVar(value="Ready. Choose a recording and a template, then preview a frame.")
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#F8FAFC")
        style.configure("TLabel", background="#F8FAFC", font=("Segoe UI", 10))
        style.configure("Title.TLabel", font=("Segoe UI", 23, "bold"), foreground="#0F172A")
        style.configure("TButton", padding=7)
        style.configure("Accent.TButton", foreground="#FFFFFF", background="#0055FF")
        self.build()
        self.load(self.project_file)
        self.window.after(120, self.poll)
        self.window.protocol("WM_DELETE_WINDOW", self.close)

    def build(self):
        frame = ttk.Frame(self.window, padding=22)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="CodeFilm Studio", style="Title.TLabel").pack(anchor="w")
        ttk.Label(frame, text="Turn a recording and a visual storyboard into a locally rendered MP4.").pack(anchor="w", pady=(3, 16))
        content = ttk.Frame(frame)
        content.pack(fill="both", expand=True)
        left = ttk.Frame(content)
        left.pack(side="left", fill="both", expand=True, padx=(0, 20))
        left.columnconfigure(1, weight=1)
        row = 0

        def field(label, key, browse=None, values=None):
            nonlocal row
            ttk.Label(left, text=label).grid(row=row, column=0, sticky="w", pady=5, padx=(0, 10))
            if values:
                widget = ttk.Combobox(left, textvariable=self.vars[key], values=values, state="readonly", width=29)
            else:
                widget = ttk.Entry(left, textvariable=self.vars[key], width=42)
            widget.grid(row=row, column=1, sticky="ew", pady=5)
            self.widgets.append((widget, "readonly" if values else "normal"))
            if browse:
                button = ttk.Button(left, text="Browse", command=lambda: self.browse(key, browse))
                button.grid(row=row, column=2, padx=(6, 0))
                self.action_buttons.append(button)
            row += 1
            return widget

        field("Project name", "name")
        field("Voiceover", "audio", "audio")
        field("Kit folder", "kit", "folder")
        field("Template", "template", values=["app-evolution", "storyboard"])
        field("Storyboard", "storyboard", "storyboard")
        field("Timing", "timing", values=["fit", "exact"])
        preset = tk.StringVar(value="2560 × 1440 (YouTube 1440p)")
        ttk.Label(left, text="Size preset").grid(row=row, column=0, sticky="w")
        presets = ttk.Combobox(left, textvariable=preset, values=["2560 × 1440 (YouTube 1440p)", "1920 × 1080 (YouTube 1080p)", "3840 × 2160 (4K)", "1080 × 1920 (Vertical)", "1080 × 1080 (Square)", "Custom"], state="readonly")
        presets.grid(row=row, column=1, sticky="ew", pady=5)
        self.widgets.append((presets, "readonly"))
        presets.bind("<<ComboboxSelected>>", lambda _: self.set_preset(preset.get()))
        row += 1
        small = ttk.Frame(left)
        ttk.Label(left, text="Width × height").grid(row=row, column=0, sticky="w")
        small.grid(row=row, column=1, sticky="ew", pady=5)
        for index, key in enumerate(["width", "height"]):
            entry = ttk.Entry(small, textvariable=self.vars[key], width=12)
            entry.pack(side="left", padx=(0, 10))
            self.widgets.append((entry, "normal"))
        row += 1
        field("Frames / second", "fps", values=["24", "25", "30", "50", "60", "120"])
        field("Encoder", "encoder", values=["auto", "cpu", "nvidia"])
        field("Quality (14–30)", "quality")
        field("Workers (1–4)", "workers")
        field("MP4 output", "output", "output")
        check = ttk.Checkbutton(left, text="Allow replacing the selected output video", variable=self.overwrite)
        check.grid(row=row, column=1, sticky="w", pady=5)
        self.widgets.append((check, "normal"))
        row += 1
        self.template_note = ttk.Label(left, wraplength=580, foreground="#475569")
        self.template_note.grid(row=row, column=0, columnspan=3, sticky="w", pady=(8, 0))
        self.vars["template"].trace_add("write", lambda *_: self.update_note())

        right = ttk.Frame(content, width=430)
        right.pack(side="right", fill="both")
        right.pack_propagate(False)
        ttk.Label(right, text="Frame preview", font=("Segoe UI", 13, "bold")).pack(anchor="w")
        self.preview = tk.Label(right, text="Your preview will appear here", bg="#E9EEF5", fg="#475569", width=48, height=16)
        self.preview.pack(fill="x", pady=(10, 12))
        time_row = ttk.Frame(right)
        time_row.pack(fill="x")
        ttk.Label(time_row, text="Preview at (seconds)").pack(side="left")
        entry = ttk.Entry(time_row, textvariable=self.vars["previewTime"], width=9)
        entry.pack(side="right")
        self.widgets.append((entry, "normal"))
        actions = ttk.Frame(right)
        actions.pack(fill="x", pady=12)
        for text, callback in [("Preview frame", lambda: self.start_job("preview")), ("5s sample", lambda: self.start_job("sample")), ("Validate", lambda: self.start_job("validate"))]:
            b = ttk.Button(actions, text=text, command=callback)
            b.pack(side="left", padx=(0, 5))
            self.action_buttons.append(b)
        ttk.Label(right, text="Activity", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(12, 6))
        self.log = tk.Text(right, height=14, width=45, wrap="word", font=("Consolas", 9), bg="#FFFFFF", relief="flat", padx=10, pady=10, state="disabled")
        self.log.pack(fill="both", expand=True)

        bottom = ttk.Frame(frame)
        bottom.pack(fill="x", pady=(14, 0))
        for label, callback in [("Open project", self.open_project), ("Save project as…", self.save_as), ("Check setup", lambda: self.start_job("doctor"))]:
            b = ttk.Button(bottom, text=label, command=callback)
            b.pack(side="left", padx=(0, 6))
            self.action_buttons.append(b)
        self.cancel = ttk.Button(bottom, text="Cancel", command=self.cancel_job, state="disabled")
        self.cancel.pack(side="right", padx=(6, 0))
        b = ttk.Button(bottom, text="Save & render MP4", style="Accent.TButton", command=lambda: self.start_job("render"))
        b.pack(side="right")
        self.action_buttons.append(b)
        self.progress = ttk.Progressbar(frame, maximum=100)
        self.progress.pack(fill="x", pady=(12, 5))
        ttk.Label(frame, textvariable=self.status, wraplength=1080).pack(anchor="w")

    def update_note(self):
        value = self.vars["template"].get()
        text = ("App Evolution reuses this film’s visuals and word cues. It does not use kit images. Use matching narration, or select Storyboard for a different topic." if value == "app-evolution" else "Storyboard reads timed scenes from JSON or the kit’s beat-plan CSV. Asset paths are relative to the kit. Fit scales timing; exact keeps supplied timestamps.")
        self.template_note.configure(text=text)

    def set_preset(self, value):
        if value != "Custom":
            width, height = value.split(" (")[0].split(" × ")
            self.vars["width"].set(width)
            self.vars["height"].set(height)

    def browse(self, key, kind):
        if kind == "folder": value = filedialog.askdirectory(title="Select your kit folder")
        elif kind == "output": value = filedialog.asksaveasfilename(title="Output MP4", defaultextension=".mp4", filetypes=[("MP4 video", "*.mp4")])
        elif kind == "storyboard": value = filedialog.askopenfilename(title="Select timed storyboard", filetypes=[("Storyboard", "*.json *.csv"), ("All files", "*.*")])
        else: value = filedialog.askopenfilename(title="Select voiceover", filetypes=[("Audio", "*.aac *.wav *.mp3 *.m4a *.flac *.ogg *.mp4"), ("All files", "*.*")])
        if value: self.vars[key].set(value)

    def load(self, filename):
        try:
            filename = Path(filename).resolve()
            data = json.loads(filename.read_text(encoding="utf-8-sig"))
            self.extra = data.copy()
            defaults = {"width": 2560, "height": 1440, "fps": 30, "template": "storyboard", "timing": "fit", "encoder": "auto", "quality": 18, "workers": 1, "previewTime": 0}
            for key, var in self.vars.items():
                value = data.get(key, defaults.get(key, ""))
                if key in ["audio", "kit", "storyboard", "output"] and value: value = str((filename.parent / value).resolve())
                var.set(str(value))
            self.overwrite.set(data.get("overwrite", False))
            self.project_file = filename
            self.status.set("Loaded " + str(filename))
        except Exception as error: messagebox.showerror("Could not open project", str(error))

    def open_project(self):
        filename = filedialog.askopenfilename(title="Open CodeFilm project", filetypes=[("Project JSON", "*.json")])
        if filename: self.load(filename)

    def project_data(self):
        data = {**self.extra, **{key: var.get().strip() for key, var in self.vars.items()}, "overwrite": self.overwrite.get()}
        for key in ["width", "height", "fps", "quality", "workers"]: data[key] = int(data[key])
        data["previewTime"] = float(data["previewTime"])
        if not math.isfinite(data["previewTime"]): raise ValueError("Preview time must be a finite number.")
        return data

    def save(self):
        protected = [self.vars[key].get() for key in ["audio", "storyboard", "output"] if self.vars[key].get()]
        if any(self.project_file.resolve() == Path(value).resolve() for value in protected):
            raise ValueError("Save the project JSON separately from audio, storyboard, and video files.")
        self.project_file.parent.mkdir(parents=True, exist_ok=True)
        content = json.dumps(self.project_data(), indent=2, ensure_ascii=False) + "\n"
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.project_file.parent, prefix=".codefilm-config-", suffix=".tmp", delete=False) as handle:
            handle.write(content)
            temporary = Path(handle.name)
        temporary.replace(self.project_file)

    def save_as(self):
        filename = filedialog.asksaveasfilename(title="Save project", defaultextension=".json", filetypes=[("Project JSON", "*.json")])
        if filename:
            old = self.project_file
            try:
                self.project_file = Path(filename).resolve()
                self.save()
                self.status.set("Saved " + str(self.project_file))
            except Exception as error:
                self.project_file = old
                messagebox.showerror("Could not save project", str(error))

    def append(self, message):
        self.log.configure(state="normal")
        self.log.insert("end", message + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def busy(self, value):
        self.running = value
        for widget, normal in self.widgets: widget.configure(state="disabled" if value else normal)
        for button in self.action_buttons: button.configure(state="disabled" if value else "normal")
        self.cancel.configure(state="normal" if value else "disabled")

    def start_job(self, kind):
        if self.running: return
        node = shutil.which("node")
        if not node:
            messagebox.showerror("Node.js is missing", "Install Node.js 22 or newer, then run Setup.cmd.")
            return
        if not (ROOT / "node_modules/@napi-rs/canvas").exists():
            messagebox.showerror("Setup required", "Run Setup.cmd once to install the free renderer dependency.")
            return
        try:
            if kind != "doctor": self.save()
            args = [node, str(ROOT / "src/cli.mjs"), kind]
            if kind != "doctor": args.append(str(self.project_file))
            if kind == "preview": args += ["--time", self.vars["previewTime"].get(), "--output", str(ROOT / "outputs/preview.png"), "--overwrite"]
            if kind == "sample": args += ["--start", self.vars["previewTime"].get(), "--seconds", "5"]
            self.cancelled = False
            self.process = subprocess.Popen(args, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
            self.busy(True)
            self.progress["value"] = 0
            self.status.set("Working… " + kind)
            self.append("Started: " + kind)
            threading.Thread(target=self.read_output, args=(self.process,), daemon=True).start()
        except Exception as error: messagebox.showerror("Could not start", str(error))

    def read_output(self, process):
        for line in process.stdout:
            try: self.events.put(("event", json.loads(line)))
            except json.JSONDecodeError: self.events.put(("log", line.rstrip()))
        self.events.put(("exit", process.wait()))

    def poll(self):
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "log": self.append(payload)
                elif kind == "exit":
                    self.busy(False)
                    if self.cancelled: self.status.set("Cancelled. The final output was not replaced. Work files may remain in its folder.")
                    elif payload: self.status.set("The operation failed. See Activity for the reason.")
                    elif not self.status.get().startswith(("Saved", "Preview", "Validated", "Setup")): self.status.set("Done.")
                    self.process = None
                else: self.handle_event(payload)
        except queue.Empty: pass
        self.window.after(120, self.poll)

    def handle_event(self, event):
        name = event.get("event")
        if name == "progress":
            self.progress["value"] = event["percent"]
            eta = event.get("eta") or 0
            self.status.set(f"Rendering {event['percent']:.1f}% · {event['done']:,}/{event['frames']:,} frames · about {int(eta // 60)}m {int(eta % 60)}s remaining")
        elif name == "preview":
            try:
                image = tk.PhotoImage(file=event["output"])
                factor = max(1, math.ceil(image.width() / 425), math.ceil(image.height() / 255))
                self.image = image.subsample(factor)
                self.preview.configure(image=self.image, text="", width=425, height=255)
                self.status.set("Preview ready: " + event["output"])
            except tk.TclError as error: self.append("Preview image: " + str(error))
        elif name == "complete":
            self.progress["value"] = 100
            self.status.set("Saved " + event["output"])
            self.append(f"Complete: {event['width']}×{event['height']} · {event['fps']} FPS · {event['duration']:.3f}s\n{event['output']}")
        elif name in ["project", "validated"]:
            self.append(f"{event['template']} · {event['duration']:.2f}s · {event['beats']} beats")
            if name == "validated": self.status.set("Validated. Review timing and preview before rendering.")
        elif name == "start": self.append(f"Encoder: {event['encoder']} · {event['workers']} worker(s)")
        elif name == "error": self.append("ERROR: " + event["message"])
        elif name == "doctor":
            self.append(event["ffmpeg"] + "\nCanvas and fonts are ready. No network is needed to render.")
            self.status.set("Setup checked. Renderer, fonts, FFmpeg, and FFprobe are available.")
        elif name == "mux": self.status.set(event["message"])
        for warning in event.get("warnings", []): self.append("NOTE: " + warning)

    def cancel_job(self):
        if not self.process or self.process.poll() is not None: return
        self.cancelled = True
        if os.name == "nt":
            # PID belongs to the process created by this instance, not a name-based search.
            subprocess.run(["taskkill", "/PID", str(self.process.pid), "/T", "/F"], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
        else: self.process.send_signal(__import__("signal").SIGINT)
        self.append("Cancellation requested.")

    def close(self):
        if self.running:
            if not messagebox.askyesno("Render running", "Cancel the current operation and close CodeFilm Studio?"): return
            self.cancel_job()
        self.window.destroy()


if __name__ == "__main__":
    window = tk.Tk()
    app = Studio(window)
    window.mainloop()
