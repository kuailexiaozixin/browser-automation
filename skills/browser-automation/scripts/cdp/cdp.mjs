#!/usr/bin/env node
/**
 * cdp.mjs - 零依赖 CDP 客户端（Node 原生 fetch + WebSocket）
 *
 * 只使用 Node 标准库与原生 JavaScript，不引入任何第三方包。
 * 提供三层能力：
 *   1) 裸发命令：client.send('Domain.method', params)
 *   2) domain 封装：const c = withDomains(client); await c.Network.enable()
 *   3) 事件订阅糖：client.on('Network.requestWillBeSent', cb) / off / 一次性退订
 * 以及交互式 REPL（子命令 repl）。
 *
 * CLI 子命令：
 *   node cdp.mjs list   [--host H] [--port P]
 *   node cdp.mjs version [--host H] [--port P]
 *   node cdp.mjs eval   <expression> [--url-key K] [--host H] [--port P] [--timeout MS]
 *   node cdp.mjs send   <Domain.method> ['<params-json>'] [--url-key K] [...]
 *   node cdp.mjs repl   [--url-key K] [...]
 *
 * 参数默认值：host=127.0.0.1, port=9222, timeout=10000ms。
 * 目标选择：--url-key 用子串匹配 url/title；不传则取第一个 type=page 的目标。
 */

import readline from 'node:readline';
import { pathToFileURL } from 'node:url';

// ---------- 参数解析 ----------
export function parseArgs(tokens) {
  const opts = { host: '127.0.0.1', port: 9222, urlKey: null, timeout: 10000, owner: null, idle: null, forget: null, targetId: null, force: false };
  const pos = [];
  const set = (k, v) => {
    if (k === 'host') opts.host = v;
    else if (k === 'port') opts.port = Number(v);
    else if (k === 'url-key') opts.urlKey = v;
    else if (k === 'timeout') opts.timeout = Number(v);
    else if (k === 'owner') opts.owner = v;
    else if (k === 'idle') opts.idle = Number(v);
    else if (k === 'forget') opts.forget = Number(v);
    else if (k === 'target-id') opts.targetId = v;
  };
  const valued = ['--host', '--port', '--url-key', '--timeout', '--owner', '--idle', '--forget', '--target-id'];
  for (let i = 0; i < tokens.length; i++) {
    const a = tokens[i];
    const eq = a.indexOf('=');
    if (a.startsWith('--') && eq > 0) {
      set(a.slice(2, eq), a.slice(eq + 1));
    } else if (a === '--force') {
      opts.force = true;
    } else if (valued.includes(a)) {
      set(a.slice(2), tokens[++i]);
    } else {
      pos.push(a);
    }
  }
  return { opts, pos };
}

async function httpJson(url, timeout) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), timeout);
  try {
    const r = await fetch(url, { signal: ctl.signal });
    if (!r.ok) throw new Error(`HTTP ${r.status} for ${url}`);
    return await r.json();
  } finally {
    clearTimeout(timer);
  }
}

// ---------- 核心客户端 ----------
export class CDPClient {
  constructor(ws, { timeout = 10000 } = {}) {
    this.ws = ws;
    this.timeout = timeout;
    this._id = 0;
    this._pending = new Map();   // id -> {resolve, reject, timer}
    this._handlers = new Map();  // event -> Set<cb>
    this._onMessage = this._onMessage.bind(this);
    ws.addEventListener('message', this._onMessage);
  }

  _onMessage(ev) {
    let msg;
    try { msg = JSON.parse(typeof ev.data === 'string' ? ev.data : String(ev.data)); }
    catch { return; }
    if (msg.id != null) {
      const p = this._pending.get(msg.id);
      if (!p) return;
      clearTimeout(p.timer);
      this._pending.delete(msg.id);
      if (msg.error) p.reject(new Error(msg.error.message || JSON.stringify(msg.error)));
      else p.resolve(msg.result);
      return;
    }
    if (msg.method) {
      const set = this._handlers.get(msg.method);
      if (set) for (const cb of [...set]) { try { cb(msg.params, msg); } catch { /* 订阅者异常不影响分发 */ } }
    }
  }

  send(method, params = {}, sessionId = null) {
    const id = ++this._id;
    const payload = { id, method, params };
    if (sessionId) payload.sessionId = sessionId;
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        this._pending.delete(id);
        reject(new Error(`CDP timeout: ${method}`));
      }, this.timeout);
      this._pending.set(id, { resolve, reject, timer });
      try { this.ws.send(JSON.stringify(payload)); }
      catch (e) { clearTimeout(timer); this._pending.delete(id); reject(e); }
    });
  }

  on(event, cb) {
    if (!this._handlers.has(event)) this._handlers.set(event, new Set());
    this._handlers.get(event).add(cb);
    return () => this.off(event, cb); // 返回一次性退订函数
  }

  once(event, cb) {
    const off = this.on(event, (params, msg) => { off(); cb(params, msg); });
    return off;
  }

  off(event, cb) {
    const set = this._handlers.get(event);
    if (set) set.delete(cb);
  }

  close() {
    try { this.ws.removeEventListener('message', this._onMessage); } catch { /* noop */ }
    try { this.ws.close(); } catch { /* noop */ }
  }
}

/** domain 封装：把未知属性当作 domain 名，返回可调用的方法代理。 */
export function withDomains(client) {
  return new Proxy(client, {
    get(target, prop) {
      if (prop in target) return Reflect.get(target, prop);
      if (typeof prop === 'symbol') return undefined;
      return new Proxy({}, {
        get(_t, method) {
          return (params = {}, sessionId = null) => target.send(`${String(prop)}.${String(method)}`, params, sessionId);
        },
      });
    },
  });
}

/** 连接到一个页面目标，返回 { ws, target, client }。 */
export async function connectTarget({ host, port, urlKey, timeout }) {
  const list = await httpJson(`http://${host}:${port}/json/list`, timeout);
  const pages = list.filter((t) => t.type === 'page');
  const chosen = urlKey
    ? pages.find((t) => (t.url || '').includes(urlKey) || (t.title || '').includes(urlKey))
    : pages[0];
  if (!chosen) throw new Error(`no page target found (url-key=${urlKey || '<none>'})`);
  if (!chosen.webSocketDebuggerUrl) throw new Error('target has no webSocketDebuggerUrl');
  const ws = new WebSocket(chosen.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error('websocket connect timeout')), timeout);
    ws.addEventListener('open', () => { clearTimeout(timer); resolve(); }, { once: true });
    ws.addEventListener('error', (e) => { clearTimeout(timer); reject(e); }, { once: true });
  });
  return { ws, target: chosen, client: new CDPClient(ws, { timeout }) };
}

// ---------- REPL ----------
export async function runRepl(client, target) {
  console.log(`Connected to: ${target.url}`);
  console.log('输入格式：Domain.method {json}  |  on <Event>  |  eval <表达式>  |  .target  |  .quit');
  const rl = readline.createInterface({ input: process.stdin, output: process.stdout, prompt: 'cdp> ' });
  for await (const raw of rl) {
    const line = raw.trim();
    if (!line) continue;
    if (line === '.quit' || line === 'quit' || line === 'exit') break;
    if (line === '.target') { console.log(JSON.stringify(target, null, 2)); continue; }
    try {
      if (line.startsWith('on ')) {
        const ev = line.slice(3).trim();
        client.on(ev, (params) => console.log('EVENT', ev, JSON.stringify(params)));
        console.log('subscribed:', ev);
        continue;
      }
      if (line.startsWith('eval ')) {
        const expr = line.slice(5);
        const r = await client.send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true });
        console.log(JSON.stringify(r?.result?.value ?? r, null, 2));
        continue;
      }
      const m = line.match(/^([A-Za-z]+\.[A-Za-z]+)\s*(.*)$/);
      if (m) {
        const params = m[2].trim() ? JSON.parse(m[2]) : {};
        const r = await client.send(m[1], params);
        console.log(JSON.stringify(r, null, 2));
        continue;
      }
      // 兜底：把输入当作在 client 作用域求值的表达式（支持 withDomains 风格）
      const wrapped = withDomains(client);
      const fn = new Function('client', `return (async () => { ${line} })()`);
      const r = await fn(wrapped);
      if (typeof r !== 'undefined') console.log(typeof r === 'string' ? r : JSON.stringify(r, null, 2));
    } catch (e) {
      console.log('ERR', e.message);
    }
  }
  rl.close();
}

// ---------- CLI ----------
function printHelp() {
  console.log(`cdp.mjs - 零依赖 CDP 客户端（原生 fetch + WebSocket）
用法：
  node cdp.mjs list   [--host H] [--port P]
  node cdp.mjs version [--host H] [--port P]
  node cdp.mjs eval   <表达式> [--url-key K] [--host H] [--port P] [--timeout MS]
  node cdp.mjs send   <Domain.method> ['<params-json>'] [--url-key K] [...]
  node cdp.mjs repl   [--url-key K] [...]
默认：host=127.0.0.1 port=9222 timeout=10000`);
}

async function main() {
  const [cmd, ...rest] = process.argv.slice(2);
  const { opts, pos } = parseArgs(rest);
  if (!cmd || cmd === 'help' || cmd === '--help' || cmd === '-h') { printHelp(); return; }

  if (cmd === 'list' || cmd === 'version') {
    const data = await httpJson(`http://${opts.host}:${opts.port}/json/${cmd}`, opts.timeout);
    const out = cmd === 'list'
      ? (Array.isArray(data) ? data.map((t) => ({ id: t.id, type: t.type, title: t.title, url: t.url })) : data)
      : data;
    console.log(JSON.stringify(out, null, 2));
    return;
  }

  const conn = await connectTarget({ ...opts });
  try {
    if (cmd === 'eval') {
      const expression = pos.join(' ');
      if (!expression) throw new Error('eval 缺少表达式');
      const r = await conn.client.send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
      if (r?.exceptionDetails) throw new Error(r.exceptionDetails.text || 'evaluate exception');
      console.log(JSON.stringify(r?.result?.value ?? r, null, 2));
    } else if (cmd === 'send') {
      const method = pos[0];
      if (!method) throw new Error('send 缺少 Domain.method');
      const params = pos[1] ? JSON.parse(pos[1]) : {};
      const r = await conn.client.send(method, params);
      console.log(JSON.stringify(r, null, 2));
    } else if (cmd === 'repl') {
      await runRepl(conn.client, conn.target);
    } else {
      printHelp();
    }
  } finally {
    conn.client.close();
  }
}

// 作为 CLI 直接运行时才执行 main；被 import 时只导出类/函数。
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  main().catch((e) => { console.error('ERR', e.message); process.exitCode = 1; });
}
