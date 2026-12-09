---
name: 本机浏览器自动化环境配置（Edge 扩展通道）
summary: Edge 扩展通道已实测连通（2026-12-08）；python 命令修复方式、PLAYWRIGHT_BROWSERS_PATH 落点与扩展会话用法，供后续会话直接复用
tags: [Edge, playwright-cli, extension, PLAYWRIGHT_BROWSERS_PATH, python, PATH]
kind: reference
noteTypes: [reference]
---

来源：本机配置与连通性实测，2026-12-08。

## 环境事实

- <b>Playwright 浏览器落点</b>：用户级环境变量 <code>PLAYWRIGHT_BROWSERS_PATH=D:\PlaywrightBrowsers</code> 已持久化，目录已建；后续 <code>playwright install</code> 自动落此目录（本次按要求未执行安装，目录为空）。
- <b>python 命令修复</b>：真实解释器在 <code>D:\Python\cpython-3.13.18-windows-x86_64-none</code>（Python 3.13.18）。已把该目录与其 <code>Scripts</code> 子目录置于用户 PATH 最前，并补 <code>python.exe</code> 同源 <code>python3.exe</code> 副本；<code>python</code>/<code>python3</code> 不再被 Microsoft Store 占位符遮蔽。已打开的终端/进程需重启或重新登录才感知新 PATH。
- <b>七件套</b>：Python playwright 1.65.3、<code>@playwright/cli@0.1.25</code>、<code>@playwright/mcp@0.0.86</code>、<code>@playwright/test@1.65.2</code>、<code>chrome-devtools-mcp@1.15.0</code> 均已全局安装并复检 <code>installed=true</code>；Playwright Agents 就绪；subskills 镜像 current、无漂移。
- <b>Extension</b>：已装于 Edge Default 配置（扩展 ID <code>mmlmfjhmonkocbjadbfplnigmagldckm</code>），token 已配置为用户级环境变量 <code>PLAYWRIGHT_MCP_EXTENSION_TOKEN</code>（43 字符，原文不入库）。

## 连接与收尾（实测口径）

- 连接：<code>playwright-cli attach --extension=msedge --session=conntest --no-tab-group</code>；后续命令均带 <code>-s=conntest</code>。
- 实测：<code>goto https://example.com</code> 成功，标题 <code>Example Domain</code>，控制台 0 错误。
- 收尾：<code>detach --close-tabs</code> 关测试标签并断开（Edge 本身保持运行）；终检脚本 <code>node scripts/cdp/postflight-tabs-cleanup.mjs --ext-id=mmlmfjhmonkocbjadbfplnigmagldckm --session=conntest</code> 输出 <code>{groups:0, junkLeft:0}</code> 且 exit 0，用户原有标签完好保留。

## 复验命令

```bash
python scripts/run.py detect extension   # 期望 detected=true, tokenConfigured=true
```
