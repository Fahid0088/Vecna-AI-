from __future__ import annotations

import torch

from .filters import lowpass_filter


class SplitBands(torch.nn.Module):
    def __init__(self, n_bands: int, n_freqs: int):
        super().__init__()
        self.n_bands = n_bands
        self.n_freqs = n_freqs

    def forward(self, x):
        return split_bands(x, self.n_bands, [1 / 3, 2 / 3])


def split_bands(x, sr, cutoffs=None):
    if cutoffs is None:
        cutoffs = [0.33, 0.66]
    low = lowpass_filter(x, cutoffs[0])
    mid = x - lowpass_filter(x, cutoffs[-1])
    high = x - lowpass_filter(x, cutoffs[-1])
    return [low, mid, high]
