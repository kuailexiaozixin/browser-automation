---
name: 估值接口fundgz失效墓碑
summary: GET fundgz.1234567.com.cn/js/{code}.js 应返回JSONP jsonpgz({fundcode,name,jzrq,dwjz,gsz,gszzl,gztime})，但本轮fetch返回"页面未找到"HTML(3814字节)、script标签注入onerror——坐实失效，降级为最新净值
tags: [天天基金, fundgz, 估值, JSONP, 失效, 墓碑]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-16，早期精炼手册内容融入本库；全网调研（基金估值接口文档、fund-watch-web 多级降级）。

## 站点事实

- 端点（理论）：`GET https://fundgz.1234567.com.cn/js/<code>.js?rt=<ts>`，JSONP 回调 `jsonpgz({fundcode, name, jzrq, dwjz(昨日净值), gsz(估值), gszzl(估算涨幅), gztime(估值时间)})`。
- **本轮双重墓碑**：
  1. 页面上下文 `fetch` → HTTP 200 但 body 是「页面未找到 - 东方财富网」HTML（3814 字节），非 JSONP。
  2. `<script src=端点>` JSONP 注入 → `script onerror`（加载失败，连回调都没触发）。
  - 早期（2026-12-10）裸 goto 也是错误页——**跨轮次一致，端点对本环境失效**。
- 调研补充：fundgz 对**部分网络/海外 IP**（如 Vercel 美国区）返回 404；项目 fund-watch-web 用「fundgz 失败→lsjz 最新净值」降级链（available:false 标注"净值(非盘中)"）。
- 交易时间内估值约每 15 秒更新；非交易时间估值可能空或上一交易日数据。

## 界面定位

接口直达，无 UI 依赖。

## 会话与凭据

访客态，无登录要求。

## 交互流程

1. 需要盘中估值时先试 fundgz（script JSONP）；成功取 `gsz/gszzl/gztime`。
2. 本环境已知失效 → 直接用降级：pingzhongdata/SSR 的最新单位净值标注为「净值(非盘中)」，不要假装是盘中估值。
3. 遇到 fundgz 错误页/onerror 记墓碑，不反复重试。

## 七件套取证

- fetch：`status 200`、`len 3814`、head `<title>页面未找到 - 东方财富网</title>`。
- script 注入：`{error:"script onerror"}`（6 秒 timeout 内未触发 jsonpgz 回调）。

## 复核记录

- 2026-12-16：fetch 错误页 + script onerror 双重确认失效。墓碑成立（跨 12-10/12-16 两轮一致）；用降级路径。
