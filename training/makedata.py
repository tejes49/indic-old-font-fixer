"""Makes practice lines: normal Tamil and Hindi text typed again in old fonts, mixed with English, names and numbers."""
import re, random, glob, os, json, string, warnings, xml.etree.ElementTree as ET
warnings.filterwarnings('ignore')
from fontfix import Tables, FontFixer, clean, nfc, SKIP, INDIC
from tables_make import SYL
TAM = re.compile(r'[\u0B80-\u0BFF]'); DEV = re.compile(r'[\u0900-\u097F]'); PIECE = re.compile(SYL.pattern + '|.')
HI_OFFICE = '''एवं दिनांक कार्यालय मंत्रालय विभाग निदेशक सचिव अपर उप सहायक अधिकारी कर्मचारी आयोग परिषद निगम प्राधिकरण प्राधिकारी अधिनियम नियम उपनियम धारा अनुसार अनुसूची आदेश ज्ञापन अधिसूचना
परिपत्र पत्रांक क्रमांक संख्या विषय संदर्भ प्रति प्रेषक सेवा महोदय भवदीय हस्ताक्षर प्रतिलिपि सूचनार्थ आवश्यक कार्यवाही हेतु आवेदन आवेदक अभ्यर्थी परीक्षा प्रवेश परिणाम योग्यता पात्रता आयु आरक्षण वर्ग अन्य पिछड़ा
अनुसूचित जाति जनजाति प्रमाण पत्र निवास जिला तहसील ग्राम पंचायत नगर राज्य केंद्र केन्द्रीय शासन सरकार भारत उत्तर प्रदेश मध्य बिहार राजस्थान विश्वविद्यालय महाविद्यालय विद्यालय शिक्षा शिक्षक छात्र पाठ्यक्रम
वेतन भत्ता पेंशन वित्त वित्तीय बजट व्यय राशि रुपये भुगतान बैंक खाता निविदा अनुबंध ठेकेदार निर्माण परियोजना योजना न्यायालय याचिका निर्णय वादी प्रतिवादी अधिवक्ता श्री श्रीमती सुश्री डॉ. प्रो. तथा द्वारा अंतर्गत
उक्त निम्नलिखित उपर्युक्त संलग्न प्रपत्र स्वीकृति नियुक्ति स्थानांतरण पदोन्नति अवकाश संवर्ग पुस्तिका अनुवाद राजभाषा हिंदी अंग्रेजी मुख्य मंत्री प्रधानमंत्री राष्ट्रपति संसद सदस्य बैठक समिति गठन प्रतिवेदन में ने है हैं के का की को से पर'''.split()
TA_OFFICE = '''அரசு அரசாணை துறை துறையின் செயலாளர் இயக்குநர் ஆணையர் மாவட்ட ஆட்சியர் வட்டாட்சியர் அலுவலகம் அலுவலர் பணியாளர் பணியிடம் நியமனம் விண்ணப்பம் விண்ணப்பதாரர் தகுதி வயது கல்வி கல்வித்தகுதி தேர்வு தேர்வாணையம்
அறிவிப்பு அறிக்கை சுற்றறிக்கை நாள் தேதி எண் பார்வை பொருள் பெறுநர் அனுப்புநர் ஐயா நகல் இணைப்பு கையொப்பம் முத்திரை ஊராட்சி ஒன்றியம் பேரூராட்சி நகராட்சி மாநகராட்சி கிராமம் வட்டம் மாவட்டம் மாநிலம் தமிழ்நாடு இந்தியா
முதலமைச்சர் அமைச்சர் சட்டமன்றம் நாடாளுமன்றம் உறுப்பினர் கூட்டம் தீர்மானம் சட்டம் விதி பிரிவு நீதிமன்றம் மனு மனுதாரர் வழக்கு தீர்ப்பு ஊதியம் ஓய்வூதியம் நிதி நிதியாண்டு செலவு தொகை ரூபாய் வங்கி கணக்கு ஒப்பந்தம் ஒப்பந்தப்புள்ளி
பள்ளி மாணவர் மாணவர்கள் ஆசிரியர் ஆசிரியர்கள் வகுப்பு பாடம் பாடத்திட்டம் வினா விடை மதிப்பெண் புத்தகம் நூலகம் திரு திருமதி செல்வி முனைவர் மற்றும் அல்லது மேற்படி கீழ்க்கண்ட குறித்து தொடர்பாக வேண்டும் ஊரக பகுதிகளில் உரிய'''.split()

def read_lines(paths, rx, lo=15, hi=500):
    o = []
    for p in paths:
        for l in open(p, encoding='utf8', errors='replace'):
            l = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', re.sub(r'<[^>]+>|\{[^}]*\}|`[^`]*`|^[\w.\-]+\s*=\s*|[#*_>|]+', ' ', l)); l = re.sub(r'\s+', ' ', l).strip()
            if lo < len(l) < hi and len(rx.findall(l)) > .45 * len(l): o.append(nfc(l))
    return o
def conllu(p): return [nfc(l[9:].strip()) for f in glob.glob(p) for l in open(f, encoding='utf8') if l.startswith('# text = ')]
def load_texts(B):
    """training text and test text come from different sources or different books"""
    G = lambda p: sorted(glob.glob(os.path.join(B, p), recursive=True)); r = random.Random(7)
    ws = G('kaniyam/collections/tamil_wikisource/data/*.txt'); r.shuffle(ws)
    ta = read_lines(ws[:110], TAM); r.shuffle(ta); ta = ta[:60000]
    moz = read_lines(G('mozilla/ta/**/*.ftl') + G('mozilla/ta/**/*.properties'), TAM); eth = read_lines(G('ethereum/public/content/translations/ta/**/*.md') + G('guide/_articles/ta/**/*.md'), TAM)
    bible = lambda f: [nfc(re.sub(r'\s+', ' ', s.text).strip()) for s in ET.parse(G('bible/bibles/' + f)[0]).iter('seg') if s.text]
    hb = [l for l in bible('Hindi.xml') if len(DEV.findall(l)) > .4 * len(l)]; r.shuffle(hb)
    hm = read_lines(G('mozilla/hi-IN/**/*.ftl') + G('mozilla/hi-IN/**/*.properties'), DEV); he = read_lines(G('ethereum/public/content/translations/hi/**/*.md') + G('guide/_articles/hi/**/*.md') + G('kubernetes/content/hi/**/*.md'), DEV)
    r.shuffle(he); w = [l.split()[0] for l in open(G('freq/content/2018/en/en_50k.txt')[0], encoding='utf8')]; w = [x for x in w if re.fullmatch('[a-z]{2,}', x)]; r.shuffle(w)
    n = set()
    for p in G('names/NamesDatabases/**/*.txt'): n |= {x.strip().lower() for x in open(p, encoding='latin1') if x.strip().isalpha() and x.strip().isascii()}
    n = sorted(n); r.shuffle(n); a, b = int(.85 * len(w)), int(.85 * len(n))
    train = dict(ta=ta + moz * 3 + eth, hi=hb[:12000] + hm + he[:20000], en=[l for l in bible('English.xml') if len(l) > 15][:20000], w=w[:a], n=n[:b])
    t2 = read_lines(ws[150:], TAM); r.shuffle(t2); mw = conllu(os.path.join(B, 'ta_mwtt/*.conllu'))
    test = dict(ta=[x for x in mw if len(x.split()) > 3] + t2[:2000], hi=conllu(os.path.join(B, 'hi_pud/*.conllu')), en=conllu(os.path.join(B, 'en_pud/*.conllu')), w=w[a:], n=n[b:])
    return train, test

ROM = dict(zip('அஆஇஈஉஊஎஏஐஒஓஔகஙசஞடணதநபமயரலவழளறனஜஷஸஹ', 'a aa i ee u oo e e ai o o au k ng s nj d n th n p m y r l v zh l r n j sh s h'.split()))
SG = dict(zip('ாிீுூெேைொோௌ்', 'aa i ee u oo e e ai o o au'.split() + ['']))
def roman(w, r):
    o = ''; i = 0
    while i < len(w):
        c = w[i]; n = w[i + 1] if i + 1 < len(w) else ''
        if c in ROM:
            o += ROM[c]
            if 'க' <= c <= 'ஹ':
                if n in SG: o += SG[n]; i += 1
                else: o += 'a'
        elif c.isascii(): o += c
        i += 1
    if r.random() < .5: o = o.replace('aa', 'a').replace('ee', 'i').replace('oo', 'u')
    return o or 'a'

class Plain:
    """things that must be left alone: English, names, numbers, codes"""
    def __init__(s, words, names, rng): s.w, s.n, s.r = words, names, rng
    def num(s):
        r = s.r; return r.choice([lambda: str(r.randrange(1, 10 ** r.randrange(1, 7))), lambda: f"{r.randrange(1,29):02d}{r.choice('./-')}{r.randrange(1,13):02d}{r.choice('./-')}{r.randrange(1950,2027)}", lambda: str(r.randrange(1900, 2030)),
          lambda: f"{r.randrange(1,100)},{r.randrange(100,999)}" + r.choice(['', '.00', '/-']), lambda: f"{r.randrange(1,99)}.{r.randrange(1,99)}", lambda: str(r.randrange(600001, 643253)), lambda: f"({r.randrange(1,40)})", lambda: f"{r.randrange(1,100)}%"])()
    def code(s):
        r = s.r; A = string.ascii_uppercase; L = lambda k: ''.join(r.choice(A) for _ in range(k)); w = s.word().lower().strip('.')
        return r.choice([lambda: L(r.randrange(2, 6)), lambda: f"TN{r.randrange(1,99):02d}{L(2)}{r.randrange(1000,9999)}", lambda: f"33{L(5)}{r.randrange(1000,9999)}{L(1)}1Z{L(1)}", lambda: w + r.choice(['@gmail.com', '@tn.gov.in', '@nic.in']),
          lambda: r.choice(['www.', 'https://']) + w + r.choice(['.com', '.gov.in', '.in/pdf']), lambda: f"{L(1)}.{L(1)}." + r.choice(['', '(Ms)', '(D)']), lambda: L(1) + '.', lambda: w + r.choice(['.pdf', '.doc']), lambda: f"{L(1)}/{L(1)}"])()
    def word(s):
        r = s.r
        if r.random() < .04: return r.choice('Mr. Mrs. Ms. Dr. Thiru. Tmt. Selvi. Prof. No. Rs. G.O. Dt. St. Govt. Ltd. Sl.No. Ph. Smt. Shri'.split())
        w = r.choice(s.n) if r.random() < .3 else r.choice(s.w); k = r.random(); return w.capitalize() if k < .45 else w.upper() if k < .6 else w
    def tok(s):
        k = s.r.random(); t = s.num() if k < .3 else s.code() if k < .42 else s.word()
        if s.r.random() < .12: t += s.r.choice(',.:;-?')
        elif s.r.random() < .05: t = '(' + t + ')'
        return t

KSUB = [('iz', 'ç'), ('/k', 'èk'), ('nz', 'æ'), ("'k", '”k'), ("'k", '’k'), ('Z', 'Z')]
class Maker:
    def __init__(s, tables, enc, text, seed=0):
        import krutidev_unicode as kd
        s.kd = kd; s.T = Tables(tables); s.enc = enc; s.fonts = list(enc) + ['krutidev']; s.cls = ['plain'] + s.fonts; s.ci = {c: i for i, c in enumerate(s.cls)}
        s.x = text; s.r = random.Random(seed); s.p = Plain(text['w'], text['n'], s.r); s.cache = {}
        s.wt = [2.5 if f == 'tam' else 3 if f == 'bamini' else 5 if f == 'krutidev' else 1 for f in s.fonts]
    def encode(s, f, w, style):
        """old-font spelling of a word, or None when the font cannot write it without loss"""
        key = (f, w, style); c = s.cache.get(key)
        if c is None:
            c = False
            try:
                if f == 'krutidev':
                    e = clean(s.kd.unicode_to_kruti(w))
                    if style[1] < len(KSUB):
                        e2 = e.replace(*KSUB[style[1]]); e = e2 if s.T.decode(f, e2) == w else e
                else:
                    inv = s.enc[f][style[0] % len(s.enc[f])]; o = []
                    for y in PIECE.findall(w):
                        k = inv.get(y)
                        if k is None:
                            if INDIC.match(y): raise KeyError
                            k = [y]
                        o.append(k[style[1] % len(k)])
                    e = ''.join(o)
                    if style[1] in (3, 4): e = e.replace('\u2039', '<').replace('\u203a', '>')
                if e and not INDIC.search(e) and not re.search(r'\s', e) and s.T.decode(f, e) == w and not SKIP.match(e): c = e
            except Exception: pass
            if len(s.cache) > 1500000: s.cache.clear()
            s.cache[key] = c
        return c or None
    def line(s, font=None, kind=None, mix=None, noise=True):
        """returns (words, font numbers, right words)"""
        r, x = s.r, s.x; k = kind or r.choices(['font', 'eng', 'uni', 'rom', 'short', 'one'], [62, 11, 7, 7, 7, 6])[0]
        z = lambda t: (t, [0] * len(t), list(t))
        if k == 'eng': return z(r.choice(x['en']).split()[:16] if r.random() < .6 or kind else [s.p.tok() for _ in range(r.randrange(2, 9))])
        if k == 'uni': return z([s.p.tok() if r.random() < .1 else w for w in r.choice(x['ta'] if r.random() < .6 else x['hi']).split()[:14]])
        if k == 'rom': return z([roman(w, r) for w in r.choice(x['ta']).split()[:12]])
        if k == 'one': return z([roman(r.choice(r.choice(x['ta']).split()), r) if r.random() < .5 else s.p.word() for _ in range(r.choice([1, 1, 2]) if not kind else 1)])
        f = font or r.choices(s.fonts, s.wt)[0]; hin = f == 'krutidev'; src = x['hi'] if hin else x['ta']; off = HI_OFFICE if hin else TA_OFFICE
        for _ in range(30):
            style = (r.randrange(3), r.choice([0, 0, 0, 1, 2, 3, 4, 9]))
            if noise and r.random() < .15: w = [r.choice(off) for _ in range(r.randrange(2, 10))]
            else: w = r.choice(src).split()
            a = r.randrange(max(1, len(w) - 2)); w = w[a:a + (r.choice([1, 1, 2]) if k == 'short' else r.randrange(3, 16))]
            m = mix if mix is not None else 0 if k == 'short' else r.choice([0, 0, .1, .2, .35, .5]); T, L, U = [], [], []
            for y in w:
                if noise and r.random() < .06: y = r.choice(off)
                if not (TAM if not hin else DEV).search(y): T.append(y); L.append(0); U.append(y); continue
                if noise and r.random() < .04: y = '(' + y.strip('().,') + ')'
                e = s.encode(f, y, style)
                if e: T.append(e); L.append(s.ci[f]); U.append(y)
                if r.random() < m:
                    for _ in range(r.choice([1, 1, 2, 3])): p = s.p.tok(); T.append(p); L.append(0); U.append(p)
            if not any(L): continue
            if noise and r.random() < .12:                                     # PDFs break words apart and glue them together
                i = r.randrange(len(T))
                if L[i] and len(T[i]) > 3 and r.random() < .5: c = r.randrange(1, len(T[i])); T[i:i + 1] = [T[i][:c], T[i][c:]]; L[i:i + 1] = [L[i]] * 2; U[i:i + 1] = ['', '']
                elif i + 1 < len(T) and L[i] and L[i + 1]: T[i:i + 2] = [T[i] + T[i + 1]]; L[i:i + 2] = [L[i]]; U[i:i + 2] = ['']
            return T, L, U
        return s.line()
