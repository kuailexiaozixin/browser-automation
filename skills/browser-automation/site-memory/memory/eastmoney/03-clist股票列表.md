---
name: 东方财富 clist股票列表
summary: GET push2/api/qt/clist/get按fs筛选返回diff[]——全A股fs=m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23，pn从1/pageSize实回受控；现有案例早期实测total5567，本轮push2域不可达
tags: [东方财富, eastmoney, clist, 股票列表, fs筛选]
kind: reference
noteTypes: [reference]
---

来源：早期精炼手册内容融入本库（早期 2026-12-06/10 实测）+ 全网调研（eastmoney-cli API.md）。

## 站点事实

- 接口：`GET https://82.push2.eastmoney.com/api/qt/clist/get`（数字镜像 82 等）。
- 参数：`pn` 页码（从 1）/`pz` 页大小/`po=1`/`np=1`/`ut=bd1d9ddb04089700cf9c27f6f7426281`/`fltt=2`/`invt=2`/`fid=f3`（排序字段）/`fs=<筛选>`/`fields=f12,f14,...`/`_=时间戳`。
- **fs 筛选语法**（调研）：
  - 全 A 股 `fs=m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23,m:0+t:81+s:2048`
  - 行业板块 `m:90+t:2+f:!50`、概念 `m:90+t:3+f:!50`、地域 `m:90+t:1+f:!50`
  - 板块成分股 `fs=b:BK1328`、可转债 `b:MK0354`、ETF `b:MK0021`
- 响应：`data.total` + `data.diff[]`（早期实测 total=5566→5567，diff 含 f12 代码/f14 名称）。非 JSONP（fetch 直接得 JSON）；JSONP 形态备用剥壳。
- **本轮**：push2 域不可达，未重测；数字以早期实测 + 实时为准，勿写死。

## 界面定位

接口直达；静态入口 data.eastmoney.com 建上下文。

## 会话与凭据

匿名；`ut` 公开 token；早期实测 fetch/goto 均可。

## 交互流程

构造 fs → pz=5 试读 → 断言 `data.total`/`diff[]` → 按 total 翻页（pn 递增，≥150ms 间隔）→ 按 fields 取字段。

## 七件套取证

早期 `goto` clist 端点直读（rc:0/total5567/diff 真值）；本轮域不可达标墓碑。

## 复核记录

2026-12-06/10（早期，融入）：valid（total 5566→5567、diff 真值）；2026-12-15/16：push2 域网络层不可达，本轮未重测，沿用早期 valid 并标环境受阻。
