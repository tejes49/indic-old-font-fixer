"""The model: a small stack of convolutions over characters. It gives every character a score for each font."""
import torch, torch.nn as nn
class Tagger(nn.Module):
    def __init__(s, vocab, classes, d=128, layers=8):
        super().__init__(); s.e = nn.Embedding(vocab, d, padding_idx=0); s.dl = [2 ** (i % 5) for i in range(layers)]
        s.c = nn.ModuleList(nn.Conv1d(d, 2 * d, 3, padding=k, dilation=k) for k in s.dl); s.n = nn.ModuleList(nn.LayerNorm(d) for _ in s.dl)
        s.g = nn.Linear(2 * d, d); s.h = nn.Sequential(nn.LayerNorm(2 * d), nn.Linear(2 * d, d), nn.GELU(), nn.Dropout(.1), nn.Linear(d, classes))
    def forward(s, x):
        m = (x > 0).unsqueeze(-1).to(s.e.weight.dtype); h = s.e(x)
        for i, (c, n) in enumerate(zip(s.c, s.n)):
            a, b = c(n(h).transpose(1, 2)).chunk(2, 1); h = h + (torch.tanh(a) * torch.sigmoid(b)).transpose(1, 2) * m
            if i == 4:                                                               # let every character see the whole line
                h = h + s.g(torch.cat([(h * m).sum(1) / m.sum(1).clamp(min=1.), (h * m - (1. - m) * 1e4).amax(1)], -1)).unsqueeze(1) * m
        q = (h * m).sum(1, keepdim=True) / m.sum(1, keepdim=True).clamp(min=1.)
        return s.h(torch.cat([h, q.expand(-1, h.shape[1], -1)], -1))
