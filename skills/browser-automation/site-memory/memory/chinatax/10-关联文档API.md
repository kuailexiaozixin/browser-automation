---
name: 税务总局 关联文档 API（queryManuscriptAssociation）
summary: POST www.chinatax.gov.cn/queryManuscriptAssociation（body id=<articleId>）→results[0]正文contentHtml/resList/domainMetaList + results[1]关联文档policyDocument/Interpretation/QA/Guidance；本轮增值税法实测解读10/问答2
tags: [国家税务总局, chinatax, queryManuscriptAssociation, 关联文档, contentHtml, 政策解读]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；全网调研（browse.sh fgk skill）。**这是本技能新增的关键能力——现有主库 chinatax-reference.md 未覆盖。**

## 站点事实

- **接口**：`POST https://www.chinatax.gov.cn/queryManuscriptAssociation`，表单体 `id=<articleId>`（articleId 从 search5 命中 url 的第二段 c 号取，07 篇）。**必须在 www 域，调 fgk 域会 404**（调研）。
- 本轮实测（`id=5237365` 增值税法）：`code:200`、`results.data.results[]` count=2。
- **`results[0]` 当前文档**（60+ 字段）：`contentHtml`（本轮 31751 字，完整正文 HTML）、`content`（纯文本）、`resList`（附件，本轮0）、`domainMetaList`（元数据组）、`channel`/`channelLevels`（面包屑）、`title`/`titleHtml`/`subTitle`、`publishedTime`/`publishedTimeForDate`/`publishedTimeStr`、`keywords`/`keyword`、`manuscriptId`、`redirectUrl` 等。
- **`results[1]` 关联文档**：`policyDocument`（上游母法）、`policyInterpretation`（官方解读）、`policyQA`（问答）、`policyGuidance`（指引），各为数组。本轮增值税法：`policyDocument`0 / `policyInterpretation`**10** / `policyQA`**2** / `policyGuidance`0。
- **核心价值**：法规常被"不同文档定义和解释"——解读/问答/母法只通过此接口关联，跳过它就是"引了法规却漏了适用口径"（调研称最常见的失败模式）。

## 界面定位

- 详情页底部"相关解读/政策问答"区块即这些关联，API 取更全。

## 会话与凭据

- 匿名可读（本轮 credentials:omit 200）。

## 交互流程

关联取数工作流：1) search5 命中取 url → 2) 正则提 articleId → 3) POST queryManuscriptAssociation(id) → 4) results[0].contentHtml 得正文（优于抓页面）→ 5) **遍历 results[1] 的四类关联**，逐条递归取（母法/解读/问答/指引）→ 6) 合并输出，标注效力（06 篇）。

## 七件套取证

- `run-code` 内 `fetch(BASE+'/queryManuscriptAssociation',{method:'POST',body:'id='+aid,headers:{'Content-Type':'application/x-www-form-urlencoded'}})`。

## 复核记录

- 2026-12-15：接口形态、code200、results[0/1] 结构、增值税法解读10/问答2 均实测确认——本技能新增能力。valid。
