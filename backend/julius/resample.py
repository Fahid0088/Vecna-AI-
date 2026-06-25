from __future__ import annotations

from typing import Optional

import torch
import torchaudio

from .utils import simple_repr


class ResampleFrac(torch.nn.Module):
    def __init__(self, old_sr: int, new_sr: int, zeros: int = 24, rolloff: float = 0.945):
        super().__init__()
        self.old_sr = int(old_sr)
        self.new_sr = int(new_sr)
        self.zeros = zeros
        self.rolloff = rolloff

    def forward(self, x: torch.Tensor, output_length: Optional[int] = None, full: bool = False):
        if self.old_sr == self.new_sr:
            y = x
        else:
            orig_shape = x.shape[:-1]
            flat = x.reshape(-1, x.shape[-1])
            y = torchaudio.functional.resample(flat, self.old_sr, self.new_sr)
            y = y.reshape(*orig_shape, y.shape[-1])
        if output_length is not None:
            y = y[..., : int(output_length)]
        elif not full:
            y = y[..., : int(round(x.shape[-1] * self.new_sr / self.old_sr))]
        return y

    def __repr__(self):
        return simple_repr(self)


def resample_frac(x: torch.Tensor, old_sr: int, new_sr: int, zeros: int = 24, rolloff: float = 0.945, output_length: Optional[int] = None, full: bool = False):
    return ResampleFrac(old_sr, new_sr, zeros=zeros, rolloff=rolloff)(x, output_length=output_length, full=full)
