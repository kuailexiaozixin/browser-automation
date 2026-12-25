# 静态内容读取：不开浏览器的成本分流做法

## 判据（why，工具无关）

目标如果是**无需浏览器即可取得答案的内容**——静态内容（本地 HTML、纯文本/JSON、data URL、源码文件、无需渲染即可回答的问题），或**无需 JS 渲染、无需登录态、无 JS 挑战的公开动态 HTTP/JSON 接口（GET/POST）**——开浏览器是浪费：启动、CDP 连接、渲染每一步都有成本，且动态接口同样可直接用 HTTP 请求取回响应再解析。判据是**能不开就不开**，只有需要 JS 渲染、真实交互、登录态、JS 挑战或视觉验证时才进浏览器场景。

**分层选型（成本从低到高）**：

1. **本地文件**：直接读文件，零依赖——Python `open()` / Node `fs.readFileSync` / shell `cat`；
2. **远端 URL（静态页或公开动态 HTTP/JSON 接口）**：按运行时可用性选 HTTP 客户端（见下）；
3. **AI 友好的正文提取**：需要把网页转成干净 Markdown 时，用 Jina Reader（目标 URL 前缀 `https://r.jina.ai/`）；
4. 以上都不够（JS 渲染/登录态/交互）才开浏览器。

**HTTP 客户端选择**（本技能零依赖优先）：

- **urllib（Python 标准库，零依赖）**：`urllib.request.urlopen(url).read()`——无需安装，任何 Python 环境可用，作为默认；
- **node fetch（Node 18+ 内置，零依赖）**：`fetch(url).then(r => r.text())`——Node 环境默认；
- **curl / PowerShell Invoke-WebRequest（系统内置）**：命令行快速抓取，Windows 自带；
- **requests / httpx / httpx2 / axios**：第三方库，需安装，仅在上述内置方式不够（HTTP/2、连接池、SSE、超时默认值等）时按需选用——本技能不预装、不依赖它们。

**httpx 与 httpx2 的选择**：`httpx2` 是 Pydantic 于 2026 从 httpx 0.28.1 fork 的活跃维护版本（API 兼容、HTTP/2、SSE/WebSocket 内置、Python 3.11+）；旧 `httpx` 近期活动有限。两者 API 相同、可共存。**若确需第三方 HTTP 库，选 httpx2**（活跃维护优先），但仍以标准库 urllib / node fetch 为零依赖默认。

**为什么"能不开就不开"是判据而非偏好**：浏览器路径的每一步——启动、CDP 连接、渲染——都有真实成本，且引入更多不稳定因素（登录态、会话、渲染时序）。若目标只是回答"这个静态文档里写了什么"，读文件/抓文本就能回答，开浏览器是把简单问题复杂化。判据落在"只有需要 JS 渲染、真实交互、登录态、JS 挑战或视觉验证时才进浏览器"，把"开不开浏览器"从随手决定变成按需求类型判断。

**为什么分层选型把零依赖内置客户端放最前**：本地文件 `open()`/`fs.readFileSync`/`cat` 零依赖零启动；远端静态优先 urllib（Python 标准库）与 node fetch（Node 18+ 内置）——任何对应运行时环境都可用、无需安装。第三方 requests/httpx/axios 需安装、引入依赖面，仅在内置方式确实不够（HTTP/2、连接池、SSE）时按需引入。这样把"依赖成本"从低到高排，默认路径永远是无依赖的那条。

## 工具做法（how，命令形态）

```
# 1) 本地文件（零依赖）
python -c "print(open('page.html', encoding='utf-8').read())"
node -e "console.log(require('fs').readFileSync('page.html','utf8'))"

# 2) 远端 URL（静态页或公开动态接口）—— urllib（Python 标准库，零依赖，默认）
python -c "import urllib.request; print(urllib.request.urlopen(url, timeout=10).read().decode('utf-8','replace'))"

# 2a') 公开动态 POST JSON 接口 —— urllib
python -c "import json,urllib.request; req=urllib.request.Request(url, data=json.dumps(body).encode(), headers={'Content-Type':'application/json'}); print(urllib.request.urlopen(req, timeout=10).read().decode('utf-8','replace'))"

# 2b) node fetch（Node 18+ 内置，零依赖）
node -e "fetch(url).then(r=>r.text()).then(console.log)"

# 2c) curl / PowerShell（系统命令）
curl -sL <url>
powershell -NoProfile -Command "(Invoke-WebRequest -Uri <url>).Content"

# 3) 需要更强能力时才用第三方库（需安装，非默认）
# pip install httpx2  ->  import httpx2; httpx2.get(url).text
# pip install requests ->  import requests; requests.get(url).text
# npm install axios    ->  axios.get(url)

# 4) AI 友好正文提取（Jina Reader，把网页转 Markdown）
curl -sL "https://r.jina.ai/<目标URL>"
```

**判据补充**：Jina Reader 依赖外部服务、返回内容由服务方处理——**不把它的输出当成权威原文**，关键事实回原页核对；凭证页/内网页不走第三方 Reader。

## 来源标注

判据来自"成本分流、能不开浏览器就不开"的原则与 HTTP 客户端的分层选型，工具无关；urllib / node fetch / curl / PowerShell 均为语言运行时自带或系统内置命令，可读远端静态页；httpx2 / requests / axios 为第三方库、需安装，仅在内置方式不足时按需选用。命令参数以各工具实时帮助为准。
