"""Install the small, pinned RNNoise denoiser into this project only."""
import sys
import json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.bootstrap import download
from backend.config import ROOT

def install():
    directory=ROOT/'models/audio'
    url='https://raw.githubusercontent.com/richardpl/arnndn-models/0fda24c46d78f0207d820bb970fbe85c1971b39c/std.rnnn'
    digest='6b8943dc4a9b6b24425873992a44f29c0577503276456af46a8854774faeb294'
    model=directory/'std.rnnn'
    download(url,model,digest)
    model.with_suffix('.rnnn.verified.json').write_text(json.dumps({'url':url,'sha256':digest,'publisher_checksum':None,'expected_checksum':digest,'checksum_provenance':'Locally measured from the pinned upstream commit; not an independently published publisher checksum.'}),encoding='utf8')
    if not (directory/'LICENSE-rnnoise.txt').exists():
        download('https://raw.githubusercontent.com/xiph/rnnoise/70f1d256acd4b34a572f999a05c87bf00b67730d/COPYING',directory/'LICENSE-rnnoise.txt')

if __name__=='__main__':install()
