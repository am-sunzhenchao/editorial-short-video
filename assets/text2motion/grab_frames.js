// CDP 逐帧抓图：window.seek(t) 定位 → Page.captureScreenshot。
// 用法: node grab_frames.js <story.html> <outdir> <duration> [fps]
// 依赖 ws 模块：优先 require('ws')，失败则自动探测 ~/.npm/_npx/*/node_modules/ws。
const { spawn } = require('child_process');
const http = require('http');
const fs = require('fs');
const os = require('os');
const path = require('path');

function loadWS() {
  try { return require('ws'); } catch (e) {}
  const base = path.join(os.homedir(), '.npm/_npx');
  try {
    for (const d of fs.readdirSync(base)) {
      const p = path.join(base, d, 'node_modules/ws');
      if (fs.existsSync(p)) return require(p);
    }
  } catch (e) {}
  console.error('未找到 ws 模块：请先 npm i ws 或确保 ~/.npm/_npx 下有缓存');
  process.exit(2);
}
const WebSocket = loadWS();

const CHROME = process.env.CHROME_PATH ||
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const HTML = process.argv[2];
const OUT = process.argv[3];
const FPS = parseFloat(process.argv[5] || '12');
const DUR = parseFloat(process.argv[4] || '8');
const PORT = 9411;
if (!HTML || !OUT) { console.error('用法: node grab_frames.js <html> <outdir> <duration> [fps]'); process.exit(1); }
fs.mkdirSync(OUT, { recursive: true });
const URL = 'file://' + path.resolve(HTML);
const get = u => new Promise((r, j) => http.get(u, x => {
  let d = ''; x.on('data', c => d += c); x.on('end', () => r(JSON.parse(d)));
}).on('error', j));

(async () => {
  const ch = spawn(CHROME, ['--headless=new', '--no-sandbox', '--disable-gpu',
    '--hide-scrollbars', `--remote-debugging-port=${PORT}`, '--window-size=920,880', URL],
    { stdio: 'ignore' });
  await new Promise(r => setTimeout(r, 2500));
  const tabs = await get(`http://127.0.0.1:${PORT}/json`);
  const page = tabs.find(t => t.type === 'page');
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise(r => ws.on('open', r));
  let id = 0; const pend = new Map();
  ws.on('message', raw => {
    const m = JSON.parse(raw);
    if (m.id && pend.has(m.id)) { pend.get(m.id)(m.result); pend.delete(m.id); }
  });
  const send = (method, params = {}) => new Promise(r => {
    const i = ++id; pend.set(i, r); ws.send(JSON.stringify({ id: i, method, params }));
  });
  await send('Runtime.evaluate', { expression: 'window.__ready' });
  const N = Math.ceil(DUR * FPS);
  for (let k = 0; k < N; k++) {
    const t = k / FPS;
    await send('Runtime.evaluate', { expression: `window.seek(${t})` });
    const shot = await send('Page.captureScreenshot', { format: 'png' });
    fs.writeFileSync(`${OUT}/f${String(k).padStart(4, '0')}.png`, Buffer.from(shot.data, 'base64'));
  }
  console.log('grabbed', N, 'frames');
  ws.close(); ch.kill();
})().catch(e => { console.error(e); process.exit(1); });
