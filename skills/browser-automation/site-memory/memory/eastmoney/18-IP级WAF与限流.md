---
name: 东方财富 IP级WAF与限流
summary: push2/push2his集群有IP级WAF——短时间高频后TCP层掐断(curl返回000/浏览器ERR_EMPTY_RESPONSE)，封禁10分钟+波及全部数字镜像；对策全局限速≥150ms+UA+Referer+push2delay降级
tags: [东方财富, eastmoney, WAF, 限流, push2delay, 降级]
kind: reference
noteTypes: [reference]
---

来源：全网调研（eastmoney-cli AGENTS.md/API.md、OpenCLI）+ 本轮 2026-12-15/16 实测遭遇；按 site-memory 纪律记录识别与合规处置，不提供绕过实现。

## 站点事实

- **IP 级限流**（调研 + 本轮验证）：`push2`/`push2his` 集群短时间高频请求后 **TCP 层直接掐断响应**——连接成功但无响应，curl 返回 `http=000`、浏览器 `ERR_EMPTY_RESPONSE`；封禁持续 10 分钟以上，波及 `N.push2` 全部编号镜像。
- **本轮实况**：会话内多次 fetch push2 后全部 `fetch failed`，改 goto 得 `ERR_EMPTY_RESPONSE`，curl 直测亦 http=000；`push2delay` 同样不可达，`np-listapi` `ERR_CONNECTION_CLOSED`；而 `datacenter-web` 正常——判为网络层/限流综合受阻，非站点失效。
- **合规处置**（调研对策）：
  - 全局限速（请求间隔 **≥150ms**）+ 浏览器 UA + Referer。
  - push2 失败自动降级 **push2delay**（独立集群，A股准实时；不提供 K线/五档）。
  - push2his 多镜像轮询（HIS_HOSTS 4 个）。
  - 遇封禁停手等待，不高频重试硬闯。

## 界面定位

无 DOM；网络层现象识别（curl code / 浏览器错误文案）。

## 会话与凭据

匿名；限流与登录无关。

## 交互流程

低频取数 → 若 http=000/ERR_EMPTY_RESPONSE → 判限流/阻断 → 降 push2delay 或停手等待 → 记录受阻，不在同域反复试。

## 七件套取证

本轮用 curl（http=000）+ 浏览器错误文案交叉判定；不绕过、不高频重放。

## 复核记录

2026-12-15/16（本轮）：受阻实证（curl 000 + ERR_EMPTY_RESPONSE），datacenter-web 同期正常；结论：push2 系列本轮网络层不可达，标墓碑，端点内容依调研/早期实测。
