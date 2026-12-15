---
name: 巨潮资讯 seDate日期段
summary: seDate格式YYYY-MM-DD~YYYY-MM-DD，起止须都填或都不填——本轮单端留空(2026-12-01~)返回0条；缺端补界(start补2000-01-01/end补今天)
tags: [巨潮资讯, cninfo, seDate, 日期, 起止成对]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；全网调研（baostock.NET BuildQueryForm）。

## 站点事实

- `seDate` 格式 `YYYY-MM-DD~YYYY-MM-DD`（早期手册一致）。
- **本轮铁证**：`seDate=2026-12-01~`（只填起、止留空）→ `totalAnnouncement=0`、`announcements[]` 空——**单端留空返回 0 条**。
- 调研（baostock.NET）：seDate 要求"起止都填或都不填"；缺 endDate 补今天、缺 startDate 补 2000-01-01。
- 成对填写 `2026-12-01~2026-12-15` → 21191 条（本轮 szse）。
- 公告时间过滤用 `announcementTime`（epoch 毫秒，14 篇），seDate 是服务端查询条件。

## 界面定位

日期对应页面检索的起止日期框；接口直达优先。

## 会话与凭据

匿名。

## 交互流程

要按日期查→seDate 成对填；只要某日之后→止端补今天；只要某日之前→起端补早期（2000-01-01）。0 条先查是否单端留空。

## 七件套取证

fetch 对照成对/单端/空三种 seDate 的 total。

## 复核记录

2026-12-15：单端 `2026-12-01~`→0、成对→21191——实测成立。valid。
