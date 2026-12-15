$ErrorActionPreference='Stop'
. "$PSScriptRoot/environment.ps1"
$savedProfile=$env:USERPROFILE
$env:USERPROFILE=Join-Path $ProjectRoot '.runtime/ollama/profile'
New-Item -ItemType Directory -Force $env:USERPROFILE | Out-Null
& .venv/Scripts/hf.exe download Systran/faster-whisper-base config.json tokenizer.json model.bin vocabulary.txt --revision ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66 --local-dir models/whisper/base --max-workers 2
if($LASTEXITCODE -ne 0){throw 'Whisper download failed'}
& .venv/Scripts/hf.exe download Systran/faster-whisper-small config.json tokenizer.json model.bin vocabulary.txt --revision 536b0662742c02347bc0e980a01041f333bce120 --local-dir models/whisper/small --max-workers 2
if($LASTEXITCODE -ne 0){throw 'Multilingual small-model download failed'}
& .venv/Scripts/hf.exe download Gowtham-Docglasses-AI/indic-conformer-600m-sherpa-onnx-int8 indicconformer-bn.int8.onnx indicconformer-tokens.txt README.md --revision 9fa6d9a76a863c4449935086f56155d3bc3994c1 --local-dir models/bengali-indicconformer --max-workers 1
if($LASTEXITCODE -ne 0){throw 'Bengali speech-model download failed'}
$server=$null
try{
 try{Invoke-RestMethod 'http://127.0.0.1:11435/api/version' -TimeoutSec 2 | Out-Null}catch{
  $server=Start-Process -FilePath "$ProjectRoot/.runtime/ollama/ollama.exe" -ArgumentList 'serve' -WindowStyle Hidden -PassThru -RedirectStandardOutput "$ProjectRoot/logs/ollama-setup.log" -RedirectStandardError "$ProjectRoot/logs/ollama-setup-error.log"
  Start-Sleep -Seconds 3
 }
 foreach($model in @('qwen3:1.7b','qwen3:4b')){& .runtime/ollama/ollama.exe pull $model;if($LASTEXITCODE -ne 0){throw "Model pull failed: $model"}}
}finally{if($server -and !$server.HasExited){Stop-Process -Id $server.Id};$env:USERPROFILE=$savedProfile}
