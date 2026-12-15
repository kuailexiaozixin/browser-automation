---
name: 税务总局 search5 参数体系
summary: search5关键参数siteCode固定/searchWord单编码/pageNum实测从0起(0与1不同页)/pageSize给50实回10/orderBy5相关度1时间/label文档类型/列过滤column
tags: [国家税务总局, chinatax, search5, 参数, 分页, orderBy]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；全网调研（browse.sh、一言即诺、腾讯云）。

## 站点事实

- **必填/常用参数**（调研 + 实测）：
  - `siteCode=bm29000002` — 固定，别站 siteCode 经此接口返空（17 篇）。
  - `searchWord=<词/文号>` — UTF-8 **单编码**即可（双编码服务端自动解一次，但单编码是正解）。
  - `pageNum` — 本轮实测**从 0 起**：pageNum=0 与 =1 返回不同首条（sameAsPage0=false），total 均 6013、各 10 条。注意 browse.sh 调研写"1-indexed"，与实测不符——**以实测 0 起为准**。
  - `pageSize` — 给 20/50 都**实回 10**（接口硬上限 10），翻页靠 pageNum 递增，别被参数名骗。
  - `orderBy=5` 相关度（默认）／`=1` 按发布日期倒序。
  - `uc=1&left_right_index=0` — 站点要求的样板参数。
  - `label=<文档类型逗号串>` — 过滤权威类型（09 篇）。
  - `column=政策法规` — 顶层栏目过滤（调研）。
  - `xxgkResolveType=文字|图片`、`cwrqStart/cwrqEnd`（**实测失效**，16 篇）。
- 空格多词"任一命中"，须本地 AND 收敛（现有案例）。

## 界面定位

- 高级搜索页有"精准/模糊"切换、文件/解读分类——对应 API 的 label/column 参数。

## 会话与凭据

- 匿名，无凭据要求。

## 交互流程

参数拼装工作流：1) 固定 siteCode/uc/left_right_index → 2) searchWord 单编码 → 3) pageNum 从 0 起递增、每页按 10 条算 → 4) 需要权威类型加 label、需要时间序 orderBy=1 → 5) 日期过滤不可靠，改翻页+客户端筛（16 篇）。

## 七件套取证

- 分页验证脚本：同 searchWord 分别 pageNum=0/1 fetch，比对首条 title 与 total（本轮确认不同页）。

## 复核记录

- 2026-12-15：pageNum 0起、pageSize卡10、orderBy、单编码、日期失效均实测/调研确认；修正 browse.sh"1-indexed"为实测0起。valid。
