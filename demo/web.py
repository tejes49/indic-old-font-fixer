"""Used only by the demo page. It splits the text for the model and reads the scores with plain Python, then lets fontfix.py do the rest."""
import json, math
from fontfix import FontFixer, SKIP, INDIC, WORD, clean
rd = lambda n: json.load(open(n, encoding='utf8'))
F = FontFixer(score=0, config=rd('config.json'), tables=rd('tables.json')); S = {}
def prepare(text):
    lines = clean(text).split('\n'); L = [WORD.findall(l) for l in lines]; parts = []
    for a, ws in enumerate(L):                                                     # the same cutting as FontFixer.label
        s = n = 0
        for i, w in enumerate(ws):
            if n and n + len(w) + 1 > F.MAXC: parts.append((a, s, i)); s, n = i, 0
            n += len(w) + 1
        if s < len(ws): parts.append((a, s, len(ws)))
    parts.sort(key=lambda p: sum(map(len, L[p[0]][p[1]:p[2]])))                    # and the same order, so the answers are the same
    out = []
    for a, s, e in parts:
        x, sp = [], []
        for w in L[a][s:e]:
            if x: x.append(F.cid[' '])
            sp.append([len(x), min(len(x) + len(w), F.MAXC)]); x += F.ids(w)
        out.append([x[:F.MAXC], sp])
    S.update(lines=lines, L=L, parts=parts); return json.dumps(out)
def finish(scores):
    """scores: for each part, for each word, the mean score of every class"""
    lab = [[0] * len(ws) for ws in S['L']]
    for (a, s, e), Z in zip(S['parts'], json.loads(scores)):
        P = []
        for z in Z: m = max(z); t = math.log(sum(math.exp(v - m) for v in z)) + m; P.append([v - t for v in z])
        ok = [k for k in range(e - s) if P[k].index(max(P[k])) and not SKIP.match(S['L'][a][s + k]) and not INDIC.search(S['L'][a][s + k])]
        if ok:
            f = max(range(1, len(F.cls)), key=lambda c: sum(P[k][c] for k in ok))
            for k in ok: lab[a][s + k] = f
    r = []
    for l, ws, b in zip(S['lines'], S['L'], lab):
        line = []; p = 0
        for m, o, c in zip(WORD.finditer(l), F.words(ws, b), b):
            if m.start() > p: line.append([l[p:m.start()], '', ''])
            line.append([o, F.cls[c] if c else '', m.group()]); p = m.end()
        if p < len(l): line.append([l[p:], '', ''])
        r.append(line)
    return json.dumps(r, ensure_ascii=False)
