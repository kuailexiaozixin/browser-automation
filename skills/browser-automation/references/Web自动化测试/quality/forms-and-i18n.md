# 表单、上传下载与国际化测试（forms / upload / i18n）

## 判据（why，工具无关）

这一篇回答"针对表单、文件传输、多语言这些**具体 UI 主题**怎么测"，与"失败怎么排查"（evidence/debugging-and-repro.md）是不同的主题。

**表单校验**：
- **校验看状态**：提交后的校验错误是否可见、是否与对应字段关联、焦点是否移到首个错误项——这些是可用性与功能的双重判据，不能只看"有没有错误文字"。
- **真实数据走完整流程**：用符合与不符合规则的输入分别提交，验证成功路径与每条校验规则。

**文件上传与下载**：
- **上传走文件选择器**：点 file input 会打开系统文件选择器，这是模态状态，须进入上传流程把文件交给它（详见 `浏览器自动化操作/interaction/drag-and-upload.md`）。
- **下载靠三信号判定**：下载事件、建议文件名、落盘记录三者齐备才算真的发生（详见 `浏览器自动化操作/interaction/downloads.md`）。

**国际化（i18n）**：
- **locale 是独立维度**：语言、时区、数字/日期/货币格式是相互独立的设置，测多语言时按 locale 分别设置、分别验证。
- **不硬编码文案断言**：断言针对语义或文案 key，而不是某一种语言的字面文本——否则换语言就失败。
- **布局承受文本膨胀**：某些语言的文本更长，响应式布局在长文本下不能溢出或截断。

**为什么表单校验要看"状态全集"而不只看错误文字**：一次提交的验收点不止"页面有没有红字"——错误要与字段关联（用户才能知道错在哪）、焦点要移到第一个错误项（键盘用户才能开始修正）、错误要可见（不能被折叠或截断）。只断言"存在一段错误文本"，会把"错误显示在无关位置""焦点留在页面顶部""错误被 CSS 盖住"这三类真实缺陷全部放行，而它们恰恰是表单最常见的可用性故障；把关联、焦点、可见性列为判据，测的才是用户真正经历的那次提交。

**为什么 locale 必须按维度分开设、断言必须断语义不断字面**：语言、时区、数字与日期格式是三个独立的设置源，任何一个单独看都对的组合可能整体错位（语言是德语、日期却是美式 MM/DD）——分维度设、分维度验，才能定位是哪一维在出配置问题。断言同理：硬编码某语言字面文本，换一种 locale 必然红，但那是测试配置的债、不是产品缺陷；断语义 key 或结构属性，测试的才是"这个界面在该 locale 下表达对了没有"。文本膨胀是第三个独立维度：德语复合词常比英文长三成，布局在长文本下溢出是真实缺陷，必须单独以最长文本压测，而不是等用户在生产环境发现。

## 工具做法（how，七件套命令形态）

工具：playwright-cli / chrome-devtools-mcp / Playwright（七件套之一），命令参数以实时帮助/所用版本为准。

**1）表单校验**：`fill` 后提交，用 `eval` / 断言读回校验错误文本与关联属性（如 `aria-describedby`、`aria-invalid`）：

```
playwright-cli -s=<session> fill <字段目标> <输入>
playwright-cli -s=<session> click <提交按钮>
playwright-cli -s=<session> eval "() => ({ err: <错误文本选择器>.textContent, desc: <字段>.getAttribute('aria-describedby') })"
```

**2）上传 / 下载**：`upload`（file chooser）、`run-code` 的 `waitForEvent('download')`（命令细节见 interaction 两篇）。

**3）locale / 时区**：Test runner 在 config 设 `locale` / `timezoneId`；playwright-cli 在 config 的 `contextOptions` 里设 `locale` / `timezoneId`。

**补位：chrome-devtools-mcp（即时调试）**

`evaluate_script { pageId, function }` 可即时改 locale 相关状态、验证日期/货币格式化是否符合预期，作为 Test runner 之外的即时核对手段；`pageId` 现读不写死。

## 来源标注

判据 = 表单校验的可见性/关联性/焦点原则、文件选择器模态性质、下载三信号、i18n 的 locale 独立与防硬编码与文本膨胀原则，工具无关；命令 = 取自 playwright-cli 命令面与 Playwright API；即时核对补位工具取自 chrome-devtools-mcp 工具面，参数以实时帮助 / 工具面为准。表单与上传下载的完整命令在 `浏览器自动化操作/interaction/` 对应两篇。
