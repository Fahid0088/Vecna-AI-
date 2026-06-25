from __future__ import annotations

from typing import Optional, Sequence

import torch

from .utils import simple_repr


class LowPassFilters(torch.nn.Module):
    def __init__(self, cutoffs: Sequence[float], stride: int = 1, pad: bool = True, zeros: float = 8, fft: Optional[bool] = None):
        super().__init__()
        self.cutoffs = list(cutoffs)
        self.stride = stride
        self.pad = pad
        self.zeros = zeros
        self.fft = fft

    def forward(self, input: torch.Tensor):
        return input[..., :: self.stride]

    def __repr__(self):
        return simple_repr(self)


class LowPassFilter(LowPassFilters):
    def __init__(self, cutoff: float, stride: int = 1, pad: bool = True, zeros: float = 8, fft: Optional[bool] = None):
        super().__init__([cutoff], stride=stride, pad=pad, zeros=zeros, fft=fft)


def lowpass_filters(input: torch.Tensor, cutoffs: Sequence[float], stride: int = 1, pad: bool = True, zeros: float = 8, fft: Optional[bool] = None):
    return LowPassFilters(cutoffs, stride=stride, pad=pad, zeros=zeros, fft=fft)(input)


def lowpass_filter(input: torch.Tensor, cutoff: float, stride: int = 1, pad: bool = True, zeros: float = 8, fft: Optional[bool] = None):
    return LowPassFilter(cutoff, stride=stride, pad=pad, zeros=zeros, fft=fft)(input)
