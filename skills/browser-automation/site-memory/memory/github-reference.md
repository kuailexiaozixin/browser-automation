---
name: GitHub 仓库与 Issue 读取
summary: GitHub 仓库页与 README 可直接读；匿名 api.github.com 本轮 403 限流，可用 playwright-cli/CDP 在页面内取数
tags: [GitHub, playwright-cli, playwright-mcp, CDP, README, 限流]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套实测，2026-12-04。

## 站点事实

- 目标仓库页 `https://github.com/<owner>/<repo>` 可达，README 区块可见；DOM 中可用 `[id*=readme]` 或页面文本 "README" 定位。
- 页面内 `fetch('https://api.github.com/repos/<owner>/<repo>', {headers: {Accept: 'application/vnd.github+json'}})` 本轮返回 403，`x-ratelimit-remaining=0`。
- raw README 端点同样返回 403 限流。网页可读与 API 可读是两条独立路径；API 受限时不能声称已拿到完整 README 或 Issue 正文。

## 界面定位
| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| README 区块 | heading「README」 | `[id*=readme]`（2026-12-04 可见） | 未登记 | 仓库页主文档 | `find "README"` 文本定位 |
| 等待条件 | 等仓库页渲染完成 | — | — | 页面可读与 API 可读分开判 | 页面直读替代 API |

## 会话与凭据
- 登录探针：首页 Dashboard 出现个人仓库列表 = 已登录读态（2026-12-05 本轮首页正文含用户仓库名）；匿名 API 限流与登录态无关，须分开判。
- cookie 名称（2026-12-05 本轮页面读名）：`_octo`、`fileTreeExpanded`、`color_mode`、`cpu_bucket`、`preferred_color_mode`、`tz`、`_dd_s_v2`（只记名称）。
- 获取方式：页面上下文 `fetch` 须读响应头 `x-ratelimit-remaining`；名录用页面脚本或 `context.cookies()` 只记名称。
- 不做：不写凭据值；遇 403 限流停手，不循环换方式重试。

## 交互流程
- `goto` 仓库页 → snapshot/`find` 定 README → 页面已渲染内容直接读；需结构化数据再页面内调 API 并回读限流头。
- 失败分诊：403 且 `x-ratelimit-remaining=0`→限流停手，改页面直读或等恢复；raw 同样 403→不声称已拿正文。

## 七件套取证
- 页面→snapshot/`browser_snapshot`；API 状态与限流头→页面上下文 `fetch` 回读；Network 面板可核对 403。证据：本轮未另存截图（未留档）。

## 七件套用法

- `playwright-cli attach --extension=msedge --session=<name>` 复用本地 Edge 登录态；`goto` 仓库页后用 `snapshot` / `find "README"` 定位。
- `playwright-cli eval` 或 `run-code` 在页面上下文发 `fetch`，读取响应状态与 `x-ratelimit-remaining`。
- `playwright-mcp` 可用 `browser_navigate` / `browser_evaluate` 做等价读取；ChromeDevTools Network 可核对 403 响应头。
- 遇到 403 限流应停止重试，改用页面已渲染内容或等待限流恢复；不要循环切换请求方式。

**Why:** 匿名 API 限额与网页渲染彼此独立，单看页面可读不足以推断 API 可用。
**How to apply:** 先用 playwright-cli 读页面；需要结构化数据时在页面上下文取 API，并检查限流响应头。

## 复核记录 2026-12-04 18:24

- 仓库页与 README 仍可见；匿名 `api.github.com` 返回 403，`x-ratelimit-remaining=0`。
- raw README 同样 403 限流；网页读取与 API 读取仍应分开判断。

## 复核记录 2026-12-05（回填）

- 首页 `https://github.com/` 可达，标题「GitHub」，Dashboard 可见用户仓库列表（已登录读态）；cookie 名录已记名。匿名 API 数字沿用 2026-12-04（403、`x-ratelimit-remaining=0`），本轮未重测，标 unknown。结论：valid（首页登录读态）、unknown（API 本轮状态）。
