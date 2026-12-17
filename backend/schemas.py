"""Versioned boundary schemas: model output is data, never executable code."""
from typing import Literal
import math
from pydantic import BaseModel, ConfigDict, Field, model_validator

import json
from pathlib import Path
COMPONENTS = tuple(c['id'] for c in json.loads((Path(__file__).resolve().parents[1]/'renderer/contracts/registry.json').read_text(encoding='utf8'))['components'])
THEMES = ('cinematic-tech','minimal','futuristic','educational','warm','light')
NUMERIC_COMPONENTS=('bar','line','donut','counter','vertical_bar','pie','ranking','benchmark','percentage','progress','probability','loss')

class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)

class Settings(Strict):
    resolution: Literal[720,1080,1440,2160] = 1440
    fps: Literal[24,30,60] = 30
    outputs: list[Literal['youtube','facebook','square','ultrawide']] = Field(default_factory=lambda:['youtube','facebook'],min_length=1,max_length=4)
    theme: Literal['cinematic-tech','minimal','futuristic','educational','warm','light'] = 'cinematic-tech'
    quality_preset: Literal['draft','standard','cinematic','ultra'] = 'standard'
    camera_intensity: float = Field(default=1.0,ge=0.0,le=2.0)
    broll_density: Literal['single','balanced','rich'] = 'balanced'
    presenter: bool = True
    review_mode: bool = False
    research: bool = False
    image_search: bool = True
    visual_mode: Literal['documentary','motion'] = 'documentary'
    render_engine: Literal['remotion','hyperframes'] = 'remotion'
    offline: bool = False
    captions: bool = True
    music: bool = True
    voice_profile: Literal['podcast','natural'] = 'podcast'
    music_style: Literal['cinematic','pulse'] = 'cinematic'
    music_gain_db: float = Field(default=-10,ge=-24,le=0)
    sfx_gain_db: float = Field(default=0,ge=-18,le=6)
    sfx: bool = True
    model: Literal['qwen3:4b','qwen3:1.7b'] = 'qwen3:4b'
    whisper_model: Literal['auto','base','small'] = 'auto'
    transcription: bool = True
    ai: bool = True
    portrait_safe_bottom: float = Field(default=.18,ge=.12,le=.3)
    noise_reduction: bool = True
    noise_strength: Literal['low','medium','strong'] = 'medium'
    enhance_voice: bool = True
    outro: bool = True
    deess: bool = True
    loudness: float = Field(default=-14,ge=-24,le=-12)
    peak: float = Field(default=-1,ge=-3,le=-1)

class VisualProps(Strict):
    title: str = Field(min_length=1,max_length=140)
    labels: list[str] = Field(default_factory=list,max_length=12)
    values: list[float] = Field(default_factory=list,max_length=12)
    code: str = Field(default='',max_length=2400)
    note: str = Field(default='',max_length=220)
    @model_validator(mode='after')
    def lengths(self):
        if not self.title.strip() or any(not x.strip() for x in self.labels):
            raise ValueError('Titles and supplied labels must contain visible text')
        if any(len(x)>80 for x in self.labels):
            raise ValueError('Labels must fit the layout (80 characters maximum)')
        return self

class Visual(Strict):
    component: Literal[COMPONENTS]
    props: VisualProps
    @model_validator(mode='after')
    def meaningful(self):
        graph_types={'network','api','dns','git','stack','pipeline','cluster','database','cache','architecture','flowchart'}
        minimum=3 if self.component in ('dns','api') else 2
        if self.component in graph_types and len(self.props.labels)<minimum:
            raise ValueError(f'{self.component} needs at least {minimum} meaningful labels')
        if self.component in NUMERIC_COMPONENTS and not self.props.values:
            raise ValueError('Charts need explicit values; the director cannot invent a benchmark')
        if self.component in ('vertical_bar','pie','ranking','benchmark','probability','loss') and any(v<0 for v in self.props.values):
            raise ValueError('This graphic requires nonnegative supplied values')
        if self.component in ('bar','vertical_bar','pie','ranking','benchmark','probability') and len(self.props.values)>6:
            raise ValueError('This graphic supports up to six values; use a line chart for longer series')
        if self.component=='bar' and any(v<0 for v in self.props.values):raise ValueError('Horizontal bars require nonnegative values')
        if self.component in ('percentage','progress','donut') and not 0<=self.props.values[0]<=100:
            raise ValueError('Percentages must be between zero and 100')
        if self.component in ('pie','probability') and sum(self.props.values)<=0:
            raise ValueError('A distribution requires a positive total')
        if self.component in ('code','terminal','code_typing','syntax','execution','code_transform','debugging') and not self.props.code.strip():
            raise ValueError('Code/terminal visuals need source content')
        return self

class EvidenceImage(Strict):
    asset: str = Field(pattern=r'^jobs/[a-f0-9]{32}/evidence/[a-f0-9]{64}\.(?:jpg|png|webp)$')
    title: str = Field(max_length=240)
    source_url: str = Field(pattern=r'^(?:https://|local://)')
    source_title: str = Field(max_length=240)
    license: str = Field(max_length=100)
    license_url: str = Field(default='',max_length=300)
    author: str = Field(max_length=240)
    caption: str = Field(max_length=220)
    reference_url: str = Field(default='',max_length=1000)
    reference_excerpt: str = Field(default='',max_length=220)
    claim_status: Literal['reference_only','verbatim_source'] = 'reference_only'

class PresenterTrack(Strict):
    pose_id: int = Field(ge=1,le=100)
    fps: int = Field(default=12,ge=1,le=60)
    visemes: list[str] = Field(min_length=1)
    sprites: dict[str, str] = Field(min_length=1)

class Scene(Strict):
    id: str = Field(pattern=r'^scene_\d+$')
    start_frame: int = Field(ge=0)
    end_frame: int = Field(gt=0)
    narration: str
    purpose: str = 'explanation'
    visual: Visual
    overlays: list[Visual] = Field(default_factory=list,max_length=2)
    camera: Literal['push_in','dolly_out','orbit','pan','static'] = 'push_in'
    transition: Literal['cut','fade','slide','wipe','zoom'] = 'fade'
    source_ids: list[str] = Field(default_factory=list)
    evidence: list[EvidenceImage] = Field(default_factory=list,max_length=3)
    presenter: PresenterTrack | None = None
    @model_validator(mode='after')
    def duration(self):
        if self.end_frame<=self.start_frame:
            raise ValueError('Scene duration must be positive')
        return self

class Word(Strict):
    text: str
    start: float = Field(ge=0)
    end: float = Field(ge=0)
    confidence: float = Field(default=0,ge=0,le=1)

class Caption(Strict):
    text: str
    startMs: float = Field(ge=0)
    endMs: float = Field(ge=0)
    timestampMs: float | None = None
    confidence: float | None = None
    approximate: bool = False
    words: list[Word] = Field(default_factory=list)

class Storyboard(Strict):
    schema_version: Literal[1] = 1
    project_id: str
    title: str
    language: str = 'bn-en'
    theme: str = 'cinematic-tech'
    seed: int = 42
    fps: Literal[24,30,60] = 30
    duration_frames: int = Field(gt=0)
    scenes: list[Scene] = Field(min_length=1)
    captions: list[Caption] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    @model_validator(mode='after')
    def timeline(self):
        cursor = 0
        ids = set()
        for scene in self.scenes:
            if scene.id in ids or scene.start_frame != cursor:
                raise ValueError('Scene IDs must be unique and timeline must be contiguous')
            ids.add(scene.id)
            cursor = scene.end_frame
        if cursor != self.duration_frames:
            raise ValueError('Scenes must cover the complete narration')
        previous_end=0.0
        for caption in self.captions:
            if caption.startMs<previous_end-.001:raise ValueError('Captions must be ordered and non-overlapping')
            previous_end=caption.endMs
            if caption.endMs<=caption.startMs or caption.endMs>self.duration_frames/self.fps*1000+1:
                raise ValueError('Caption outside timeline')
        return self

def frames(seconds: float, fps: int) -> int:
    return max(1,math.ceil(seconds*fps-1e-8))

def output_dimensions(orientation: str, resolution: int) -> tuple[int, int]:
    """Return even (width, height) pixels matching the Remotion/HyperFrames base compositions."""
    base={'youtube':(1280,720),'facebook':(720,1280),'square':(720,720),'ultrawide':(1680,720)}
    bw,bh=base.get(orientation,(1280,720))
    scale=resolution/720
    return (round(bw*scale/2)*2,round(bh*scale/2)*2)
