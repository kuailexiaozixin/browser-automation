---
name: flk 时效性 sxx 编码
summary: sxx时效性码——3=有效（本轮宪法1982及全量枚举sxx[3]均为3），调研另有已修改/已废止/尚未生效对应码，具体值查enumData.flcaStatus；flxz分类/ zdjgName机关字段配套
tags: [flk, npc, sxx, 时效性, 有效, flcaStatus]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；全网调研（cn-law-hub、nigo-skills）。

## 站点事实

- `sxx`（时效性）编码：本轮实测宪法(1982)行 `sxx=3`、flfgDetails 详情 `sxx=3`，判为"有效"；全量枚举用 `sxx:[3]` 取现行有效（09 篇）。
- 调研（cn-law-hub）：`3=有效`，其它码对应"已修改/已废止/尚未生效"等，具体码值查 `enumData` 的 `flcaStatus`（本轮实测 flcaStatus 是数字）或行 `sxx`。
- nigo-skills 输出把 sxx 映射为 `sxx_text`（有效/已修改/已废止/尚未生效）——说明状态至少 4 类。
- **使用纪律**：引用法规前核对 sxx（如同税总 xxgk_aging），废止/失效版本不与现行版混用；精确检索可能返回新旧多版（如宪法1982/2018修正），按 sxx + gbrq 取现行。

## 界面定位

- 高级检索的"时效性"筛选对应 sxx 参数。

## 会话与凭据

- 匿名。

## 交互流程

1. list 用 sxx:[3] 取有效；或取全状态后本地按 sxx 分类。
2. 详情 flfgDetails 再核 sxx。
3. 引用标注时效性。

## 七件套取证

- base64 回执记 sxx 值 + title + gbrq 对照。

## 复核记录

- 2026-12-15：宪法 sxx=3、全量 sxx:[3]=17309。valid（3=有效坐实，其它码标调研）。
