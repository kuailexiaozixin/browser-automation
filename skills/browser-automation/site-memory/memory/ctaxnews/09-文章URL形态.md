---
name: 中国税网 文章URL形态
summary: 详情页URL形如/<栏目拼音>/YYYY-MM/DD/content_<id>.html（如csll/2023-01/18/content_1015855.html）；articleid即content_后数字；改版前三段URL缺目录500
tags: [中国税网, ctaxnews, URL形态, content_id, 栏目拼音]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；现有精炼手册。

## 站点事实

- 详情页 URL：`https://www.ctaxnews.com.cn/<栏目拼音>/YYYY-MM/DD/content_<articleid>.html`。本轮样本 `csll/2023-01/18/content_1015855.html`（csll=税收理论栏目）。
- `articleid`（Search.do 行字段）= URL 中 `content_` 后的数字，可用 Search.do 结果直接拼 URL。
- 另有 older 形态 `/other/YYYY-MM/DD/content_<id>.html`（关于我们/会员说明等"其他"栏目，调研）。
- **改版前三段 URL 缺目录** → 500（现有手册），不判为站点故障。

## 界面定位

从 Search.do 的 url 字段取直链；articleid 备用拼 URL。

## 会话与凭据

匿名可读。

## 交互流程

goto 详情页核标题/enpcontent（08 篇）；失效 URL 回检索取直链。


## 七件套取证

goto 详情页核标题/enpcontent（08 篇）。

## 复核记录

2026-12-15：csll 栏目 URL 形态、articleid 对应确认。valid。
