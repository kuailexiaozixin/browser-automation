#!/usr/bin/env node
/**
 * daemon.mjs - 多 agent 浏览器共享守护进程（常驻服务）。
 *
 * 设计：一个常驻进程持有到浏览器的一条 CDP 连接，多个 agent 作为不同 owner
 * 共享它；每个 owner 有自己的标签、当前标签、事件缓冲；标签有所有权，别的
 * owner 操作会报 tab-taken；空闲 owner 的标签按计时器归还/释放。
 * 只用 Node 标准库 + 原生 WebSocket，零第三方依赖。
 *
 * 子命令：
 *   node daemon.mjs start  [--host H] [--port P] [--idle 秒] [--forget 秒]
 *   node daemon.mjs stop
 *   node daemon.mjs status
 *   node daemon.mjs _serve --host H --port P --idle 秒 --forget 秒   （内部：常驻体）
 */
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import fs from 'node:fs';
import crypto from 'node:crypto';
import { spawn } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { CDPClient, parseArgs } from './cdp.mjs';

const SELF = fileURLToPath(import.meta.url);
const ROOT = path.dirname(path.dirname(path.dirname(SELF))); // 技能根
const STATE = path.join(os.tmpdir(), 'browser-automation-daemon-' +
  crypto.createHash('sha1').update(ROOT).digest('hex').slice(0, 10) + '.json');

function readState() {
  try { return JSON.parse(fs.readFileSync(STATE, 'utf8')); } catch { return null; }
}
function writeState(s) { fs.writeFileSync(STATE, JSON.stringify(s), { encoding: 'utf8' }); }
function clearState() { try { fs.unlinkSync(STATE); } catch { /* noop */ } }

async function connectBrowser({ host, port, timeout }) {
  const r = await fetch(`http://${host}:${port}/json/version`, { signal: AbortSignal.timeout(timeout) });
  if (!r.ok) throw new Error(`浏览器调试端点 HTTP ${r.status}`);
  const v = await r.json();
  if (!v.webSocketDebuggerUrl) throw new Error('浏览器未提供 webSocketDebuggerUrl');
  const ws = new WebSocket(v.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {
    const t = setTimeout(() => reject(new Error('browser websocket 连接超时')), timeout);
    ws.addEventListener('open', () => { clearTimeout(t); resolve(); }, { once: true });
    ws.addEventListener('error', (e) => { clearTimeout(t); reject(e); }, { once: true });
  });
  return new CDPClient(ws, { timeout });
}

function sleep(ms) { return new Promise((r) => setTimeout(r, ms)); }

// ---------------- 客户端管理子命令 ----------------
async function cmdStart(args) {
  const existing = readState();
  if (existing) {
    try {
      const ping = await rpc(existing, { cmd: 'ping' });
      if (ping.ok) { console.log(JSON.stringify({ ok: true, already: true, ...existing })); return; }
    } catch { /* 失效，重启 */ }
    clearState();
  }
  const { opts } = parseArgs(args);
  const child = spawn(process.execPath, [SELF, '_serve',
    '--host', opts.host, '--port', String(opts.port),
    '--idle', String(opts.idle || 1800), '--forget', String(opts.forget || 86400)],
    { detached: true, stdio: 'ignore' });
  child.unref();
  for (let i = 0; i < 40; i++) {
    await sleep(200);
    const st = readState();
    if (st) {
      try { await rpc(st, { cmd: 'ping' }); console.log(JSON.stringify({ ok: true, started: true, ...st })); return; }
      catch { /* 尚未就绪 */ }
    }
  }
  console.error('ERR daemon 启动超时');
  process.exitCode = 1;
}

async function cmdStop() {
  const st = readState();
  if (!st) { console.log(JSON.stringify({ ok: true, stopped: false, note: '无运行中的 daemon' })); return; }
  try { await rpc(st, { cmd: 'shutdown' }); } catch { /* noop */ }
  for (let i = 0; i < 20; i++) { if (!readState()) break; await sleep(100); }
  clearState();
  console.log(JSON.stringify({ ok: true, stopped: true }));
}

async function cmdStatus() {
  const st = readState();
  if (!st) { console.log(JSON.stringify({ ok: false, running: false })); return; }
  try {
    const r = await rpc(st, { cmd: 'status' });
    console.log(JSON.stringify({ ok: true, running: true, state: st, info: r.data }, null, 2));
  } catch (e) {
    console.log(JSON.stringify({ ok: false, running: false, note: e.message }));
  }
}

function rpc(state, input) {
  return new Promise((resolve, reject) => {
    const body = JSON.stringify({ ...input, token: state.token });
    const req = http.request({ host: state.host, port: state.port, path: '/cmd', method: 'POST',
      headers: { 'content-type': 'application/json', 'content-length': Buffer.byteLength(body) } }, (res) => {
      let out = '';
      res.on('data', (d) => { out += d; });
      res.on('end', () => { try { resolve(JSON.parse(out)); } catch (e) { reject(e); } });
    });
    req.on('error', reject);
    req.setTimeout(10000, () => req.destroy(new Error('rpc 超时')));
    req.write(body);
    req.end();
  });
}

// ---------------- 常驻体 ----------------
async function cmdServe(args) {
  const { opts } = parseArgs(args);
  let browser;
  try { browser = await connectBrowser({ host: opts.host, port: opts.port, timeout: 10000 }); }
  catch (e) { console.error('SERVE_ERR 连接浏览器失败:', e.message); process.exit(1); }

  const token = crypto.randomUUID();
  const owners = new Map();  // owner -> {id, lastSeen, tabs:Set, current, events:[]}
  const tabs = new Map();    // targetId -> {targetId, owner, url, sessionId}
  let shutdown = false;

  function ensureOwner(id) {
    if (!id) throw new Error('缺少 owner 标识');
    if (!owners.has(id)) owners.set(id, { id, lastSeen: Date.now(), tabs: new Set(), current: null, events: [] });
    const o = owners.get(id);
    o.lastSeen = Date.now();
    return o;
  }

  // 收集每个 session 的事件到对应 owner（per-owner events）
  browser.ws.addEventListener('message', (ev) => {
    let m; try { m = JSON.parse(typeof ev.data === 'string' ? ev.data : String(ev.data)); } catch { return; }
    if (!m.method || !m.sessionId) return;
    for (const t of tabs.values()) {
      if (t.sessionId === m.sessionId) {
        const o = owners.get(t.owner);
        if (o) { o.events.push({ method: m.method, params: m.params, at: Date.now() }); if (o.events.length > 200) o.events.shift(); }
        break;
      }
    }
  });

  async function closeTab(tid) {
    const t = tabs.get(tid);
    if (!t) return;
    try { await browser.send('Target.closeTarget', { targetId: tid }); } catch { /* noop */ }
    const o = owners.get(t.owner);
    if (o) { o.tabs.delete(tid); if (o.current === tid) o.current = null; }
    tabs.delete(tid);
  }

  async function handle(x) {
    const id = x.owner;
    switch (x.cmd) {
      case 'ping': return { pong: true, owners: owners.size, tabs: tabs.size };
      case 'register': return { owner: ensureOwner(id).id };
      case 'new_tab': {
        const o = ensureOwner(id);
        const url = x.url || 'about:blank';
        try {
          const r = await browser.send('Target.createTarget', { url });
          const tid = r.targetId;
          tabs.set(tid, { targetId: tid, owner: id, url, sessionId: null });
          o.tabs.add(tid);
          o.current = tid;
          return { targetId: tid, url, via: 'create' };
        } catch (e) {
          // 某些实现（如 Electron 固定窗口应用）不支持 createTarget。
          // 明确报错并提示改用 attach 接管现有标签，不静默吞掉。
          throw new Error(`createTarget 不可用（${e.message}）；该浏览器可能不支持新建标签，请用 attach 接管现有标签`);
        }
      }
      case 'attach': {
        // 接管一个现有 target（尤其适合不能新建标签的 Electron 应用）。
        const o = ensureOwner(id);
        let targetId = x.targetId;
        if (!targetId) {
          const r = await browser.send('Target.getTargets');
          const cand = (r.targetInfos || []).find((t) => t.type === 'page' && (!x.urlKey || (t.url || '').includes(x.urlKey)));
          if (!cand) throw new Error('未找到可接管的页面目标');
          targetId = cand.targetId;
        }
        const existing = tabs.get(targetId);
        if (existing && existing.owner !== id) {
          // 已被其它 owner 接管：按 tab-taken 处理，除非强制
          if (!x.force) throw new Error(`tab-taken: 标签已被 owner ${existing.owner} 接管`);
          const oldOwner = owners.get(existing.owner);
          if (oldOwner) { oldOwner.tabs.delete(targetId); if (oldOwner.current === targetId) oldOwner.current = null; }
        }
        let url = existing?.url;
        if (!url) {
          const r = await browser.send('Target.getTargets');
          url = (r.targetInfos || []).find((t) => t.targetId === targetId)?.url || '<unknown>';
        }
        tabs.set(targetId, { targetId, owner: id, url, sessionId: existing?.sessionId || null });
        o.tabs.add(targetId);
        o.current = targetId;
        return { targetId, url, via: 'attach' };
      }
      case 'list': {
        ensureOwner(id);
        return { tabs: [...tabs.values()].map((t) => ({ targetId: t.targetId, owner: t.owner, url: t.url, mine: t.owner === id, current: owners.get(id).current === t.targetId })) };
      }
      case 'select': {
        const o = ensureOwner(id);
        const t = tabs.get(x.targetId);
        if (!t) throw new Error('no such tab');
        if (t.owner !== id) throw new Error(`tab-taken: 标签属于 owner ${t.owner}`);
        o.current = x.targetId;
        return { current: x.targetId };
      }
      case 'exec': {
        const o = ensureOwner(id);
        const tid = x.targetId || o.current;
        if (!tid) throw new Error('无当前标签，请先 new_tab 或 select');
        const t = tabs.get(tid);
        if (!t) throw new Error('no such tab');
        if (t.owner !== id) throw new Error(`tab-taken: 标签属于 owner ${t.owner}`);
        if (!t.sessionId) {
          const a = await browser.send('Target.attachToTarget', { targetId: tid, flatten: true });
          t.sessionId = a.sessionId;
        }
        const method = x.method;
        if (!method) throw new Error('缺少 method');
        return await browser.send(method, x.params || {}, t.sessionId);
      }
      case 'events': {
        const o = ensureOwner(id);
        const evs = o.events.slice();
        o.events = [];
        return { events: evs };
      }
      case 'release': {
        const o = owners.get(id);
        if (!o) return { released: false };
        for (const tid of [...o.tabs]) await closeTab(tid);
        owners.delete(id);
        return { released: true };
      }
      case 'status': {
        return { owners: [...owners.values()].map((o) => ({ id: o.id, tabs: o.tabs.size, current: o.current, idleSec: Math.round((Date.now() - o.lastSeen) / 1000) })), tabs: tabs.size };
      }
      case 'shutdown': shutdown = true; return { shutting: true };
      default: throw new Error(`unknown cmd: ${x.cmd}`);
    }
  }

  const server = http.createServer((req, res) => {
    let body = '';
    req.on('data', (d) => { body += d; });
    req.on('end', async () => {
      let out;
      try {
        const input = JSON.parse(body || '{}');
        if (input.token !== token) throw new Error('bad token');
        out = { ok: true, data: await handle(input) };
      } catch (e) { out = { ok: false, error: e.message }; }
      res.writeHead(200, { 'content-type': 'application/json; charset=utf-8' });
      res.end(JSON.stringify(out));
    });
  });

  await new Promise((resolve, reject) => {
    server.once('error', reject);
    server.listen(0, '127.0.0.1', resolve);
  });
  const addr = server.address();
  writeState({ host: '127.0.0.1', port: addr.port, token, pid: process.pid, startedAt: new Date().toISOString(),
    browserHost: opts.host, browserPort: opts.port, idle: opts.idle, forget: opts.forget });

  // 回收计时器：空闲归还非当前标签，超时释放整个 owner
  const idleSec = Number(opts.idle) || 1800;
  const forgetSec = Number(opts.forget) || 86400;
  const timer = setInterval(async () => {
    const now = Date.now();
    for (const [id, o] of [...owners]) {
      const idle = (now - o.lastSeen) / 1000;
      if (idle > forgetSec) {
        for (const tid of [...o.tabs]) await closeTab(tid);
        owners.delete(id);
      } else if (idle > idleSec) {
        for (const tid of [...o.tabs]) if (tid !== o.current) await closeTab(tid);
      }
    }
  }, 5000);
  timer.unref();

  const stopper = setInterval(() => { if (shutdown) { clearInterval(timer); clearInterval(stopper); server.close(); browser.close(); clearState(); process.exit(0); } }, 300);
  stopper.unref();
}

async function main() {
  const [cmd, ...rest] = process.argv.slice(2);
  if (cmd === 'start') return await cmdStart(rest);
  if (cmd === 'stop') return await cmdStop();
  if (cmd === 'status') return await cmdStatus();
  if (cmd === '_serve') return await cmdServe(rest);
  console.log('用法: daemon.mjs start|stop|status [--host H] [--port P] [--idle 秒] [--forget 秒]');
}

main().catch((e) => { console.error('ERR', e.message); process.exitCode = 1; });
