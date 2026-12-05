# 拖放与文件上传（drag / upload）

## 判据（why，工具无关）

- **元素间拖放**：站点对拖放的实现有两类——低层鼠标/指针事件序列，或 HTML5 拖放 API。能用一个"从一个元素拖到另一个元素"的原子动作表达时优先用它，让工具去生成正确的事件序列；不要手写一串鼠标移动去模拟，容易缺失事件。
- **文件上传是"文件选择器"不是"点击"**：点 `<input type=file>` 或"选择文件"按钮会打开系统的文件选择器，这是会卡住流程的模态状态，必须先进入上传流程把本地文件交给它，而不是继续发页面操作。未处理的文件选择器会阻塞后续命令。
- **上传要走原生文件选择器**：不要用脚本直接给 input 塞值来伪造上传——那绕过了真实交互，且站点可能在提交时校验。
- **上传后要校验**：读回 input 的值确认文件确实进入了表单（浏览器出于安全显示的是 `C:\fakepath\<文件名>` 之类的伪路径，看到伪路径即说明文件已被选中）。

## 工具做法（how，七件套命令形态）

工具：playwright-cli。

**1）元素间拖放**：

```
playwright-cli -s=<session> drag #box #dropzone
```

一个命令完成拖放（内部按 `dragTo` 生成完整事件序列）。

**2）触发文件选择器**：

```
playwright-cli -s=<session> click #fileInput
```

输出出现 Modal state：`[File chooser]: can be handled by upload` —— 见到这条就接着用 upload。

**3）把本地文件交给选择器**：

```
playwright-cli -s=<session> upload <绝对路径>/report.txt
```

参数是本地文件的绝对路径，可跟多个文件（内部按 `fileChooser.setFiles([...])` 处理）。

**4）校验上传结果**：

```
playwright-cli -s=<session> run-code "async page => await page.locator('#fileInput').inputValue()"
```

返回形如 `C:\fakepath\<文件名>` 的伪路径即说明文件已被选中。

**踩坑**：对不存在的 file input 直接执行 `setInputFiles` 会因等待定位器而超时。所以先用 `snapshot` 确认元素存在、点上文件选择器出现 `[File chooser]` 状态，再 upload。

**补位：chrome-devtools-mcp（按 uid 拖放 / 走文件选择器上传时）**

chrome-devtools-mcp 是本技能依赖边界内的 MCP 工具集；`pageId` / `uid` 取自实时页面列表与快照，均现读、不写死。

- `drag { pageId, from_uid, to_uid }`：按快照 uid 从一个元素拖到另一个元素。
- `upload_file { pageId, uid, filePaths }`：对文件输入元素上传文件；`uid` 必须是真正能接受文件的输入元素，`filePaths` 为非空绝对路径数组。若该元素不能直接接收文件、点击也不触发文件选择器，会明确报错——此时回到 playwright-cli 的文件选择器流程。

判据：uid 绑定到快照当时的节点，页面变化后重新取快照；上传后仍需读回文件名确认。

**命令参数来源**：`drag <startTarget> <endTarget>` / `upload <files...>` / `click` / `run-code` 以 playwright-cli 命令面及 `--help` 为准；chrome-devtools-mcp 工具名与参数取自其工具面。

## 来源标注

- 判据性质：拖放的两种实现、文件选择器的模态性质与阻塞、上传需校验与伪路径机制——均为浏览器输入与表单通用原理，工具无关。
- 命令来源：`drag` / `click` / `upload` / `run-code` 及 `inputValue()` 取自 playwright-cli 命令面与其标准 API，参数以工具实时 `--help` 为准。
