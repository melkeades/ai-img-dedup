"""The picker: looks at two copies at full detail, together with the 24 measured numbers, and says: a is better, b is better, equal."""
import torch
from torch import nn
F = nn.functional
MORE, LESS, HUE = 20, 21, 22  # numbers that do not simply change sign when the two copies trade places

def swapped(x):
    y = -x; y[..., MORE], y[..., LESS], y[..., HUE] = -x[..., LESS], -x[..., MORE], x[..., HUE]; return y

class Picker(nn.Module):
    """Swapping the copies swaps the answer exactly, because both ways round are always worked out and added."""
    def __init__(s):
        super().__init__(); c = lambda i, o: nn.Sequential(nn.Conv2d(i, o, 3, padding=1, bias=False), nn.BatchNorm2d(o), nn.SiLU())
        s.eyes = nn.Sequential(c(6, 24), c(24, 24), c(24, 32)); s.mix = nn.Sequential(nn.AvgPool2d(2), c(96, 64), c(64, 64), nn.AvgPool2d(2), c(64, 96), c(96, 96), nn.AvgPool2d(2), c(96, 128), c(128, 128))
        s.read = nn.Sequential(nn.Linear(24, 64), nn.SiLU(), nn.Linear(64, 64), nn.SiLU()); s.say = nn.Sequential(nn.Linear(256 + 64, 96), nn.SiLU(), nn.Dropout(.1), nn.Linear(96, 3)); s.register_buffer("k", torch.ones(24))
    def look(s, x):
        """(n, 3, h, w), 0 to 255, at full detail. Once for each copy, however many it is compared with."""
        x = x.float() / 127.5 - 1; return s.eyes(torch.cat([x, 4 * (x - F.avg_pool2d(x, 5, 1, 2, count_include_pad=False))], 1).contiguous(memory_format=torch.channels_last))
    def compare(s, p, q, x):
        """p, q from look(); x: the numbers of a against b. Gives (n, 3): a better, b better, equal."""
        h = s.mix(torch.cat([torch.cat([p, q, p - q], 1), torch.cat([q, p, q - p], 1)])); n = torch.cat([x, swapped(x)]); r = s.read((n / s.k).clamp(-6, 6)); u, v = s.say(torch.cat([h.mean((2, 3)), h.amax((2, 3)), r], 1)).chunk(2)
        return (u + v[:, [1, 0, 2]]) / 2

def better(logits):
    """How strongly a is at least as good as b: above 0 it is"""
    l = logits.float(); return torch.logsumexp(l[..., [0, 2]], -1) - torch.logsumexp(l[..., [1, 2]], -1)
