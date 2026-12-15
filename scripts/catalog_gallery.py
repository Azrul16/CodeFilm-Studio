"""Browsable contact sheets for rendered components; images remain local."""
import html
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.config import ROOT

def main():
    catalog=json.loads((ROOT/'renderer/contracts/registry.json').read_text(encoding='utf8'))
    cards=[]
    for component in catalog['components']:
        kind=component['id'];name=html.escape(component['name'])
        cards.append(f'<article><h2>{name}</h2><img loading="lazy" src="youtube-{kind}.png" alt="{name} landscape"><details><summary>Portrait</summary><img loading="lazy" src="facebook-{kind}.png" alt="{name} portrait"></details></article>')
    text='<!doctype html><meta charset="utf-8"><title>TechMotion graphic catalog</title><style>body{font:15px system-ui;background:#080d16;color:#f1f5f9;margin:30px}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:20px}article{background:#142033;border-radius:12px;padding:12px}img{width:100%;height:auto}h2{font-size:17px}summary{cursor:pointer;padding:10px}</style><h1>TechMotion: 100 rendered graphics</h1><p>Local component fixtures; illustrative inputs, not measured performance.</p><main>'+''.join(cards)+'</main>'
    (ROOT/'output/components/index.html').write_text(text,encoding='utf8')
    print('output/components/index.html')

if __name__=='__main__':main()
