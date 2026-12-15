---
name: 中国税网 foundNum计数
summary: foundNum是命中总数(随索引增长)，全页恒定不随pageNo变；企业所得税3496/增值税5689/title企业所得税264；foundNum=0先查匹配域与siteID
tags: [中国税网, ctaxnews, foundNum, 计数, 总数]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15。

## 站点事实

- `foundNum` = 命中总数，与 pageNo 无关（本轮企业所得税全页恒定 3496）。
- 本轮快照：企业所得税 q=3496、增值税 q=5689、企业所得税 title=264（早期手册 3485/260，索引持续增长属正常）。
- **`foundNum=0` 分诊**：① 换匹配域（q→title/content，04 篇）；② 查 siteID（必须 2，03 篇）；③ 查 sort（非法值返空，03 篇）。
- 与 flk 不同，本站 foundNum 本轮未见随分页漂移（05 篇恒定），但数量随时间增长，以实时为准。

## 界面定位

接口顶层直接读 foundNum。

## 会话与凭据

匿名可读。

## 交互流程

批量对照读 foundNum，base64 回执。


## 七件套取证

批量对照读 foundNum，base64 回执。

## 复核记录

2026-12-15：3496/5689/264 快照确认。valid。
