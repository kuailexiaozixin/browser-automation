---
name: GitHub Actions读取
summary: Actions端点族workflows/runs/runs-id-jobs/artifacts(下载302→Location,URL1分钟过期)；本仓workflows/runs total_count=0(未配Actions)如实记空；workflow_id可用文件名如main.yaml替代
tags: [GitHub, Actions, workflow-runs, artifacts, 302]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 真机实测，2026-12-16（本仓库 actions 为空）+ 全网调研（GitHub 官方 actions/workflow-runs/artifacts 文档）。

## 站点事实

- 端点族（`repos/{owner}/{repo}/actions/...`）：
  - `GET /actions/workflows` → `{total_count, workflows:[{id,name,path,state}]}`
  - `GET /actions/runs?actor=&branch=&event=&status=&created=&per_page=` → `{total_count, workflow_runs[]}`
  - `GET /actions/runs/{run_id}` / `/runs/{run_id}/jobs` / `/runs/{run_id}/attempts/{n}/jobs`
  - `GET /actions/artifacts`、`/runs/{run_id}/artifacts`、`/artifacts/{id}`、`/artifacts/{id}/zip`（下载）
- workflow_id 可用**文件名**替代（如 `main.yaml`）；列表类过滤参数（actor/branch/created/event/head_sha/status）单次最多返回 1000 条。
- artifact 下载 `GET /actions/artifacts/{id}/zip` → **302 Found**，`Location` 是下载 URL，**1 分钟过期**；410 Gone 表已过期。
- 本轮实测：本仓库 `/actions/workflows` 与 `/actions/runs` 均 `total_count=0`（未配 Actions）——**空结果是配置态，非故障**。

## 界面定位

- 纯 API；网页在 `github.com/{o}/{r}/actions`。

## 会话与凭据

- 公开仓 actions 匿名可读；私有仓需 repo scope；`workflow` scope 用于写操作（re-run/cancel），本库只读不写。

## 交互流程

先 `/actions/workflows` 看有无 workflow → `/actions/runs` 列运行 → 取 run_id 查 jobs → 需要产物查 artifacts → 下载走 zip 302 取 Location（1 分钟内）。total_count=0 直接记空，不视为失败。

## 七件套取证

`gh api "repos/$R/actions/runs?per_page=2" --jq '{total_count,keys:(keys|.[0:6])}'`；302 下载用 `curl -L` 跟随 Location。

## 复核记录

2026-12-16：实测 workflows/runs 均 total_count=0；artifacts 302/410 机制依官方文档记录。valid。

**Why:** 空仓 Actions 与限流失败都会给空，须用 total_count=0 + HTTP 200 区分。
**How to apply:** 先判 total_count，勿把空仓当错误重试。
