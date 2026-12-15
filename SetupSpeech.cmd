@echo off
cd /d "%~dp0"
if not exist "tools\runtime\Scripts\python.exe" (
  py -3.11 -m venv tools\runtime
  if errorlevel 1 python -m venv tools\runtime
)
if not exist "tools\runtime\Scripts\python.exe" (
  echo Install Python 3.11 or newer and run SetupSpeech.cmd again.
  exit /b 1
)
"tools\runtime\Scripts\python.exe" -m pip install -r tools\speech-requirements.txt
if errorlevel 1 exit /b 1
"tools\runtime\Scripts\python.exe" -c "from huggingface_hub.cli.hf import main; main()" download Docglasses-AI/indic-conformer-600m-sherpa-onnx-int8 indicconformer-bn.int8.onnx --local-dir models\bengali-indicconformer
if errorlevel 1 exit /b 1
"tools\runtime\Scripts\python.exe" -c "from huggingface_hub.cli.hf import main; main()" download Docglasses-AI/indic-conformer-600m-sherpa-onnx-int8 indicconformer-tokens.txt --local-dir models\bengali-indicconformer
if errorlevel 1 exit /b 1
"tools\runtime\Scripts\python.exe" -c "from huggingface_hub.cli.hf import main; main()" download parismitaglobalsolutions/indicconformer-sherpa-onnx en/model.int8.onnx --local-dir models\conformer-english
if errorlevel 1 exit /b 1
"tools\runtime\Scripts\python.exe" -c "from huggingface_hub.cli.hf import main; main()" download parismitaglobalsolutions/indicconformer-sherpa-onnx en/tokens.txt --local-dir models\conformer-english
if errorlevel 1 exit /b 1
echo Local speech runtime and model are ready. Audio is not uploaded for transcription.
