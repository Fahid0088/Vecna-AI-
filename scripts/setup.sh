#!/bin/bash
set -e
echo "Setting up Vecna AI with RTX 4050 CUDA support..."

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

cd backend
python -m venv vecna_env
source vecna_env/bin/activate

echo "Installing PyTorch with CUDA 12.1..."
pip install torch==2.3.0+cu121 torchaudio==2.3.0+cu121 \
    --index-url https://download.pytorch.org/whl/cu121

echo "Installing all dependencies..."
pip install -r requirements.txt

echo "Installing spaCy with CUDA support..."
pip install "spacy[cuda12x]==3.7.4"
python -m spacy download en_core_web_trf

echo "Downloading models (Llama GGUF, PANNs)..."
python "$ROOT/scripts/download_models.py"

echo "Verifying CUDA setup..."
python "$ROOT/scripts/check_gpu.py"

cd "$ROOT/frontend"
npm install

echo ""
echo "Vecna AI setup complete!"
echo "Your RTX 4050 is ready for inference."
echo ""
echo "Start backend: cd backend && source vecna_env/bin/activate && uvicorn main:app --reload --port 8000"
echo "Start frontend: cd frontend && npm run dev"
