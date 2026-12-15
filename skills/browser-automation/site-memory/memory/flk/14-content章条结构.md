---
name: flk content章条结构
summary: flfgDetails.data.content是树节点{id,parentId,title,index,children}，本轮宪法content.children=7（对应7章），逐层children构成章-节-条结构，可按index排序拼正文
tags: [flk, npc, content, 章条结构, 树, index]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；全网调研（cn-law-hub content.children）。

## 站点事实

- `flfgDetails.data.content` 是树节点，键 `{id,parentId,title,index,children}`：
  - 本轮宪法 `content.children` = 7（对应"第一章 总则"…"第七章 附则"7 章），首页 DOM 也显示这 7 章目录。
  - 每个 child 再带 `children`（节/条），`index` 用于排序，`parentId` 指向父节点。
- 拼正文：递归遍历 content 树，按 index 排序，取各节点 title + 条文内容（条文文本在更深节点或另有字段，需实测具体法确认——本轮只确认树骨架）。
- 调研（cn-law-hub）：`content.children` 即法规结构化内容，配合 ossFile 文件版使用。

## 界面定位

- 详情页正文区按章条渲染，对应 content 树。

## 会话与凭据

- 匿名。

## 交互流程

1. flfgDetails 取 content。
2. 递归 children + index 排序拼章条目录/正文。
3. 完整正文以 download 文件版为准（content 树可能只结构化标题）。

## 七件套取证

- base64 回执记 content 根节点 keys + children 数。

## 复核记录

- 2026-12-15：宪法 content.children=7、树键确认。valid（树骨架，条文细节标待深挖）。
