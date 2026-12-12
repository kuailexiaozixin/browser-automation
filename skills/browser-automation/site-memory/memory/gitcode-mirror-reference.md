---
name: gitcode / AtomGit 镜像站访问（fasthtml-example 案例）
summary: gitcode.com（页面品牌已显示 AtomGit）的 GitHub 镜像用扩展通道 attach + 带 Edge executablePath 的 config 可达；页面 SSR 首屏仅~411字、目录树异步加载需等3秒+滚动到~3126字；CSDN 文章经 link.gitcode.com 短链302跳来
tags: [gitcode, AtomGit, 镜像站, fasthtml-example, Edge config, extension, link.gitcode.com, 异步加载]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-12（登录态 Edge，会话 csdn2），样本 `gitcode.com/gh_mirrors/fa/fasthtml-example`（经 CSDN 文章 157830452 的联盟短链跳入）。

## 站点事实

- `gitcode.com/gh_mirrors/<x>/<repo>` 是 GitHub 仓库的国内镜像（页面明确声明"你正在访问的是 https://github.com/AnswerDotAI/fasthtml-example 的镜像地址，项目实时同步，仅用于国内用户加速访问"）；`gh_mirrors/fa/fasthtml-example` = `github.com/AnswerDotAI/fasthtml-example`。
- **品牌名**：页面 `<title>` 后缀为「AtomGit」（如「fasthtml-example:基于 FastHTML 的示例应用集合项目 - AtomGit」），gitcode.com 与 AtomGit 为同一镜像体系，不要因标题不叫 CSDN 就判错站。
- **技术栈**：页面为 SSR 服务端渲染，但页面数据主要来自运行时 XHR 调独立 API 域 `web-api.gitcode.com`，**不是**靠页面内嵌 JSON 取数。框架探针两轮读数不一：2026-12-12 早轮读到 `#__nuxt`/`__NUXT__` 在位（判 Nuxt SSR），同日晚轮落盘解码干净取数得 `nextData=false / nuxtGlobal=false / vueApp=false`——以「数据来自 web-api XHR、不依赖内嵌 JSON」为稳定结论，具体框架标记随页面版本/取数时点漂移，勿写死。
- **web-api 接口族（2026-12-12 晚轮实测，登录态，均 200）**——取仓库数据的可靠通道，比读 DOM 更稳：
  - 身份：`GET web-api.gitcode.com/uc/api/v1/user/oauth/token`、`/user/oauth/userInfo`（实测返回 `username/nickname/avatar/email`，邮箱 `...noreply.gitcode` 形式）。
  - README：`GET /api/v2/projects/<repoId>/repository/readme_file?repoId=&ref=main&aigc=true&language=zh` → `{blob_id, content}`，**content 为 base64**（实测解码为「# FastHTML 示例项目」中文 README）；`aigc=true&language=zh` 触发 AI 翻译版。
  - 文件树/日志：`GET /api/v2/projects/<repoId>/repository/logs_tree?repoId=&ref=main&path=&page=1&per_page=100` → `{page_num,page_size,total,page_count,content[]}`（实测 total=38），每项含 `name/path/type/blob_id/md5/category/size`。
  - 权限与周边：`/api/v2/ac/auth?path=<repo>`、`/extend/githubRepoChangePath`、`/merge_requests/setting`、`/repository/commit_contributors_summary`、`/releases/latest/tag?view=count`、`/api/v2/topics/project/<repo>`、`/languages`、`/repository/file-list?search=<name>`、`/api/v2/projects/wl/<repo>/all_wl`；提交列表 `GET gitcode.com/__internal/repo/commits?repoId=&ref_name=main`。
  - `GET /ai-translate/.../translation-settings/effective` 实测 **403**（翻译设置需更高权限，非核心取数，留墓碑）。
  - repoId 用法：`gh_mirrors/fa/fasthtml-example` 中的 `/` 在 URL 参数里编码为 `%2F`。
- **webfetch/urllib 直取该站常超时**（实测 120s aborted）；改用 browser-automation 扩展通道 `goto` 可达。
- **异步加载是取证关键**：`goto` 后首屏 `body.innerText` 仅约 411 字（仓库头 + 镜像声明 + README 摘要），目录树尚未渲染；等待约 3 秒 + 滚动到底后增至约 3126 字，`00_game_of_life`/`01_todo_app` 等目录项与"文件/最后提交记录/最后更新时间"表格才出现。取证必须等异步渲染，不能拿首屏字数当站点全貌。
- 部分目录/提交信息被镜像站显示为字面量 `secret`（脱敏占位），不要当成真实提交内容。
- 仓库统计示例：276 次提交；Star/Fork 在镜像页显示为 0（镜像站不同步星标，访问 GitHub 原仓库看真值）。

## 界面定位

- 仓库头：`document.body.innerText` 前段含标题、`中/EN`、`代码/分析/Watch/Star/Fork`、镜像声明、`main` 分支、`IDE/云体验/下载zip/Clone`。
- 目录表格：`body.innerText` 的"文件\t最后提交记录\t最后更新时间"后为逐目录三列；也可从 `<a>` 的 `innerText`/`title` 提取目录名（`^00_` 等编号目录、字母目录混排）。
- README：`README`/`项目介绍` 后的英文原文（如 "Example fasthtml applications demonstrating a range of web programming techniques"）+ `Apache-2.0` 许可证。
- 原仓库链接：页面含 3 处 `https://github.com/AnswerDotAI/fasthtml-example`（"访问 GitHub"按钮等）。
- 等待条件：等目录表格或某个目录链接（如 `00_game_of_life`）出现再取数。

## 会话与凭据

- 本轮用扩展通道连接**用户日常已登录 Edge**，登录态探针：CSDN 文章页 `UserName`/`AU` cookie 在位；GitCode 镜像页访客态即可读仓库，无需登录；登录态主要影响联盟短链的 `isLogin=1` 参数与下拉体验。
- 只记 cookie **名**、不记值（凭据值禁止入记忆）。token 从用户级持久环境注入进程，不打印、不写文件。

## 交互流程（连接 + 取证工作流）

连接口径（Edge 路径坑）：
1. `playwright-cli attach --extension=msedge` 报 `"msedge" executable not found` 时，建 config `{"browser":{"launchOptions":{"executablePath":"C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"}}}`（路径用正斜杠，避免 JSON 转义坑）。
2. bash 里从用户级环境注入 token：`TOK=$(powershell -NoProfile -Command "[Environment]::GetEnvironmentVariable('PLAYWRIGHT_MCP_EXTENSION_TOKEN','User')" | tr -d '\r\n'); export PLAYWRIGHT_MCP_EXTENSION_TOKEN="$TOK"`。
3. `playwright-cli -s=<会话> attach --extension=msedge --no-tab-group --config=<config>` 连；偶发 30s 握手超时，重试一次即可。
4. 收尾 `detach --close-tabs` + postflight 全枚举终检至 `{groups:0,junkLeft:0}` exit 0。

取证口径：
1. `goto <镜像URL>` 用 `{ waitUntil: 'domcontentloaded', timeout: 60000 }`——等 `load` 会因持续加载资源超时（实测 30s 超时）。
2. 等待约 3 秒 + `window.scrollTo(0, document.body.scrollHeight)` 触发目录异步渲染，再读 `body.innerText`。
3. 短链跳转用 `page.request.get(url, { maxRedirects: 0 })` 读 `Location` 头，不必真导航。
4. 载荷回执一律 base64 单行（防折行截断）。

## 七件套取证

- 连通：`playwright-cli -s=csdn2 attach --extension=msedge --no-tab-group --config=<edge.json>`；`goto <url, waitUntil:domcontentloaded>`。
- 取数：`run-code --filename=<脚本>` 内 `page.evaluate` 读 `document.title`/`body.innerText`/`<a>` 列表/`#__nuxt`；`page.request.get(...,{maxRedirects:0})` 读短链 `Location`。
- 关键断言（2026-12-12 实测）：镜像声明在位；title 后缀 AtomGit；SSR + web-api XHR 取数（框架标记漂移）；目录异步（411→3126 字）；原仓库 3 链接；短链 `link.gitcode.com/i/eec8bc...` → 302 → 带 `from_id=157830452&from_link=eec8bc...` 的镜像 URL。
- **web-api 取数（晚轮新增）**：`goto <repo>` 后 `requests | grep web-api` 列接口族，`response-body <n>` 读现成响应；readme_file 的 content 走 base64 解码、logs_tree 读 total/content[]。大 JSON 回执先 `> raw.txt` 落盘再用解码脚本读文件，勿在终端直接打印（展示噪声会造成假读数）。
- 证据指针：本轮未另存截图/HAR（未留档）；正文与链接形态记于本篇。

## 复核记录

- 2026-12-12 早轮（登录态）：确认品牌 AtomGit、Nuxt SSR 探针、目录异步加载、`link.gitcode.com` 302 联盟链路；修正"正文 ~3200 字"为"首屏 411 字 / 异步后 ~3126 字"。
- 2026-12-12 晚轮（登录态，落盘解码）：新增 web-api 接口族（readme_file base64 / logs_tree total=38 / oauth userInfo / 周边元数据），干净取数得框架探针全 false——修正早轮 Nuxt 断言为「SSR + web-api XHR，框架标记漂移」，AI 翻译设置 403 留墓碑。valid。

## 来源标注

- 判据：DOM/正文/响应头实测；gitcode/AtomGit 为第三方镜像，内容以原 GitHub 仓库为准。
