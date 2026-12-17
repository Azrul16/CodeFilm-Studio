$script:ProjectRoot=Split-Path $PSScriptRoot -Parent
$localPaths=@{
 PIP_CACHE_DIR='.cache/pip'; UV_CACHE_DIR='.cache/uv'; UV_PYTHON_INSTALL_DIR='.runtime/python';
 NPM_CONFIG_CACHE='.cache/npm'; HF_HOME='.cache/huggingface'; HF_HUB_CACHE='.cache/huggingface/hub';
 OLLAMA_MODELS='models/ollama'; PLAYWRIGHT_BROWSERS_PATH='.runtime/chromium'; TEMP='temp'; TMP='temp'; XDG_CACHE_HOME='.cache'; PUPPETEER_CACHE_DIR='.cache/puppeteer'; HYPERFRAMES_CACHE_DIR='.cache/hyperframes'
}
foreach($entry in $localPaths.GetEnumerator()){
 $value=Join-Path $ProjectRoot $entry.Value
 New-Item -ItemType Directory -Force -Path $value | Out-Null
 [Environment]::SetEnvironmentVariable($entry.Key,$value,'Process')
}
$env:PIP_REQUIRE_VIRTUALENV='true';$env:OLLAMA_HOST='127.0.0.1:11435';$env:OLLAMA_NUM_PARALLEL='1';$env:OLLAMA_MAX_LOADED_MODELS='1'
$env:HF_HUB_DISABLE_TELEMETRY='1';$env:DO_NOT_TRACK='1';$env:TOKENIZERS_PARALLELISM='false'
$env:PUPPETEER_SKIP_DOWNLOAD='1';$env:HYPERFRAMES_SKIP_SKILLS='1';$env:HYPERFRAMES_NO_TELEMETRY='1'
$env:PATH=(Join-Path $ProjectRoot '.runtime/node')+';'+(Join-Path $ProjectRoot '.runtime/ffmpeg')+';'+$env:PATH
Set-Location -LiteralPath $ProjectRoot
