from __future__ import annotations

import argparse
from pathlib import Path
from urllib.request import urlretrieve


DEFAULT_FILES = [
    (
        "ES2004a.Mix-Headset.wav",
        "https://groups.inf.ed.ac.uk/ami/AMICorpusMirror//amicorpus/ES2004a/audio/ES2004a.Mix-Headset.wav",
    ),
    (
        "ES2004a.rttm",
        "https://raw.githubusercontent.com/pyannote/AMI-diarization-setup/main/only_words/rttms/test/ES2004a.rttm",
    ),
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Download public business meeting audio for Vecna AI testing")
    parser.add_argument("--output-dir", default="test_assets/ami", help="Directory to store the downloaded files")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    for filename, url in DEFAULT_FILES:
        dest = output_dir / filename
        print(f"Downloading {filename}...")
        urlretrieve(url, dest)
        print(f"Saved to {dest}")

    print("Done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())