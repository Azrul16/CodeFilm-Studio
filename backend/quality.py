"""Technical validation and diagnostics; visual/story quality requires review."""
from pathlib import Path
import re
from .audio import probe
from .config import binary
from .process import Runner

def validate(path:Path,width:int,height:int,fps:int,duration:float,runner:Runner) -> dict:
    info=probe(path,runner);streams=info['streams'];video=next((s for s in streams if s['codec_type']=='video'),{});audio=next((s for s in streams if s['codec_type']=='audio'),{})
    numerator,denominator=map(int,video.get('r_frame_rate','0/1').split('/'))
    checks={'file_exists':path.is_file(),'dimensions':(video.get('width'),video.get('height'))==(width,height),
            'fps':abs(numerator/max(1,denominator)-fps)<.01,'video_codec':video.get('codec_name')=='h264',
            'pixel_format':video.get('pix_fmt')=='yuv420p','audio':audio.get('codec_name')=='aac',
            'sample_rate':audio.get('sample_rate')=='48000','duration':abs(float(info['format']['duration'])-duration)<max(.15,2/fps),
            'av_duration':abs(float(video.get('duration',0))-float(audio.get('duration',0)))<.15}
    diagnostics=runner.run([binary('ffmpeg'),'-hide_banner','-v','info','-i',str(path),'-vf','blackdetect=d=0.4:pix_th=0.05:pic_th=0.99,freezedetect=n=-55dB:d=2','-af','astats=metadata=0:reset=0,ebur128=peak=true','-f','null','-'],timeout=7200)
    checks['full_decode']=True
    checks['timestamps']=not bool(re.search(r'non.monoton|invalid.*timestamp|corrupt',diagnostics,re.I))
    peaks=re.findall(r'Peak level dB:\s*([\-\d.]+)',diagnostics)
    checks['no_hard_clipping']=not peaks or float(peaks[-1])<-.01
    black=[float(n) for n in re.findall(r'black_duration:([\d.]+)',diagnostics)]
    checks['no_unexpected_black']=not black
    freezes=[float(n) for n in re.findall(r'freeze_duration: ([\d.]+)',diagnostics)]
    loudness=re.findall(r'I:\s*([\-\d.]+) LUFS',diagnostics);true_peaks=re.findall(r'Peak:\s*([\-\d.]+) dBFS',diagnostics)
    return {'file':path.name,'passed':all(checks.values()),'checks':checks,'probe':info,'black_durations':black,'freeze_durations':freezes,
            'timing':{'expected_seconds':duration,'file_seconds':float(info['format']['duration']),
                      'video_seconds':float(video.get('duration',0)),'audio_seconds':float(audio.get('duration',0))},
            'integrated_lufs':float(loudness[-1]) if loudness else None,'true_peak_dbtp':float(true_peaks[-1]) if true_peaks else None,
            'warnings':['Frozen spans need manual review: a diagram may intentionally hold.'] if freezes else [],
            'limits':['Technical duration checks do not prove phoneme-level synchronization or narrative quality.']}
