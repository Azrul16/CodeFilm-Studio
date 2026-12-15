"""Measurable output checks. This does not claim human editorial judgment."""
import json
from pathlib import Path
import re
import subprocess
import sys


def review(video, expected, folder):
    folder = Path(folder)
    folder.mkdir(exist_ok=True)
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True)
    metadata = json.loads(probe.stdout)
    streams = metadata["streams"]
    v = next(s for s in streams if s["codec_type"] == "video")
    a = next((s for s in streams if s["codec_type"] == "audio"), None)
    duration = float(metadata["format"]["duration"])
    errors, warnings = [], []
    if v["width"] != expected["width"] or v["height"] != expected["height"]:
        errors.append("Output dimensions differ from requested dimensions.")
    if not a:
        errors.append("No audio stream was found.")
    if abs(duration - expected["duration"]) > 1 / expected["fps"] + .05:
        errors.append("Output duration differs from the requested audio section.")
    rate = v["r_frame_rate"].split("/")
    if abs(float(rate[0]) / float(rate[1]) - expected["fps"]) > .01:
        errors.append("Output frame rate differs from the requested frame rate.")
    print(json.dumps({"event": "review", "message": "Decoding the complete output and checking black frames, freezes, and silence."}), flush=True)
    checked = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-vf", "blackdetect=d=0.3:pix_th=0.08,freezedetect=n=-55dB:d=4", "-af", "silencedetect=noise=-45dB:d=3,volumedetect", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    (folder / "decode-review.log").write_text(checked.stderr, encoding="utf-8")
    if checked.returncode:
        errors.append("FFmpeg reported a decoding/filter failure. See the review log.")
    black = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", checked.stderr)
    freezes = re.findall(r"freeze_start: ([\d.]+)", checked.stderr)
    silence = re.findall(r"silence_start: ([\d.]+)", checked.stderr)
    if black: warnings.append(f"Detected {len(black)} black spans; inspect the video.")
    if freezes: warnings.append(f"Detected {len(freezes)} long still spans; intentional holds may trigger this check.")
    if silence: warnings.append(f"Detected {len(silence)} silence spans of at least three seconds; inspect the narration.")
    contact = folder / "contact.jpg"
    thumbnail = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", f"fps=8/{max(.1,duration)},scale=480:-2,tile=4x2:padding=3:margin=3", "-frames:v", "1", str(contact)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if thumbnail.returncode or not contact.exists(): warnings.append("The contact sheet could not be generated.")
    max_volume = re.search(r"max_volume: ([\-\d.]+) dB", checked.stderr)
    result = {"passed": not errors, "errors": errors, "warnings": warnings, "width": v["width"], "height": v["height"], "fps": expected["fps"], "duration": duration, "frames": v.get("nb_frames"), "audio": bool(a), "peakDb": float(max_volume.group(1)) if max_volume else None, "blackSpans": black, "freezeStarts": freezes, "silenceStarts": silence, "scope": "Automated technical checks and sampled contact sheet. Review storytelling, subtitle accuracy, and sound by watching/listening before saving."}
    (folder / "review.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({"event": "review_complete", **result}), flush=True)
    return result


if __name__ == "__main__":
    try:
        review(sys.argv[1], json.loads(Path(sys.argv[2]).read_text(encoding="utf-8")), sys.argv[3])
    except Exception as exc:
        print(json.dumps({"event": "error", "message": str(exc)}), flush=True)
        sys.exit(1)
