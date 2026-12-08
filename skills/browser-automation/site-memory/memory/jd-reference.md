---
name: 京东搜索取数
summary: 京东全站（搜索/类目/详情/移动端）对自动化访客会话统一登录墙；风控为设备指纹型（risk-cdn/seq/s.js），旁路穷尽；gl-item 解析待登录态重估
tags: [京东, jd, 搜索, 风控, 登录墙, 反爬]
kind: reference
noteTypes: [reference]
---

来源：四篇公众号文章（正则/BeautifulSoup/CSS/XPath 四法抓京东商品信息，均以 `https://search.jd.com/Search?keyword={urlencode}&enc=utf-8` + `li.gl-item[data-sku]` 解析为核心主张）；文章年代久远（urllib 直连取 HTML 时代）。

## 站点事实

- 首页 `https://www.jd.com/` 访客可达（标题「京东(JD.COM)-正品低价、品质保障、配送及时、轻松购物！」）。
- 搜索直达 `https://search.jd.com/Search?keyword={urlencode}&enc=utf-8` 访客态被双重拦截：先跳 `https://cfe.m.jd.com/privatedomain/risk_handler/03101900/?returnurl=…`（标题「京东验证」），再落 `https://passport.jd.com/new/login.aspx?ReturnUrl=…&czLogin=1`（标题「京东-欢迎登录」）。
- 文章主张的 `li.gl-item[data-sku]` 卡片与 `.p-img/.p-price/.p-name` 字段：本轮三次（直达/首页会话后/站内搜索框）均未能进入结果页，**未验**；该 DOM 形态为文章时代的结构，大概率已漂移，不得按文章直接复用。

## 界面定位

| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| 搜索框（首页） | 关键词输入 | `#key, input[name="keyword"]`（本轮 exists 未验成，searchTry 输出未见 found） | 未登记 | 主文档 | 直接构造 Search URL（访客态会被墙） |
| 结果卡片 | 商品条目 | `li.gl-item[data-sku]`（**未验**，文章主张） | 未登记 | 结果页 | 登录态重测后登记 |
| 等待条件 | — | — | — | — | 风控跳转后 DOM 计数恒 0，勿误判空结果 |

## 会话与凭据

- 登录探针：`search.jd.com` 跳 `passport.jd.com/new/login.aspx`（`czLogin=1`）或先落 `cfe.m.jd.com/privatedomain/risk_handler/` = 访客态被风控拦截，须用户本人登录。
- cookie 名称：本轮未列举（unknown）。
- 不做：不代登录、不绕验证码；风控页（risk_handler）不是可解析页面，勿在其上下文继续取数。

## 交互流程

- 访客路线已穷尽（2026-12-06 三路全拦）：①直达 Search URL；②先 `goto` 首页建会话再进 Search；③首页搜索框输入+Enter。三路终态均为 passport 登录页。
- 登录态路线（待用户登录后重估）：登录会话内直达 Search URL → 滚动触发懒加载 → 再验 `li.gl-item[data-sku]` 是否仍为卡片结构。
- 失败分诊：URL 出现 `cfe.m.jd.com/privatedomain/risk_handler` → 风控拦截，停手请用户登录，不重试轰炸；`gl-item` 计数 0 且 URL 非 search 域 → 判拦截非空结果。

## 七件套取证

- 三路拦截证据：`playwright-cli run-code` 单会话实测（2026-12-06），落点 URL 与页面 title 已录上方；本轮未存截图/HAR。
- 访客可用面：首页可达（title 正常）；搜索域无任何匿名端点验证成功。

## 复核记录 2026-12-06（首建 + 旁路逆向轮）

- 文章四主张核验：搜索 URL 形态（域名/参数名）与记忆一致但被墙；直取解析路线全败（风控+登录墙），`.gl-item` 结构未验标 stale。
- **旁路逆向轮（同日）**：`item.jd.com/{sku}.html` 商品详情 → passport 登录；`list.jd.com/list.html?cat=…` 类目列表 → passport 登录；`so.m.jd.com/ware/search.action` → `plogin.m.jd.com` 移动登录墙——**全站统一登录墙，无可匿名旁路**。
- **风控机制逆向**：`risk_handler` 页无 meta refresh、无 iframe；passport 落点加载 `static.360buyimg.com/risk-cdn/seq/s.js`（环境指纹序列采集）、`wl.jd.com/wl.js`、`fido-source` trace-chain/ubc 等——设备指纹型风控，非延时跳转型，等待不可过、页面上下文无可解析数据。
- 结论：invalid（访客态全站直取）、unknown（登录态）。待用户本人登录后复跑登录态路线再更新；登录前本案例仅全站墙与风控链事实可用。
