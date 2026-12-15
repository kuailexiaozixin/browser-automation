---
name: 中国税网 分页与start
summary: pageNo从1起，start=(pageNo-1)×20，每页20条；企业所得税page1/2/3→start0/20/40、foundNum恒定3496；翻页只改pageNo
tags: [中国税网, ctaxnews, 分页, pageNo, start]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15。

## 站点事实

- 本轮铁证（企业所得税 q）：
  - pageNo=1 → start=0、article 20 条、首条"一文了解小型微利企业所得税优惠政策"
  - pageNo=2 → start=20、20 条、首条"预缴、汇缴、清缴：企业所得税申报'三部曲'"
  - pageNo=3 → start=40、20 条、首条"享受企业所得税优惠政策，留存备查资料有何要求？"
- `start = (pageNo-1)×20`，每页固定 20 条，`foundNum` 全页恒定 3496。
- 翻页只改 `pageNo`，其余参数（q/siteID/channel/sort）保持不变。

## 界面定位

接口直达无 DOM 依赖。

## 会话与凭据

匿名可读。

## 交互流程

pageNo=1/2/3 逐页 fetch，核对 start 与 article 首条。


## 七件套取证

page1/2/3 对照脚本，base64 回执。

## 复核记录

2026-12-15：start 0/20/40、每页20条确认。valid。
