# Vecna AI

Multimodal business conversation analysis platform: transcription, diarization, emotion, intent, entities, topics, acoustic analysis, and CPU-based LLM summaries. Optimized for **NVIDIA RTX 4050 (6GB VRAM)** with sequential GPU model loading.

## Architecture

- **Frontend**: Next.js 14 (App Router), TypeScript, Tailwind CSS, shadcn/ui, Recharts  
- **Backend**: FastAPI, SQLite jobs, threaded pipeline runner  
- **GPU**: CUDA 12.1+ PyTorch; models load one at a time with VRAM cleanup between stages  

## Prerequisites

- **Windows / Linux** with NVIDIA GPU (optional; CPU fallback supported)  
- **CUDA 12.1+** and matching NVIDIA drivers  
- **Python 3.10+**  
- **Node.js 18+**  
- **Hugging Face account** (free) for pyannote weights  

## Hugging Face setup (pyannote)

1. Create a **read** token at [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens).  
2. Accept the user agreement for [pyannote/speaker-diarization-3.1](https://huggingface.co/pyannote/speaker-diarization-3.1).  
3. Accept the user agreement for [pyannote/segmentation-3.0](https://huggingface.co/pyannote/segmentation-3.0).  
4. Copy `backend/.env.example` to `backend/.env` and set `HF_TOKEN=hf_...`.  

## Installation

### Linux / macOS

From the **repository root** (`vecna-ai/`):

```bash
chmod +x scripts/setup.sh
./scripts/setup.sh
```

### Windows

Run from **repository root**:

```cmd
scripts\setup_windows.bat
```

The scripts create `backend/vecna_env`, install PyTorch **CUDA 12.1** wheels, install Python dependencies, download spaCy `en_core_web_trf`, run `scripts/download_models.py`, and `npm install` in `frontend/`.

**Manual PyTorch (CUDA 12.1)** if needed:

```bash
pip install torch==2.3.0+cu121 torchaudio==2.3.0+cu121 --index-url https://download.pytorch.org/whl/cu121
```

### Windows CUDA PATH note

If `torch.cuda.is_available()` is false despite a GPU, ensure the NVIDIA CUDA toolkit bin directory is on your system PATH, or reinstall drivers from [NVIDIA](https://www.nvidia.com/Download/index.aspx).

## Model downloads

- **Llama 3.1 8B Q4_K_M** and **PANNs CNN14** weights are fetched by `scripts/download_models.py` (also invoked from setup).  
- Other models download automatically on first pipeline run (Whisper, pyannote, transformers, SpeechBrain, sentence-transformers).

## Running locally

**Terminal 1 — backend** (from `backend/` with `vecna_env` activated):

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 2 — frontend** (from `frontend/`):

```bash
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

Set `NEXT_PUBLIC_BACKEND_URL=http://localhost:8000` in `frontend/.env.local` (see `frontend/.env.example`).

## API

| Method | Path | Description |
|--------|------|-------------|
| POST | `/upload` | Multipart audio upload; returns `job_id` |
| GET | `/job/{job_id}` | Job status, `stage`, and full result when `done` |
| GET | `/gpu-status` | CUDA / VRAM snapshot |
| WS | `/ws/stream` | Optional streaming endpoint (client may connect directly) |

Next.js proxies uploads and job polling via `app/api/*` routes.

## Production / publish checklist

Before publishing, verify the following:

1. Set `backend/.env` with `HF_TOKEN` for pyannote and correct model cache paths.
2. Install GPU-enabled PyTorch in `backend/vecna_env` and confirm `python scripts/check_gpu.py` reports CUDA.
3. Set `frontend/.env.local` to the published backend URL.
4. Run `python scripts/download_models.py` so Llama and PANNs are available locally if you want the full feature set.
5. Run the pipeline smoke test on a real short meeting clip:

```bash
python scripts/test_pipeline.py --audio path/to/sample.wav
```

6. Build the frontend and start the backend in production mode:

```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000
cd ../frontend
npm run build
npm run start
```

## Deployment notes

- The app is designed to run with local uploads and local SQLite, so publishing does not require any paid backend service.
- Live microphone mode connects directly to the FastAPI websocket at `/ws/stream`.
- If CUDA is unavailable, the app still runs on CPU, but inference will be much slower.
- If you do not ship the optional Llama GGUF file, summary generation falls back to heuristic output.

## VRAM strategy

Models run **sequentially** (Whisper → pyannote → emotion → BART → spaCy → KeyBERT/BERTopic → SpeechBrain → PANNs → CPU Llama). Peak VRAM stays within ~6GB on RTX 4050. Llama 3.1 8B runs on **CPU only** (`n_gpu_layers=0`).

## Testing

```bash
backend\vecna_env\Scripts\activate   # Windows
# source backend/vecna_env/bin/activate  # Linux/Mac
python scripts/test_pipeline.py --audio path/to/sample.wav
```

## Deployment notes

- **Vercel**: host the frontend; point `NEXT_PUBLIC_BACKEND_URL` to your backend.  
- **Backend**: run locally with CUDA, or on CPU-only hosts (Railway free tier) — slower but functional.  

## License

Stack components use their respective licenses (MIT, Apache 2.0, Hugging Face model licenses, pyannote terms, Llama license for GGUF weights). Ensure compliance for your use case.
