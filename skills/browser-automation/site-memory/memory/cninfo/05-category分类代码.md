---
name: 巨潮资讯 category分类代码
summary: category参数按公告类型过滤，代码多以_szsh结尾——年报category_ndbg_szsh/半年报category_bndbg_szsh/一季报category_yjdbg_szsh/三季报category_sjdbg_szsh/临时公告category_lshgg_szsh
tags: [巨潮资讯, cninfo, category, 分类代码, 年报]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；全网调研（baostock.NET、alwqx/sec、cninf.py）。

## 站点事实

本轮实测可用的 category 代码（深市 _szsh 后缀）：

| 类型 | category |
|---|---|
| 年报 | `category_ndbg_szsh` |
| 半年报 | `category_bndbg_szsh` |
| 一季报 | `category_yjdbg_szsh` |
| 三季报 | `category_sjdbg_szsh` |
| 业绩预告 | `category_yjygjxz_szsh`（另有资料写 `category_yjyg_szsh`）|
| 业绩快报 | `category_yjkb_szsh` |
| 临时公告 | `category_lshgg_szsh` |
| IPO/招股书 | `category_sf_szsh` / `category_scgkfx_szsh` |
| 全部 | 空串 |

本轮实测：年报/半年报/一季报/三季报各返回对应"更正后"公告（12月发布故命中少），临时公告码结果近似全量（21191）。

## 界面定位

分类对应页面检索的"公告类型"下拉；接口直达优先。

## 会话与凭据

匿名。

## 交互流程

确定类型→选 category 码→填入 query→注意返回的 `Category` 文本与码非严格1:1（调研），以传入码为准；港股不支持 category（见 17 篇）。

## 七件套取证

逐码 fetch 对比 total/首条标题。

## 复核记录

2026-12-15：5 个主分类代码逐一实测可用；多码并用可用分号连接（调研 `category_ndbg_szsh;category_bndbg_szsh`）。valid。
