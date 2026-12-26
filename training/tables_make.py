"""Builds tables.json from the open-tamil package (MIT licence). Close copies of the same layout are joined into one family."""
import re, json, warnings; warnings.filterwarnings('ignore')
from fontfix import clean, nfc
FAMILY = {'bamini': ['bamini'], 'vanavil': ['vanavil', 'murasoli'], 'webulagam': ['webulagam'], 'tam': ['tam'], 'tab': ['tab'], 'tscii': ['tscii'],
  'shreelipi': ['shreelipi', 'shreelipiavid', 'libi'], 'dinamani': ['dinamani'], 'softview': ['softview', 'nakkeeran', 'kavipriya'], 'dinathanthy': ['dinathanthy'],
  'oldvikatan': ['oldvikatan'], 'boomi': ['boomi'], 'anjal': ['anjal'], 'anu': ['anu', 'pallavar'], 'indica': ['indica'], 'indoweb': ['indoweb']}
SYL = re.compile(r'(?:க்ஷ|[க-ஹ])[\u0BBE-\u0BCD]?|[அ-ஔஃ]|ஸ்ரீ')
# the package writes some keys as patterns (\[ means [), but a backslash before any other letter is a real key: it is ற in Dinamani and ஷ in Bamini
ESC = re.compile(r'\\([\^\[\]$|+*.()?{}\\`-])')
# gaps found on real PDFs: TAM writes ங் as ƒ, Bamini writes ளூ as @ and ஷ as ~
ADD = {'tam': {'ƒ': 'ங்'}, 'bamini': {'@': 'ளூ', '~': 'ஷ', '~;': 'ஷ்'}}
def raw(name):
    from tamil.txt2unicode import encode2utf8 as E
    x = getattr(E, name + '2utf8'); r = {}
    for k, u in (x.items() if isinstance(x, dict) else x):
        k = clean(ESC.sub(r'\1', k)); u = nfc(u)
        if not k or re.search(r'[\u0B80-\u0BFF ]', k) or re.search(r'\d', u) or re.fullmatch(r'[\u0BE6-\u0BF2]+', u): continue
        if (name, k) == ('murasoli', 'h'): continue                              # a slip in the package: h is only the sign ா
        if SYL.fullmatch(u) or (len(u) == 1 and not u.isalnum()): r.setdefault(k, u)
    return r
def build(tamil_lines):
    dec, enc = {}, {}
    for f, names in FAMILY.items():
        d = dict(ADD.get(f, {})); subs = []
        for n in names:
            t = {**raw(n), **ADD.get(f, {})}; inv = {}
            for k, u in t.items():
                if SYL.fullmatch(u): inv.setdefault(u, []).append(k)
            subs.append(inv)
            for k, u in t.items(): d.setdefault(k, u)
        for k, u in list(d.items()):                                            # some PDFs give < and > for the thin quotes
            a = k.replace('\u2039', '<').replace('\u203a', '>')
            if a != k: d.setdefault(a, u)
        dec[f] = d; enc[f] = subs
    import collections, math
    c = collections.Counter(s for l in tamil_lines for s in SYL.findall(l)); n = sum(c.values())
    cost = {s: round(-math.log((v + .5) / n), 2) for s, v in c.items()}
    return {'fonts': dec, 'cost': cost}, enc
