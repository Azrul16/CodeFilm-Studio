"""Voice-synced talking presenter animation using the bundled character kit."""
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import numpy as np
from .config import ROOT, binary
from .schemas import PresenterTrack, Settings, Storyboard

KIT_DIR = ROOT / 'assets' / 'presenter_talking_character_kit'
_KIT_MODULE = None


def _load_kit():
    global _KIT_MODULE
    if _KIT_MODULE is None:
        spec = importlib.util.spec_from_file_location('presenter_lipsync_kit', KIT_DIR / 'scripts' / 'lipsync.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _KIT_MODULE = module
    return _KIT_MODULE


def available() -> bool:
    return (KIT_DIR / 'data' / 'pose_metadata.json').is_file() and (KIT_DIR / 'poses_png' / 'pose_001.png').is_file()


def visemes_from_audio(audio_path: Path, fps: int = 12) -> list[str]:
    """Decode narration audio with project FFmpeg and derive amplitude-synced visemes."""
    if not audio_path.is_file():
        return ['REST']
    cmd = [binary('ffmpeg'), '-v', 'error', '-i', str(audio_path), '-ac', '1', '-ar', '16000', '-f', 's16le', '-']
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    data = np.frombuffer(proc.stdout, dtype='<i2').astype('float32') / 32768.0
    if not len(data):
        return ['REST']
    env = []
    step = 16000 / max(1, fps)
    for i in range(math.ceil(len(data) / step)):
        chunk = data[round(i * step):round((i + 1) * step)]
        env.append(float(np.sqrt(np.mean(chunk * chunk))) if len(chunk) else 0.0)
    ref = max(float(np.quantile(env, 0.76)), 0.01)
    shapes = ['A', 'E', 'O', 'I', 'U', 'L', 'W', 'E']
    seq: list[str] = []
    for i, amp in enumerate(env):
        lev = min(1.0, amp / ref)
        if lev < 0.13:
            seq.append('M' if i % 4 == 0 else 'REST')
        elif lev < 0.28:
            seq.append('M' if i % 3 == 0 else 'I')
        elif lev < 0.46:
            seq.append('E' if i % 3 else 'L')
        else:
            seq.append(shapes[(i // 2) % len(shapes)] if lev < 0.75 else ['A', 'O', 'A', 'E'][i % 4])
    return seq or ['REST']


def _valid_poses() -> list[int]:
    meta = json.loads((KIT_DIR / 'data' / 'pose_metadata.json').read_text(encoding='utf8'))
    preferred = [1, 11, 30, 55, 90, 5, 19, 42, 72]
    detected = {int(r['id']) for r in meta if r.get('face_detected') and (KIT_DIR / 'poses_png' / r['pose']).is_file()}
    ordered = [p for p in preferred if p in detected] + sorted(detected - set(preferred))
    return ordered or [1]


def attach_presenter(story: Storyboard, audio_path: Path, settings: Settings, viseme_fps: int = 12) -> None:
    """Attach voice-synced presenter sprites to hook, conclusion, and selected scenes."""
    for scene in story.scenes:
        scene.presenter = None
    if not getattr(settings, 'presenter', True) or not available():
        return

    kit = _load_kit()
    poses = _valid_poses()
    seq = visemes_from_audio(audio_path, fps=viseme_fps)
    dest = ROOT / 'renderer' / 'public' / 'jobs' / story.project_id / 'presenter'
    dest.mkdir(parents=True, exist_ok=True)

    # Select contextual beats: hook, conclusion, and periodic non-evidence explanation beats.
    chosen_indices: list[int] = []
    total = len(story.scenes)
    for idx, scene in enumerate(story.scenes):
        if scene.evidence:
            continue
        is_edge = idx == 0 or idx == total - 1
        is_periodic = idx % 3 == 0 and (scene.end_frame - scene.start_frame) >= story.fps * 1.5
        if is_edge or is_periodic:
            chosen_indices.append(idx)
    if not chosen_indices and story.scenes:
        chosen_indices = [0]

    generated: dict[tuple[int, str], str] = {}
    for pos, idx in enumerate(chosen_indices):
        scene = story.scenes[idx]
        pose_id = poses[0] if idx == 0 else (poses[min(4, len(poses) - 1)] if idx == total - 1 else poses[(pos % min(5, len(poses)))])
        t0 = scene.start_frame / story.fps
        t1 = scene.end_frame / story.fps
        s0 = max(0, min(len(seq) - 1, math.floor(t0 * viseme_fps)))
        s1 = max(s0 + 1, min(len(seq), math.ceil(t1 * viseme_fps)))
        slice_visemes = seq[s0:s1] or ['REST']
        for v in set(slice_visemes):
            key = (pose_id, v)
            if key not in generated:
                filename = f'pose_{pose_id:03d}_{v}.png'
                target = dest / filename
                if not target.is_file():
                    kit.generate_viseme(pose_id, v).save(target, format='PNG')
                generated[key] = f'jobs/{story.project_id}/presenter/{filename}'
        scene.presenter = PresenterTrack(
            pose_id=pose_id,
            fps=viseme_fps,
            visemes=slice_visemes,
            sprites={v: generated[(pose_id, v)] for v in set(slice_visemes)},
        )
