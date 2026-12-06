# 检测面与反检测：信号成因、只读自检、逐级升级（detection surface）

## 判据（why，工具无关）

前面各篇逆向的是"站点的接口"；本篇逆向的是**检测方如何识别自动化**。总判据：被拦住时先分清"接口流程问题"还是"检测层拦截"，再按"先理解信号成因 → 只读自检暴露面 → 逐级升级对策"推进，而不是一上来就上重手段。

**一、检测信号分三层**（自检与对策都按这层归位）：
1. **协议层**：调试协议的使用方式留痕（启用某调试域会向页面发出可观测事件，如启用运行时域后页面传带 getter 的对象、序列化触发可见钩子）；启动参数（自动化开关）、输入事件参数关系（合成事件 pageX 与 screenX 恒等）也属此层。由工具/浏览器配置决定，页面级脚本通常改不了。
2. **渲染层**：Canvas / WebGL / 字体 / 音频 / GPU 等由浏览器与设备共同决定的输出，以及"各属性之间是否自洽"（UA 说一个系统、指纹像另一台机器）。
3. **行为层**：鼠标轨迹、时序、点击分布、导航模式（如跳过浏览直奔结算）——与真人操作模式的差异。

**二、几条关键认知（避免走弯路）**：
- **TLS 握手本身不是破绽**：驱动真实浏览器时握手就是该浏览器的真实握手；真正缺的是"多套 profile 轮换 + 渲染一致性 + 行为 + 服务兜底"的产品级组合。HTTP 代理会终止 TLS 并替换指纹，SOCKS 代理才转发原握手——代理类型影响这一层。
- **移除假补丁优于添加假属性**：手工伪造 `navigator` 字段（插件数组、canvas 噪声、硬编码硬件、删 webdriver、languages getter）每加一个就制造一处潜在不一致；把自动化留下的痕迹**删掉**、让真实浏览器自己报告，比逐个伪造更稳。
- **整体一致 > 单字段伪造**：成熟方案用生成模型从真实设备数据采样出互相一致的指纹组合、用 UA 反向约束指纹，主线程与 worker 报告的值必须一致（只改主线程会制造新不一致）。
- **headless 与真实登录态不可兼得**：无头壳能驱动页面，但通常打不开带登录态的真实 profile；需要登录态时用扩展模式复用或持久化上下文的可见窗口。
- **挑战型防护不是 OCR 题**：行为挑战（无感挑战、工作量证明、Web API 探测、环境信号采集、token 一次性校验）没有"图里的字"可认；对抗是系统级工程，本地规则追不上云端持续更新的模型（详见 `captcha-and-challenges.md`）。
- **CDP 静默导航**：调试域（网络/调试器）一旦启用本身留痕。判据是"按需启用"——加载/导航时默认不激活，直到某操作真需要抓包或下断点才开启、用完关闭。

**三、逐级升级（被拦时的对策顺序）**：
① **环境层**：真实浏览器 + 一致配置 + 限速 + 会话轮换，先用下面的自检确认暴露面；② **执行层**：行为拟真、必要时专用反检测方案；③ **人工层**：验证码/双因素/权限不足转人工接管（见 `governance/agent-safety.md` 的 HANDOFF 四态）。不要一上来就上最重手段。

**为什么先分信号层、再动手**：三层信号的成因与治理点完全不同、且不在同一个手里。协议层留痕由工具与浏览器配置决定（启用调试域、启动参数），页面脚本改不了，硬改它就是在错误的层级上花力气；渲染层是设备与浏览器共同决定的输出，逐个伪造字段只会制造新的不一致；行为层才在执行节奏手里。先按层归位才能知道"这一拦该动哪件工具"——归错层，手段再重也打不中。伪造字段的诱惑恰恰来自把三层混成一层来治：补一个 `navigator` 字段看起来修复了一个信号，实际上在渲染层新增了一处"自称与实测对不上"的破绽。

**为什么只读自检要排在对策之前**：对策顺序的前提是先知道暴露面在哪。自检是只读读回（不改任何属性），成本几乎为零，却能回答"这一拦到底是哪一层在拦"——没做自检就上执行层手段，等于在不知道病灶的情况下开处方：行为拟真、专用方案一个个试，试错本身还会在行为层留痕、让下一轮更难判。自检把猜测换成读数：先分清接口问题还是检测拦截、是哪一层信号，再逐级升级，每升一级都有读数背书。

## 工具做法（how，命令形态）

工具：playwright-cli（七件套之一）。以下 eval 都是**只读自检**——读回当前浏览器暴露的信号，不修改任何属性；值一律现读、不写死。

**1）读协议/环境层信号**：

```
playwright-cli -s=<session> eval "() => ({
  webdriverProp: 'webdriver' in navigator,     # 属性存在本身就是信号，即使值为 false
  webdriverValue: navigator.webdriver,
  hasChrome: !!window.chrome,
  hasRuntime: !!(window.chrome && window.chrome.runtime),
  uaIncludesHeadless: /HeadlessChrome/i.test(navigator.userAgent),
  plugins: navigator.plugins.length,
  languages: navigator.languages
})"
```

**2）读视口/屏幕关系（headless 常见破绽）**：

```
playwright-cli -s=<session> eval "() => ({
  innerW: innerWidth, outerW: outerWidth, screenW: screen.width,
  dpr: devicePixelRatio, hasFocus: document.hasFocus()
})"
# 关注 innerW / outerW / screenW 的关系是否异常（如三者恒等）
```

**3）读渲染层签名（Canvas，自造元素、不依赖页面是否已有）**：

```
playwright-cli -s=<session> eval "() => {
  const c = document.createElement('canvas');
  const x = c.getContext('2d');
  x.fillStyle = '#f00'; x.fillRect(0,0,10,10);
  return c.toDataURL();                          # 同一环境稳定、跨设备不同
}"
```

**4）整体一致的合规配置**：需要真实登录态与一致环境时，用持久化上下文 + 真实通道 + 可见窗口（Playwright core 的 `chromium.launchPersistentContext({ channel: 'chrome', headless: false })` 形态），不要逐字段注入；参数以所用 Playwright 版本的 API 为准。

**5）CDP 静默导航**：调试域按需启用——导航时不激活网络/调试器域，直到工具真的需要抓包或下断点才启用、用完关闭（见 `js-reverse-workflow.md` 的 Network/Debugger 命令）。

**补位：chrome-devtools-mcp**：需要看启动 flags / 网络层细节时用 `evaluate_script { pageId, function }` 只读求值、`list_network_requests { pageId }` 判断"被拦"是检测层挑战还是接口错误；`pageId` 取自实时页面列表、不写死。cdm 不提供指纹伪装/打码能力，这部分不在本技能做法内。

## 来源标注

判据 = 自动化检测与反检测的通用原理（三层信号成因、TLS/profile 边界、移除假补丁优于添加、整体一致、挑战非 OCR、逐级升级），工具无关；命令 = 取自 playwright-cli 命令面、Playwright core 公开 API 与 chrome-devtools-mcp 工具面，参数以实时帮助 / API 为准。文中占位值一律现读、不写死。
