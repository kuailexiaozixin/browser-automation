---
name: GitHub git-refs与markdown端点
summary: GET git-refs-tags轻量tag的object.type=commit/sha直接是commit(annotated才type=tag需二次解)；POST /markdown默认返回text/html(非JSON,gh --jq报"invalid character <"),Accept:application/vnd.github.html+json才返JSON
tags: [GitHub, git-refs, 轻量tag, markdown渲染, text-html]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 真机实测，2026-12-16；全网调研（GitHub 官方 git/markdown 文档）。

## 站点事实

- `GET /repos/{owner}/{repo}/git/refs/tags` → `[{ref:"refs/tags/v1.0.0", object:{sha,type}}]`。
  - **轻量 tag**（本轮全部）`object.type="commit"`、`sha` 直接是 commit sha，可当 commit 用。
  - **annotated tag** `object.type="tag"`、`sha` 指向 tag 对象，须 `GET /git/tags/{sha}` 二次解出 commit sha 与 message/tagger。
  - 本轮实测前三条：v1.0.0→925aba9…、v1.0.1→08e5f3e…、v1.0.10→3ed8c92…，均 type=commit。
- `POST /markdown`（body `{text, mode:"markdown"|"gfm", context}`）渲染 Markdown 为 HTML。
  - **默认返回 `text/html`**（非 JSON）——本轮 gh api --jq 报 `invalid character '<' looking for beginning of value`。
  - 要 JSON 须带 `Accept: application/vnd.github.html+json`（响应 `{"data":"<html>..."}`）或用 `gh api -H "Accept: application/vnd.github.html+json"`；gfm 模式支持 @提及、#issue 引用（context 指定仓库）。

## 界面定位

- 纯 API；无页面 CSS。

## 会话与凭据

- git refs/markdown 公开可读；markdown POST 匿名可用（低额度）。本轮 gh token。

## 交互流程

要 tag 对应 commit → git/refs/tags → 判 object.type（commit 直用 / tag 二次解）→ 用 sha 做 compare 或读 commit。要渲染 Markdown → POST /markdown，按需要选 Accept（HTML 文本 or JSON 包装）。

## 七件套取证

`gh api "repos/$R/git/refs/tags" --jq '[.[]|{ref,sha:.object.sha,type:.object.type}]|.[0:3]'`；markdown 用 `gh api -X POST markdown -f text='# Hi' -f mode=markdown`（不加 --jq 看原始 HTML）。

## 复核记录

2026-12-16：实测轻量 tag type=commit；POST markdown 返回 HTML 致 jq 报错，确认需换 Accept。valid。

**Why:** tag 有轻量/annotated 两种、markdown 默认非 JSON，不分流会取错 sha 或解析失败。
**How to apply:** 按 object.type 决定是否二次解；markdown 按 Accept 定解析方式。
