---
name: 中国税网 数字报 period.xml
summary: 数字报ctaxnews.net.cn无站内检索，靠整月清单/paper/pc/layout/YYYYMM/period.xml列出各日period；本轮202512实测200(text/xml,UTF-8,3753字节)，period含paper_id/period_date/front_page
tags: [中国税网, ctaxnews, 数字报, period.xml, 版面清单]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；现有精炼手册。

## 站点事实

- 数字报 `www.ctaxnews.net.cn` **无站内检索**（现有手册），取版面靠整月清单：`GET https://www.ctaxnews.net.cn/paper/pc/layout/YYYYMM/period.xml`（YYYYMM 如 202512）。
- 本轮实测 200、`text/xml`、UTF-8、3753 字节，结构：

```
<periodlist>
  <period id="01"><paper_id>1</paper_id><period_date>2025-12-01</period_date>
    <period_name>2025-12-01</period_name><front_page>node_01.html</front_page></period>
  ...
</periodlist>
```

- 每月一天一个 `period`，`front_page` 指向 `node_01.html`（当日第一版）。逐日扫版面（14 篇）。

## 界面定位

XML 文档树文本定位，无 DOM 容器；先读 period.xml 定 front_page。

## 会话与凭据

匿名可读。

## 交互流程

fetch period.xml → 正则/XML 解析 → 取各日 front_page。


## 七件套取证

`fetch period.xml` + 正则/XML 解析，base64 回执。

## 复核记录

2026-12-15：202512 period.xml 200、结构确认。valid。
