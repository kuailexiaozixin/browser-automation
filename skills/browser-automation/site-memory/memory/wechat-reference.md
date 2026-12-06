---
name: 微信公众号检索（元宝 so.qq.com / mp.weixin.qq.com）
summary: 元宝 POST 主路顶层 cards 取数，须带 weixin_vertical 与 x-original-uri；直链只认 mp.weixin.qq.com 主机
tags: [wechat, soqq, playwright-cli, 公众号]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 实测，2026-12-05（playwright-cli 复用本地 Edge）。

## 站点事实
- 主路 `POST https://so.qq.com/searchweb/api/search/next-page`，体 `query/page/sp` 且 `sp.tab=weixin_vertical`，头须带 `x-original-uri`（`/iweixin?tab=weixin_article&query=...`）；综合档 `sp={}` 非同一路。
- 响应顶层 `cards`（`data.cards` 已失效）含 `mp.weixin.qq.com` 直链；垂直档不执行 `timeFilter`，日期本地筛。
- 直链白名单：主机精确 `mp.weixin.qq.com`、无端口无用户信息；跟跳只同主机。
- 正文容器 `js_content` 只提 `<p>`；GET `/isearch` 仅第三档 SSR 骨架，不作主路。

## 界面定位
| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| 首页搜索框 | placeholder「输入关键词或问题」 | `input[placeholder*="输入关键词"]`（`id/name` 为空） | 无 | 主文档，count≥1 | 接口直达（推荐） |
| 公众号卡片 | 卡片区文本 | 无已验稳定 class（以接口 `cards` 为准） | 无 | 接口响应 `cards[]` | 正文回 `mp` 页 |
| 正文容器 | 文章正文 | `#js_content`（只提 `<p>`） | 无 | `mp.weixin.qq.com` 页 | 接口摘要仅作线索 |
| 等待条件 | 等接口 200 与 `cards` 非空 | — | — | — | 先开同域页再 fetch |

## 会话与凭据
- 登录探针：接口 `ok=true` 且 `cards` 非空即垂直档可用；未登录不等于无结果，先核两枚头齐全。
- cookie 名单（`so.qq.com`）：`cuid`（**HttpOnly**，须 `context.cookies()` 读）、`SNUID`、`a_pk__02`、`a_sk__05`、`a_pk__04`、`a_sk__10`、`a_sk__07__0WEB0783R2JURDUU`——多数统计/设备类；只记名称，`cuid` 禁以页面脚本判缺失。
- 获取方式：先打开 `so.qq.com` 同域页，再带两枚头 POST；异域上下文直连易失败。
- 不做：不收异主机直链；不写 cookie 值。

## 交互流程
- 同域开 `so.qq.com` → POST（`weixin_vertical`+`x-original-uri`）→ 读顶层 `cards` → 主机白名单校验 → 回原文页提 `js_content`。
- 正文提取：打开 `cards` 里的 `mp.weixin.qq.com` 直链后，用 `python scripts/run.py page-markdown <直链> --session <s> --filter js_content`（官方 playwright-cli 通道，DOM_TO_MD 对 `<p>` 全支持；`--filter` 只留含关键词段，标题恒留）把 `#js_content` 提为 markdown；只需大纲加 `--outline`。
- 失败分诊：`ok` 非 true 或 `cards` 空→核两枚头与 `sp.tab`；直链异主机→拒收；日期错位→本地按卡片字段筛。
- 节流：串行请求，垂直档与综合档不混记口径。

## 七件套取证
- 接口与计数→`playwright-cli run-code` 页面上下文 `fetch`；元素→snapshot 语义定位 + 页面求值核 `count()`；cookie 名单→`page.context().cookies()`（只记名称/标志）。证据留档：本轮未另存截图/HAR，md 只记结论数字与断言（未留档）。

**Why:** 页面可读不能推断接口可用。
**How to apply:** 接口直达优先，UI 路径作回退；遇登录/挑战页停手标记受阻，不绕过风控。

## 复核记录 2026-12-05

企业所得税优惠/增值税样例：200、`ok=true`、`cards=28`。结论：valid。
