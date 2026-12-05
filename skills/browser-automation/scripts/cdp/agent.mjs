#!/usr/bin/env node
/**
 * agent.mjs - 多 agent daemon 的客户端（每个 agent 带自己的 owner 标识）。
 *
 * 每条命令都带 --owner，子 agent 必须显式指定自己的 owner（否则会撞到默认 owner）。
 * 通过 daemon 的本地 IPC 发命令；daemon 未启动时自动 start（可选）。
 *
 * 用法（owner 也可用环境变量 BA_OWNER 提供）：
 *   node agent.mjs register                    --owner A
 *   node agent.mjs new-tab <url>               --owner A
 *   node agent.mjs list                        --owner A
 *   node agent.mjs select <targetId>           --owner A
 *   node agent.mjs eval <表达式>               --owner A
 *   node agent.mjs exec <method> '<params-json>' --owner A
 *   node agent.mjs events                      --owner A
 *   node agent.mjs release                     --owner A
 *   node agent.mjs status                      （无需 owner）
 *   node agent.mjs ensure [--host H] [--port P]   （确保 daemon 已启动）
 */
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import http from 'node:http';
import crypto from 'node:crypto';
import os from 'node:os';
import fs from 'node:fs';
import { parseArgs } from './cdp.mjs';

const SELF = fileURLToPath(import.meta.url);
const DAEMON = path.join(path.dirname(SELF), 'daemon.mjs');
const ROOT = path.dirname(path.dirname(path.dirname(SELF)));
const STATE = path.join(os.tmpdir(), 'browser-automation-daemon-' +
  crypto.createHash('sha1').update(ROOT).digest('hex').slice(0, 10) + '.json');

function readState() {
  try { return JSON.parse(fs.readFileSync(STATE, 'utf8')); } catch { return null; }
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
    req.setTimeout(15000, () => req.destroy(new Error('rpc 超时')));
    req.write(body);
    req.end();
  });
}

function print(out) { console.log(JSON.stringify(out, null, 2)); }

async function main() {
  const [cmd, ...rest] = process.argv.slice(2);
  const { opts, pos } = parseArgs(rest);
  const owner = opts.owner || process.env.BA_OWNER || null;

  if (cmd === 'ensure') {
    const r = spawnSync(process.execPath, [DAEMON, 'start', '--host', opts.host || '127.0.0.1',
      '--port', String(opts.port || 9222), '--idle', String(opts.idle || 1800), '--forget', String(opts.forget || 86400)],
      { encoding: 'utf8' });
    process.stdout.write(r.stdout || '');
    if (r.stderr) process.stderr.write(r.stderr);
    return;
  }
  if (cmd === 'status') {
    const r = spawnSync(process.execPath, [DAEMON, 'status'], { encoding: 'utf8' });
    process.stdout.write(r.stdout || '');
    return;
  }

  const state = readState();
  if (!state) { console.error('ERR daemon 未启动，请先运行: node agent.mjs ensure --port <调试端口>'); process.exitCode = 1; return; }

  let input;
  switch (cmd) {
    case 'register': input = { cmd: 'register', owner }; break;
    case 'new-tab': input = { cmd: 'new_tab', owner, url: pos[0] || 'about:blank' }; break;
    case 'attach': input = { cmd: 'attach', owner, targetId: opts.targetId || null, urlKey: opts.urlKey || pos[0] || null, force: !!opts.force }; break;
    case 'list': input = { cmd: 'list', owner }; break;
    case 'select': input = { cmd: 'select', owner, targetId: pos[0] }; break;
    case 'eval': {
      const expression = pos.join(' ');
      input = { cmd: 'exec', owner, method: 'Runtime.evaluate',
        params: { expression, returnByValue: true, awaitPromise: true } };
      break;
    }
    case 'exec': input = { cmd: 'exec', owner, method: pos[0], params: pos[1] ? JSON.parse(pos[1]) : {} }; break;
    case 'events': input = { cmd: 'events', owner }; break;
    case 'release': input = { cmd: 'release', owner }; break;
    default: console.log('用法: agent.mjs ensure|register|new-tab|attach|list|select|eval|exec|events|release|status [--owner A] [--url-key K] [--target-id ID] [--force]'); return;
  }

  try {
    const out = await rpc(state, input);
    if (!out.ok) { console.error('ERR', out.error); process.exitCode = 1; return; }
    if (cmd === 'eval') {
      const r = out.data;
      if (r?.exceptionDetails) { console.error('ERR evaluate:', r.exceptionDetails.text || 'exception'); process.exitCode = 1; return; }
      print(r?.result?.value ?? r);
    } else {
      print(out.data);
    }
  } catch (e) { console.error('ERR', e.message); process.exitCode = 1; }
}

main().catch((e) => { console.error('ERR', e.message); process.exitCode = 1; });
