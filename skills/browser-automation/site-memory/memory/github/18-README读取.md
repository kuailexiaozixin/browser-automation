---
name: GitHub README读取
summary: 网页README选择器本轮实测漂移——旧[id*=readme]/#readme全null，实际article.markdown-body/.markdown-body(3012字)；API用contents/README.md或raw；网页可读与API限流独立，网页DOM是兜底路径
tags: [GitHub, README, markdown-body, 选择器漂移, DOM]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-16，修正早期精炼手册的 README 定位断言。

## 站点事实

- **网页选择器本轮实测**：仓库页 README 在 `article.markdown-body`（textLen 3012）与 `.markdown-body`（同元素）；**旧案例的 `[id*=readme]`、`#readme` 本轮均 null**——选择器已漂移，须更新。
- 定位兜底：`find "README"` 文本定位（旧案例）；或 `article.markdown-body` 直接取正文。
- **API 路径**：`GET /repos/{o}/{r}/contents/README.md`（base64）或 raw URL（纯文本），与网页独立。
- 早期案例"raw README 403 限流"同样是时点状态（03 篇），本轮 raw 200。
- README 正文含 markdown 渲染后的纯文本（innerText），取结构化原文用 API/raw。

## 界面定位

| 语义 | CSS | 本轮 |
|---|---|---|
| README 区块 | `article.markdown-body` / `.markdown-body` | 命中，3012字 |
| 旧选择器 | `[id*=readme]` / `#readme` | **null（漂移）** |

## 会话与凭据

- 网页登录态读 DOM；API token 读 contents。

## 交互流程

网页：goto 仓库页 → `article.markdown-body` 取 innerText；API：contents/raw 取原文。两者独立判断可用性。

## 七件套取证

run-code `page.evaluate` 取 `document.querySelector('article.markdown-body').innerText`，base64 回执。

## 复核记录

2026-12-16：README 选择器漂移实测（旧 null、新命中），修正早期断言。valid。
