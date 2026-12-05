# 对话框（dialog）

## 判据（why，工具无关）

浏览器原生对话框（`alert` / `confirm` / `prompt` / `beforeunload`）会**冻结页面的 JS 主线程**：对话框未被处理前，页面里的其它脚本、点击、导航都不会继续推进。因此：

- **先检测、再处理**：任何可能触发对话框的动作之后，先看工具输出里有没有出现对话框状态（消息类型、提示文本）；只要它还在，就先处理它。
- **未处理会阻塞后续所有命令**：对话框未关闭时，连导航、执行脚本等命令都会被拒绝执行，并提示先处理对话框。所以"卡住"时先找对话框，而不是反复发命令。
- **四类区别**：
  - `alert`：只有"确定"，接受即可。
  - `confirm`：有"确定/取消"，页面脚本拿到的布尔值取决于选了哪一个——接受为 `true`，拒绝为 `false`。要验证分支走向，回到页面读那个布尔结果。
  - `prompt`：在 `confirm` 基础上还能带一段输入文本，接受时把文本交给页面。
  - `beforeunload`：离开/刷新页面前弹出，用于确认是否放弃未保存内容；同样按接受/拒绝处理，处理前页面不会离开。
- **不要注入脚本伪造对话框**：用页面脚本覆盖 `alert`/`confirm` 这类假做法会改变页面真实行为，且可被站点通过 `window.alert.toString()` 等手段检测出来；始终用工具提供的原生对话框处理能力。
- **异步触发要小心**：用定时器之类的异步方式延迟触发对话框，可能让自动化会话在对话框弹出前就结束，导致命令失去目标。优先用与页面元素同步绑定的触发方式（如点击一个按钮）。

## 工具做法（how，七件套命令形态）

工具：playwright-cli（七件套之一，版本以第一项自动检测输出为准）。交互统一用 `-s=<session>` 命名会话。

**1）检测对话框**：触发动作后，输出里会出现 Modal state 段，直接给出类型和可选处理命令。

```
$ playwright-cli -s=<session> click #alertBtn
...
### Modal state
- ["alert" dialog with message "..."]: can be handled by dialog-accept or dialog-dismiss
```

`confirm`、`prompt`、`beforeunload` 同样以 Modal state 呈现。

**2）alert —— 接受**：

```
playwright-cli -s=<session> dialog-accept
```

**3）confirm —— 拒绝并核对返回值**：

```
playwright-cli -s=<session> dialog-dismiss
playwright-cli -s=<session> eval () => window.__confirm
```

`dialog-dismiss` 对应"取消"（页面脚本得到 `false`），`dialog-accept` 对应"确定"（`true`）；用 `eval` 读回页面承接的变量即可核对分支走向。

**4）prompt —— 带文本接受并核对**：

```
playwright-cli -s=<session> dialog-accept <输入文本>
playwright-cli -s=<session> eval () => window.__name
```

`dialog-accept` 的可选参数就是 prompt 的输入文本。

**5）beforeunload —— 离开页面时的确认**：

```
playwright-cli -s=<session> goto <目标URL>       # 触发 beforeunload 时会停在原地并给出 Modal state
playwright-cli -s=<session> dialog-accept        # 确认离开；dialog-dismiss 则取消离开
```

注意：beforeunload 未处理时，后续命令一律被拒绝执行并提示先处理对话框。

**补位：chrome-devtools-mcp（需要更强的对话框处理时）**

chrome-devtools-mcp 是本技能依赖边界内的 MCP 工具集：`pageId` 取自页面列表，均为实时读取、不写死；工具名与参数取自其工具面。

- `handle_dialog`：`{"pageId": <页面ID>, "action": "accept"|"dismiss", "promptText": <可选输入>}`。触发对话框的动作返回后会明确提示需先处理；`action` 选接受/拒绝，`promptText` 给 prompt 的输入文本。处理完再继续后续动作——未处理时后续命令会被拒绝。
- `evaluate_script`：`{"pageId": <页面ID>, "function": "() => <表达式>"}`。处理对话框后读回页面承接的变量（如 confirm 的布尔值、prompt 的输入），核对分支走向。

**命令参数来源**：`click` / `dialog-accept [prompt]` / `dialog-dismiss` / `eval` 的名称与参数以 `playwright-cli --help` 及各命令 `--help` 为准；`handle_dialog` / `evaluate_script` 取自 chrome-devtools-mcp 工具面。

## 来源标注

- 判据性质：对话框冻结 JS 主线程、四类对话框语义、未处理阻塞后续命令、禁止脚本伪造——均为浏览器 / DOM 通用原理，工具无关。
- 命令来源：`click` / `dialog-accept` / `dialog-dismiss` / `eval` / `goto` 取自 playwright-cli 命令面，参数以工具实时 `--help` 为准。
