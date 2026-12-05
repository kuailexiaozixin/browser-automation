---
name: 税屋 shui5.cn
summary: 无凭据同回挑战页、放行态可直读；站内检索与搜狗 site: 通道排序不同、非备份关系
tags: [shui5, playwright-cli, 税屋]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 实测，2026-12-05（playwright-cli 复用本地 Edge）。

## 站点事实
- 无凭据时首页/文章/`robots.txt`/不存在路径同回挑战页（200），放行靠 `acw_sc__v2` 约 60 分钟；判据看正文形态，不以状态码判可用。
- 站内 `POST /e/search/index.php` 整串匹配（空格非 AND）、`classid` 逗号多选、时间须成对、`line` 不认恒 30 行；栏目以 `shui5_columns.json`（47 栏）为据。
- 与搜狗 `site:shui5.cn` 排序不同、非备份关系，分别记录。

## 界面定位
| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| 站内搜索框 | placeholder「请输入关键词」 | `input[name="q"]` | 无 | 主文档 | 接口直达 |
| 搜索表单 | 提交动作 | `form[action*="zhannei.baidu.com/cse/site"]`（首页表单，count=1） | 无 | 主文档 | 站内接口 |
| 隐藏字段 | 无可见文本 | `input[name="show"]`、`input[name="tempid"]`、`input[name="cc"]` | 无 | 主文档 | 不直填，优先接口 |
| 等待条件 | 等标题区与正文出现 | — | — | 放行态 | 挑战页即受阻 |

## 会话与凭据
- 登录/放行探针：首页标题「税 屋——第一时间传递财税政策法规！」且含中央法规导航即放行可用；同回挑战页（验证文案）即未放行。
- cookie 名单：`acw_sc__v2`（`www.shui5.cn`，放行关键，非 HttpOnly）、`bdshare_ty`、`ssxmod_itna`/`ssxmod_itna2`（`.shui5.cn`）——只记名称，值禁入记。
- 获取方式：浏览器自然访问领放行 cookie（约 60 分钟）；失效症状=首页/文章同回挑战页；不伪造该 cookie。
- 不做：不绕验证；无放行时标记受阻，改走搜狗线索回核。

## 交互流程
- 打开首页验放行（标题+导航）→ 文章页验正文（标题含「_税 屋…」）→ 检索优先站内接口，搜狗仅作线索。
- 失效分诊：首页与文章同挑战→等放行窗口，不循环刷新；`total`/列表异常→回接口参数表逐项核（`classid`、时间成对）。
- 限速：串行访问，两路结果分别留痕。

## 七件套取证
- 接口与计数→`playwright-cli run-code` 页面上下文 `fetch`；元素→snapshot 语义定位 + 页面求值核 `count()`；cookie 名单→`page.context().cookies()`（只记名称/标志）。证据留档：本轮未另存截图/HAR，md 只记结论数字与断言（未留档）。

**Why:** 页面可读不能推断接口可用。
**How to apply:** 接口直达优先，UI 路径作回退；遇登录/挑战页停手标记受阻，不绕过风控。

## 复核记录 2026-12-05

首页与文章放行态可直读（文章样例含来源行与日期）；`acw_sc__v2` 在名单中。结论：valid。
