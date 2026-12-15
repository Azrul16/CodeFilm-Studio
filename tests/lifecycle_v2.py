"""End-to-end EXE lifecycle test, including abrupt owner death during a render."""
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/v2-verification"
OUT.mkdir(parents=True, exist_ok=True)
info_file = OUT / "forced-exe-session.json"
if info_file.exists(): info_file.unlink()
with (OUT / "forced-exe-server.log").open("w", encoding="utf-8") as log:
    process = subprocess.Popen([str(ROOT / "CodeFilm Studio.exe"), "--no-browser", "--session-info", str(info_file)], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        for _ in range(150):
            if info_file.exists(): break
            if process.poll() is not None: raise RuntimeError("EXE stopped before becoming ready.")
            time.sleep(.1)
        info = json.loads(info_file.read_text())
        base = f"http://127.0.0.1:{info['port']}"
        def api(route, data=None):
            req = urllib.request.Request(base + '/api/' + route, data=None if data is None else json.dumps(data).encode(), headers={'Authorization': 'Bearer ' + info['token'], 'Content-Type': 'application/json'})
            with urllib.request.urlopen(req, timeout=30) as r: return json.load(r)
        try:
            urllib.request.urlopen(base + '/api/state')
            raise AssertionError("Unauthenticated API should be rejected")
        except urllib.error.HTTPError as error: assert error.code == 403
        assert api('state')['speechReady']
        original = OUT / 'voice.wav'
        job = api('start', {'name': 'EXE abrupt-close test', 'audio': str(original), 'sceneMode': 'app-evolution', 'captionMode': 'off', 'sfx': 'off', 'vfx': 'subtle', 'width': 1920, 'height': 1080, 'fps': 120, 'encoder': 'cpu', 'workers': 1})['id']
        for _ in range(150):
            state = next(j for j in api('state')['jobs'] if j['id'] == job)
            if state['status'] == 'failed': raise AssertionError(str(state['events']))
            if state['status'] == 'rendering' and state['progress'] > 0: break
            time.sleep(.1)
        assert state['status'] == 'rendering'
        saved = OUT / 'exe-explicit-save.mp4'
        digest = hashlib.sha256(saved.read_bytes()).hexdigest()
        os.kill(info['pid'], signal.SIGTERM)  # Main owner only; not a blanket process-tree kill.
        for _ in range(150):
            if not Path(info['session']).exists(): break
            time.sleep(.1)
        assert not Path(info['session']).exists(), 'Watchdog failed to remove the temporary session.'
        assert hashlib.sha256(saved.read_bytes()).hexdigest() == digest
        assert original.exists()
        report = {'compiledExe': True, 'forcedCloseDuringRender': True, 'unauthenticatedApiRejected': True, 'sessionRemoved': True, 'savedOutputPreserved': True, 'originalAudioPreserved': True}
        (OUT / 'exe-lifecycle-result.json').write_text(json.dumps(report, indent=2))
        print(json.dumps(report))
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=10)
