#!/usr/bin/env node
// Post-Flight 强制终检与清理（一命令完成，替代临时探针）
// 用法：node postflight-tabs-cleanup.mjs --ext-id=<扩展ID> [--session=taxsop] [--channel=msedge]
//       [--also-prefix=<url前缀>]…（额外待删页签的 URL 前缀，可多次）
// 行为：attach --no-tab-group → 扩展管理页上下文全枚举 → 删 junk（灰组空白页/未分组空白页/
//       非本会话遗留扩展管理页/--also-prefix 命中页）→ 复枚举 → detach --close-tabs
//       终态输出 { groups, junkLeft, removed, removeError, userTabs }；exit 0 当且仅当
//       groups=0 且 junkLeft=0 且无 removeError。用户页绝不删除；失败停手报告，禁止重试轰炸。
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const argv = process.argv.slice(2);
const args = Object.fromEntries(argv.map((a) => { const m = a.match(/^--([^=]+)(?:=(.*))?$/); return m ? [m[1], m[2] === undefined ? true : m[2]] : [a, true]; }));
const extId = args['ext-id'];
const session = args.session || 'taxsop';
const channel = args.channel || 'msedge';
const alsoPrefixes = argv.filter((a) => a.startsWith('--also-prefix=')).map((a) => a.split('=').slice(1).join('='));
if (!extId) { console.error('usage: --ext-id=<扩展ID>（由 detect/扩展安装路径给出，不写死）'); process.exit(2); }

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'pw-postflight-'));
function sh(cmdline, timeoutMs = 120000) {
  return new Promise((res) => {
    const p = spawn('cmd.exe', ['/d', '/s', '/c', cmdline], { stdio: ['ignore', 'pipe', 'pipe'], windowsHide: true });
    let out = '', err = '';
    const t = setTimeout(() => { try { p.kill(); } catch {} res({ code: 'TIMEOUT', out, err }); }, timeoutMs);
    p.stdout.on('data', (d) => out += d);
    p.stderr.on('data', (d) => err += d);
    p.on('error', (e) => { clearTimeout(t); res({ code: 'ERR ' + e.message, out, err }); });
    p.on('close', (c) => { clearTimeout(t); res({ code: c, out, err }); });
  });
}
function resultOf(r) {
  const i = (r.out || '').indexOf('### Result');
  if (i < 0) return null;
  const s = (r.out || '').slice(i + 10).trim().split('\n###')[0].trim();
  try { return JSON.parse(JSON.parse(s)); } catch { try { return JSON.parse(s); } catch { return null; } }
}

const mgmt = `chrome-extension://${extId}/manage.html`;
const f = path.join(tmp, 'probe.js');
fs.writeFileSync(f, `async page => {
  const res = await page.evaluate(async (also) => {
    const self = await chrome.tabs.getCurrent();
    const isBlank = (u) => !u || u === 'about:blank' || u === 'about:blank#blocked';
    const isExt = (u) => u.startsWith('chrome-extension://${extId}/');
    const groups = await chrome.tabGroups.query({});
    const grey = new Set(groups.filter((g) => g.color === 'grey').map((g) => g.id));
    const tabs = await chrome.tabs.query({});
    const junk = [];
    for (const t of tabs) {
      if (self && t.id === self.id) continue; // 自身不删：留给 detach --close-tabs（删了会关页丢结果）
      const u = t.url || '';
      if ((t.groupId !== -1 && grey.has(t.groupId) && isBlank(u)) || (t.groupId === -1 && isBlank(u)) || isExt(u) || also.some((p) => p && u.startsWith(p))) junk.push(t.id);
    }
    let removeError = '';
    if (junk.length) { try { await chrome.tabs.remove(junk); } catch (e) { removeError = String(e && e.message || e); } }
    const g2 = await chrome.tabGroups.query({});
    const t2 = await chrome.tabs.query({});
    const junkLeft = t2.filter((t) => { const u = t.url || ''; return t.id !== self.id && ((t.groupId !== -1 && grey.has(t.groupId) && isBlank(u)) || (t.groupId === -1 && isBlank(u)) || isExt(u) || also.some((p) => p && u.startsWith(p))); }).length;
    return { groups: g2.length, junkLeft, removed: junk.length, removeError, userTabs: t2.filter((t) => { const u = t.url || ''; return !isBlank(u) && !isExt(u); }).map((t) => (t.url || '').slice(0, 70)) };
  }, ${JSON.stringify(alsoPrefixes)});
  return JSON.stringify(res);
}
`, 'utf8');

const a = await sh(`playwright-cli -s=${session} attach --extension=${channel} --no-tab-group`);
if (String(a.code) !== '0') { console.error('ATTACH_FAILED', (a.out || '') + (a.err || '')); process.exit(1); }
const n = await sh(`playwright-cli -s=${session} tab-new ${mgmt}`);
if (String(n.code) !== '0') console.error('TABNEW_FAILED', (n.out || '') + (n.err || ''));
const r = await sh(`playwright-cli -s=${session} run-code --filename=${f}`, 120000);
const parsed = resultOf(r);
if (!parsed) console.error("RAWOUT>>>" + ((r.out||"")+(r.err||"")).slice(0, 1500));
const d = await sh(`playwright-cli -s=${session} detach --close-tabs`);
console.log(JSON.stringify({ probe: parsed, detach: String(d.code) }, null, 2));
fs.rmSync(tmp, { recursive: true, force: true });
const ok = parsed && parsed.removeError === '' && parsed.groups === 0 && parsed.junkLeft === 0 && String(d.code) === '0';
process.exit(ok ? 0 : 1);
