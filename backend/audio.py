"""Conservative FFmpeg narration processing with no trimming or time stretch."""
from pathlib import Path
import json
import re
from fractions import Fraction
import math
from .config import binary
from .process import Runner
from .schemas import Settings
from .sound import cues,synthesize

def probe(path:Path,runner:Runner) -> dict:
    return json.loads(runner.run([binary('ffprobe'),'-v','error','-show_streams','-show_format','-of','json',str(path)],timeout=120))

def decoded_duration(path:Path,runner:Runner) -> float:
    """Read exact sample timing from decoded PCM, never a compressed bitrate estimate."""
    stream=next(s for s in probe(path,runner)['streams'] if s['codec_type']=='audio')
    duration=float(int(stream['duration_ts'])*Fraction(stream['time_base']))
    if not 0<duration<=4*3600:raise ValueError('Decoded narration must contain 0–4 hours of audio')
    return duration

def normalize_audio(source:Path,out:Path,settings:Settings,runner:Runner,filters:str='',stereo:bool=False) -> dict:
    """Two-pass measured loudness normalization; never change narration speed."""
    peak=settings.peak-.5  # AAC encoding headroom.
    target=f'loudnorm=I={settings.loudness}:TP={peak}:LRA=11'
    prefix=filters+',' if filters else ''
    output=runner.run([binary('ffmpeg'),'-hide_banner','-i',str(source),'-map','0:a:0','-af',prefix+target+':print_format=json','-f','null','-'])
    match=re.search(r'\{\s*"input_i".*?\}',output,re.S)
    if not match:raise RuntimeError('FFmpeg did not report loudness measurements')
    stats=json.loads(match.group())
    if all(math.isfinite(float(stats[k])) for k in ('input_i','input_tp','input_lra','input_thresh','target_offset')):
        measured=f':measured_I={stats["input_i"]}:measured_TP={stats["input_tp"]}:measured_LRA={stats["input_lra"]}:measured_thresh={stats["input_thresh"]}:offset={stats["target_offset"]}:linear=true'
        normalizer=target+measured
    else:normalizer='anull'  # Silence has no finite integrated loudness.
    limit=10**(peak/20)
    runner.run([binary('ffmpeg'),'-v','warning','-y','-i',str(source),'-map','0:a:0','-af',prefix+normalizer+f',alimiter=limit={limit}:level=false:latency=true','-ar','48000','-ac','2' if stereo else '1','-c:a','pcm_s16le',str(out)])
    return stats

def prepare(original:Path,directory:Path,settings:Settings,runner:Runner) -> dict:
    directory.mkdir(parents=True,exist_ok=True)
    info=probe(original,runner)
    if not any(s['codec_type']=='audio' for s in info['streams']):raise ValueError('Uploaded media has no audio stream')
    estimated_duration=info['format'].get('duration')
    filters=[]
    if settings.enhance_voice:filters+=['highpass=f=70','lowpass=f=15500']
    if settings.noise_reduction:
        reduction={'low':6,'medium':10,'strong':14}[settings.noise_strength]
        filters.append(f'afftdn=nf=-40:nr={reduction}:tn=1')
    if settings.deess:filters.append('deesser=i=0.15:m=0.3')
    if settings.enhance_voice:filters+=['equalizer=f=2400:t=q:w=1:g=1.2','acompressor=threshold=0.125:ratio=2:attack=20:release=250']
    loudness=normalize_audio(original,directory/'narration-clean.wav',settings,runner,','.join(filters))
    duration=decoded_duration(directory/'narration-clean.wav',runner)
    runner.run([binary('ffmpeg'),'-v','warning','-y','-i',str(directory/'narration-clean.wav'),'-ar','16000','-ac','1',str(directory/'transcription.wav')])
    diagnostic=runner.run([binary('ffmpeg'),'-hide_banner','-i',str(original),'-af','silencedetect=n=-40dB:d=0.4,astats=metadata=0:reset=0','-f','null','-'])
    peaks=re.findall(r'Peak level dB:\s*([\-\d.]+)',diagnostic)
    return {'duration_seconds':duration,'source_duration_estimate':float(estimated_duration) if estimated_duration else None,'source':info,'loudness_measurement':loudness,'peak_db':float(peaks[-1]) if peaks else None,
            'clipping_possible':bool(peaks and float(peaks[-1])>=-.01),
            'silence_starts':[float(x) for x in re.findall(r'silence_start: ([\d.]+)',diagnostic)]}

def mix(directory:Path,settings:Settings,duration:float,runner:Runner,scenes:list|None=None):
    clean=directory/'narration-clean.wav';out=directory/'final-mix.wav'
    events=cues(duration,scenes or [],settings.fps,settings.sfx,settings.outro)
    (directory/'audio-cues.json').write_text(json.dumps(events,indent=2),encoding='utf8')
    if not settings.music and not events:
        import shutil
        shutil.copy2(clean,out);return
    inputs=[binary('ffmpeg'),'-v','warning','-y','-i',str(clean)]
    graph=[];streams=['[voice]'];idx=1
    graph.append(f'[0:a]asplit={1+int(settings.music)+int(bool(events))}[voice]'+('[music_control]' if settings.music else '')+('[fx_control]' if events else ''))
    if settings.music:
        inputs+=['-f','lavfi','-i',f'aevalsrc=0.008*(sin(2*PI*110*t)+0.4*sin(2*PI*164.81*t)):s=48000:d={duration}']
        graph.append(f'[{idx}:a][music_control]sidechaincompress=threshold=0.025:ratio=8:attack=15:release=300[music]')
        streams.append('[music]');idx+=1
    if events:
        effects=directory/'effects.wav';synthesize(effects,duration,events)
        inputs+=['-i',str(effects)]
        graph.append(f'[{idx}:a][fx_control]sidechaincompress=threshold=0.025:ratio=8:attack=5:release=150[fx]')
        streams.append('[fx]')
    graph+=[''.join(streams)+f'amix=inputs={len(streams)}:duration=first:normalize=0[out]']
    raw=directory/'mix-before-normalization.wav'
    runner.run(inputs+['-filter_complex',';'.join(graph),'-map','[out]','-ar','48000','-ac','2',str(raw)])
    normalize_audio(raw,out,settings,runner,stereo=True)
    raw.unlink(missing_ok=True)
