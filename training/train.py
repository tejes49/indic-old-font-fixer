"""Training. Run it again after a disconnect and it goes on from the last save."""
import argparse, json, math, os, pickle, random, time, numpy as np, torch, torch.nn.functional as F
from makedata import Maker; from fontfix import FontFixer, SKIP; from net import Tagger
ap = argparse.ArgumentParser(); ap.add_argument('--work', default='work'); ap.add_argument('--lines', type=int, default=0); ap.add_argument('--batch', type=int, default=0); a = ap.parse_args()
gpu = torch.cuda.is_available(); dev = 'cuda' if gpu else 'cpu'; BS = a.batch or (256 if gpu else 64); GOAL = a.lines or (1500000 if gpu else 200000)
D = pickle.load(open(f'{a.work}/data.pkl', 'rb')); cfg = json.load(open(f'{a.work}/out/config.json', encoding='utf8')); tables = json.load(open(f'{a.work}/out/tables.json', encoding='utf8'))
ff = FontFixer(score=0, config=cfg, tables=tables); MAXC = FontFixer.MAXC
class Lines(torch.utils.data.IterableDataset):
    def __init__(s, seed): s.seed = seed
    def __iter__(s):
        i = torch.utils.data.get_worker_info(); mk = Maker(tables, D['enc'], D['train'], s.seed * 1000 + (i.id if i else 0))
        while True:
            X, W, Y = [], [], []
            for _ in range(BS):
                T, L, _ = mk.line(); x, w, y = [], [], []
                for t, l in zip(T, L):
                    if len(x) + len(t) + 1 > MAXC: break
                    if x: x.append(ff.cid[' ']); w.append(0)
                    y.append(l); x += ff.ids(t); w += [len(y)] * len(t)
                if y: X.append(x); W.append(w); Y.append(y)
            M = max(map(len, X)); N = max(map(len, Y)); A = np.zeros((len(X), M), np.int64); B = np.zeros((len(X), M), np.int64); C = np.full((len(X), N), -100, np.int64)
            for j, (x, w, y) in enumerate(zip(X, W, Y)): A[j, :len(x)] = x; B[j, :len(w)] = w; C[j, :len(y)] = y
            yield torch.from_numpy(A), torch.from_numpy(B), torch.from_numpy(C)
torch.manual_seed(0); m = Tagger(len(cfg['chars']) + 3, len(cfg['classes'])).to(dev); opt = torch.optim.AdamW(m.parameters(), lr=2e-3, weight_decay=.01); seen = 0; ck = f'{a.work}/checkpoint.pt'
if os.path.exists(ck):
    c = torch.load(ck, map_location=dev)
    if c['classes'] == cfg['classes'] and c['chars'] == cfg['chars']: m.load_state_dict(c['model']); opt.load_state_dict(c['opt']); seen = c['seen']; print(f'going on from the save at {seen:,} lines')
    else: print('the saved model uses other fonts, so training starts fresh')
print(f"{'GPU' if gpu else 'CPU (slower, but it works)'} | {sum(p.numel() for p in m.parameters()):,} parameters | goal {GOAL:,} lines", flush=True)
def save():
    torch.save(dict(model=m.state_dict(), opt=opt.state_dict(), seen=seen, classes=cfg['classes'], chars=cfg['chars']), ck + '.tmp'); os.replace(ck + '.tmp', ck)
if seen < GOAL:
    it = iter(torch.utils.data.DataLoader(Lines(1 + seen), batch_size=None, num_workers=2 if gpu else 0)); t0 = t1 = time.time(); s0 = seen; run = None; k = 0; m.train()
    while seen < GOAL:
        X, W, Y = (z.to(dev, non_blocking=True) for z in next(it)); p = seen / GOAL
        for g in opt.param_groups: g['lr'] = 3e-3 * min(1., (seen - s0 + BS) / (100 * BS), p / .05 + .05) * (.02 + .98 * .5 * (1 + math.cos(math.pi * p)))
        o = m(X).float(); n = Y.shape[1] + 1; ix = W.unsqueeze(-1)
        z = torch.zeros(len(X), n, o.shape[-1], device=dev).scatter_add(1, ix.expand_as(o), o) / torch.zeros(len(X), n, 1, device=dev).scatter_add(1, ix, torch.ones_like(o[..., :1])).clamp(min=1)
        l = F.cross_entropy(z[:, 1:].reshape(-1, o.shape[-1]), Y.reshape(-1), ignore_index=-100)
        opt.zero_grad(); l.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(), 1.); opt.step(); seen += BS; k += 1; run = l.item() if run is None else .98 * run + .02 * l.item()
        if k % 100 == 0 or seen >= GOAL:
            r = (seen - s0) / (time.time() - t0); print(f'{seen:>9,} / {GOAL:,} lines   loss {run:.4f}   {r:,.0f} lines a second   about {max(0, GOAL - seen) / r / 60:.0f} min left', flush=True)
        if time.time() - t1 > 60: save(); t1 = time.time()
    save()
print('training is finished')
# the published file: ONNX, which runs in Python, Java and the browser
m = m.cpu().eval(); x = torch.randint(3, len(cfg['chars']), (2, 40)); x[1, 30:] = 0
torch.onnx.export(m, (x,), f'{a.work}/out/model.onnx', input_names=['chars'], output_names=['scores'], dynamic_axes={'chars': {0: 'lines', 1: 'length'}, 'scores': {0: 'lines', 1: 'length'}}, opset_version=17, dynamo=False)
import onnxruntime as ort
from safetensors.torch import save_file
save_file({k: v.contiguous() for k, v in m.state_dict().items()}, f'{a.work}/out/model.safetensors')
s = ort.InferenceSession(f'{a.work}/out/model.onnx', providers=['CPUExecutionProvider']); x = torch.randint(3, len(cfg['chars']), (5, 97)); x[2:, 60:] = 0
with torch.no_grad(): d = float((m(x) - torch.from_numpy(s.run(None, {'chars': x.numpy()})[0]))[x > 0].abs().max())
assert d < 1e-3, f'the ONNX file does not match the model ({d})'; print(f'model.onnx written, largest difference from the trained model {d:.6f}')
