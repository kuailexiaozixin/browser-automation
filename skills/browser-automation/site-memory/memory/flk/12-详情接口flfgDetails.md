---
name: flk 详情接口 flfgDetails
summary: GET /law-search/search/flfgDetails?bbbs= 匿名200，data含14字段（bbbs/ossFile/xgwj/lsyg/xgzl/flfg/flxz/zdjgName/gbrq/sxrq/title/sxx/content/xfFlag）；title/flxz/日期/时效直接可读
tags: [flk, npc, flfgDetails, 详情接口, bbbs]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15（宪法1982，bbbs=2c909fdd...eb80037）；全网调研（cn-law-hub）。

## 站点事实

- `GET https://flk.npc.gov.cn/law-search/search/flfgDetails?bbbs=<bbbs>` 匿名 200、`code:200`。
- 本轮实测 `data` **14 字段**：`bbbs`/`ossFile`/`xgwj`（相关文件，本轮0）/`lsyg`（历史沿革）/`xgzl`（相关材料）/`flfg`/`flxz`（分类=宪法）/`zdjgName`（全国人民代表大会）/`gbrq`/`sxrq`/`title`/`sxx`/`content`/`xfFlag`。
- 比调研多出的字段：`lsyg`（历史沿革）、`flfg`、`xfFlag`（宪法标志？本轮宪法有值）——记录待解读，不臆测语义。
- 正文两条路：`data.content`（章条树，13 篇）或签名下载（15 篇）；**不要用 ossFile 路径直接 GET**（14 篇墓碑）。

## 界面定位

- 对应详情页 `/detail?id=<bbbs>`（SPA），接口直达取数优先。

## 会话与凭据

- 匿名。

## 交互流程

1. list 拿 bbbs → flfgDetails 取元数据 + content 树。
2. 需要原文件走 download/pc（15 篇）。

## 七件套取证

- GET + base64 落盘；列 dataKeys 确认结构。

## 复核记录

- 2026-12-15：宪法详情 14 字段、ossFile 6 键、content.children=7。valid。
