# 浏览器指纹的只读观测（fingerprint observe）

## 判据（why，工具无关）

浏览器指纹是站点用来区分设备的信号组合，分两层：

- **渲染层指纹**：Canvas / WebGL / 字体 / AudioContext 等由浏览器与设备共同决定的输出——这一层**可以在页面内读到**，本技能能观测；
- **TLS 握手指纹**（JA3/JA4）：在 JS 执行之前由网络栈决定——这一层页面脚本读不到，属浏览器/网络栈层。它来自 ClientHello 的版本/密码套件/扩展列表/椭圆曲线等字段，是各 TLS 库（浏览器、脚本语言、curl）的固有"笔迹"；改 User-Agent 头只改了 HTTP 层声明，改不了握手字节，二者不一致反而是强识别信号。

**最稳的"反指纹"不是伪造，而是用真实环境**。扩展模式连到的是用户日常浏览器本身，天然带来不可伪造的一致性：

- **真实指纹**：UA、插件数、语言、`hardwareConcurrency`、屏幕尺寸、WebGL renderer 都是这台真机的真实值，彼此天然自洽；无需逐字段注入，也就不会制造"UA 说一个系统、渲染像另一台机器"的矛盾；
- **真实 TLS 握手**：扩展连的是真实浏览器进程，握手由浏览器自身的 TLS 栈发出，JA3/JA4 与 HTTP/2 参数是真浏览器的真实值——这一点是脚本层伪装根本做不到的（JS 碰不到握手字节）。要过"连接层指纹"这一关，复用真实浏览器比用专门库伪造握手更直接；
- **真实 cookie / 登录态**：扩展复用用户 profile 的会话，目标站点看到的是长期、连续、带真实历史的身份，而不是一次性干净会话；
- **真实行为轨迹**：操作发生在用户真实浏览器窗口里，鼠标/键盘/时序是真实交互产物，比脚本合成事件更难与真人区分；
- **真实性可自检**：真实环境留下的信号特征（`webdriver` 为 false、`chrome.runtime`  absent、视口小于窗口尺寸因为有真实边框、插件数非 0）可通过只读 eval 读回确认——**读到这些一致值，比"改了某个字段"更能说明环境可信**。

判据总结：**观测渲染层是为了知道暴露了什么；要"不被识别为自动化"，优先用扩展复用真实浏览器，而不是在干净实例里逐字段伪装**。整体一致 > 单字段伪造；真实来源 > 事后修饰。

## 工具做法（how，七件套命令形态）

**1）只读观测渲染层信号**：

```
playwright-cli -s=<session> eval "() => ({
  ua: navigator.userAgent,
  languages: navigator.languages,
  platform: navigator.platform,
  hardwareConcurrency: navigator.hardwareConcurrency,
  webgl: (() => { const c=document.createElement('canvas'); const gl=c.getContext('webgl');
    return gl ? gl.getParameter(gl.RENDERER) : null; })(),
  canvasHash: document.createElement('canvas').toDataURL().slice(-32)
})"
```

**2）用扩展模式复用真实浏览器**（见 `governance/browser-lifecycle-discipline.md` 的连接门禁）：

```
playwright-cli -s=<session> attach --extension=msedge --config=<含Edge可执行路径的配置>
playwright-cli -s=<session> eval "() => ({
  webdriver: String(navigator.webdriver),        # 真实浏览器为 false
  plugins: navigator.plugins.length,             # 真实浏览器通常非 0
  innerW: innerWidth, outerW: outerWidth,        # 真实窗口 innerW < outerW（有边框）
  chromeRuntime: !!(window.chrome && window.chrome.runtime)
})"
playwright-cli -s=<session> tab-list              # 读回用户真实标签，确认复用的是登录态 profile
```

读回的这些值来自真实浏览器，**不修改任何属性**——只用来确认当前环境是"真实一致"的。断开用 `detach`，不用 `close`（见生命周期纪律）。

**更完整的信号清单与成因**见 `逆向/cdp-detection-surface.md`（协议/渲染/行为三层信号与逐级升级）。

## 来源标注

渲染层指纹可在页面内读取、TLS 指纹在 JS 前由网络栈决定——属浏览器工作原理，工具无关；扩展模式复用真实 profile 带来真实指纹/登录态/行为轨迹，是"整体一致优于单字段伪造"判据的直接体现；`eval` / `attach --extension` 属 playwright-cli 工具面，参数现读不写死。
