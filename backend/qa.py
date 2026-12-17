"""Pre-render storyboard, camera choreography, and layout QA with bounded auto-correction."""
from .schemas import Settings, Storyboard


def _clamp_words(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    trimmed = text[:limit].rsplit(' ', 1)[0].strip()
    return trimmed or text[:limit].strip()


def inspect_and_correct(story: Storyboard, settings: Settings, max_attempts: int = 2) -> dict:
    """Validate storyboard typography, camera rhythm, and sync; apply bounded repairs."""
    corrections: list[str] = []
    warnings: list[str] = []
    rotation = ('push_in', 'pan', 'orbit', 'dolly_out')

    for attempt in range(max_attempts):
        changed = False
        run_camera = ''
        run_length = 0
        for idx, scene in enumerate(story.scenes):
            title = scene.visual.props.title.strip()
            if len(title) > 115:
                scene.visual.props.title = _clamp_words(title, 115)
                corrections.append(f'{scene.id}: shortened long title to fit mobile safe area')
                changed = True
            for li, label in enumerate(scene.visual.props.labels):
                if len(label) > 60:
                    scene.visual.props.labels[li] = _clamp_words(label, 60)
                    corrections.append(f'{scene.id}: shortened label {li + 1} for readability')
                    changed = True
            if settings.camera_intensity > 0 and len(story.scenes) > 2:
                if scene.camera == run_camera:
                    run_length += 1
                    if run_length >= 3:
                        scene.camera = rotation[(idx + 1) % len(rotation)]
                        corrections.append(f'{scene.id}: varied consecutive camera to {scene.camera}')
                        changed = True
                        run_camera = scene.camera
                        run_length = 1
                else:
                    run_camera = scene.camera
                    run_length = 1
            if scene.end_frame - scene.start_frame < max(1, story.fps // 3):
                warnings.append(f'{scene.id}: very short beat ({scene.end_frame - scene.start_frame} frames)')
        if not changed:
            break

    max_ms = story.duration_frames / story.fps * 1000 + 1
    sync_ok = all(0 <= c.startMs < c.endMs <= max_ms for c in story.captions)
    coverage_ok = bool(story.scenes) and story.scenes[0].start_frame == 0 and story.scenes[-1].end_frame == story.duration_frames
    return {
        'passed': sync_ok and coverage_ok,
        'attempts': min(max_attempts, 1 + len(corrections)),
        'corrections': corrections,
        'warnings': warnings,
        'camera_modes': [s.camera for s in story.scenes],
        'scene_count': len(story.scenes),
        'sync_ok': sync_ok,
        'coverage_ok': coverage_ok,
    }
