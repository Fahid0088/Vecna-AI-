"""Load AudioSet display names for PANNs outputs."""

from __future__ import annotations

import csv
import os
import urllib.request

LABELS_URL = (
    "https://raw.githubusercontent.com/qiuqiangkong/audioset_tagging_cnn/"
    "master/metadata/class_labels_indices.csv"
)


def ensure_audioset_labels(cache_dir: str) -> list[str]:
    os.makedirs(cache_dir, exist_ok=True)
    path = os.path.join(cache_dir, "class_labels_indices.csv")
    if not os.path.isfile(path):
        try:
            urllib.request.urlretrieve(LABELS_URL, path)
        except Exception:
            return [f"class_{i}" for i in range(527)]
    names: list[str] = []
    try:
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            names = [""] * len(rows)
            for row in rows:
                idx = int(row["index"])
                while len(names) <= idx:
                    names.append("")
                names[idx] = row["display_name"].strip('"')
        while len(names) < 527:
            names.append(f"class_{len(names)}")
        return names[:527]
    except Exception:
        return [f"class_{i}" for i in range(527)]
