"""Explicit, allowlisted model downloads; progress originates from local runtimes."""
import argparse
import json
from .config import ROOT,OLLAMA_URL,initialize

ALLOWED=('qwen3:4b','qwen3:1.7b','base','small','bengali-ctc')
def download(model:str):
    if model not in ALLOWED:raise ValueError('Unsupported model')
    initialize()
    if model=='bengali-ctc':
        from huggingface_hub import snapshot_download
        snapshot_download('Gowtham-Docglasses-AI/indic-conformer-600m-sherpa-onnx-int8',revision='9fa6d9a76a863c4449935086f56155d3bc3994c1',local_dir=ROOT/'models/bengali-indicconformer',allow_patterns=['indicconformer-bn.int8.onnx','indicconformer-tokens.txt','README.md'],max_workers=1)
        print(json.dumps({'stage':'model_download','percent':100}),flush=True)
    elif model in ('base','small'):
        from huggingface_hub import snapshot_download
        revisions={'base':'ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66','small':'536b0662742c02347bc0e980a01041f333bce120'}
        snapshot_download(f'Systran/faster-whisper-{model}',revision=revisions[model],local_dir=ROOT/'models/whisper'/model,allow_patterns=['config.json','tokenizer.json','model.bin','vocabulary.txt'],max_workers=2)
        print(json.dumps({'stage':'model_download','percent':100}),flush=True)
    else:
        import httpx
        with httpx.stream('POST',OLLAMA_URL+'/api/pull',json={'model':model,'stream':True},timeout=120,trust_env=False) as response:
            response.raise_for_status()
            for line in response.iter_lines():
                if not line:continue
                value=json.loads(line)
                if value.get('error'):raise RuntimeError(value['error'])
                print(json.dumps({'stage':'model_download','percent':value.get('completed',0)/max(1,value.get('total',1))*100,'message':value.get('status','')}),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('model',choices=ALLOWED);download(parser.parse_args().model)
