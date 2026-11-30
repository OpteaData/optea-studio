// Renders a reel page frame by frame, or serves a project for preview in a browser.
//
//   node studio/render.cjs frames <project-dir> <reel>                -> reels/<reel>/frames/f00000.jpg … + dur.txt
//   node studio/render.cjs stills <project-dir> <reel> 0.5,3,7.2      -> reels/<reel>/stills/ + sheet.jpg (contact sheet)
//   node studio/render.cjs serve  <project-dir> [port]                -> http://127.0.0.1:<port>/reels/<reel>/reel.html
//
// Pages are served over a local HTTP server whose root is the project. A request is answered from the project first;
// if the file is not there, from the engine:
//   /lib/brand/*  -> STUDIO_BRAND_DIR       /lib/*  -> kit/ (kit.css, kit.js, parts.js, fonts/)
//   /faces/*, /caras/*  -> STUDIO_FACES_DIR (optional library of illustrated faces)
// So a reel at reels/<reel>/reel.html links ../../lib/kit.css, and a project overrides any kit file by having its own.
// Every page defines window.DUR and a deterministic window.render(t); the duration comes from window.DUR.
// Playwright: the module named by PW, else the `playwright` package installed in this repo.
const path = require('path');
const fs = require('fs');
const http = require('http');
const { execFileSync } = require('child_process');

const [mode, projectArg, third, fourth] = process.argv.slice(2);
const ROOT = path.resolve(__dirname, '..');
const PROJECT = path.resolve(projectArg || '.');
const abs = (v, d) => { const p = v || d; return path.isAbsolute(p) ? p : path.join(ROOT, p); };
const KIT = path.join(ROOT, 'kit');
const BRAND = abs(process.env.STUDIO_BRAND_DIR, 'brand');
const FACES = abs(process.env.STUDIO_FACES_DIR, 'faces');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.cjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json',
  '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp',
  '.woff2': 'font/woff2', '.woff': 'font/woff', '.ttf': 'font/ttf', '.otf': 'font/otf', '.wav': 'audio/wav', '.mp3': 'audio/mpeg' };

function resolveFile(urlPath) {
  const rel = path.posix.normalize(decodeURIComponent(urlPath.split('?')[0])).replace(/^\/+/, '');
  const cands = [[PROJECT, rel]];
  if (rel.startsWith('lib/brand/')) cands.push([BRAND, rel.slice('lib/brand/'.length)]);
  else if (rel.startsWith('lib/')) cands.push([KIT, rel.slice('lib/'.length)]);
  for (const pre of ['faces/', 'caras/']) if (rel.startsWith(pre)) cands.push([FACES, rel.slice(pre.length)]);
  for (const [base, r] of cands) {
    const f = path.resolve(base, r);
    if (!f.startsWith(path.resolve(base) + path.sep)) continue;   // no escaping the allowed roots
    if (fs.existsSync(f) && fs.statSync(f).isFile()) return f;
  }
  return null;
}

function startServer(port = 0) {
  const server = http.createServer((req, res) => {
    const f = resolveFile(req.url);
    if (!f) { res.writeHead(404); res.end('not found'); console.log('404', req.url); return; }
    res.writeHead(200, { 'Content-Type': TYPES[path.extname(f).toLowerCase()] || 'application/octet-stream', 'Cache-Control': 'no-store' });
    fs.createReadStream(f).pipe(res);
  });
  return new Promise((ok) => server.listen(port, '127.0.0.1', () => ok(server)));
}

function playwright() {
  const local = path.join(ROOT, 'node_modules', 'playwright');
  return require(process.env.PW || (fs.existsSync(local) ? local : 'playwright'));
}

async function render(reel, stills) {
  const fps = 30;
  const dir = path.join(PROJECT, 'reels', reel);
  if (!fs.existsSync(path.join(dir, 'reel.html'))) throw new Error(`no reel.html in ${dir}`);
  const out = path.join(dir, stills ? 'stills' : 'frames');
  fs.rmSync(out, { recursive: true, force: true });
  fs.mkdirSync(out, { recursive: true });
  const server = await startServer();
  const url = `http://127.0.0.1:${server.address().port}/reels/${encodeURIComponent(reel)}/reel.html?render`;
  const b = await playwright().chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  p.on('pageerror', (e) => console.log('PAGE ERROR', e.message));
  p.on('console', (m) => { if (m.type() === 'error') console.log('CONSOLE', m.text()); });
  p.on('requestfailed', (r) => console.log('REQUEST FAILED', r.url()));
  await p.goto(url, { waitUntil: 'load' });
  await p.evaluate(() => document.fonts.ready);
  await p.waitForTimeout(600);
  const dur = await p.evaluate(() => window.DUR);
  if (!(dur > 0)) throw new Error('window.DUR is not set: does the page load vo.js and define DUR?');
  fs.writeFileSync(path.join(dir, 'dur.txt'), String(dur));
  const times = stills || Array.from({ length: Math.round(dur * fps) }, (_, i) => i / fps);
  const files = [];
  for (let i = 0; i < times.length; i++) {
    await p.evaluate((t) => window.render(t), times[i]);
    const name = stills ? `s${String(i).padStart(2, '0')}.jpg` : `f${String(i).padStart(5, '0')}.jpg`;
    await p.screenshot({ path: path.join(out, name), type: 'jpeg', quality: stills ? 80 : 93 });
    files.push(path.join(out, name));
  }
  await b.close();
  server.close();
  if (stills) {   // contact sheet, cropped to the safe-ish area, for a quick visual review
    const args = ['-v', 'error', '-y'];
    files.forEach((f) => args.push('-i', f));
    const cols = Math.min(files.length, 6);
    args.push('-filter_complex', `${files.map((_, i) => `[${i}]crop=1080:1500:0:200,scale=320:-1[v${i}]`).join(';')};${files.map((_, i) => `[v${i}]`).join('')}xstack=inputs=${files.length}:layout=${files.map((_, i) => `${(i % cols) * 320}_${Math.floor(i / cols) * 444}`).join('|')}:fill=0x0B1B33`, path.join(dir, 'sheet.jpg'));
    if (files.length > 1) execFileSync('ffmpeg', args); else fs.copyFileSync(files[0], path.join(dir, 'sheet.jpg'));
  }
  console.log('rendered', times.length, 'dur', dur, stills ? 'times ' + times.join(' ') + ' -> ' + path.join(dir, 'sheet.jpg') : '');
}

(async () => {
  if (mode === 'serve') {
    const server = await startServer(Number(third) || 8123);
    const port = server.address().port;
    const reels = fs.existsSync(path.join(PROJECT, 'reels')) ? fs.readdirSync(path.join(PROJECT, 'reels')) : [];
    console.log(`serving ${PROJECT}`);
    reels.forEach((r) => console.log(`  http://127.0.0.1:${port}/reels/${encodeURIComponent(r)}/reel.html`));
    console.log('Ctrl-C to stop.');
  } else if (mode === 'frames' || mode === 'stills') {
    const stills = mode === 'stills' ? String(fourth || '').split(',').filter(Boolean).map(Number) : null;
    if (mode === 'stills' && !stills.length) throw new Error('stills needs a comma list of seconds');
    await render(third, stills);
  } else {
    console.log('usage: node studio/render.cjs frames|stills|serve <project-dir> <reel> [seconds]');
    process.exit(2);
  }
})().catch((e) => { console.error(e.message); process.exit(1); });
