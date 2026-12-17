param([switch]$SkipModels,[switch]$SkipSmoke)
$ErrorActionPreference='Stop'
. "$PSScriptRoot/scripts/environment.ps1"
if(![Environment]::Is64BitOperatingSystem){throw 'Windows x64 is required.'}
if([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT){throw 'This installer targets native Windows.'}
if([Environment]::OSVersion.Version.Build -lt 19045){throw 'Windows 10 22H2 (build 19045) or newer is required for the standalone AI runtime.'}
if((Get-PSDrive -Name ([System.IO.Path]::GetPathRoot($ProjectRoot).Substring(0,1))).Free -lt 12GB){throw 'Setup needs at least 12 GiB free storage.'}
foreach($folder in @('.runtime/uv','.runtime/python','.runtime/node','.runtime/ffmpeg','.runtime/ollama','.runtime/chromium','logs','data','projects','output')){New-Item -ItemType Directory -Force $folder | Out-Null}
if(!(Test-Path '.runtime/python/python.exe')){
 $uvArchive=Join-Path $ProjectRoot '.cache/uv-portable.zip'
 Invoke-WebRequest -UseBasicParsing 'https://github.com/astral-sh/uv/releases/download/0.7.13/uv-x86_64-pc-windows-msvc.zip' -OutFile $uvArchive
 Expand-Archive -LiteralPath $uvArchive -DestinationPath '.runtime/uv' -Force
 & .runtime/uv/uv.exe python install 3.11.11
 if($LASTEXITCODE -ne 0){throw 'Portable Python download failed.'}
 $python=Get-ChildItem .runtime/python -Filter python.exe -Recurse | Select-Object -First 1
 & .runtime/uv/uv.exe venv --python $python.FullName .venv
}elseif(!(Test-Path '.venv/Scripts/python.exe')){& .runtime/python/python.exe -m venv .venv}
if(Test-Path requirements.lock.txt){$requirements='requirements.lock.txt'}else{$requirements='requirements.txt'}
if(Test-Path '.venv/Scripts/pip.exe'){& .venv/Scripts/python.exe -m pip install -r $requirements}else{& .runtime/uv/uv.exe pip install --python .venv/Scripts/python.exe -r $requirements}
if($LASTEXITCODE -ne 0){throw 'Python dependency installation failed.'}
& .venv/Scripts/python.exe scripts/bootstrap.py node
if($LASTEXITCODE -ne 0){throw 'Portable Node installation failed.'}
foreach($name in @('ffmpeg.exe','ffprobe.exe')){
 if(!(Test-Path ".runtime/ffmpeg/$name")){
  $existing=Get-Command $name -ErrorAction SilentlyContinue
  if($existing){Copy-Item $existing.Source ".runtime/ffmpeg/$name"}
  else{
   $zip=Join-Path $ProjectRoot '.cache/ffmpeg.zip'
   Invoke-WebRequest -UseBasicParsing 'https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip' -OutFile $zip
   $expected=((Invoke-WebRequest -UseBasicParsing 'https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip.sha256').Content -split '\s+')[0]
   if((Get-FileHash $zip -Algorithm SHA256).Hash -ne $expected){throw 'FFmpeg checksum mismatch'}
   Expand-Archive -LiteralPath $zip -DestinationPath '.runtime/ffmpeg-download' -Force
   Get-ChildItem .runtime/ffmpeg-download -Recurse -Filter $name | Select-Object -First 1 | Copy-Item -Destination ".runtime/ffmpeg/$name"
  }
 }
}
Push-Location renderer
try{& ../.runtime/node/npm.cmd ci --no-audit --no-fund;if($LASTEXITCODE -ne 0){throw 'Renderer dependency installation failed.'};New-Item -ItemType Directory -Force public/fonts | Out-Null;Copy-Item ../assets/fonts/*.ttf public/fonts/;& ../.runtime/node/node.exe scripts/browser.mjs;if($LASTEXITCODE -ne 0){throw 'Browser installation failed.'}}finally{Pop-Location}
& .venv/Scripts/python.exe scripts/bootstrap.py ollama
if($LASTEXITCODE -ne 0){throw 'Standalone Ollama installation failed.'}
if(!$SkipModels){& "$PSScriptRoot/scripts/download_models.ps1";if($LASTEXITCODE -ne 0){throw 'Model installation failed.'}}
& .venv/Scripts/python.exe scripts/audio_model.py
if($LASTEXITCODE -ne 0){throw 'Narration denoiser installation failed.'}
& .venv/Scripts/python.exe scripts/install_video_tools.py --skip-packages
if($LASTEXITCODE -ne 0){throw 'Local video editing helper installation failed.'}
& .venv/Scripts/python.exe -c 'from backend.storage import init_db; init_db()'
& .venv/Scripts/python.exe scripts/diagnostics.py
if(!$SkipSmoke){& .venv/Scripts/python.exe scripts/render_smoke.py;if($LASTEXITCODE -ne 0){throw 'Rendering smoke test failed.'}}
Write-Output 'TechMotion Studio setup completed. Start with start.bat.'
