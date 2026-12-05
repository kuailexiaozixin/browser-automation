# 验证码文字识别与行为挑战（captcha & challenges）

## 判据（why，工具无关）

站点要求"证明你是人"的关卡分两大类，**先把它们分开**——应对思路完全不同：

**一、文字识别型验证码（CAPTCHA OCR）**：答案是**一张图里的字符**（扭曲数字/字母、中文、算术）。本质是**图像识别问题**：本技能负责"把图取下来"，字符识别交给**当前 Agent 的图像理解能力**完成——本技能不内置任何字符识别引擎、不引入识别库（这是能力分工，不是"能不能"的问题）。判据：

- **取图优先于截图**：`<canvas>` 直接读 `toDataURL()` 拿原始图像数据，比整页截图再裁剪更清晰；`<img>` 则截该元素本身，避免把周边页面一起截进来。
- **原图交给 Agent 识别**：把取到的图像（文件或 dataURL 解码出的文件）交给 Agent 的图像理解，让它逐字符读出，再填入表单。识别不中时，**换更清晰的取图方式重试**（更大尺寸、元素原图），不是在脚本里堆图像预处理逻辑——预处理和识别都属于 Agent 侧，不属本技能工具箱。
- **识别结果在真实控件里提交并闭环**：填入、提交走真实输入 API，判据是**提交后读回可见反馈**（成功进入下一步 / 出现错误提示），而不是"我填了"就算完成。
- **授权与频率**：只处理授权范围内的验证码；高频提交会触发站点风控，按规则层限速；不把验证码内容写进日志或上报。

**二、行为挑战（如 Turnstile / DataDome 这类）**：它们**不给"图里的字"去认**，而是综合判定"这是不是真人会话"。要理解它们**凭什么判定**，才知道七件套能做什么、不能做什么：

- **判定看三类信号（判据层认知，工具无关）**：
  - **环境信号**：浏览器与协议层特征（如调试域的启用状态、启动参数痕迹、navigator 属性、UA、视口/窗口关系、插件与 Web API 的存在性）；
  - **行为信号**：交互节奏、鼠标/触摸轨迹、导航顺序是否异常（如跳过正常步骤直奔目标）；
  - **会话与服务端风险**：请求频率、来源声誉、以及**在服务端完成的校验**——很多挑战的关键判定在后端，页面上的控件只是采集端。
- **OCR 对行为挑战无效**：没有"文字"可识别，它是环境+行为的综合判定；别拿"读图"的思路去解它。
- **控件呈现 ≠ 通过**：很多挑战成功与否由服务端校验决定，且校验凭据通常**一次性、短时效**——不能"存一个结果反复用"。判据是**看业务是否真的继续**（后续请求、目标数据是否拿到），不看"控件转了一下圈 / 勾选框变绿"。
- **整体一致优于单字段伪造**：这类系统看信号之间是否互相吻合，单独改一个属性会制造矛盾、反而更易被判定。七件套的正确姿势是**用真实浏览器 + 真实控件交互**，不逐字段伪装。
- **先自检再决定**：用**只读自检**确认当前环境暴露了什么信号（webdriver 属性、UA、视口/窗口关系、插件数、协议域启用状态），知道问题落在哪一层——与 `cdp-detection-surface.md` 同源。
- **复现靠状态清理**：挑战常与会话状态绑定；反复复现前清理站点数据（localStorage/cookies），让每次从干净状态开始，避免上次失败态污染本次。
- **诚实上报**：行为挑战是**站点侧的合法防护**。在七件套范围内处理不了时，如实报告"被挑战拦截、未能通过"并给出自检信号，交上层（人）决策——不假装成功、不臆造能力、不绕开授权边界。

## 工具做法（how，七件套命令形态）

工具：playwright-cli、Playwright 库、cdp.mjs（均为七件套）。命令参数以各工具实时 `--help` 为准，端口/目标/路径等运行时现读、不写死。

**1）取图形验证码——canvas 取 dataURL（原图，最清晰）**：
```
playwright-cli -s=<session> eval "() => document.getElementById('<canvas-id>').toDataURL('image/png')"
# → data:image/png;base64,...；解码存成图片文件，交给 Agent 图像理解逐字符识别
```

**2）取图形验证码——<img> 元素截图**：
```
playwright-cli -s=<session> screenshot "#<img-id>" --filename "<输出路径>"
# → 元素级截图文件，交给 Agent 识别
```

**3）把识别结果提交并闭环（读回可见反馈）**：
```
playwright-cli -s=<session> fill "#<输入框>" "<识别出的字符>"
playwright-cli -s=<session> click "#<提交按钮>"
playwright-cli -s=<session> eval "() => document.getElementById('<结果元素>').textContent"
# 成功进入下一步 / 报错提示，都算明确的反馈；没有反馈要如实记录为"未确认"
```

**4）行为挑战——只读自检信号**：
```
playwright-cli -s=<session> eval "() => ({
  webdriverProp: 'webdriver' in navigator,
  uaHeadless: /HeadlessChrome/i.test(navigator.userAgent),
  innerW: innerWidth, outerW: outerWidth,
  pluginCount: navigator.plugins.length
})"
# 关注属性存在性、UA 的 headless 标记、视口与窗口尺寸关系——是自检信号，不是要改的目标
```

**5）行为挑战——看页面呈现了什么控件（快照，不靠猜）**：
```
playwright-cli -s=<session> snapshot
# 从快照判断当前是"无感判定 / 转圈 / 勾选框 / 滑块"哪种呈现
```

**6）行为挑战——清理站点状态后复现**：
```
# 用 Playwright 库 / CdpClient 发 Storage.clearDataForOrigin 清掉该来源的 localStorage/cookie，
# 再重新导航，让挑战从干净状态开始；命令形态见 cdp.mjs 的 send 子命令与 Playwright 库脚本
```

**7）行为挑战——看是否真通过（网络与反馈，而非控件表象）**：
```
playwright-cli -s=<session> requests                    # 列出请求，找校验相关请求
playwright-cli -s=<session> request <index>             # 看该请求详情与响应
playwright-cli -s=<session> console                     # 看控制台是否有挑战失败信息
playwright-cli -s=<session> eval "() => document.title" # 读回关键页面信号，判断业务是否继续
```

**补位：chrome-devtools-mcp**：需要元素级截图、按资源类型过滤请求、看单请求详情、读控制台时，用其 `take_screenshot` / `list_network_requests` / `get_network_request` / `get_console_message` / `evaluate_script`——参数取自其工具面。它提供的是**观测补位**，不改变"验证码识别交 Agent、行为挑战只做自检/复现/观测"的边界。

## 来源标注

判据来自两类机制的原理（验证码 = 图像识别问题；行为挑战 = 环境+行为+服务端的综合判定），工具无关；命令取自 playwright-cli / Playwright 库 / cdp.mjs 的命令面，参数以实时帮助为准。字符识别交由 Agent 的图像理解能力完成，本技能不内置任何字符识别引擎、不引入识别库。行为挑战部分只覆盖七件套内的自检/复现/观测能力，属于站点侧合法防护；超出七件套范围的部分如实上报、不臆造、不涉及。
