---
name: GitHub 案例库导航
summary: GitHub 细节点案例库索引，32 篇正文按双路径(网页/API)/Search搜索族/Read读取族/限流/认证/RAW/GraphQL/DOM/合规/取证方法组织
tags: [GitHub, 案例库, Search, Read, 索引]
kind: context
noteTypes: [context]
---

来源：browser-automation 七件套真机实测，2026-12-16（扩展通道 msedge + gh token），早期精炼手册内容融入本库；全网调研（GitHub 官方 REST/GraphQL/Search 限流文档）。

## 站点一句话

GitHub 取数分**网页**与 **API** 两条独立路径：网页（github.com）登录态可读仓库/README/文件；API（api.github.com）匿名 60/h、token 5000/h、GraphQL 5000点/h、Search 独立限流。**本轮推翻早期"匿名 API 403 限流"断言**——那是时点状态（remaining=0），非站点能力。取数又分 **Search**（找仓库/代码/Issue/提交/用户）与 **Read**（读目录树/文件内容/RAW/GraphQL），两族端点与限流各异。

## 环境实况（本轮实测）

- gh 登录：kuailexiaozixin，scopes `gist/read:org/repo/workflow`；限流匿名 core 60/search 10，登录 core **5000**/search 30/graphql 5000点。
- 以实测为准，易变数字不写死；完整端点行为见各篇。

## 文档导航（32 篇：01-04 总览、05-12 Search、13-20 Read、21-22 合规与取证、23-32 深挖端点族）

| 篇 | 文档 | 何时读 |
|---|---|---|
| 01 | [站点与双路径](01-站点与双路径.md) | 初识网页/API 分工 |
| 02 | [认证与token](02-认证与token.md) | 判断登录态与 scopes |
| 03 | [限流体系](03-限流体系.md) | 遇到 403/429 时 |
| 04 | [REST通用约定](04-REST通用约定.md) | 调 API 前看通用约定 |
| 05 | [Search总览](05-Search总览.md) | 找东西先分流 |
| 06 | [搜索仓库](06-搜索仓库.md) | 按名/限定符找仓库 |
| 07 | [搜索代码](07-搜索代码.md) | 在文件内搜文本 |
| 08 | [搜索Issue与PR](08-搜索Issue与PR.md) | 找问题/合并请求 |
| 09 | [搜索提交](09-搜索提交.md) | 按提交信息找 commit |
| 10 | [搜索用户与组织](10-搜索用户与组织.md) | 找账号 |
| 11 | [搜索限定符与分页](11-搜索限定符与分页.md) | 精确收窄与翻页 |
| 12 | [搜索排序与高亮](12-搜索排序与高亮.md) | 排序与 text-match |
| 13 | [Read总览](13-Read总览.md) | 读取路径全貌 |
| 14 | [contents目录与文件](14-contents目录与文件.md) | 列目录/取单文件 |
| 15 | [git-trees递归树](15-git-trees递归树.md) | 递归/引用取树 |
| 16 | [RAW正文直取](16-RAW正文直取.md) | 取纯文件内容 |
| 17 | [GraphQL读取](17-GraphQL读取.md) | 一次取多资源 |
| 18 | [README读取](18-README读取.md) | 网页/API 读 README |
| 19 | [仓库元信息与列表](19-仓库元信息与列表.md) | 取元信息/列仓库 |
| 20 | [分支标签与提交](20-分支标签与提交.md) | 取 refs/commit 历史 |
| 21 | [错误诊断与合规](21-错误诊断与合规.md) | 失败分诊/边界 |
| 22 | [七件套取证方法](22-七件套取证方法.md) | 命令形态与纪律 |
| 深挖·速率 | [23-速率查询rate-limit](23-速率查询rate-limit.md) | rate_limit 不耗额度/reset epoch |
| 深挖·Releases | [24-Releases读取](24-Releases读取.md) | latest/by tag/assets/immutable |
| 深挖·compare | [25-compare比较](25-compare比较.md) | ahead_by/files[]/patch 统一diff |
| 深挖·Actions | [26-Actions读取](26-Actions读取.md) | workflows/runs/artifacts 302 |
| 深挖·归档 | [27-归档下载与raw-CDN](27-归档下载与raw-CDN.md) | codeload/raw.githubusercontent |
| 深挖·Gist | [28-Gist读取](28-Gist读取.md) | files对象/raw_url/truncated |
| 深挖·Events | [29-Events活动流](29-Events活动流.md) | 延迟30s-6h/type.payload |
| 深挖·统计 | [30-贡献者与语言统计](30-贡献者与语言统计.md) | languages字节/stats 202 |
| 深挖·git-refs | [31-git-refs与markdown端点](31-git-refs与markdown端点.md) | 轻量tag/POST markdown text-html |
| 深挖·诊断 | [32-深挖错误诊断与端点选择器](32-深挖错误诊断与端点选择器.md) | 端点选择器/302·410·202 |

## 取证口径

网页用扩展通道 `attach --extension=msedge`（避 cdp、不下载浏览器）；API 用 `gh api` / curl + token，读 `x-ratelimit-*` 响应头；大回执落盘解码，不在终端直打。遇限流停手等重置，不循环换方式重试。
