---
name: flk 检索接口 search/list
summary: POST /law-search/search/list（JSON体）匿名200，响应code/msg/total/rows；宪法精确total89、企业所得税法模糊total随分页变；行含bbbs/title/gbrq/sxrq/sxx等12字段
tags: [flk, npc, search/list, 检索接口, POST]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；全网调研（cn-law-hub）。

## 站点事实

- **主检索接口** `POST https://flk.npc.gov.cn/law-search/search/list`，Content-Type: application/json，匿名 `fetch(credentials:'omit')` 实测 200。
- 请求 JSON 体（本轮验证可用）：`{searchRange,sxrq:[],gbrq:[],sxx:[],searchType,xgzlSearch:false,searchContent,orderByParam:{order:'-1',sort:''},flfgCodeId:[],zdjgCodeId:[],gbrqYear:[],pageNum,pageSize}`。
- 响应顶层：`code:200`、`msg:"查询成功"`、`total`（**不可信，见 04 篇**）、`rows[]`、`searchType`、`searchContent:null`。
- 本轮实测：宪法精确（`searchType:1`）total=89、rows 5 条；行 12 字段（03 篇）。
- 调研（2026-06 抓包）：响应体结构与本轮一致，证明接口稳定。

## 界面定位

- 对应 UI：首页/检索页的「标题/精确/模糊/高级检索」表单；接口直达优先。

## 会话与凭据

- 匿名可用，无 token/cookie 依赖。

## 交互流程

1. 同域 goto 首页建上下文。
2. `run-code` 内 POST JSON 体，base64 回执解码取 rows。
3. 标题含 `<em>` 高亮，剥标签（07 篇）；精确全称复核（08 篇）。

## 七件套取证

- `fetch(...,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(...)})` + base64 落盘。

## 复核记录

- 2026-12-15：宪法精确 total89、检索 200、字段 12。valid。
