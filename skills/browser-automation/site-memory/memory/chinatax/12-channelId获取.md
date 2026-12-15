---
name: 税务总局 channelId 获取（新法：从命中字段取）
summary: getFileListByCodeId所需channelId（32位hex）本轮实测可直接从search5命中的channelId字段取得（如0ac34e96...），比调研的"从栏目页HTML正则提取"（栏目页已404）更可靠
tags: [国家税务总局, chinatax, channelId, 从命中取, 栏目页404]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15。

## 站点事实

- `channelId` 是 getFileListByCodeId 的必填参数，32 位 hex（本轮：`0ac34e96afbb4be28844f18eef412421`）。
- **本轮新法（推荐）**：search5 命中的 `channelId` 字段**直接就是**所需的 channelId——本轮 `searchWord=税务部门规章&label=税务部门规章` 首条命中带 `channelId=0ac34e96...`，拿它调 getFileListByCodeId 成功（11 篇）。
- **调研旧法已失效**：cn-law-hub/腾讯云说"从栏目列表页 HTML 正则 `channelId = "..."` 提取"，但本轮实测栏目页 `/zcfgk/c100011/listflfg.html` 返回 **404**（body 47172 字节含 channelId 字样但非正常页）——路径已变，别再依赖正则提取栏目页。
- 注意 `channelId`（32位hex，API 用）≠ `codeId`（c100011 等栏目码）≠ url 里的 c 号（articleId）——三者不同，勿混。

## 界面定位

- 栏目页入口从首页导航/URL 取，但 channelId 值走 API 命中字段。

## 会话与凭据

- 匿名可读。

## 交互流程

channelId 获取工作流（推荐路径）：1) search5 检索加 label=<目标类型> → 2) 取首条 hit.channelId → 3) 传入 getFileListByCodeId → 4) 成功则翻页；若命中无 channelId，退而查页面源码（但栏目页可能404，标受阻）。

## 七件套取证

- `hits[0].channelId` 直接从 search5 结果 JSON 读（02/04 篇）。

## 复核记录

- 2026-12-15：从命中取 channelId 成功、栏目页404、三id区分均实测确认。valid（修正调研旧法）。
