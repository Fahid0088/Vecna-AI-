from __future__ import annotations

from typing import Optional, Sequence

import torch

from .lowpass import LowPassFilter, LowPassFilters, lowpass_filter, lowpass_filters
from .utils import simple_repr


class HighPassFilters(torch.nn.Module):
    def __init__(self, cutoffs: Sequence[float], stride: int = 1, pad: bool = True, zeros: float = 8, fft: Optional[bool] = None):
        super().__init__()
        self._lowpasses = LowPassFilters(cutoffs, stride=stride, pad=pad, zeros=zeros, fft=fft)
        self.cutoffs = list(cutoffs)
        self.stride = stride
        self.pad = pad
        self.zeros = zeros
        self.fft = fft

    def forward(self, input):
        return input[..., :: self.stride] - self._lowpasses(input)

    def __repr__(self):
        return simple_repr(self)


class HighPassFilter(HighPassFilters):
    def __init__(self, cutoff: float, stride: int = 1, pad: bool = True, zeros: float = 8, fft: Optional[bool] = None):
        super().__init__([cutoff], stride=stride, pad=pad, zeros=zeros, fft=fft)


def highpass_filters(input: torch.Tensor, cutoffs: Sequence[float], stride: int = 1, pad: bool = True, zeros: float = 8, fft: Optional[bool] = None):
    return HighPassFilters(cutoffs, stride=stride, pad=pad, zeros=zeros, fft=fft)(input)


def highpass_filter(input: torch.Tensor, cutoff: float, stride: int = 1, pad: bool = True, zeros: float = 8, fft: Optional[bool] = None):
    return HighPassFilter(cutoff, stride=stride, pad=pad, zeros=zeros, fft=fft)(input)


class BandPassFilter(torch.nn.Module):
    def __init__(self, cutoff_low: float, cutoff_high: float, stride: int = 1, pad: bool = True, zeros: float = 8, fft: Optional[bool] = None):
        super().__init__()
        self.cutoff_low = cutoff_low
        self.cutoff_high = cutoff_high
        self.stride = stride
        self.pad = pad
        self.zeros = zeros
        self.fft = fft

    def forward(self, input):
        return input[..., :: self.stride]

    def __repr__(self):
        return simple_repr(self)


def bandpass_filter(input: torch.Tensor, cutoff_low: float, cutoff_high: float, stride: int = 1, pad: bool = True, zeros: float = 8, fft: Optional[bool] = None):
    return BandPassFilter(cutoff_low, cutoff_high, stride=stride, pad=pad, zeros=zeros, fft=fft)(input)
