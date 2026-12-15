---
name: flk 新旧API两代（api vs law-search）
summary: flk有两代API——旧GET /api/(page从1、id为base64、result.data结构，2022-2023资料)与新POST /law-search/search/list(bbbs为32位hex、data.rows结构，本轮实测可用)；资料混杂须辨代际勿混用
tags: [flk, npc, 新旧API, api, law-search, bbbs, base64-id]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测（新API）+ 全网调研（mdnice 2022 旧API、law-datasets 2023）。

## 站点事实

- **旧 API**（2022-2023 资料，mdnice/law-datasets）：`GET https://flk.npc.gov.cn/api/?type=flfg&...&page=1&size=10`，响应 `result.data[]` + `result.page/totalSizes`；条目 `id` 是 **base64 编码**（形如 `MmM5MDlm...`），详情 `GET /api/detail?id=<id>`，链接相对路径须拼 `https://wb.flk.npc.gov.cn`。
- **新 API**（本轮实测可用）：`POST /law-search/search/list`，响应 `code/msg/total/rows`，`bbbs` 是 **32 位 hex**（本轮 `2c909fdd...`），详情 `/law-search/search/flfgDetails?bbbs=`，下载 `/download/pc`。
- **代际辨析**：网上教程混杂两代——2024+ 的 cn-law-hub 用新 `/law-search/`，2022-2023 教程用旧 `/api/`。**本技能以新 API 为准**（本轮验证），旧 API 仅用于理解历史资料、不主动使用。
- 页面路由也有新旧：`/detail?id=<bbbs>`（新）与 `/detail2.html?id=<base64-old>`（旧，law-datasets）。

## 界面定位

- 当前站点前端走新 API；旧 API 是历史版本，页面不再使用。

## 会话与凭据

- 两代均匿名。

## 交互流程

1. 一律用新 `/law-search/*`（02/12/15 篇）。
2. 遇到旧教程的 `/api/` 或 base64 id，识别为旧代、转换思路到新 API（用标题/文号重新检索拿 bbbs）。

## 七件套取证

- 本轮实测新 API；旧 API 特征来自调研资料（标注年代）。

## 复核记录

- 2026-12-15：新 API 实测可用、旧 API 仅资料辨析。valid（代际厘清）。
