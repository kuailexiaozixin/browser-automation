# 爬虫（references 域索引）

本域承接"批量抓取、整站结构、反爬绕过"类需求，按**抓取生命周期**组织——每一步对应一个阶段，另有贯穿全程的保障篇、站点手册写法与轻量引擎说明。每个阶段文档独立完整，用指针互链、不重复展开。

## 生命周期七阶段（按阶段操作）

| 阶段 | 文档 | 何时读 |
|---|---|---|
| ① 分析 | [01-analysis.md](01-analysis.md) | 面对站点先分析：四问、取数手法优先级、借现成结果免逆向、静态优先 |
| ② 定规则 | [02-rules.md](02-rules.md) | 开爬前定约束：robots 合规、自适应限速、深度/域/路径边界、规范化去重 |
| ③ 搭环境 | [03-setup.md](03-setup.md) | 选工具与备会话：七件套+自带工具箱角色映射、被测服务启停、登录态复用 |
| ④ 抓取 | [04-crawl.md](04-crawl.md) | 实际抓取：持久队列、BFS/DFS、渲染自适应、会话池、两级并发、checkpoint |
| ⑤ 提取 | [05-extract.md](05-extract.md) | 取字段：选择器/Markdown/LLM 递进、多候选回退、列表详情两阶段、字段校验 |
| ⑥ 保障 | [06-resilience.md](06-resilience.md) | **贯穿全程**：请求指纹去重、错误分类退避、元素自适应、缓存、产物不覆盖、变更检测、懒加载 |
| ⑦ 验证交付 | [07-verify-deliver.md](07-verify-deliver.md) | 收尾：各步门禁、可复盘、覆盖度自检、按格式交付、留档回归 |

阶段篇按"先做什么后做什么"组织，每个主题在阶段线里只有一个归属处——需要"动手"时按阶段查。

## 站点手册（实例层）

| 条目 | 何时读 |
|---|---|

## 轻量爬虫引擎

自带工具箱 `scripts/extract/crawler.py`（经 `python scripts/run.py crawler` 调用）把通用机制封装成零依赖命令：`crawl`（队列/调度/robots/限速/去重/边界/续爬）、`retry`（错误分类退避）、`extract`（字段提取）、`store`（sqlite/dbm/shelve/json 四种存储后端）、`async`（asyncio 有界并发）、`middleware`（UA轮换/自定义头/日志责任链）。它只做 HTTP 静态抓取；需 JS 渲染/登录态的页面按 ③⑤ 交浏览器工具。

## 框架模式与替代边界（专题）

| 文档 | 何时读 |
|---|---|
| [framework-patterns.md](framework-patterns.md) | 抓取框架的通行可迁模式：三档 fetcher 升级、adaptive 重定位、readability 正文、结构化查询、auto-diff、输出格式、shell 引号规避 |

## 相关能力（跨域指针）

- 反爬/检测相关的只读自检判据见 `references/逆向/`（CDP 可检测面）；浏览器会话与登录态复用见 `浏览器自动化操作/session`。
- 自动化能力边界见 `SKILL.md` 第一项；反爬拦截的升级方向在 `06-resilience.md` 给判据。

命令形态以工具实时帮助为准；具体值（域名、选择器、延迟、端口）一律现读、不写死。