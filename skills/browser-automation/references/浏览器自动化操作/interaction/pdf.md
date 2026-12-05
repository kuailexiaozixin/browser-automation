# 页面转 PDF（pdf）

## 判据（why，工具无关）

- **导出 PDF 走浏览器打印管道**：把页面存成 PDF 是浏览器按打印样式渲染的结果，与截图（位图）不同——PDF 保留可选文本、分页与打印样式。适合需要留存、打印或归档的场景。
- **打印样式可能与屏幕不同**：页面可以定义专门的打印样式（隐藏导航、调整分页），所以 PDF 呈现未必与屏幕截图一致；以导出的 PDF 为准，不要用屏幕截图去推断。
- **产物要落到明确路径**：导出时指定输出文件，事后确认文件存在；不要覆盖已有重要文件。

## 工具做法（how，七件套命令形态）

工具：playwright-cli（七件套之一）。

**1）导出当前页为 PDF**：

```
playwright-cli -s=<session> pdf --filename=page.pdf
```

`--filename` 指定输出路径（相对会话 cwd 的文件名；含空格的绝对路径经 `cmd.exe /c` 调用时会被切参报错，2026-12-05 实测），导出后确认该文件存在。`pdf` 命令在官方通道只有 `--filename` 一参（无 `landscape/format`），以 `playwright-cli pdf --help` 为准。

**命令参数来源**：`pdf` 及其 `--filename` 参数以 `playwright-cli pdf --help` 为准。

## 来源标注

- 判据性质：PDF 走打印管道、打印样式差异、产物路径明确——均为浏览器打印机制通用原理，工具无关。
- 命令来源：`pdf --filename` 取自 playwright-cli 命令面，参数以工具实时 `--help` 为准。
