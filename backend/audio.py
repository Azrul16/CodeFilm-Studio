"""Conservative FFmpeg narration processing with no trimming or time stretch."""
from pathlib import Path
import json
import re
from fractions import Fraction
import math
from .config import ROOT,binary
from .process import Runner
from .schemas import Settings
from .sound import cues,synthesize
from .music import compose as compose_music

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
    output=runner.run([binary('ffmpeg'),'-hide_banner','-i',str(source),'-map','0:a:0','-af',prefix+target+':print_format=json','-f','null','-'],cwd=ROOT)
    match=re.search(r'\{\s*"input_i".*?\}',output,re.S)
    if not match:raise RuntimeError('FFmpeg did not report loudness measurements')
    stats=json.loads(match.group())
    if all(math.isfinite(float(stats[k])) for k in ('input_i','input_tp','input_lra','input_thresh','target_offset')):
        measured=f':measured_I={stats["input_i"]}:measured_TP={stats["input_tp"]}:measured_LRA={stats["input_lra"]}:measured_thresh={stats["input_thresh"]}:offset={stats["target_offset"]}:linear=true'
        normalizer=target+measured
    else:normalizer='anull'  # Silence has no finite integrated loudness.
    limit=10**(peak/20)
    runner.run([binary('ffmpeg'),'-v','warning','-y','-i',str(source),'-map','0:a:0','-af',prefix+normalizer+f',alimiter=limit={limit}:level=false:latency=true','-ar','48000','-ac','2' if stereo else '1','-c:a','pcm_s16le',str(out)],cwd=ROOT)
    return stats

def prepare(original:Path,directory:Path,settings:Settings,runner:Runner) -> dict:
    directory.mkdir(parents=True,exist_ok=True)
    info=probe(original,runner)
    if not any(s['codec_type']=='audio' for s in info['streams']):raise ValueError('Uploaded media has no audio stream')
    estimated_duration=info['format'].get('duration')
    filters=[];warnings=[];engine='bypass'
    if settings.enhance_voice:filters+=['highpass=f=70','lowpass=f=15500']
    if settings.noise_reduction:
        if (ROOT/'models/audio/std.rnnn').is_file():
            blend={'low':.6,'medium':.8,'strong':1}[settings.noise_strength]
            filters+=['aresample=48000',f"arnndn=m='models/audio/std.rnnn':mix={blend}"];engine='rnnoise'
        else:
            reduction={'low':6,'medium':10,'strong':14}[settings.noise_strength]
            filters.append(f'afftdn=nf=-40:nr={reduction}:tn=1');engine='adaptive_fft'
            warnings.append('Neural denoiser missing; adaptive FFT cleanup used. Run setup.bat to install the pinned model.')
    if settings.deess:filters.append('deesser=i=0.15:m=0.3')
    if settings.enhance_voice:
        if settings.voice_profile=='podcast':
            filters+=['equalizer=f=240:t=q:w=1:g=-2.5','bass=g=1.2:f=120:w=0.7','equalizer=f=3200:t=q:w=1:g=1.8',
                      'dynaudnorm=f=250:g=15:m=3:p=0.85:r=0.14:n=0',
                      'acompressor=threshold=0.09:ratio=3:attack=15:release=180:makeup=1.4:knee=4:detection=rms']
        else:filters+=['equalizer=f=2400:t=q:w=1:g=1.2','acompressor=threshold=0.125:ratio=2:attack=20:release=250']
    # Spectral gate removes residual quiet noise floor without affecting narration
    # Disabled for stability on Windows; filters are applied in normalize_audio instead
    pass
    # A loudness-matched reference makes the before/after comparison meaningful.
    normalize_audio(original,directory/'narration-reference.wav',settings,runner)
    original_duration=decoded_duration(directory/'narration-reference.wav',runner)
    loudness=normalize_audio(original,directory/'narration-clean.wav',settings,runner,','.join(filters))
    duration=decoded_duration(directory/'narration-clean.wav',runner)
    if abs(duration-original_duration)>.1:raise RuntimeError('Vocal processing unexpectedly changed the recording length')
    runner.run([binary('ffmpeg'),'-v','warning','-y','-i',str(directory/'narration-clean.wav'),'-ar','16000','-ac','1',str(directory/'transcription.wav')])
    diagnostic=runner.run([binary('ffmpeg'),'-hide_banner','-i',str(original),'-af','silencedetect=n=-40dB:d=0.4,astats=metadata=0:reset=0','-f','null','-'])
    peaks=re.findall(r'Peak level dB:\s*([\-\d.]+)',diagnostic)
    return {'duration_seconds':duration,'original_decoded_seconds':original_duration,'processing_duration_delta_seconds':duration-original_duration,'source_duration_estimate':float(estimated_duration) if estimated_duration else None,'source':info,'enhancement_engine':engine,'profile':settings.voice_profile,'warnings':warnings,'loudness_measurement':loudness,'peak_db':float(peaks[-1]) if peaks else None,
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
        raw_music=directory/'music-composed.wav'
        custom=sorted((directory.parent/'input').glob('custom-music.*'))
        if custom:
            runner.run([binary('ffmpeg'),'-v','warning','-y','-stream_loop','-1','-i',str(custom[0]),'-t',f'{duration:.6f}','-ar','48000','-ac','2','-c:a','pcm_s16le',str(raw_music)])
        else:
            compose_music(raw_music,duration,settings.music_style)
        music=directory/'music-bed.wav'
        normalize_audio(raw_music,music,settings.model_copy(update={'loudness':-18,'noise_reduction':False,'enhance_voice':False}),runner,stereo=True);raw_music.unlink(missing_ok=True)
        inputs+=['-i',str(music)]
        graph.append(f'[{idx}:a]volume={settings.music_gain_db}dB,equalizer=f=2200:t=q:w=0.7:g=-3[bed]')
        graph.append('[bed][music_control]sidechaincompress=threshold=0.06:ratio=5:attack=35:release=550:link=average[music]')
        streams.append('[music]');idx+=1
    if events:
        effects=directory/'effects.wav';synthesize(effects,duration,events)
        inputs+=['-i',str(effects)]
        graph.append(f'[{idx}:a]volume={settings.sfx_gain_db}dB,lowpass=f=7500[effects]')
        graph.append('[effects][fx_control]sidechaincompress=threshold=0.09:ratio=3:attack=8:release=180[fx]')
        streams.append('[fx]')
    # Mix all streams first, then apply final processing
    graph+=[''.join(streams)+f'amix=inputs={len(streams)}:duration=first:normalize=0[mixed]']
    graph+=['[mixed]equalizer=f=500:t=q:w=1:g=-3,alimiter=limit=0.8:level=false:latency=true[out]']
    raw=directory/'mix-before-normalization.wav'
    runner.run(inputs+['-filter_complex',';'.join(graph),'-map','[out]','-ar','48000','-ac','2',str(raw)])
    normalize_audio(raw,out,settings,runner,stereo=True)
    raw.unlink(missing_ok=True)
