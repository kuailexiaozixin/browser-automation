---
name: flk total随分页变（计数陷阱）
summary: search/list的total不可信——企业所得税法模糊size5→total519、size10/20/100→489；须本地翻页取齐去重后自行计数，不引用接口total作总量
tags: [flk, npc, total, 计数陷阱, 分页, 去重]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；早期精炼手册已有此断言，本轮再次量化验证。

## 站点事实

- **本轮铁证**（企业所得税法，模糊检索，pageNum=1）：
  - pageSize=5 → total=519，rows=5
  - pageSize=10 → total=489，rows=10
  - pageSize=20 → total=489，rows=20
  - pageSize=100 → total=489，rows=100
- `total` 随 pageSize/pageNum 变化（size5 的 519 ≠ 其余 489），说明接口 total 不是稳定的全量计数（疑与去重/分词统计口径有关）。
- **结论**：取某主题全部法规须本地翻页取齐 rows → 按 bbbs 去重 → 自行计数；不引用接口 total 当总量（现有主库核心断言，本轮确认）。

## 界面定位

- 类别计数块（「法律305」等）是聚合口径，与检索 total 不同源（05 篇）。

## 会话与凭据

- 匿名。

## 交互流程

1. 固定 pageSize=100（实测可用）逐页取 rows。
2. 每页 rows 按 bbbs 去重累积。
3. rows 数小于 pageSize 或重复率骤增时停，本地计数为准。

## 七件套取证

- 循环 POST 不同 pageSize/pageNum，base64 回执记录 total 与 rows.length 对照。

## 复核记录

- 2026-12-15：企业所得税法 total 519/489/489/489 量化确认。valid（陷阱坐实）。
