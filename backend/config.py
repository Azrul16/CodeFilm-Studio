"""Project-local paths and environment inherited by all owned workers."""
from pathlib import Path
import os
import shutil

ROOT = Path(__file__).resolve().parents[1]
STATE = Path(os.getenv('TECHMOTION_STATE', str(ROOT))).resolve()
PROJECTS = STATE / 'temp' / 'productions'
EXPORTS = STATE / 'exports'
DATA = STATE / 'data'

def environment() -> dict[str, str]:
    env = os.environ.copy()
    paths = {'PIP_CACHE_DIR':'.cache/pip','UV_CACHE_DIR':'.cache/uv','UV_PYTHON_INSTALL_DIR':'.runtime/python',
             'NPM_CONFIG_CACHE':'.cache/npm','HF_HOME':'.cache/huggingface','HF_HUB_CACHE':'.cache/huggingface/hub',
             'OLLAMA_MODELS':'models/ollama','PLAYWRIGHT_BROWSERS_PATH':'.runtime/chromium',
             'TEMP':'temp','TMP':'temp','XDG_CACHE_HOME':'.cache','PUPPETEER_CACHE_DIR':'.cache/puppeteer',
             'HYPERFRAMES_CACHE_DIR':'.cache/hyperframes'}
    for key, relative in paths.items():
        target = ROOT / relative
        target.mkdir(parents=True, exist_ok=True)
        env[key] = str(target)
    env.update(PIP_REQUIRE_VIRTUALENV='true', OLLAMA_HOST=os.getenv('TECHMOTION_OLLAMA','127.0.0.1:11435'),
               OLLAMA_NUM_PARALLEL='1', OLLAMA_MAX_LOADED_MODELS='1', HF_HUB_DISABLE_TELEMETRY='1',
               DO_NOT_TRACK='1', TOKENIZERS_PARALLELISM='false')
    env['PYTHONUTF8']='1'
    env.update(PUPPETEER_SKIP_DOWNLOAD='1',HYPERFRAMES_SKIP_SKILLS='1',HYPERFRAMES_NO_TELEMETRY='1')
    return env

def initialize() -> None:
    os.environ.update(environment())
    for path in (PROJECTS, DATA, ROOT/'logs', ROOT/'output'):
        path.mkdir(parents=True, exist_ok=True)

def binary(name: str) -> str:
    folder = 'node' if name == 'node' else 'ffmpeg'
    local = ROOT / '.runtime' / folder / (name + ('.exe' if os.name == 'nt' else ''))
    if local.exists():
        return str(local)
    found = shutil.which(name)
    if found:
        return found
    raise RuntimeError(f'Missing {name}; run setup.bat')

def ollama_environment() -> dict[str,str]:
    env=environment()
    profile=ROOT/'.runtime/ollama/profile'
    profile.mkdir(parents=True,exist_ok=True)
    # Go's Windows UserHomeDir uses USERPROFILE for identity keys. This override
    # belongs only to the standalone child, never the user's account settings.
    env['USERPROFILE']=str(profile)
    for key,relative in (('LOCALAPPDATA','.cache/ollama/local'),('APPDATA','.cache/ollama/roaming')):
        path=ROOT/relative;path.mkdir(parents=True,exist_ok=True);env[key]=str(path)
    env['OLLAMA_ORIGINS']='http://127.0.0.1:8000'
    return env

OLLAMA_URL = 'http://' + os.getenv('TECHMOTION_OLLAMA', '127.0.0.1:11435')
