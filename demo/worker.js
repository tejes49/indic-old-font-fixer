// Runs the model and fontfix.py inside the browser. The text is never sent anywhere.
const ORT = 'https://cdn.jsdelivr.net/npm/onnxruntime-web@1.31.1/dist/', PY = 'https://cdn.jsdelivr.net/npm/pyodide@314.0.8/';
let ort, session, web;
async function load() {
  const [o, p] = await Promise.all([import(ORT + 'ort.wasm.min.mjs'), import(PY + 'pyodide.mjs')]);
  ort = o.InferenceSession ? o : o.default; ort.env.wasm.numThreads = 1; ort.env.wasm.wasmPaths = ORT;
  const get = async (n) => { const r = await fetch(new URL(n, self.location)); if (!r.ok) throw new Error(n + ' could not be loaded'); return new Uint8Array(await r.arrayBuffer()); };
  const names = ['fontfix.py', 'web.py', 'config.json', 'tables.json', 'krutidev_unicode/__init__.py', 'krutidev_unicode/_engine.py', 'krutidev_unicode/_tables.py'];
  const [py, model, ...files] = await Promise.all([p.loadPyodide({ indexURL: PY }), get('model.onnx'), ...names.map(get)]);
  session = await ort.InferenceSession.create(model, { executionProviders: ['wasm'] });
  py.FS.mkdirTree('/app/krutidev_unicode'); names.forEach((n, i) => py.FS.writeFile('/app/' + n, files[i]));
  py.runPython("import sys, os; os.chdir('/app'); sys.path.insert(0, '/app')"); web = py.pyimport('web');
}
async function fix(text) {
  const parts = JSON.parse(web.prepare(text)), res = new Array(parts.length), B = 64;
  const order = parts.map((_, i) => i);
  for (let s = 0; s < order.length; s += B) {
    const g = order.slice(s, s + B), M = Math.max(...g.map((i) => parts[i][0].length)), X = new BigInt64Array(g.length * M);
    g.forEach((i, r) => parts[i][0].forEach((c, k) => { X[r * M + k] = BigInt(c); }));
    const out = (await session.run({ chars: new ort.Tensor('int64', X, [g.length, M]) })).scores, C = out.dims[2], Z = out.data;
    g.forEach((i, r) => { res[i] = parts[i][1].map(([p, q]) => { const m = new Array(C).fill(0); for (let k = p; k < q; k++) for (let c = 0; c < C; c++) m[c] += Z[(r * M + k) * C + c] / (q - p); return m; }); });
    self.postMessage({ progress: Math.min(1, (s + B) / order.length) });
  }
  return JSON.parse(web.finish(JSON.stringify(res)));
}
const ready = load();
ready.then(() => self.postMessage({ ready: true }), (e) => self.postMessage({ failed: String(e.message || e) }));
let queue = ready.catch(() => {});
self.onmessage = ({ data }) => { queue = queue.then(async () => { try { self.postMessage({ id: data.id, lines: await fix(data.text) }); } catch (e) { self.postMessage({ id: data.id, error: String(e.message || e) }); } }); };
