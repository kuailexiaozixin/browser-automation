# HAR 专篇：HTTP Archive 的录制、识别、提取、生成、验证、分析与调用

> 跨域参考篇（浏览器自动化操作 / Web自动化测试 / 爬虫 / 逆向 四域共用）。命令形态以工具实时 `--help` 为准。

## 一、概念与规格

HAR（HTTP Archive）是**一次浏览会话全部网络流量的 JSON 存档**（现行规格 HAR 1.2）：顶层 `log` 对象含 `version`、`creator`（录制器标识）、`pages[]`（页面时间线，可选）与 `entries[]`（逐请求记录）。

每个 `entry` 的关键字段（判据级，提取/分析都从这里取数）：

| 字段 | 内容 | 用途 |
|---|---|---|
| `startedDateTime` / `time` | 请求发起时刻 / 总耗时 | 时序还原、瀑布分析 |
| `request.method/url/httpVersion` | 方法 / 完整 URL / 协议 | 端点识别、参数 diff |
| `request.queryString[]` / `headers[]` / `cookies[]` | 查询参数 / 头 / cookie | 参数化提取、认证材料识别 |
| `request.postData{mimeType,text,params[]}` | 请求体（POST 场景） | 表单/JSON 体提取、签名参数定位 |
| `response.status/statusText` | 状态 | 成败分诊 |
| `response.content{size,mimeType,text}` | 响应体（**text 仅当录制器存了正文**） | 字段提取、结构识别 |
| `response.redirectURL` / `timings{blocked,dns,connect,send,wait,receive,ssl}` | 重定向 / 分阶段耗时 | 跳转链、性能分析 |
| Playwright/DevTools 扩展字段：`_resourceType`（xhr/fetch/document/script/…）、`_initiator`、`_webSocketMessages` | 资源类型 / 发起者 / WS 帧 | 过滤 XHR、定位发射源、WS 取证 |

两条规格级事实决定用法：①`content.text` **不一定有**（录制器可只存元数据；二进制/流式常为空）——"HAR 里有这条请求"≠"有响应正文"；②HAR 是**凭据集合**（cookies/headers/POST body 全在里面），见第六节。

## 二、功能与用途矩阵

| 用途 | 一句话 | 本技能落点 |
|---|---|---|
| 参数对比 | 同一流程两组输入各录一次，diff 分清参数与固定值 | `har-diff` + [逆向/api-derivation](逆向/api-derivation.md) |
| 接口推导 | 从流量识别端点→提取形状→生成客户端 | [逆向/api-derivation.md](逆向/api-derivation.md)（本篇是它的"录制/存档"供给篇） |
| 录制回放 | 稳定流程录成 HAR，测试时回放替代真实后端 | [Web自动化测试/runtime/network.md](Web自动化测试/runtime/network.md)（`routeFromHAR`） |
| 取证存档 | 逆向/排障的请求级事实链 | [逆向/protocol-forensics.md](逆向/protocol-forensics.md)、site-memory「七件套取证」 |
| 性能分析 | timings 瀑布定位慢在哪段 | 配合 Web Vitals（toolbox `web-vitals`） |

## 三、录制（本机七件套实测矩阵，2026-12-07）

| 路径 | 能否产 HAR/清单 | 形态 | 适用 |
|---|---|---|---|
| **干净 headless Edge + recordHar（“auto 模式”等价物，公开数据首选）**：`chromium.launch({ channel: 'msedge', headless: true })` + `newContext({ recordHar })` | ✅ 完整 HAR（实测 179 entries / `content.text` 嵌入） | 标准 HAR 1.2 | 公开数据抓一次包后**离线反复推导**（换字段/改客户端不再访问站点）；见下方姿势 |
| **Playwright 库 / Test runner**：`newContext({ recordHar })` / `routeFromHAR` | ✅ 完整 HAR（含 `content.text` 可配） | 标准 HAR 1.2 | 需要回放/离线重放；见 network.md |
| **playwright-cli attach（扩展通道）** | ❌ 无 `--save-har`（0.1.25 实测） | — | 需流量存档时改走下面两条 |
| **chrome-devtools-mcp** | ⚠️ 无 HAR 导出；`list_network_requests` 内存保留请求清单（默认最近 3 次导航，headers 在、响应正文多失） | 请求清单（非 HAR） | 轻量端点盘点、喂 har-diff |
| **页面上下文监听落盘**：`page.on("request"/"response")` 收集 URL/POST/body 写 JSON | ✅ 自定清单 | har-diff 输入形态 ② | 扩展通道的默认替代；响应正文经 `response.text()` 按需取 |
| **DevTools UI 手动导出** | ✅ 标准 HAR | 标准 HAR | 仅用户手动场景兜底 |

**扩展通道的等价姿势（实测可行）**：单会话 attach → `tab-new` 目标页 → `run-code` 挂 `page.on('response')` 边操作边把 `{method,url,postData,status,mimeType,text(按需)}` 推数组 → 结束 `JSON.stringify` 落盘。这就是"扩展通道没有 recordHar 时的 HAR"——**按 HAR 的 entry 语义自建清单，字段对齐规格**（method/url/queryString/postData/status/timings 可选），下游 har-diff 与 api-derivation 全兼容。

**取舍判据**：要完整回放/正文 → 库路线 recordHar；要登录态+实时观察 → 扩展通道+监听清单；只要端点盘点 → chrome-devtools-mcp 列表。

## 四、识别（读一份 HAR 的顺序）

1. **先看体量**：`entries.length` 与 `_resourceType` 分布——document/script/css/img 通常占大头，真正的 API 在 `xhr/fetch`。
2. **筛 API 候选**：`_resourceType ∈ {xhr, fetch}` 或 mimeType 含 `json`；排除静态资源与三方统计（域名聚类看 host）。
3. **认端点**：按 `(host, path, method)` 分组；同 path 多次出现=分页/轮询；`queryString` 键集随输入变=参数位置。
4. **认认证**：`request.headers` 里找 `authorization`/`x-csrf-token`/`cookie`；与页面 cookie 对照（`api-derivation.md` 认证材料节）。
5. **认时序**：`_initiator` 定位发射脚本（逆向域的"发射栈"入口）。

## 五、提取与生成

- **参数位置提取**：`har-diff` 吃**请求清单 JSON**（三种形态：URL 字符串数组 / `{url,method}` 对象数组 / 带 `requests|data|items` 包裹键；对象形态兼容 `item.request.url` 即 HAR 的 entry 形）。**注意：不直接吃裸 `.har`**——顶层键是 `log`，须先提取 `entries[].request.url` 清单再喂；`--ignore query__token,query__ts` 剔除噪声参数。
- **正文提取**：`response.content.text` 存在才提取；JSON 先 `JSON.parse` 再按键取，`text` 缺失回浏览器现取（重放该请求）。
- **客户端生成**：走 [api-derivation.md](逆向/api-derivation.md) 五步范式——HAR 提供录制侧事实（端点/形状/头），客户端的每个函数对应一个 `(method,path)` 流程，类型来自真实响应结构；**验证用真实数据断言而非 200 状态**。
- **Mock 生成**：把 HAR 条目转 `route.fulfill`/`routeFromHAR` 回放；未命中策略（`update`/`abort`/`fallback`）按测试意图选。

## 六、安全纪律（强制）

1. **HAR=凭据集合**：cookies、`authorization` 头、POST body（含密码/签名字段）全在明文里。落盘即按机密对待：不入版本库（`.gitignore`）、不贴聊天/issues/commits、用完删或脱敏（删 `cookies[]`/`headers[].authorization`/`postData.text` 中的敏感值后再存档）。
2. **site-memory 只记指针**：复核记录的「七件套取证」节记 HAR 的**路径与条目数**，不摘录内容。
3. **共享/交接前二次检查**：哪怕已"脱敏"，重查一遍 queryString 与 postData——签名字段、会话 id 常伪装成普通参数。
4. **需登录才录的流程**：先登录后录制会把凭据灌进文件；若目的只是端点识别，尽量用游客态录结构、凭据另出（api-derivation 会话节）。

## 七、分析与验证

- **成功判据（回放/客户端）**：真实业务数据断言（字段值域/条数/与页面展示一致），非 200 状态；回放未命中按策略处理并记录。
- **har-diff 判读**（实测回执）：`无共同端点` = 两次录的不是同一流程，先对齐操作；`参数位置` 列表即函数签名候选；噪声参数用 `--ignore`。
- **失败分诊**：`content.text` 空 → 录制器没存正文，重录（`recordHar: { content: true }`）或浏览器现取；`entries` 为 0 → 录制起点晚于导航，把录制挂在导航前；HAR 里全是 document/script → 目标 API 未触发，检查操作是否真的走到了该流程。
- **大文件**：entries 上千时先按 `_resourceType`/host 过滤再分析，避免整读。

## 八、常见坑（实测）

- 裸 `.har` 直接喂 `har-diff` 得空结果（顶层键不匹配）——先提 entries。
- 扩展通道不要为录 HAR 反复重启浏览器换 headless——用监听清单等价替代（单会话纪律优先）。
- `timings` 各段 `-1` 表示未发生（如复用连接时 `dns/connect`），不是错误。
- `recordHar.content` 在新版 Playwright（1.65 实测）是**枚举 `'omit'|'attach'|'embed'`，不是布尔**——传 `true` 报 `options.content: expected one of (embed|attach|omit)`。
- HAR 在 `context.close()` 时才 flush——浏览器没关完就看文件会拿到空/半截。
- 本机经 `createRequire` 引用七件套 playwright-core 的实际嵌套路径：`D:/npm/node_modules/@playwright/test/node_modules/playwright-core`（顶层 `D:/npm/node_modules/playwright-core` 不存在，勿写死——运行时现查）。
- 离线再推导姿势（实测）：`context.close()` 后纯读 HAR——按 `_resourceType ∈ {xhr,fetch}` 过滤、排除三方统计域、按 `method+host+path` 聚类出端点表，GraphQL 场景可直接从 `postData.text` 读 `operationName`；全程零网络请求。
- WS 流量在标准 HAR 1.2 外（`_webSocketMessages` 扩展字段），WS 取证走 [js-reverse-workflow.md](逆向/js-reverse-workflow.md) 网络与 WS 节。

## 来源标注

概念与字段 = HAR 1.2 规格与 Playwright 扩展字段，工具无关；录制矩阵 = 本机七件套实测（playwright-cli 0.1.25 无 --save-har、playwright-mcp 0.0.86 无 --save-har、chrome-devtools-mcp 内存保留最近 3 次导航请求、har-diff --help 三种输入形态）；判据句 = 各域既有文档（api-derivation/protocol-forensics/network.md/js-hooks.md）汇流，本篇不改写其内容、只做 HAR 视角的总纲。
