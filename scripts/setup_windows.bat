@echo off
setlocal
echo Setting up Vecna AI with RTX 4050 CUDA support...

set ROOT=%~dp0..
cd /d "%ROOT%"

cd backend
python -m venv vecna_env
call vecna_env\Scripts\activate.bat

echo Installing PyTorch with CUDA 12.1...
pip install torch torchaudio torchvision --index-url https://download.pytorch.org/whl/cu121

echo Installing dependencies...
pip install -r requirements.txt
pip install "spacy[cuda12x]==3.7.4"
python -m spacy download en_core_web_trf

echo Downloading models...
python "%ROOT%\scripts\download_models.py"

echo Checking GPU...
python "%ROOT%\scripts\check_gpu.py"

cd ..\frontend
call npm install

echo.
echo Setup complete! RTX 4050 CUDA ready.
echo NOTE: If CUDA is not detected, add CUDA toolkit bin to PATH or reinstall NVIDIA drivers.
echo Backend: cd backend ^&^& vecna_env\Scripts\activate ^&^& uvicorn main:app --reload --port 8000
echo Frontend: cd frontend ^&^& npm run dev
