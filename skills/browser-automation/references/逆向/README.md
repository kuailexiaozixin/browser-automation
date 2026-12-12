# 逆向（references 域索引）

本域承接"JS 逆向取证、打包/混淆还原、sourcemap、hook、反调试、加密协议、行为检测分析"类需求。为避免把"方法/工具/规则/流程/框架/体系/机制"七个平行维度混在一层造成重叠，本域按**两个正交维度**组织：

- **调查主线**（横向）：面对一个目标按什么顺序推进、每步门禁、工具怎么选——`reverse-playbook.md`。
- **对象专题**（纵向）：按逆向对象分篇，每篇一个主题、互不重叠。

## 场景内工作流主线

先沿**调查主线**（`reverse-playbook.md`）定目标与合规 → 分层定位 → 先静态后动态 → 观测与意图分离 → 导出工作台 → 验证交付，每一步按对象类型到下方**对象专题**取对应篇；专题是主线的"弹药库"，不是并列清单。`reverse-rigor.md` 贯穿全程，负责让结论站得住。

**跨场景协同**：接口推导的录制侧（HAR）与 [../爬虫/](../爬虫/README.md) 共用 `har-guide.md`；浏览器连接/会话纪律见 [../浏览器自动化操作/](../浏览器自动化操作/README.md)；遇到"参数推导不出来 / 结论反复推翻"这类卡点，转母 SKILL 第 5 步「纪律化诊断回路」——先建可证伪假设与最小反馈回路，再继续取证，不靠反复试错。

## 一、调查主线（先看这个）

| 文档 | 何时读 |
|---|---|
| [reverse-playbook.md](reverse-playbook.md) | 面对一个逆向目标不知从何下手时：定目标与合规→分层定位→先静态后动态→观测与意图分离→导出工作台→验证交付；含 AI-native 工具设计原则与各阶段工具映射 |
| [reverse-rigor.md](reverse-rigor.md) | 要让结论站得住时：动态状态分类（类型/来源/节奏）、离线重建逐级升级、完成契约、观察/推断/未知三分、摘要优先与脱敏 |

## 二、对象专题（按逆向对象取用）

| 对象 | 文档 | 何时读 |
|---|---|---|
| 站点接口 | [api-derivation.md](api-derivation.md) | 把网站操作转成直接调内部 API 的客户端：录制→识别→提取→生成→验证；含"接口可推导 vs 检测层拦截"的分流 |
| 检测/反检测 | [cdp-detection-surface.md](cdp-detection-surface.md) | 检测信号三层成因、只读自检暴露面（协议/渲染/行为）、整体一致优于单字段、逐级升级（环境→执行→人工）、CDP 静默导航 |
| JS 代码 | [js-reverse-workflow.md](js-reverse-workflow.md) | 脚本分析、断点与暂停态求值、Hook 与断点驱动取舍、网络与 WS、状态清理复现、可复盘；含**L1-L5 取证深度阶梯**（网络观察→发射栈→断点局部→hook 中间值→本地重放，摘 hook 复现才算验收）、**契约三态判据**（not-honoured / honoured-equivalently / undecidable-parameter-inert，换值对照组不可省）、发射栈 callFrames/frames 字段陷阱 |
| 反调试形状 | [anti-debug-shapes.md](anti-debug-shapes.md) | 只读文本认反调试形状（debugger 语句、计时求差、窗口尺寸探针、字符串拼构造函数）；**只报形状不做对抗**，与运行时链路/拆包通道互不替代 |
| 拆包与字符串表 | [bundle-reverse.md](bundle-reverse.md) | 不装解析器读 JSONP 模块图与可证字符串表（旋转表/异或表）；**解出几条只说明解出几条**，控制流平坦化/VM 型混淆不碰 |
| hook 片段库 | [js-hooks.md](js-hooks.md) | 零依赖、粘进 Console 即生效的分组取证片段（network/storage/crypto/dom/runtime）+ 降噪配置 + 反例清单；**挂上 hook 的读数只算线索，摘 hook 复现才算验收** |
| sourcemap | [sourcemap.md](sourcemap.md) | 把压缩产物的行列问回源文件；位置与原文是两问，**三种"查不到"成因不同**，mappings 差分编码三累加器铁律 |
| 协议收口 | [protocol-forensics.md](protocol-forensics.md) | 三问塌缩（真实请求/真实动态状态/可本地重建）、五行门禁、观察者效应、cookie 四证据面、固定向量、K1-K5 交付阶梯、证据契约与采集礼仪 |
| 加解密链路 | [crypto-flow-reverse.md](crypto-flow-reverse.md) | 识别算法、挂钩观察入参出参、定位密钥来源；含**页面内 WebCrypto 可用性判据**（about:blank 无 subtle、btoa 单字节陷阱、cookie/CORS 可见性边界） |
| 加解密桥接 | [crypto-bridge.md](crypto-bridge.md) | 把逆向结果变成可改包通道（解密→改包→加密代理链）、可逆/不可逆分清 |
| 验证码与行为挑战 | [captcha-and-challenges.md](captcha-and-challenges.md) | 文字验证码取图交 Agent 识别；行为挑战的只读自检、状态清理复现、通过观测（仅七件套范围） |
| 流量存档（HAR） | [har-guide.md](har-guide.md) | HTTP Archive 全生命周期：规格字段、录制矩阵（headless recordHar vs 扩展通道监听清单）、识别/提取/回放/凭据卫生；api-derivation 与 protocol-forensics 的录制侧供给 |

## 三、关系

主线回答"先做什么后做什么、用什么工具"；专题回答"这类对象具体怎么逆向"。专题里的具体命令来自七件套真实工具面，值现读不写死。反检测的产品级组件（driver 级补丁、二进制指纹 patch、打码服务、住宅 IP 池）按需选型，不写入本技能依赖。

命令形态以工具实时帮助为准。

## 来源标注

- 来源 = 本文件是域导航索引，列出域内篇目与路由；篇目内容判据见各篇自身「来源标注」节。
