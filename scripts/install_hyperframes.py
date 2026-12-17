"""Install the optional HTML renderer without changing any global environment."""
import os
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.config import ROOT,environment
from scripts.bootstrap import node


def main():
    node()  # Verified official Node 22.24.0 archive and checksum.
    env=environment();env.update(HYPERFRAMES_NO_TELEMETRY='1',HYPERFRAMES_SKIP_SKILLS='1',PUPPETEER_SKIP_DOWNLOAD='1')
    env['PATH']=str(ROOT/'.runtime/node')+os.pathsep+env.get('PATH','')
    subprocess.run([str(ROOT/'.runtime/node/node.exe'),str(ROOT/'.runtime/node/node_modules/npm/bin/npm-cli.js'),
                    'ci','--no-audit','--no-fund'],cwd=ROOT/'renderer',env=env,check=True)
    print('Installed pinned HyperFrames and GSAP in renderer/node_modules; existing local Chromium is reused.')


if __name__=='__main__':main()
