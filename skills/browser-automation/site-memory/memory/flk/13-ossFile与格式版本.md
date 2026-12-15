---
name: flk ossFile与格式版本
summary: flfgDetails的ossFile含6字段（ossWordPath/ossWordOfdPath/ossWordOfdSize/ossPdfPath/ossPdfOfdPath/ossPdfOfdSize），提供docx/pdf及OFD版；本轮宪法pdf-ofd8.2MB；ossFile路径不可直取须走download API
tags: [flk, npc, ossFile, docx, pdf, OFD, 格式]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；全网调研（cn-law-hub）。

## 站点事实

- `flfgDetails.data.ossFile` 本轮 6 字段：

| 字段 | 样本值（宪法1982） |
|---|---|
| `ossWordPath` | prod/19821204/e8258613...e.docx |
| `ossWordOfdPath` | prod/19821204/e8258613...e.ofd |
| `ossWordOfdSize` | 246604 字节 |
| `ossPdfPath` | prod/19821204/ed1563b1...5.pdf |
| `ossPdfOfdPath` | prod/19821204/ed1563b1...5.ofd |
| `ossPdfOfdSize` | 8206317 字节 |

- 提供 docx（WPS 版）/pdf（公报版）/OFD（国产版式）多格式；注意有 `ossWordOfdPath`（docx 的 OFD Conversion）与 `ossPdfOfdPath` 两种 OFD。
- **关键警示**（调研 + 现有案例）：直接 `GET https://flk.npc.gov.cn/{ossWordPath}` 返回 SPA 首页（不是文件）——ossFile 路径仅参考，**取文件走 `/download/pc` 签名 API**（15 篇）。

## 界面定位

- 详情页下载按钮触发的是 download API，不是 ossFile 路径。

## 会话与凭据

- 匿名（download API 也匿名，见 15 篇）。

## 交互流程

1. flfgDetails 读 ossFile 了解可用格式（有 pdf 否）。
2. 真正下载走 download/pc?format=docx|pdf&bbbs=。

## 七件套取证

- base64 回执记 ossFile 全字段 + size。

## 复核记录

- 2026-12-15：宪法 ossFile 6 字段实测。valid。
