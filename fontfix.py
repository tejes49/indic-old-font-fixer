"""Turns old-font Tamil and Hindi text back into real Unicode and leaves English alone.

    from fontfix import FontFixer
    f = FontFixer("folder with model.onnx, config.json and tables.json")
    print(f.fix("jkpo;ehL muR Notice No. 14"))

The model only decides which font each word was typed in. A fixed table does the conversion."""
import json, math, os, re, unicodedata

INDIC = re.compile(r'[\u0900-\u0DFF]')
SKIP = re.compile(r'^[\d.,:/()|&@%*#_=+\-\u2013\u2014\u2022\u2026\[\]]+$')     # numbers, dates, list marks
WORD = re.compile(r'[^ \t\r\n]+')
nfc = lambda s: unicodedata.normalize('NFC', s)
_C1 = {}
for _b in range(0x80, 0xA0):
    try: _C1[_b] = bytes([_b]).decode('cp1252')
    except UnicodeDecodeError: pass
for _b in range(0x21, 0x100): _C1[0xF000 + _b] = _C1.get(_b, chr(_b))              # symbol-font codes some PDFs use

def clean(s):
    """PDF readers write the same byte in different ways. Bring them to one form."""
    return s.translate(_C1)

class Hindi:
    """Kruti Dev types श् as ' and ष् as ". Word turns both into curly quotes, and then the two get mixed up. This picks the
    spelling that is a known Hindi word, or else the one that is more usual next to the same letters."""
    CURLY = re.compile('[‘’“”]'); SH = re.compile('[शष]'); DEV = re.compile('[ऀ-ॣ॰-ॿ]+')
    def __init__(self, words=''):
        self.w = set(words.split()); self.c = {}
        for w in self.w:
            for k, x, _ in self.ctx(w):
                for q in k: self.c.setdefault(q, [0, 0])[x == 'ष'] += 1
    @staticmethod
    def ctx(w):
        p = '^^^' + w + '$$$'; r = []
        for i in range(3, len(p) - 3):
            if p[i] in 'शष':
                k = [('=' + p[:i], p[i + 1:i + 3])] + [('=' + p[:i], '')] * (i > 5)                # the same beginning, as in पुरुष and पुरुषों
                r.append((k + [(p[i - 3:i], p[i + 1]), (p[i - 2:i], p[i + 1:i + 4]), (p[i - 1:i], p[i + 1:i + 3]), (p[i - 1:i], p[i + 1]), ('', p[i + 1:i + 3]), ('', p[i + 1]), ('', '')], p[i], p[i + 1:i + 3] in ('्ट', '्ठ', '्ण')))
        return r
    def score(self, text):
        t = 0.0
        for w in self.DEV.findall(text):
            if self.SH.search(w):
                if w in self.w: t += 20; continue
                for k, x, h in self.ctx(w):
                    if h: t += 3 if x == 'ष' else -3; continue                       # before ट ठ ण it is always ष
                    n = next((self.c[q] for q in k if q in self.c), (0, 0)); t += math.log((n[x == 'ष'] + .3) / (sum(n) + .6))
        return t
    def decode(self, w, kruti):
        P = [m.start() for m in self.CURLY.finditer(w)]
        if not P or len(P) > 6 or not self.w: return kruti(w)
        if not w.strip('‘’“”'): return w
        z = ''; m = re.search(r'([‘’“”]+)([\]\-A%&)½|?!@*]*)$', w)         # no word ends in a half letter, so this is a real quote mark
        if m and m.start(): w = w[:m.start()]; z = m[1] + (kruti(m[2]) if m[2] else '')
        best = None; P = [m.start() for m in self.CURLY.finditer(w)]
        for i in range(1 << len(P)):
            v = list(w)
            for b, p in enumerate(P): v[p] = '"' if i >> b & 1 else "'"
            u = kruti(''.join(v)); t = self.score(u) + (.01 if u == kruti(w) else 0)
            if best is None or t > best[0]: best = (t, u)
        if P and P[0] == 0 and w[1:2] != 'k' and best[0] < 15:                      # a quote mark before the word
            if len(w) > 1: return w[0] + self.decode(w[1:], kruti) + z
        return best[1] + z

class Tables:
    """Tamil fonts: a table of key -> syllable. Some key strings can be cut in two ways, so the cut with the most
    common syllables wins. Kruti Dev uses the krutidev-unicode package."""
    def __init__(self, tables):
        self.t = tables['fonts']; self.cost = tables['cost']; self.hi = Hindi(tables.get('hindi', '')); self.m = {f: max(map(len, d)) for f, d in self.t.items()}
    def decode(self, font, w):
        if font == 'krutidev':
            import krutidev_unicode as kd
            return nfc(self.hi.decode(w, kd.kruti_to_unicode))
        t, m, n = self.t[font], self.m[font], len(w)
        best = [(0.0, '')] + [None] * n
        for i in range(n):
            c, o = best[i]
            for L in range(1, min(m, n - i) + 1):
                v = t.get(w[i:i + L])
                if v is None:
                    if L > 1: continue
                    v, k = w[i], 25.0
                else: k = self.cost.get(v, 12.0)
                if best[i + L] is None or c + k < best[i + L][0]: best[i + L] = (c + k, o + v)
        return nfc(best[n][1])

class FontFixer:
    MAXC = 250
    def __init__(self, folder=None, score=None, config=None, tables=None):
        """score: function(int64 array lines x chars) -> array lines x chars x classes. Default: model.onnx in the folder."""
        rd = lambda n: json.load(open(os.path.join(folder, n), encoding='utf8'))
        self.cfg = config or rd('config.json'); self.tab = Tables(tables or rd('tables.json'))
        self.cls = self.cfg['classes']; self.cid = {c: i + 3 for i, c in enumerate(self.cfg['chars'])}
        if score is None:
            import onnxruntime as ort
            s = ort.InferenceSession(os.path.join(folder, 'model.onnx'), providers=['CPUExecutionProvider'])
            score = lambda x: s.run(None, {'chars': x})[0]
        self.score = score
    def ids(self, w): return [self.cid.get(c, 1 if INDIC.match(c) else 2) for c in w]
    def label(self, lines, batch=64):
        """lines: list of word lists. Returns (font number per word, sureness per word); 0 = leave alone"""
        import numpy as np
        parts = []                                                               # cut long lines into pieces
        for a, ws in enumerate(lines):
            s = 0; n = 0
            for i, w in enumerate(ws):
                if n and n + len(w) + 1 > self.MAXC: parts.append((a, s, i)); s, n = i, 0
                n += len(w) + 1
            if s < len(ws): parts.append((a, s, len(ws)))
        parts.sort(key=lambda p: sum(map(len, lines[p[0]][p[1]:p[2]])))
        out = [[0] * len(ws) for ws in lines]; conf = [[1.0] * len(ws) for ws in lines]
        for b in range(0, len(parts), batch):
            P = parts[b:b + batch]; X = []; W = []
            for a, s, e in P:
                x, sp = [], []
                for w in lines[a][s:e]:
                    if x: x.append(self.cid[' '])
                    sp.append((len(x), min(len(x) + len(w), self.MAXC))); x += self.ids(w)
                X.append(x[:self.MAXC]); W.append(sp)
            M = max(map(len, X)); A = np.zeros((len(X), M), dtype=np.int64)
            for i, x in enumerate(X): A[i, :len(x)] = x
            Z = np.asarray(self.score(A), dtype=np.float32)
            for i, (a, s, e) in enumerate(P):
                L = np.stack([Z[i, p:q].mean(0) for p, q in W[i]]); L = L - L.max(1, keepdims=True)
                L = L - np.log(np.exp(L).sum(1, keepdims=True)); c = L.argmax(1)
                ok = [k for k in range(e - s) if c[k] and not SKIP.match(lines[a][s + k]) and not INDIC.search(lines[a][s + k])]
                if ok:
                    f = int(L[ok][:, 1:].sum(0).argmax()) + 1                      # one line uses one old font
                    for k in ok: out[a][s + k] = f; conf[a][s + k] = float(1 - np.exp(L[k, 0]))
        return out, conf
    def words(self, ws, lab):
        r = []; kr = any(l and self.cls[l] == 'krutidev' for l in lab); open_ = False; prev = 0
        for w, l in zip(ws, lab):
            if l and self.cls[l] == 'krutidev':                                    # real round brackets inside Kruti Dev text
                a = z = ''
                if w[0] == '(' and len(w) > 1: a, w, open_ = '(', w[1:], True
                if w[-1] == ')' and open_ and len(w) > 1: w, z, open_ = w[:-1], ')', False
                try: w = self.tab.decode('krutidev', w)
                except Exception: pass
                w = a + w + z
            elif l: w = self.tab.decode(self.cls[l], w)
            elif kr and SKIP.match(w):
                if re.search(r'\d[&@]\d', w): w = w.replace('&', '-').replace('@', '/')      # 4&8&1965
                elif prev and w in ('%', '%&', '&'): w = {'%': ':', '%&': ':-', '&': '-'}[w]
            r.append(w); prev = l
        return r
    def explain(self, text):
        """list of (original word, font or '', sureness, fixed word)"""
        L = [WORD.findall(l) for l in clean(text).split('\n')]; lab, conf = self.label(L); r = []
        for ws, a, c in zip(L, lab, conf): r += [(w, self.cls[i] if i else '', round(p, 3), o) for w, i, p, o in zip(ws, a, c, self.words(ws, a))]
        return r
    def fix(self, text):
        lines = clean(text).split('\n'); L = [WORD.findall(l) for l in lines]; lab, _ = self.label(L); r = []
        for l, ws, a in zip(lines, L, lab):
            it = iter(self.words(ws, a)); r.append(WORD.sub(lambda m: next(it), l))
        return '\n'.join(r)
