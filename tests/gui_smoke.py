"""Hidden-window UI smoke test; requires the same Python/Tkinter as the app."""
import importlib.util
import json
from pathlib import Path
import tempfile
import time
import tkinter as tk

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("studio", ROOT / "studio.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
root = tk.Tk()
root.withdraw()
app = module.Studio(root)
app.set_preset("1920 \u00d7 1080 (YouTube 1080p)")
assert app.vars["width"].get() == "1920"
app.vars["width"].set("640")
app.vars["height"].set("360")
app.vars["previewTime"].set("208.5")
test_project = ROOT / "outputs" / "gui-test-project.json"
app.project_file = test_project
app.save()
assert json.loads(test_project.read_text())["width"] == 640
app.start_job("preview")
deadline = time.monotonic() + 45
while app.running and time.monotonic() < deadline:
    root.update()
    time.sleep(.02)
assert not app.running, "Preview operation timed out"
assert app.status.get().startswith("Preview ready"), app.status.get()
assert app.image is not None
app.busy(True)
app.busy(False)
preserved = ROOT / "outputs" / "cancel-preserved.mp4"
preserved.write_bytes(b"existing video must remain untouched")
app.vars["output"].set(str(preserved))
app.vars["width"].set("1920")
app.vars["height"].set("1080")
app.vars["encoder"].set("cpu")
app.overwrite.set(True)
app.start_job("render")
root.after(1200, app.cancel_job)
deadline = time.monotonic() + 15
while app.running and time.monotonic() < deadline:
    root.update()
    time.sleep(.02)
assert not app.running, "Cancellation timed out"
assert app.status.get().startswith("Cancelled"), app.status.get()
assert preserved.read_bytes() == b"existing video must remain untouched"
root.destroy()
print("Desktop project save, preset, subprocess, image preview, cancellation, and original-output protection passed.")
