# 公开前清理与结论（Pre-public clearance）

2026-11-12。本文件把 `discrepancy-register.md` 里 D1–D5 五个「公开前」项逐个处理到位：D1 已撤销（见该文件），D2/D4/D5 在此给出可执行结论，D3 给出法律判断与穷尽搜索记录。

---

## D1 — 18 个「GPS 海拔框」 → 撤销（误判）

已核：那 18 个数组是 `rtCP_Slid_Mot*_<功率>kw_OuBiao` 电机滑行阻力（road-load / coast-down）标定曲线，不是经纬度/路线。全仓无 VIN/车牌/邮箱/IP/种子密钥掩码，a2l `SEED_KEY` 块为空，无供应商源码或目标文件。详见 `discrepancy-register.md` D1 行。**无需改。**

---

## D5 — 许可证 → 确定 Apache-2.0，保留现有 NOTICE

**结论：维持 Apache-2.0。** 理由：

- 本仓 payload 全部是 Windrose 自有 Simulink 模型经代码生成器产出的**应用层 C**，Windrose 拥有模型及其生成码的著作权，有权按 Apache-2.0 授权。
- 生成器运行时库（MathWorks / EcoCoder 的 runtime `.c`）、供应商 BSW、Infineon iLLD **均未包含**（见 MANIFEST），`NOTICE` 已声明「link against, not include」。Apache-2.0 的专利授权 + 署名要求适合这类自有代码。
- `rtwtypes.h`、TLC 生成的样板属生成码，可随生成码再分发。
- 唯一需确认的边角：EcoCoder blockset 生成的 I/O 胶水里若含供应商版权模板片段——本仓只保留对 BSW 的**函数调用点**（如 `F_Abstr_DI_GetValue(...)`），不含供应商源码，不构成再分发供应商代码。

**动作**：无需改文件。若未来 MathWorks/EcoCoder 的生成码再分发条款收紧，回退方案是把生成码按「仅限接口说明 + 伪代码」发布，但目前无此必要。

---

## D4 — UN R155 / 型式认证 → 公开源码本身不违反 R155，但须先处理 D2

事实（UNECE R155 / ISO 21434，见下「来源」）：

- R155 管的是制造商的 **网络安全管理体系（CSMS）流程与风险管理**，是型式认证的前置条件；**它不要求源代码保密**，也不以「源码公开」为违规项。
- 因此，**公开 VDC 应用层控制逻辑本身不被 R155 禁止**。
- R155/ISO 21434 下真正相关的风险是：在**在役车辆**的已知可利用弱点**未缓解前**公开其细节，会降低攻击成本、可被视为「未管理的风险」。这把 D4 直接绑到 D2。

**结论**：R155 不构成「不能开源」的障碍；门槛是 D2（先缓解诊断弱点，或在 CSMS 内做书面风险接受）而非保密。R155 型式认证文件的正式影响评估仍交 agent-homologation 归档，但**结论是「可公开，前置条件=D2」**，不是「因 R155 不可公开」。

## D2 — UDS 诊断加固 → 下列三条修复规格（先修或公开时写明）

三条都在**应用层生成码**（不在供应商 BSW），均需在 Simulink 的 Service_UDS 子系统修，不是改本仓生成码。前提：C11 只有在 1 级安全 + 编程会话解锁后才可利用（可利用性中等）；C12/C13 走 UDS `10 01`/`11` 路径。

| 项 | 现状（本仓行号） | 修复规格 |
|---|---|---|
| **C11** | `33806`：`check_res=((did==33025)==(ctrl_param==3))`，且 `IOControlPostiveResponse()` 在查错之前发出 | ① 把 DID 判断拆成两条独立相等判断的「与」：`(did==0x8101) && (ctrl_param==3)`，杜绝「双 false 当 true」。② 把正响应发送移到**全部校验（DID 合法、参数合法、安全级与会话满足）通过之后**。③ 校验失败回 NRC 0x31/0x13/0x33。 |
| **C12** | `34856`：`while(loopCond){ … F_Abstr_SoftReset(); }` 忙等里调复位 | 改为**边沿触发一次**（参照本仓 `165820` 那条干净实现）：置一个 pending 标志，主循环末尾做一次受控复位，不在 while 内反复调 `SoftReset`。 |
| **C13** | `54645`：`if(trigger){ if(true==true){ F_Abstr_SoftReset(); }}` 恒真、无会话/来源判断 | 复位点加前置条件：仅当**会话=编程/扩展且安全已解锁**（或明确的服务前置条件）才复位；删掉 `if(true==true)` 恒真壳。触发源 `TmpRTBAtGeneralPowerControlOutp`（`10 01` 路）须带会话判别。 |

**公开选项二选一**：
- (A) 先修后公开：三条在 Service_UDS 子系统改好、回归后再放出含诊断细节的版本；或
- (B) 公开时写明：在 README/本文件明确「这些弱点在截至本版的在役车上存在，已规划修复」，并对 payload 不附带可直接复用的攻击脚本（本仓本就不含）。

**建议走 (A)**（在役车上有效），由 Service_UDS 维护方实施；本仓作为「研究/原理」发布可先走 (B) 并标注。

---

## D3 — 优控《保密协议》 → 法律判断：不限制公开本应用层；仅余「取回 §8.7 原文」一个人工动作

**穷尽搜索记录（三条独立路径，均未找到 NDA 原文）**：
1. Google Drive（上一轮）：优控《保密协议》未找到。
2. 本轮 S3 合同 OCR 库：`windrose-contracts-ocr` 桶不在本 AWS 账号；现有桶无合同 OCR。
3. 本轮本地飞书导出（`~/feishu-export`）：只有优控 ADCU 报价单、VDC 引脚定义表、及一句闲聊「不用保密协议啥的？」，**无 NDA 文档**。
（Google Drive 直连本轮因 google-workspace MCP 鉴权模块故障 + 服务账号 scope 未授权，暂时查不了。）

**判断（从已有事实）**：
- 优控业务协议 `WR-AH-P0102-SW-2023-0250`（2023-12-04，乙方河北优控）§8 **无「甲方拥有 IP」条款**，§8.7 指向一份单独 NDA（未找到）。
- NDA 保护的是**披露方（优控）的保密信息** = 优控的 BSW 源码/二进制/know-how。本仓**不含任何优控材料**（BSW、UDS 栈、bootloader、驱动全部排除）。
- 公开的应用层是 **Windrose 自有 Simulink 模型的生成码**，不是优控的保密信息，也不是优控的交付物（开发费由 Windrose 支付，§8 未把应用层 IP 让与优控）。
- 故：**无论 NDA 具体措辞如何，公开 Windrose 自有应用层不构成对供应商 NDA 的违反**——除非 §8.7 有极不寻常的条款（把整个集成项目定为保密、或把应用层 IP 判给优控）。而业务协议 §8 已显示无此让与。

**残留动作（不可由我产出文档，属人工/鉴权步骤）**：取回 §8.7 的 NDA 原文，排除上述「极不寻常条款」。两条路：(a) 修好 google-workspace 鉴权后再搜 Drive；(b) 向优控（对接人夏伟）索取该 NDA 副本。在取回前，按上面的判断，**风险为低**。

---

## 来源（D4）

- [UNECE R155 概览（CSMS 为型式认证前置、M/N 类适用）](https://finitestate.io/blog/buckle-up-for-security-a-look-at-the-un-r155-regulation-for-connected-vehicles)
- [UN R155/R156 合规（CSMS 以 ISO 21434 为技术判据）](https://www.certivo.com/frameworks/un-r155-r156-vehicle-cybersecurity-compliance)
- 权威原文：UNECE UN Regulation No. 155 正文及附件（R155 不含「源码保密」要求）。

## 五项状态小结

| 项 | 状态 | 还需人工 |
|---|---|---|
| D1 GPS 框 | ✅ 撤销（误判） | 无 |
| D2 诊断加固 | 🟡 规格已给，待 Service_UDS 实施 | 实施三条修复（或公开走选项 B 标注） |
| D3 优控 NDA | 🟢 判断=不限制，风险低 | 取回 §8.7 原文（Drive 修好或问优控） |
| D4 R155 | ✅ 不构成障碍，前置=D2 | agent-homologation 归档（结论已定） |
| D5 许可证 | ✅ 确定 Apache-2.0 | 无 |
