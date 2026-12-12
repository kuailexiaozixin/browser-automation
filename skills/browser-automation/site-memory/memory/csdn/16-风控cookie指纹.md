---
name: CSDN 风控 cookie 指纹（bc_bot_* 系列）
summary: 实测 cookie 含 bc_bot_session/token/rules/score/fp 五大风控项 + dc_session_id/fid 等；bc_bot_score 疑为风控评分，挑战成功后由浏览器写入，是 521 是否被触发的关键
tags: [CSDN, 风控cookie, bc_bot, 指纹, bc_bot_score, 反爬]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-12（登录态 document.cookie 名清单）；机制解读参照 15 篇调研。

## 站点事实

- 实测登录态 `document.cookie` 名清单（只记名称，不记值）：

```
uuid_tt_dd, dc_session_id, bc_bot_session, fid, c_segment, bc_bot_token,
bc_bot_rules, bc_bot_score, bc_bot_fp, hide_login, dc_sid, popPageViewTimes,
Hm_lvt_6bcd52f51e9b3dce32bec4a3997715ac, HMACCOUNT, _clck, loginbox_strategy,
dc_sid, UserName, UserNick, AU, UN, BT, p_uid, csdn_newcert_weixin_43693509,
_clsk, c_pref, c_ref, c_first_ref, c-sidebar-collapse, vip_auto_popup,
Hm_lvt_e5ef47b9f471504959267fd614d579cd
```

- **风控指纹五件套**（`bc_bot_*`）：
  - `bc_bot_session`：风控会话标识
  - `bc_bot_token`：风控令牌（疑为 15 篇 JS 挑战 `getCookie` 算出的结果）
  - `bc_bot_rules`：下发的风控规则
  - `bc_bot_score`：**疑为风控评分**——分数高低可能影响是否触发 521（推断，标注为推断）
  - `bc_bot_fp`：浏览器指纹（fingerprint）
- 统计/会话类：`Hm_lvt_*`/`HMACCOUNT`（百度统计）、`_clck`/`_clsk`（起来/统计）、`dc_session_id`/`dc_sid`/`fid`（会话）、`uuid_tt_dd`（设备/访客 ID）。
- 身份类：`UserName`/`UserNick`/`AU`/`UN`/`BT`/`p_uid`/`csdn_newcert_<username>`（认证凭证，见 17 篇）。

## 界面定位

| 目标 | 取法 |
|---|---|
| 风控 cookie 名 | `document.cookie.split('; ').map(x=>x.split('=')[0])` |
| 是否有风控项 | 检查 `bc_bot_*` 是否齐全 |
| cookie 值 | **不读取、不记录**（机密 + 反爬敏感） |

## 会话与凭据

- 真实浏览器加载 CSDN 页面时自动执行挑战 JS（15 篇）、写入 `bc_bot_*`；随后同会话的请求带上这些 cookie，通常能正常访问。批量 fetch 触发 521 往往是因为调用模式异常导致风控重判，而非缺 cookie。
- **只记 cookie 名与语义，绝不记录值**——值既是凭据（17 篇）又是风控敏感信息，入记即为违规（verify-notes 的 SECRET_RES 也禁凭据值形态）。

## 交互流程（风控观察工作流）

1. 需要判断会话"健康度"时，`eval` 只取 cookie **名列表**，检查 `bc_bot_*` 五件套是否齐全。
2. 遇 521：说明风控 challenged，不伪造 bc_bot_token/score；用真实浏览器会话、降频、或如实记需住宅 IP。
3. 不修改/注入 bc_bot_* cookie 去"骗过"风控——越界且脆弱。

## 七件套取证

- `run-code --filename`：`page.evaluate(() => document.cookie.split('; ').map(x=>x.split('=')[0]))` 取名（实测 30 项）。
- 关键断言（2026-12-12）：bc_bot_session/token/rules/score/fp 五项均在位；身份 cookie UserName/UserNick/AU/UN 在位。

## 协同

- 挑战机制 → 14/15 篇；身份 cookie → 17 篇；登录态写操作 → 12 篇。

## 复核记录

- 2026-12-12 首建：30 项 cookie 名实测；bc_bot_score 为评分属推断，已标注。

## 来源标注

- 判据：cookie 名为实测；bc_bot_* 语义为合理推断（标注推断），不作铁证。
- 命令：playwright-cli 实时帮助为准。
