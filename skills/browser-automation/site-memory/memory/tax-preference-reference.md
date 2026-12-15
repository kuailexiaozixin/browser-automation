---
name: 减免税政策代码目录 chinatax n810346
summary: 栏目页有 xlsx 直链（每月更新、8 位代码）；定级以目录文件为准直链在纳税服务栏目页
tags: [preference, chinatax, playwright-cli, 减免税]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 实测，2026-12-05（playwright-cli 复用本地 Edge）。

## 站点事实
- 栏目页 `https://www.chinatax.gov.cn/chinatax/n810346/index.html`（纳税服务）上有「减免税政策代码目录」直链（xlsx，每月更新，8 位减免性质代码）。
- 定级以目录文件行内字段（代码/名称/适用范围）为准，不以栏目标题代替。
- xlsx 为文件下载，页内只有直链；取数在浏览器上下文取直链后读文件。

## 界面定位
| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| 目录直链 | link 文本「减免税政策代码目录」 | 无已验 id（文本定位） | 无 | 主文档，count≥1 | 栏目页链接区扫描 |
| 栏目标题 | 文本「纳税服务_国家税务总局」 | 无 | 无 | 主文档 | — |
| 等待条件 | 等链接区出现 | `domcontentloaded`+短等 | — | — | 重访栏目页 |

## 会话与凭据
- 登录探针：栏目页含「减免税政策代码目录」链接即匿名可用；同域 `chinatax` cookie 名单见 `chinatax/18-cookie与登录探针.md`（含 HttpOnly `bm29000002`），本篇只记直链。
- 获取方式：页面上下文取 `href` 直链，再读 xlsx 行内字段；不以页面文本冒充目录内容。
- 不做：不写 cookie 值；目录版本以文件内字段与更新时间为准。

## 交互流程
- 开栏目页 → 按文本定位目录直链 → 取 `href` → 读 xlsx 行内字段定级 → 记录文件版本行。
- 失败分诊：链接 absent→重访栏目页核链接区；文件为空→等更新窗口，不以旧文件冒充最新。
- 限速：单次取链，低频。

## 七件套取证
- 接口与计数→`playwright-cli run-code` 页面上下文 `fetch`；元素→snapshot 语义定位 + 页面求值核 `count()`；cookie 名单→`page.context().cookies()`（只记名称/标志）。证据留档：本轮未另存截图/HAR，md 只记结论数字与断言（未留档）。

**Why:** 页面可读不能推断接口可用。
**How to apply:** 接口直达优先，UI 路径作回退；遇登录/挑战页停手标记受阻，不绕过风控。

## 复核记录 2026-12-05

栏目页可达，目录直链指向 `c102373/.../5346407b83b743fea51a4af9d2dc125c.xlsx`（与企业所得税申报事项目录并列）。结论：valid。
