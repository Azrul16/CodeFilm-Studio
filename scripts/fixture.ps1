$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$destination=Join-Path $root 'tests/fixtures/techmotion'
New-Item -ItemType Directory -Force $destination | Out-Null
Add-Type -AssemblyName System.Speech
$speech=New-Object System.Speech.Synthesis.SpeechSynthesizer
$speech.Rate=0
$speech.SetOutputToWaveFile((Join-Path $destination 'voice.wav'))
$text='A browser asks DNS for an address. The server returns a response.'
$speech.Speak($text)
$speech.Dispose()
[System.IO.File]::WriteAllText((Join-Path $destination 'script.txt'),$text,[System.Text.UTF8Encoding]::new($false))
Write-Output 'Original test narration synthesized locally with Windows Speech. Not a Bengali recognition test.'
