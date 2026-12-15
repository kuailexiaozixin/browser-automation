---
name: 巨潮资讯 PDF文件名与断点
summary: PDF落盘文件名按secCode+secName+title+adjunctSize拼，*在文件名非法须替换(如*ST→SST)，非PDF(HTML)跳过/改扩展名；大文件用Range断点续传
tags: [巨潮资讯, cninfo, PDF文件名, 断点续传, 扩展名]
kind: reference
noteTypes: [reference]
---

来源：全网调研（herrkun get_url_example.py、cninf.py、baostock.NET）；本轮 PDF 下载验证（10 篇）。

## 站点事实

- **文件名拼接**（调研）：`secCode + secName + announcementTitle + (adjunctSize KB) + 后缀`，后缀取 adjunctUrl 末段扩展名。
- `*` 在 Windows 文件名非法，`*ST` 公司名须替换（如 `*`→`S`，`*ST`→`SST`）。
- **并非所有附件都是 PDF**（调研）：早期摘要可能是 HTML，`adjunctUrl` 不含 `PDF` 时跳过或改扩展名；本轮首条 adjunctType=PDF。
- **Range 断点续传**：大 PDF 用 `Range: bytes=N-` 续传，本地按已存在文件大小断点（调研 baostock.NET）。
- 空 adjunctUrl 过滤（调研）。

## 界面定位

文件名为落盘产物，非站点元素。

## 会话与凭据

匿名下载。

## 交互流程

解析 adjunctUrl→判断后缀→拼安全文件名（过滤非法字符）→GET 下载→大文件 Range 续传→校验 PDF magic。

## 七件套取证

本轮只验证下载元信息（10 篇）；文件名/续传为调研配方，落地在约方脚本。

## 复核记录

2026-12-15：PDF 下载验证通过；文件名/续传为调研记录（未在本轮逐一实测，如实标注）。valid（下载）/ 调研（文件名）。
