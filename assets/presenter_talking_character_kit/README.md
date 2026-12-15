# Presenter Character — 100 Poses + Talking Animation Kit

A reusable **stylized cartoon presenter** with **100 gesture poses** and talking-mouth animations.

**Important likeness note:** No portrait of the user was supplied for this character creation. This is a consistent invented presenter based on the previously generated example, **not a verified portrait likeness of the user**. A photo would be required to make a closer personal likeness.

## Files

- `poses_png/pose_001.png` … `pose_100.png`: **100 transparent RGBA images**, all on a **480 × 650** canvas. The first 10 are sourced from the initial larger pose sheet, and the remaining 90 from a generated collage; the latter are intentionally best for smaller screen overlays.
- `animations/pose_001_talking.webm` … `pose_100_talking.webm`: **100 ready-to-use 1.83-second looping transparent VP9 WebM clips**, 480 × 650, 12 fps, no sound. They use a generic speaking rhythm, *not* actual narration sync.
- `animations/pose_XXX_talking.gif`: 10 animated transparent GIF examples. Use GIF for previews or where WebM import is unsupported.
- `frames_demo/pose_001/`: a 24-frame sequence of transparent PNGs at 12 fps for editorial import.
- `previews/100_pose_contact_sheet.jpg`: contact sheet, with pose number for reference.
- `previews/mouth_shapes_contact.jpg`: reference showing mouth shapes (`REST`, `M`, `A`, `E`, `I`, `O`, `U`, `F`, `L`, `W`).
- `previews/presenter_talking_preview.mp4`: 3-second sample on a dark background.
- `source_sheets/`: original generated sprite-sheet images (so you can recrop or restyle).
- `data/pose_metadata.json`: face anchor positions for all 100 poses.
- `scripts/lipsync.py`: generates viseme PNGs, transparent WebM animations, or MP4 with a solid background, optionally driven by audio loudness.
- `scripts/export_png_sequence.py`: outputs PNG frame sequences with alpha, ideal for Premiere, DaVinci Resolve, After Effects, Blender and custom code pipelines.
- `viewer.html`: browse all 100 talking poses on a transparent-looking grid.

## Try it right away

1. Extract the ZIP.
2. Open `viewer.html` to browse the animations (browser must support VP9 alpha WebM).
3. In a compatible editor, overlay `animations/pose_001_talking.webm` above your documentary video. Loops are silent.
4. For professional editing where WebM transparency is unsupported, use `frames_demo/pose_001/` as a PNG sequence; or create the equivalent for any pose as described below.

## Generate from an actual voiceover

Install Python packages `pip install pillow numpy opencv-python` and ensure **FFmpeg** is installed and available on PATH. From the extracted ZIP directory:

```bash
# 1. Transparent video overlay aligned approximately to audio amplitude
python scripts/lipsync.py --pose 11 --audio my_voiceover.wav --output my_talking_presenter.webm --fps 25

# 2. Video on a solid dark background, easy to import in almost any editor
python scripts/lipsync.py --pose 11 --audio my_voiceover.wav --output my_talking_presenter.mp4 --fps 25 --background '#172232'

# 3. Lossless transparent PNG image sequence (best universal editing workflow)
python scripts/export_png_sequence.py --pose 11 --audio my_voiceover.wav --fps 25 --output-dir exported_frames

# 4. Single lip shape PNG
python scripts/lipsync.py --pose 11 --viseme O --output round_mouth.png
```

For PNG sequences, import `frame_00001.png` as an **image sequence** and set the timeline frame rate to match `--fps`.

### How accurate is the lip sync?

The script derives mouth activity from the **volume (RMS energy)** of the speech and cycles among mouth shapes. This is a helpful approximation for cartoon explainers, but **not phoneme-perfect or word-accurate lip sync**. For precise Bengali articulation, phoneme forced alignment or manual mouth cue editing is needed. The kit does not contain any user voiceover.

### Important format notes

- Transparent WebM (VP9 `alpha_mode=1`) is supported by some players and editing environments, but **Adobe Premiere Pro and other editors may not directly support VP9-alpha import**. Use the supplied PNG sequence exporter where needed.
- H.264 MP4 normally has no alpha transparency. The provided MP4 sample uses a solid background.
- The GIFs have a limited color palette and lower fidelity than PNG / WebM.
- All assets were created without stock footage. The visual art began as generated character illustrations and the cutouts, lip changes and motion videos were assembled programmatically.
- Some poses in the 90-pose contact-sheet portion are lower resolution or have small hand crops. Prefer poses 001–010 for larger close-ups.

## Suggested educational video usage

Use poses 001–010 when the presenter is prominent. Use poses 011–100 for small picture-in-picture talking-head callouts, with the main documentary visual remaining dominant. A good starting point is a 20% frame-width presenter overlay in the lower-right corner.
