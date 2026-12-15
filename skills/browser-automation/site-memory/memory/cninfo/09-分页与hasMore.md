---
name: 巨潮资讯 分页与hasMore
summary: pageNum从1起、pageSize实测生效(给10回10)，响应hasMore布尔+totalpages总页数控制翻页；停止条件hasMore=false或已取够，勿只依赖total
tags: [巨潮资讯, cninfo, 分页, hasMore, totalpages]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；全网调研（cninf.py hasMore 循环）。

## 站点事实

- `pageNum` 从 1 起，`pageSize` 本轮实测生效（给 10 回 10、给 30 回 30；调研有"固定30"说法存在分歧，以实测为准）。
- 响应 `hasMore`（布尔）+ `totalpages`（总页数）控制翻页；早期 cninf.py 用 `while hasMore: page+=1` 循环。
- `totalAnnouncement`/`totalRecordNum` 是总数锚点（本轮 21191），但翻页停止以 `hasMore=false` 或已取够为准，勿只依赖 total。
- 大 total 时按日期段/分类收窄，避免翻 thousands 页。

## 界面定位

分页对应页面翻页控件；接口直达优先。

## 会话与凭据

匿名。

## 交互流程

pageNum=1 起 → 取 announcements[] → 看 hasMore → 继续或停；记录 totalpages 估算工作量。

## 七件套取证

逐页 fetch 对照 start/条数/hasMore；批量串行低频。

## 复核记录

2026-12-15：pageSize=10→10条、hasMore=true、totalpages 在位——实测成立。valid。
