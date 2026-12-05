#!/usr/bin/env node
/**
 * crypto-hook.mjs - 轻量加解密观察器（基于零依赖 CDP 薄封装）。
 *
 * 用途：逆向"加解密链路"时，观察页面调用了哪些 Web Crypto / 编码 API、
 * 传入什么、产出什么。它只做**只读观测**：包装目标函数记录入参摘要与结果摘要，
 * 不改动返回值、不替页面做加解密。用 Page.addScriptToEvaluateOnNewDocument
 * 在导航前注入，结束时移除，避免污染后续页面。
 *
 * 只用 Node 标准库 + 原生 WebSocket（经 cdp.mjs 的 CDPClient），零第三方依赖。
 *
 * 子命令：
 *   node crypto-hook.mjs list   [--host H] [--port P] [--url-key K]
 *   node crypto-hook.mjs watch  --apis <名字逗号分隔> [--trigger <表达式>] [--wait ms] [--host H] [--port P] [--url-key K]
 *
 * 说明：--apis 是页面全局可见的 crypto/编码函数路径（如 crypto.subtle.digest,
 * atob, btoa）。watch 注入包装后可选执行 --trigger 触发页面自身逻辑，再读回日志。
 * 端口、url-key、函数名一律运行时传参，不写死。
 */
import { pathToFileURL } from 'node:url';
import { connectTarget } from './cdp.mjs';

function parse(args) {
  const o = { host: '127.0.0.1', port: 9222, urlKey: null, apis: '', trigger: null, wait: 1200 };
  const val = (k) => ({ '--host': 'host', '--port': 'port', '--url-key': 'urlKey', '--apis': 'apis', '--trigger': 'trigger', '--wait': 'wait' }[k]);
  for (let i = 0; i < args.length; i++) {
    const k = val(args[i]);
    if (k) { o[k] = (k === 'port' || k === 'wait') ? Number(args[++i]) : args[++i]; }
  }
  return o;
}

// 把 "crypto.subtle.digest" 解析成挂点表达式；只支持点路径，拒绝任意代码注入。
function hookSource(apiPaths) {
  const paths = apiPaths.split(',').map(s => s.trim()).filter(Boolean)
    .filter(s => /^[A-Za-z_$][\w$]*(\.[A-Za-z_$][\w$]*)+$/.test(s));
  const lines = paths.map((p) => {
    const parts = p.split('.');
    const method = parts.pop();
    const owner = parts.join('.');
    return `try{const o=${owner};const m=o[${JSON.stringify(method)}];if(typeof m==='function'){o[${JSON.stringify(method)}]=function(){const a=[...arguments].map(x=>{try{return typeof x==='string'?x.slice(0,80):(x&&x.byteLength!=null)?('bytes:'+x.byteLength):String(x)}catch(e){return '?'}});(window.__cryptoHookLog=window.__cryptoHookLog||[]).push({api:${JSON.stringify(p)},args:a});return m.apply(this,arguments)}}}catch(e){}`;
  });
  return `(function(){window.__cryptoHookLog=[];${lines.join('')}})();`;
}

async function main() {
  const [cmd, ...rest] = process.argv.slice(2);
  const o = parse(rest);
  const conn = await connectTarget({ host: o.host, port: o.port, urlKey: o.urlKey, timeout: 10000 });
  const c = conn.client;

  if (cmd === 'list') {
    const r = await c.send('Runtime.evaluate', {
      expression: `JSON.stringify(['crypto.subtle.digest','crypto.subtle.encrypt','crypto.subtle.decrypt','crypto.subtle.sign','atob','btoa','encodeURIComponent','decodeURIComponent'].filter(p=>{try{let o=window;for(const k of p.split('.'))o=o[k];return typeof o==='function'}catch(e){return false}}))`,
      returnByValue: true,
    });
    console.log(r.result?.value || '[]');
    c.close();
    return;
  }

  if (cmd === 'watch') {
    if (!o.apis) { console.error('ERR 缺少 --apis'); c.close(); process.exitCode = 1; return; }
    await c.send('Page.enable');
    const added = await c.send('Page.addScriptToEvaluateOnNewDocument', { source: hookSource(o.apis) });
    try {
      await c.send('Page.reload', { ignoreCache: true });
      await new Promise(r => setTimeout(r, o.wait));
      if (o.trigger) {
        await c.send('Runtime.evaluate', { expression: o.trigger });
        await new Promise(r => setTimeout(r, 400));
      }
      const log = await c.send('Runtime.evaluate', { expression: 'JSON.stringify(window.__cryptoHookLog||[])', returnByValue: true });
      console.log(log.result?.value || '[]');
    } finally {
      await c.send('Page.removeScriptToEvaluateOnNewDocument', { identifier: added.identifier });
      c.close();
    }
    return;
  }

  console.error('用法: crypto-hook.mjs list|watch --apis <名字,...> [--trigger <表达式>] [--wait ms] [--host H] [--port P] [--url-key K]');
  c.close();
  process.exitCode = 1;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  main().catch(e => { console.error('ERR', e.message); process.exitCode = 1; });
}
