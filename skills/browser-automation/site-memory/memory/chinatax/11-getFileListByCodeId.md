---
name: 税务总局 getFileListByCodeId 分类清单
summary: POST www.chinatax.gov.cn/getFileListByCodeId（表单体codeId/channelId/page/size，page从1起）→code200/results.data.{page,rows,channelId,total,results}；channelId必填且须正确，空值触发ES parsing_exception(code500)
tags: [国家税务总局, chinatax, getFileListByCodeId, 分类清单, channelId]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；全网调研（cn-law-hub、一言即诺、腾讯云）。

## 站点事实

- **接口**：`POST https://www.chinatax.gov.cn/getFileListByCodeId`，**表单体**（application/x-www-form-urlencoded）：`codeId=<栏目码>&channelId=<32位hex>&page=<1起>&size=<每页>`。
- 本轮实测成功（`codeId=c100011&channelId=0ac34e96...&page=1&size=10`）：`code:200`、`results.data` 含 `{page:1, rows:10, channelId, total:87, results[]}`、results 10 条。
- **channelId 必填且必须正确**：本轮用空 channelId + json body 返回 `code:500` + ES `parsing_exception`：`[terms] query does not support [domainMetaList.resultList.codeId]`——channelId 空会触发底层查询异常，不是数据为空。
- **body 形态**：现有主库记"表单体"，调研 cn-law-hub 用 json body（Content-Type application/json）——两种都见过；本轮表单体成功、json+空channelId失败，说明关键在 channelId 而非 body 形态，推荐表单体。
- 元信息在 `domainMetaList[].resultList[]`（"成文日期"用于按年份过滤），列表项含 `titleHtml`/`url`/`publishedTimeStr`（调研）。
- 数据按成文日期倒序；翻页遇非目标年份可终止（但见 16 篇"早停漏数据"陷阱）。

## 界面定位

- 栏目列表页（如 `/zcfgk/c100011/listflfg.html`）本轮实测 404 但 body 非空（含 channelId 字样）——页面路径已变，channelId 改从 search5 命中取（12 篇）。

## 会话与凭据

- 匿名可读；Referer 建议带 fgk 首页（调研）。

## 交互流程

分类清单工作流：1) search5 带 label 取一条命中 → 2) 读其 channelId（12 篇）→ 3) POST getFileListByCodeId（表单体，page 从1）→ 4) 取 results.data.results/total → 5) domainMetaList 读成文日期按年筛 → 6) 翻页。

## 七件套取证

- `run-code` fetch 表单体 + base64 落盘（22 篇）；错误态 head 含 parsing_exception 即判 channelId 问题。

## 复核记录

- 2026-12-15：成功样本（total87/n10）、空channelId的ES异常、表单体可用均实测确认。valid。
