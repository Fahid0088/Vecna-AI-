from __future__ import annotations

import threading
import time
from collections import OrderedDict
from contextlib import contextmanager
from typing import Any, Callable, Iterator

from core.gpu_manager import clear_gpu_memory, log_vram


MODEL_REGISTRY: dict[str, dict[str, Any]] = {
    "whisper": {"vram": 2.0, "device": "cuda"},
    "pyannote": {"vram": 0.8, "device": "cuda"},
    "speechbrain": {"vram": 0.9, "device": "cuda"},
    "bart_intent": {"vram": 1.5, "device": "cuda"},
    "emotion_text": {"vram": 0.3, "device": "cuda"},
    "spacy": {"vram": 0.4, "device": "cuda"},
    "panns": {"vram": 0.3, "device": "cuda"},
    "keybert_topic": {"vram": 0.35, "device": "cuda"},
    "silero_vad": {"vram": 0.1, "device": "cuda"},
    "llama": {"vram": 0.0, "device": "cpu"},
}

VRAM_THRESHOLD_GB = 5.5


class ModelManager:
    """Loads models on demand and offloads LRU CUDA models when nearing VRAM threshold."""

    def __init__(self):
        self._lock = threading.RLock()
        self._loaded: OrderedDict[str, Any] = OrderedDict()
        self._factories: dict[str, Callable[[], Any]] = {}
        self._destroyers: dict[str, Callable[[Any], None]] = {}

    def register(self, name: str, factory: Callable[[], Any], destroyer: Callable[[Any], None] | None = None):
        if name not in MODEL_REGISTRY:
            MODEL_REGISTRY[name] = {"vram": 0.1, "device": "cuda"}
        self._factories[name] = factory
        self._destroyers[name] = destroyer or self._default_destroy

    def _default_destroy(self, model: Any) -> None:
        del model

    def _estimated_vram_after_load(self, name: str) -> float:
        total = 0.0
        for key, obj in self._loaded.items():
            if key == name:
                continue
            meta = MODEL_REGISTRY.get(key, {"vram": 0.1, "device": "cuda"})
            if meta.get("device") == "cuda":
                total += float(meta.get("vram", 0.1))
        meta_new = MODEL_REGISTRY.get(name, {"vram": 0.1})
        total += float(meta_new.get("vram", 0.1))
        return total

    def _offload_lru_cuda(self, exclude: str | None = None):
        while self._estimated_vram_after_load(exclude or "") > VRAM_THRESHOLD_GB and self._loaded:
            evict_key = None
            for k in list(self._loaded.keys()):
                meta = MODEL_REGISTRY.get(k, {})
                if meta.get("device") == "cuda" and k != exclude:
                    evict_key = k
                    break
            if evict_key is None:
                break
            log_vram(f"before offload {evict_key}")
            obj = self._loaded.pop(evict_key)
            try:
                self._destroyers.get(evict_key, self._default_destroy)(obj)
            except Exception as e:
                print(f"[ModelManager] destroy error {evict_key}: {e}")
            clear_gpu_memory()
            log_vram(f"after offload {evict_key}")

    def load(self, name: str) -> Any:
        with self._lock:
            if name in self._loaded:
                self._loaded.move_to_end(name)
                return self._loaded[name]
            self._offload_lru_cuda(exclude=name)
            log_vram(f"before load {name}")
            factory = self._factories.get(name)
            if factory is None:
                raise KeyError(f"No factory registered for model '{name}'")
            model = factory()
            self._loaded[name] = model
            log_vram(f"after load {name}")
            return model

    def offload(self, name: str) -> None:
        with self._lock:
            if name not in self._loaded:
                return
            obj = self._loaded.pop(name)
            log_vram(f"before offload explicit {name}")
            try:
                self._destroyers.get(name, self._default_destroy)(obj)
            except Exception as e:
                print(f"[ModelManager] offload error {name}: {e}")
            clear_gpu_memory()
            log_vram(f"after offload explicit {name}")

    def touch(self, name: str) -> None:
        with self._lock:
            if name in self._loaded:
                self._loaded.move_to_end(name)

    @contextmanager
    def use(self, name: str) -> Iterator[Any]:
        model = self.load(name)
        try:
            yield model
        finally:
            self.touch(name)

    def unload_all_cuda(self) -> None:
        with self._lock:
            keys = [k for k in self._loaded if MODEL_REGISTRY.get(k, {}).get("device") == "cuda"]
            for k in keys:
                obj = self._loaded.pop(k)
                try:
                    self._destroyers.get(k, self._default_destroy)(obj)
                except Exception as e:
                    print(f"[ModelManager] unload_all error {k}: {e}")
            clear_gpu_memory()


model_manager = ModelManager()
