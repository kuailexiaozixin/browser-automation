---
name: flk 分类树 enumData（结构修正）
summary: GET /law-search/search/enumData 的data.flfgfl是单个根对象{id,parentId,name,codeId,codeIdList,level,children}，children才是6个一级分类数组（不是顶层数组）；zdjgfl同结构机关树
tags: [flk, npc, enumData, 分类树, codeIdList, 结构修正]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；早期精炼手册。

## 站点事实

- `GET https://flk.npc.gov.cn/law-search/search/enumData` 匿名 200，`code:200`，`data` 三键：`flfgfl`（法规分类树）、`zdjgfl`（制定机关树）、`flcaStatus`（数字）。
- **本轮结构修正**：现有主库记"enumData.flfgfl 为树"，本轮进一步确认——`data.flfgfl` 是**单个根对象**（`{id,parentId,name,codeId,codeIdList,level,children}`），`children` 才是 6 个一级分类数组；`codeIdList` 字段（含自身及后代 codeId）是关键，父节点靠它聚合叶节点。`zdjgfl` 同结构。
- 本轮 `Array.isArray(data.flfgfl)` 返回 false（因为是对象不是数组）——用 `data.flfgfl.children` 遍历，别当数组直接 map。

## 界面定位

- 对应高级检索的法规分类/制定机关下拉树。

## 会话与凭据

- 匿名。

## 交互流程

1. GET enumData → 取 `data.flfgfl.children` 一级分类 → 递归 `children` 到叶节点。
2. 叶节点 `codeId` 用于 list 的 flfgCodeId/zdjgCodeId 过滤（07 篇）。

## 七件套取证

- GET + base64 落盘；递归描述对象结构（type/keys/children）确认层级。

## 复核记录

- 2026-12-15：flfgfl 根对象+children6项、zdjgfl 同构、flcaStatus 数字。valid（结构精化）。
