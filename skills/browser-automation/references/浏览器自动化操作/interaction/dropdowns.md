# 下拉选择（dropdown）

## 判据（why，工具无关）

- **原生 select 按 value 选择最稳**：`<select>` 的 option 有稳定的 value；按 value 选不受可见文本里的空白、大小写、国际化影响。优先读快照确认 value，再选。
- **自定义下拉不是 select**：浮层式、可搜索 combobox、虚拟滚动菜单都由普通元素模拟，不是 `<select>`，`select` 命令对它们无效。对它们要按可见文本定位，且**打开之后选项 DOM 往往延迟出现**，所以打开后要重新取快照、等选项出现再操作，不要沿用打开前的元素清单。
- **可搜索下拉要先过滤再选**：带输入框的下拉，先填关键词把候选缩小，再从结果里按文本选，命中更稳。
- **优先用 ref 定位**：快照给出的元素 ref（`e1`、`e2`…）比易变的 CSS 选择器更稳；选择器用唯一标识兜底。

## 工具做法（how，七件套命令形态）

工具：playwright-cli。

**一、原生 select**

1）读出下拉结构：

```
playwright-cli -s=<session> snapshot
```

快照里 `combobox` 节点下列出各 `option` 及其 value/是否选中。

2）按 value 选择：

```
playwright-cli -s=<session> select #fruit banana
```

第二个参数就是 option 的 value。目标既可用 CSS 选择器（`#fruit`），也可用快照里的 ref。

**二、自定义下拉（浮层 / 可搜索 / 虚拟菜单）**

1）点开下拉：

```
playwright-cli -s=<session> click #combo
```

2）**打开后重新取快照**（选项 DOM 可能延迟出现）：

```
playwright-cli -s=<session> snapshot
```

此时 `listbox` 下才出现 `option` 节点，按文本/ref 定位它们。

3）可搜索下拉先填关键词过滤，再重新取快照从缩小后的结果里选：

```
playwright-cli -s=<session> fill #search <关键词>
playwright-cli -s=<session> snapshot
playwright-cli -s=<session> click <目标option的ref>
```

4）虚拟滚动菜单：选项可能只在滚动到可视区时才存在于 DOM，需边滚动边取快照找目标，不要假设全部 option 都已渲染。

**三、确认定位唯一**：

```
playwright-cli -s=<session> generate-locator #fruit
```

返回唯一的定位写法，可用于确认选择器是否唯一。

**补位：chrome-devtools-mcp（需要按 uid 操作自定义下拉 / 键盘选择时）**

chrome-devtools-mcp 是本技能依赖边界内的 MCP 工具集，经 MCP 客户端调用；`pageId` 取自页面列表、`uid` 取自快照，不写死。

- `click { pageId, uid }` / `hover { pageId, uid }`：按 `uid` 点开或悬停下拉；`uid` 来自 `take_snapshot`。
- `fill { pageId, uid, value }`：给可搜索 combobox 的输入框填关键词（自定义下拉先过滤再选）。
- `press_key { pageId, key }`：用键盘（如下箭头、Enter、Escape）在候选项间选择与关闭。

这些是用 `uid` + 键盘操作自定义下拉的补位；原生 `<select>` 用 playwright-cli 的 `select` 更简单。参数以工具面为准。

**命令参数来源**：`select <target> <val>` / `snapshot` / `click` / `fill` / `generate-locator` 均以 playwright-cli 命令面及其 `--help` 为准；补位工具以 chrome-devtools-mcp 工具面为准。

## 来源标注

- 判据性质：原生 select 按 value 选择的稳定性、自定义下拉的延迟渲染与搜索过滤、ref/uid 定位优先——均为浏览器表单与 DOM 通用原理，工具无关。
- 命令来源：playwright-cli 命令面 + chrome-devtools-mcp 工具面（`uid` + 键盘操作补位），参数以实时帮助 / 工具面为准。
- 命令来源：`snapshot` / `select` / `click` / `fill` / `generate-locator` 取自 playwright-cli 命令面，参数以工具实时 `--help` 为准。
