from __future__ import annotations

import math

import torch


def sinc(x: torch.Tensor) -> torch.Tensor:
    return torch.where(x == 0, torch.ones_like(x), torch.sin(x) / x)


def pure_tone(freq: float, sr: int = 128, dur: int = 4) -> torch.Tensor:
    time = torch.arange(sr * dur, dtype=torch.float32) / float(sr)
    return torch.cos(2 * math.pi * freq * time)


def volume(x: torch.Tensor) -> torch.Tensor:
    return x.abs().mean()
