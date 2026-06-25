from __future__ import annotations

import torch

from .utils import simple_repr


class FFTConv1d(torch.nn.Module):
    def __init__(self, in_channels: int, out_channels: int, kernel_size: int):
        super().__init__()
        self.conv = torch.nn.Conv1d(in_channels, out_channels, kernel_size)

    def forward(self, x):
        return self.conv(x)

    def __repr__(self):
        return simple_repr(self)


def fft_conv1d(x, weight, bias=None, stride=1, padding=0, dilation=1, groups=1):
    return torch.nn.functional.conv1d(x, weight, bias=bias, stride=stride, padding=padding, dilation=dilation, groups=groups)
