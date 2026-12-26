"""Hand-written rules for the same job, so the model has something fair to beat: try every table, keep the font whose output looks
most like real Tamil or Hindi, and leave a word alone if it is in an English word list or name list."""
import re, math, collections
from fontfix import SKIP, INDIC, Tables
from makedata import TAM, DEV
P = '.,:;!?()"\'-\u2013\u201c\u201d\u2018\u2019[]{}\u2026/*'
class LM:
    def __init__(s, lines, rx):
        s.c = collections.Counter(); s.b = collections.Counter()
        for l in lines:
            for w in re.findall(rx.pattern + '+', l):
                x = '^^' + w + '$'
                for i in range(2, len(x)): s.c[x[i - 2:i + 1]] += 1; s.b[x[i - 2:i]] += 1
    def __call__(s, w):
        x = '^^' + w + '$'; return sum(math.log((s.c[x[i - 2:i + 1]] + .01) / (s.b[x[i - 2:i]] + 1.)) for i in range(2, len(x))) / (len(x) - 2)
class Rules:
    def __init__(s, tables, classes, text, sure=-2.8, ok=-5.0):
        s.T = Tables(tables); s.cls = classes; s.t = LM(text['ta'][:25000], TAM); s.h = LM(text['hi'][:15000], DEV); s.d = set(text['w']) | set(text['n']); s.sure, s.ok = sure, ok
    def plain(s, t): return bool(INDIC.search(t) or SKIP.match(t) or re.search(r'@\S+\.\w|https?://|www\.', t) or (t.strip(P).isalpha() and t.strip(P).lower() in s.d))
    def sc(s, f, t):
        try: u = s.T.decode(f, t).strip(P + '।')
        except Exception: return -9.
        rx = DEV if f == 'krutidev' else TAM; w = ''.join(rx.findall(u))
        return (s.h if f == 'krutidev' else s.t)(w) - 6 * (1 - len(w) / len(u)) if w else -9.
    def __call__(s, ws):
        c = [i for i, t in enumerate(ws) if not s.plain(t)]; o = [0] * len(ws)
        if c:
            v, f, q = max((sum(max(x, -7) for x in q) / len(q), k, q) for k in range(1, len(s.cls)) for q in [[s.sc(s.cls[k], ws[i]) for i in c]])
            if max(q) > s.sure:
                for i, x in zip(c, q):
                    if x > s.ok: o[i] = f
        return o
