"""Download optional model artifacts into backend/models_cache."""

from __future__ import annotations

import argparse
import os
import sys
import urllib.request


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-llama", action="store_true", help="Do not download the Llama GGUF model")
    parser.add_argument("--skip-panns", action="store_true", help="Do not download the PANNs CNN14 weights")
    args = parser.parse_args()

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cache = os.path.join(root, "backend", "models_cache")
    os.makedirs(cache, exist_ok=True)

    if not args.skip_llama:
        try:
            from huggingface_hub import hf_hub_download

            print("Downloading Llama 3.1 8B Instruct Q4_K_M GGUF (~4.7GB)...")
            hf_hub_download(
                repo_id="bartowski/Meta-Llama-3.1-8B-Instruct-GGUF",
                filename="Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf",
                local_dir=cache,
            )
            print("Llama GGUF saved.")
        except Exception as e:
            print(f"Warning: Llama download failed: {e}")

    if not args.skip_panns:
        panns_path = os.path.join(cache, "panns_cnn14.pth")
        if not os.path.isfile(panns_path):
            url = "https://zenodo.org/record/3987831/files/Cnn14_mAP%3D0.431.pth"
            print("Downloading PANNs CNN14 weights...")
            try:
                urllib.request.urlretrieve(url, panns_path)
                print("PANNs weights saved.")
            except Exception as e:
                print(f"Warning: PANNs download failed: {e}")
        else:
            print("PANNs weights already present.")

    print("download_models.py finished.")


if __name__ == "__main__":
    main()
    sys.exit(0)
