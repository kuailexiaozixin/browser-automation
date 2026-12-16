---
name: GitHub GraphQL读取
summary: POST https://api.github.com/graphql(body{query})Bearer认证，一次查多资源；本轮查repository{name/stargazerCount/defaultBranchRef/object(expression:"main:path"){...on Blob{byteSize text}}}成功取SKILL.md正文；限流5000点/h按查询计点
tags: [GitHub, GraphQL, blob, 查询计点]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-16 + 官方 GraphQL 文档。

## 站点事实

- 端点：`POST https://api.github.com/graphql`，body `{"query":"query { ... }"}`，头 `Authorization: Bearer <token>`。
- 本轮查询：`repository(owner:"kuailexiaozixin",name:"browser-automation"){ name stargazerCount defaultBranchRef{name} object(expression:"main:skills/browser-automation/SKILL.md"){ ... on Blob { byteSize text } } }` → 成功取 repo 名/stars/分支/SKILL.md byteSize=54232 + text 正文。
- `object(expression:"<ref>:<path>")` 取文件内容（Blob.text 直接是文本、byteSize 是大小）；expression 可为 `HEAD:path`、`main:path`、`<sha>:path`。
- 限流：**5000 点/h**（用户），按查询复杂度计点（查询通常 1 点、变更 5 点）；secondary 2000 点/min。
- 优势：一次请求取多资源（REST 需多次），适合聚合读取。

## 界面定位

- 无 UI；GraphQL Explorer 是网页工具（非本库路径）。

## 会话与凭据

- 必须 token（GraphQL 无匿名）。

## 交互流程

构 query（多资源一次）→ POST → 读 data/errors → errors 非空须处理（部分成功）。

## 七件套取证

curl `-X POST -H "Authorization: Bearer $TOK" -d '{"query":"..."}' https://api.github.com/graphql`。

## 复核记录

2026-12-16：GraphQL 查 repo+Blob.text 成功。valid。
