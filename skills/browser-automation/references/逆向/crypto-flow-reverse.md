# 加解密链路逆向：识别算法、观察入参出参、定位密钥

## 判据（why，工具无关）

站点把敏感数据在前端加密后再发出，逆向的目标是搞清楚"用了什么算法、密钥从哪来、明文/密文如何对应"，从而能独立复现或验证这条链路。判据：

- **先观测再推断**：不要看到一串 Base64 就猜算法。先用观测手段记录"调用了哪些加解密/编码函数、传了什么、返回什么"，再由行为推断算法，比纯静态读混淆代码快且准。
- **挂钩在调用边界**：最有效的观察点是加解密函数的**入口与出口**——包装目标函数记录入参摘要与返回值摘要，不改动其行为、不替页面算结果。这样页面逻辑照常跑，你只拿到事实。
- **导航前注入**：hook 要在页面脚本执行前装好（用"在新文档上执行脚本"这类能力），否则页面初始化阶段的一次加密会漏掉；观察完要移除注入，避免污染后续页面。
- **摘要而非全文**：密钥、明文可能很长或很敏感；记录类型/长度/前缀摘要即可定位链路，不把完整机密塞进日志或上下文。
- **密钥来源要单独定位**：固定密钥常硬编码或藏在全局变量，动态密钥来自接口/会话/时间。观察"加密函数的某个参数在多轮里是否恒定"能区分两者；密钥的提取与脱敏要符合国家秘密与隐私要求。
- **静态特征作辅助**：常见算法有可识别特征（AES-GCM/SM4 的分组与模式、RSA/SM2 的非对称签名、HMAC 的定长摘要、JWT 三段式、Base64/Hex 编码），作为"该挂钩哪些函数"的线索，不能替代运行时观测。
- **只在授权范围内做**：加解密链路逆向用于授权测试与自有系统排查；不要绕过他人系统的保护措施。

**为什么先观测调用边界再推断算法、而不是先猜**：一串 Base64 只说明它被编码过，不说明算法、模式、密钥与用途——猜算法猜中的概率低、猜错的成本是整条链路在错误假设上推演。调用边界的入参/出参摘要是事实层：长度、定长字段、分块形状直接排除大半候选（GCM 密文长明文 16 字节、RSA 产物等于模数长度），剩下的候选再用静态特征收窄。观测走在推断前面，链路从一开始就钉在事实而不是联想上。

**为什么摘要而非全文、且密钥来源必须单独定位**：密钥与明文全文进日志，一是不可逆地扩散机密（日志会落盘、被引用、进上下文），二是多数情况下根本不需要——定位链路需要的是"哪个参数恒定、哪段在变、长度如何"，类型与长度摘要已足够。密钥来源单独定位是另一层：固定密钥与动态密钥的取证动作完全不同（前者搜全局变量与硬编码，后者追接口/会话/时间源），多轮比较参数恒定性是成本最低的区分法；不先分清就去"找密钥"，会在错误的来源层翻遍也找不到下手处。

## 工具做法（how，命令形态）

工具：本技能自带 CDP 薄封装与加解密观察器（`python scripts/run.py cdp ...`、`python scripts/run.py crypto-hook ...`）+ playwright-cli + chrome-devtools-mcp 补位。函数名、表达式、端口、url 关键字按实际现读、不写死。

**1）列出页面可用的加解密/编码函数**：

```
python scripts/run.py crypto-hook list --port <端口> --url-key <目标>
```

**2）挂钩并观察入参出参**：

```
python scripts/run.py crypto-hook watch --apis "<函数路径,逗号分隔>" [--trigger "<触发表达式>"] [--wait <毫秒>] --port <端口> --url-key <目标>
```

`watch` 在导航前注入只读包装、可选执行一个触发表达式、读回调用日志、结束移除注入。日志记录函数名与参数摘要（字符串前缀、字节长度），不改返回值。

**3）手动挂钩（需要更细控制时）**：用 CDP 薄封装发 `Page.addScriptToEvaluateOnNewDocument` 注入自定义观察脚本，`Page.reload` 后触发，`Runtime.evaluate` 读回，`Page.removeScriptToEvaluateOnNewDocument` 移除：

```
python scripts/run.py cdp send "Page.addScriptToEvaluateOnNewDocument" '{"source":"<观察脚本>"}' --port <端口> --url-key <目标>
python scripts/run.py cdp send "Page.reload" '{"ignoreCache":true}' --port <端口> --url-key <目标>
python scripts/run.py cdp eval "<触发表达式>" --port <端口> --url-key <目标>
python scripts/run.py cdp eval "<读回日志的表达式>" --port <端口> --url-key <目标>
```

**4）定位密钥来源**：多轮触发同一加密，比较密钥参数是否恒定；用只读求值观察全局候选值（如配置对象、会话字段）与加密参数的关系：

```
playwright-cli -s=<session> eval "<只读表达式：读候选密钥来源>"
```

**5）请求侧对照**：确认加密结果确实被发出、发给哪个端点：

```
playwright-cli -s=<session> requests
python scripts/run.py cdp send "Network.enable" '{}' --port <端口> --url-key <目标>
# 订阅 Network.requestWillBeSent / requestWillBeSentExtraInfo 收集请求与头
```

**chrome-devtools-mcp 补位**：需要带调用栈的控制台、按内容过滤请求、在指定源码行打日志点时，用 `get_console_message`、`list_network_requests`、`get_network_request`、`set_logpoints`（配合 `evaluate_script` 读回）。cdm 具体参数以其工具面为准；它不具备的任意协议命令仍用 cdp 薄封装。

## 页面内密码学可用性判据（WebCrypto 面）

识别加解密链路前先分清**"想在页面里做密码学，能不能成"**——这是判算法的第一步，也是移植/重写时的边界。判据：

- **页面里能用的密码学就是 WebCrypto 那一套**（`crypto.subtle`）：它没有的（MD5、DES、RC4、国密），浏览器就真没有，别指望"绕一下就有了"。摘要实测形状：SHA-256 / SHA-1 / SHA-384 输出 32 / 20 / 48 字节，MD5 调用直接抛 `NotSupportedError: Algorithm: Unrecognized name`——**不是写法问题，是它不在算法表里**。
- **`about:blank` 上没有 `crypto.subtle`**（`window.isSecureContext === false`）：最容易踩的坑是载荷起手 `goto('about:blank')`，结果所有摘要/HMAC/AES/RSA 全报 `undefined`，看着像"浏览器不支持 WebCrypto"，其实是导航到了一个没有它的地方。**要用 subtle，先 `goto` 到一个 http(s) 源**；`127.0.0.1` / `localhost` 算可信源，明文 HTTP 也是安全上下文。
- **形状写错的报错长什么样**（记报错原文，它们不会告诉你正确写法）：
  - `importKey('raw', bytes, 'HMAC', …)` → `HmacImportParams: hash: Missing or not an AlgorithmIdentifier`；正确形状是第三个参数给对象 `{ name: 'HMAC', hash: 'SHA-256' }`。
  - AES-GCM 密文 = 明文长度 + **16（GCM 认证标签）**——看到密文比明文长 16 字节就是 GCM 的标签，不是 padding；AES-CBC 是补到 16 的整数倍。**长度差是识别加密方式的第一线索**，比猜算法名靠谱。
  - RSA 签名/密文长度 = 模数长度（2048 位 → 256 字节）：抓到一个"看起来很长"的固定长度字段，先按模数长度反推它是不是 RSA 产物。
  - `exportKey('raw')` 拿到的裸字节可以 `importKey` 回去再解——**密钥一旦导出，在 JS 里就是一段可读的字节**，别把它当黑盒。
- **Base64 的两个陷阱**：`btoa` 收的是 **latin1 字节序列**，直接喂非 ASCII 字符串会抛 `InvalidCharacterError`（不是静默出乱码）——带中文的签名串要先 `TextEncoder` → 字节 → 逐字节 `String.fromCharCode` → `btoa`；`atob` 出来的是字节含义的字符串，当文本读会把 `0xff` 读成 `ÿ`。**"我们的 base64 和 node 的不一样"绝大多数是这个原因，不是加密不同**。
- **cookie 与响应头的可见性边界**（与 `js-hooks.md` storage 组、`protocol-forensics.md` 四证据面对账）：
  - **页面 JS 永远读不到 `Set-Cookie`**——它属于禁止列出的响应头，`xhr.getAllResponseHeaders()` 与 `fetch` 的 `response.headers` 都看不到；想核对"服务器给我种了什么 cookie"走 Playwright 层（`request.allHeaders()` 含 cookie、`context.cookies()` 是唯一同时给值和属性的入口）。
  - **`HttpOnly` 只挡页面 JS，不挡请求**：登录态照样带上；它防的是 XSS 偷 cookie，不是防浏览器层看见。`request.headers()` 不含 cookie、`request.allHeaders()` 含——想核对"我到底发出去了什么"用后者。
  - **CORS 分治**：ACAO 决定请求成不成功；`Access-Control-Expose-Headers` 决定成功后能读哪几个自定义响应头。跨源时简单响应头之外的一律看不见（连 `date` 都不给）——**别把"读不到"当成"服务器没发"**，Playwright 层复看那里是全的。跨源资源计时条目 `transferSize` 归零是"不让你知道"，不是"没传输"。
  - `about:blank` 上读 `document.cookie` / `localStorage` 直接抛 `SecurityError`（无权源）——读到空容易被误写成"cookie/存储被清了"，真相是**这个源没有任何权限去读**；任何要碰 cookie、localStorage、subtle 的载荷都必须先 `goto` 一个真实源（先证明在正常页面里读得到，再谈"被清了"）。

## 来源标注

- 判据 = 加解密链路逆向的通用原则（先观测再推断、调用边界挂钩、导航前注入、摘要而非全文、密钥来源定位、静态特征辅助、授权范围）+ 页面内密码学可用性表（WebCrypto 面、Base64 陷阱、cookie/CORS 可见性边界），工具无关。
- 命令 = 取自本技能 CDP 薄封装、加解密观察器、playwright-cli 的命令面，chrome-devtools-mcp 工具名与参数取自其工具面；CDP 命令参数以所用浏览器版本的协议为准。文中函数名、表达式、端口等一律现读、不写死。
