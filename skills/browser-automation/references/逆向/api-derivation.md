# 从录制流量推导站点 API 客户端

## 判据（why，工具无关）

- **首次用浏览器、重复调用用客户端**：浏览器擅长第一次探索与登录，但同一个流程跑上百次时，直接调用站点的内部接口更省时省资源。判据是"同一站点是否被反复自动化"。
- **五步范式通用**：录制流量 → 在噪声中识别真实 API 端点 → 提取请求形状/响应结构/认证材料 → 生成客户端（每个流程一个函数）→ 对每个端点真实调用验证。缺最后一步就不算完成。
- **录制内容要足够**：
  - 每个目标流程至少用**两组不同输入**各跑一次；对两次录制的 URL 做 diff，才能分清哪些是参数、哪些是固定路径。
  - 需要登录时**先登录再开始录制**，避免凭据落进流量文件；会话凭据另行导出。
  - 文本响应体（JSON/HTML/JS）默认嵌入即可，离线也能分析；二进制体按需。
  - 只有流量文件能跨导航、跨浏览器关闭存活，多页面流程必须以它为准，而非"当前请求列表"。
- **识别端点要过滤噪声**：埋点/遥测（`/collect`、`/track`、`/beacon`、`/log`）、第三方域名（统计、监控、客服、热图）、静态资源都不是目标。真实 API 通常是一方域名、JSON 响应、且与刚才的操作时序对应。
- **先分清"接口流程可推导"还是"检测层拦截"**：站点有反爬时，不要立刻判定"接口推导失败"。先看失败发生在哪一层——若请求本身能正常返回、只是流程复杂，属本文主线（照五步推导客户端）；若连正常导航都被挑战页/验证码/风控拦截，那是检测层问题，本文的方法帮不上，应转向 `cdp-detection-surface.md` 的自检与能力边界说明。把两类问题混为一谈，会浪费大量时间在"推导一个根本到不了的接口"上。
- **认证材料靠"对比 + 删减法"确定**：比较各请求的头部，找出 `authorization` / `cookie` / `x-csrf-token` / `x-api-key` 及站点自定义 `x-*`；逐个省略重放，只有真正必需的才保留。**凭据写入运行时文件或环境变量，绝不硬编码进源码**。
- **生成客户端的要点**：每个流程一个函数、类型来自真实响应结构；复现 API 实际要求的头部（有些站点缺 `user-agent`/`referer`/`x-requested-with` 就 403）；把录制里出现的分页/排序/筛选参数保留为函数选项。
- **验证阶段的常见失败与对策**：
  - 401/403 → 会话过期，重新登录并重新导出凭据；
  - 写操作 403/419 → CSRF token 是按会话/表单签发的，先取 token 或让该步继续走浏览器；
  - 时好时坏 → 参数带签名或时效，该步退回浏览器，其余步骤仍用客户端；
  - 响应结构与录制不一致 → A/B 测试或地区差异，重新录制并把差异字段视为可选。
- **安全与合规**：流量文件含活动会话凭据，按机密对待（不入版本库、用完删除）；遵守站点条款与速率限制，批量抓取加延时；内部接口无版本承诺、随时会变，保留录制以便重推。

## 工具做法（how，七件套命令形态）

工具：playwright-cli（第一项自动检测会确认其可用与版本）。会话用 `-s=<session>` 命名，避免碰用户日常浏览器。

**1）录制**：先登录，再进入需要分析的操作序列。整个过程中用请求列表代替流量文件做即时查看；浏览器侧的"请求列表"只在当前页面生命周期内有效。

```
playwright-cli -s=<session> requests                 # 列出加载以来的请求，每条带序号
playwright-cli -s=<session> requests --static        # 连静态资源一起列（默认隐藏）
playwright-cli -s=<session> request <序号>            # 单条完整详情：方法/状态/请求头/响应头
playwright-cli -s=<session> request-headers <序号>    # 只看请求头（找认证头）
playwright-cli -s=<session> request-body <序号>       # 只看请求体（看 POST 参数）
playwright-cli -s=<session> response-headers <序号>   # 只看响应头
playwright-cli -s=<session> response-body <序号>      # 看响应体：文本内联，二进制另存文件并给路径
```

注意：请求序号从 **1** 开始（传 0 会报错）；`response-body` 的文本响应直接内联输出，就是推导响应结构的原始材料。

**2）识别与提取**：把上面命令的输出按 URL / mime 过滤，剔除埋点与第三方域；对目标端点逐条取 `request-headers` / `request-body` / `response-body`，归纳出参数与结构。凭据用存储状态单独导出，不写进源码：

```
playwright-cli -s=<session> state-save <绝对路径>/auth-state.json   # 导出会话存储状态（含登录态）
playwright-cli -s=<session> cookie-list                              # 查看 cookie（按域名/路径过滤）
playwright-cli -s=<session> cookie-get <名称>                        # 取单个 cookie
```

**3）验证请求假设（mock）**：在写客户端前，可先把目标请求替换成已知响应，确认"改了响应页面确实按预期变化"，从而锁定该端点与页面行为的因果关系；验证后务必移除规则，避免污染后续请求：

```
playwright-cli -s=<session> route "<url模式>" --status <码> --body '<响应体>' --content-type <类型>
playwright-cli -s=<session> route-list                         # 核对生效的规则
playwright-cli -s=<session> reload                             # 重新触发请求观察变化
playwright-cli -s=<session> unroute "<url模式>"                # 移除规则（unroute 不带参数则清全部）
```

**4）生成客户端**：用 Python 标准库 `urllib.request` 或 Node.js 内置 `fetch` 编写（均为本技能允许的运行时），从上一步导出的状态文件读取凭据；命令形态因站点而异，不在此固化。

**5）真实验证**：对每个生成的函数真实调用一次，把响应结构与 `response-body` 的录制结果比对（字段集合、类型、分页结构），一致才算通过；按上表对策处理失败。

**补位：chrome-devtools-mcp（需要响应体落盘 / 单消息堆栈时）**

chrome-devtools-mcp 是本技能依赖边界内的 MCP 工具集，经 MCP 客户端调用；`pageId` / `reqid` 取自实时页面列表与请求列表，不写死。

- `get_network_request { pageId, reqid, requestFilePath?, responseFilePath? }`：把请求体 / 响应体**落盘到文件**——当响应体很大、内联不便阅读时，用它取回完整原文再离线分析，比内联输出更适合推导响应结构。
- `list_network_requests { pageId, resourceTypes?, pageSize?, pageIdx? }`：按资源类型过滤请求列表，便于在识别阶段剔除图片 / 样式等噪声、聚焦 XHR / fetch。

判据不变（录制—识别—提取—生成—验证、凭据单独导出、写完真实调用验证）；补位只换"取更大响应体"的手段。参数以工具面为准。

## 来源标注

判据 = 通用逆向工程范式（录制—识别—提取—生成—验证）与 HTTP 认证/会话的通行原理，工具无关；命令 = 取自 playwright-cli 命令面；响应体落盘 / 资源类型过滤的补位工具取自 chrome-devtools-mcp 工具面，参数以实时帮助 / 工具面为准。
