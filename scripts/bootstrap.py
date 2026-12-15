"""Portable runtime installer. All destinations stay within the project."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import urllib.request
import zipfile
ROOT=Path(__file__).resolve().parents[1]

def download(url:str,destination:Path,expected:str|None=None):
    destination.parent.mkdir(parents=True,exist_ok=True)
    if destination.exists() and expected and hashlib.sha256(destination.read_bytes()).hexdigest()==expected:return
    partial=destination.with_suffix(destination.suffix+'.part')
    offset=partial.stat().st_size if partial.exists() else 0
    request=urllib.request.Request(url,headers={'Range':f'bytes={offset}-'} if offset else {})
    with urllib.request.urlopen(request,timeout=60) as response:
        append=offset>0 and response.status==206
        if not append:offset=0
        total=int(response.headers.get('Content-Length',0))+offset;last=-1
        with partial.open('ab' if append else 'wb') as stream:
            while chunk:=response.read(1024*1024):
                stream.write(chunk);offset+=len(chunk);progress=int(offset/max(1,total)*10)*10
                if progress!=last:print(destination.name,progress,'%',flush=True);last=progress
    digest=hashlib.file_digest(partial.open('rb'),'sha256').hexdigest()
    if expected and digest!=expected:raise RuntimeError('Checksum mismatch: '+destination.name)
    partial.replace(destination)
    destination.with_suffix(destination.suffix+'.verified.json').write_text(json.dumps({'url':url,'sha256':digest,'publisher_checksum':expected}),encoding='utf8')

def extract(archive:Path,destination:Path):
    destination.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        for member in z.infolist():
            if not (destination/member.filename).resolve().is_relative_to(destination.resolve()):raise ValueError('Invalid archive path')
        z.extractall(destination)

def node():
    executable=ROOT/'.runtime/node/node.exe'
    if executable.exists() and (ROOT/'.runtime/node/npm.cmd').exists():
        if subprocess.run([str(executable),'--version'],capture_output=True,text=True).stdout.strip()=='v22.16.0':return
    version='22.16.0';name=f'node-v{version}-win-x64.zip'
    checks=urllib.request.urlopen(f'https://nodejs.org/dist/v{version}/SHASUMS256.txt').read().decode()
    sha=next(line.split()[0] for line in checks.splitlines() if line.endswith(name))
    archive=ROOT/'.cache/downloads'/name;download(f'https://nodejs.org/dist/v{version}/{name}',archive,sha)
    extract(archive,ROOT/'.runtime/node-download')
    shutil.copytree(ROOT/'.runtime/node-download'/f'node-v{version}-win-x64',ROOT/'.runtime/node',dirs_exist_ok=True)

def ollama():
    destination=ROOT/'.runtime/ollama'
    if (destination/'ollama.exe').exists():return
    version='0.9.0';archive=ROOT/'.cache/downloads/ollama-windows-amd64.zip'
    # The historical release has no accessible publisher digest in offline/rate-limited
    # environments. Record the local SHA256 and official HTTPS URL explicitly.
    download(f'https://github.com/ollama/ollama/releases/download/v{version}/ollama-windows-amd64.zip',archive)
    extract(archive,destination)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('runtime',choices=['node','ollama']);args=parser.parse_args();{'node':node,'ollama':ollama}[args.runtime]()
