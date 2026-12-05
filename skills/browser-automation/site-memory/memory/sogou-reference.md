---
name: 搜狗移动搜索 m.sogou.com
summary: 手机端检索页须读 JSON 数据岛、旧列表锚点失效；反爬看跳转、长等待易丢页，须串行短等
tags: [sogou, playwright-cli, 数据岛]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 实测，2026-12-05（playwright-cli 复用本地 Edge）。

## 站点事实
- `https://m.sogou.com/web/searchList.jsp?keyword=`（标题「QQ浏览器搜索」），结果不在 `.vrwrap`（本轮 0），须读 `<script type="application/json">` 数据岛与正文文本。
- 岛上时间不作发布日，只作线索；`site:` 无结果第二形态 `.site-vr-none`。
- 反爬页同 200，判据看跳转（`/antispider/`、`antip=web_hd/wap_hd`）。
- 须串行限流（状态文件+熔断+最小间隔）；整页缓存 30 分钟、键不含 size。长等待后页面易被关，验证时短等并立即读岛。

## 界面定位
| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| 结果数据岛 | 非可见脚本块 | `script[type="application/json"]`（本轮 15 个） | 无 | 主文档，count≥1 | 正文文本 |
| 旧列表容器 | 无 | `.vrwrap`（本轮 0，已失效） | 无 | — | 禁作唯一锚，改数据岛 |
| 无结果块 | 无结果文本 | `.site-vr-none`（本轮 0） | 无 | 主文档 | 看正文「以下是网页…结果」 |
| 等待条件 | `domcontentloaded` 后立即读岛 | — | — | **禁止长 `waitForTimeout`** | 重连新标签短等读 |

## 会话与凭据
- 登录探针：标题「QQ浏览器搜索」且正文含结果区即匿名可用；出现 `/antispider/` 跳转即受阻。
- cookie 名单（非 HttpOnly）：`cuid`、`SUV`、`SUID`、`SNUID`、`wuid`、`front_screen_resolution`、`front_screen_dpi`、`arialoadData`——设备/统计类，不作登录判据。
- 获取方式：短等读岛；会话中断（页面被关）→重连+新标签+立即读，不在原标签长等。
- 不做：不绕反爬；受阻即标记，线索回原文站核对。

## 交互流程
- 新标签打开检索 URL（`domcontentloaded`）→ 立即读数据岛与正文 → 条目回原文站核对日期与正文。
- 串行单发，轮间留间隔；整页缓存键不含 size，换 size 须放宽间隔或绕缓存。
- 失败分诊：页面被关→短等重连；无结果块出现→换词；跳 `/antispider/`→停手冷却，不循环重试。

## 七件套取证
- 接口与计数→`playwright-cli run-code` 页面上下文 `fetch`；元素→snapshot 语义定位 + 页面求值核 `count()`；cookie 名单→`page.context().cookies()`（只记名称/标志）。证据留档：本轮未另存截图/HAR，md 只记结论数字与断言（未留档）。

**Why:** 页面可读不能推断接口可用。
**How to apply:** 接口直达优先，UI 路径作回退；遇登录/挑战页停手标记受阻，不绕过风控。

## 复核记录 2026-12-05

`site:shui5.cn 增值税`：数据岛 15 个、`.vrwrap=0`，正文含结果区文案。结论：valid（短等策略已入记）。
