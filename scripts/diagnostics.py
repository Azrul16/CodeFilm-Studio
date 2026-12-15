import json
from pathlib import Path
import shutil
import subprocess
import sys
import psutil
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.config import ROOT,initialize,binary,environment

def main():
    initialize();result={'python':sys.version,'virtualenv':sys.prefix!=sys.base_prefix,'ram':psutil.virtual_memory()._asdict(),'disk_free':shutil.disk_usage(ROOT).free,'runtimes':{}}
    for name in ('node','ffmpeg','ffprobe'):
        try:r=subprocess.run([binary(name),'--version' if name=='node' else '-version'],capture_output=True,text=True,timeout=15,env=environment());result['runtimes'][name]=r.stdout.splitlines()[0]
        except Exception as exc:result['runtimes'][name]=str(exc)
    result['browser']=(ROOT/'.runtime/chromium/browser.json').exists();result['ollama']=(ROOT/'.runtime/ollama/ollama.exe').exists()
    result['whisper_models']=[p.name for p in (ROOT/'models/whisper').glob('*/model.bin')]
    gpu=shutil.which('nvidia-smi')
    if gpu:result['gpu']=subprocess.run([gpu,'--query-gpu=name,memory.total,driver_version','--format=csv,noheader'],capture_output=True,text=True).stdout.strip()
    result['nvenc_test']=subprocess.run([binary('ffmpeg'),'-v','error','-f','lavfi','-i','color=s=640x360:d=0.1','-c:v','h264_nvenc','-f','null','-'],capture_output=True,text=True).returncode==0
    result['render_evidence']=[p.name for p in (ROOT/'output/smoke').glob('*.mp4')]
    print(json.dumps(result,indent=2));(ROOT/'logs/diagnostics.json').write_text(json.dumps(result,indent=2),encoding='utf8')
if __name__=='__main__':main()
