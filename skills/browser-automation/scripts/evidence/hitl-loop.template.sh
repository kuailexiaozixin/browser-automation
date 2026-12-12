#!/usr/bin/env bash
# 人工在环复现回路模板（客观边界的最后手段）。
#
# 纪律化诊断回路（SKILL.md 第 5 步）默认构建可自动运行的反馈回路；仅当复现
# 依赖客观边界（真人手势 / 扫码 / 验证码 / 2FA / 凭据输入）时才用本模板：
# agent 运行脚本，用户按终端提示操作，捕获值回传给 agent 继续诊断。
#
# 用法：复制本文件 → 编辑下方步骤 → bash hitl-loop.template.sh
# 末尾把捕获值打印为 KEY=VALUE 供 agent 解析。
#
# 两个助手：
#   step "<instruction>"          → 显示指令，等 Enter
#   capture VAR "<question>"      → 显示问题，读入 VAR
#
# 注：脚本内不写任何真实凭据/口令；凭据由用户在自己的终端输入，不落盘、不回显。

set -euo pipefail

step() {
  printf '\n>>> %s\n' "$1"
  read -r -p "    [Enter when done] " _
}

capture() {
  local var="$1" question="$2" answer
  printf '\n>>> %s\n' "$question"
  read -r -p "    > " answer
  printf -v "$var" '%s' "$answer"
}

# --- edit below ---------------------------------------------------------

step "在浏览器打开目标页面并完成登录（如需扫码/验证码，请在此完成）。"

capture ERRORED "触发复现步骤后，是否出现异常？(y/n)"

capture ERROR_MSG "粘贴观察到的错误信息（无则填 none）："

# --- edit above ---------------------------------------------------------

printf '\n--- Captured ---\n'
printf 'ERRORED=%s\n' "$ERRORED"
printf 'ERROR_MSG=%s\n' "$ERROR_MSG"
