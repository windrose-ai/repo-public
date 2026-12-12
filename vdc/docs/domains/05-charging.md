# 05 充电与能量（WH11 VDC，模型 WH11_12_15_VDC_V1_1_03L_GLB_BW，版本 1.3167）

来源：分段笔记 out/000、003、005、006、009、010、011、024、025、028、029、030、031，并回到 chunks/*.c 逐条核对；标定值来自 calibrations.tsv 和 chunks/*.ref；规范来自 spec_v53_front.txt 与 spec_v53_tail_note.md（D53 = 规范 V5.3）。

**时间基准**：本域全部逻辑在 step2（10 ms，031 中 `cLimit[2] = 10`）。Stateflow 的 `temporalCounter` 和各 `ti*` 计数器每拍 +1，下文「N 拍」= N × 10 ms。通用延时 `Chart(条件, 开延时, 关延时)` 的两个参数单位是 ms。`TaskTi(n)` 每 n+1 拍出一次 1 拍脉冲（005.c:5274，`Cnt >= Input` 时清零出脉冲），所以 TaskTi(25)/(50)/(5) 的实际周期是 260 / 510 / 60 ms，不是分段笔记里写的 250 / 500 / 50 ms。

**配置字**：`VehConfig_eunm_cal_Open = 1`，所以运行时 BatType、FcuType、LCC2Type、RCC2Type、DoublechgType 等都取 EOL 写入值（`VhCfg_*_wrt`，来自 DID 0xF010），不是 calibrations.tsv 里的标定值（标定值：BatType 3、FcuType 0、LCC2/RCC2Type 0、DoublechgType 1、HWType 1）。代码里 BatType 的分支：1 = LFP 4 包（BRM 电池类型 3，028 的零扭矩选择也按 1 = LFP）；2、3 = 6 包（截止电压名 NCMYW / NCMZH）；4 / 其他 = 4 包、BRM 电池类型 6。

---

## 一、实现逻辑

### 1. 两把枪的硬件与通道

| 项 | A 枪（左，L） | B 枪（右，R） |
|---|---|---|
| CC2 采样 | ADC12 `SInVC_Chg1_CC2` → `Out_ezo` | ADC11 `SInVC_Chg2_CC2` → `Out_jj3` |
| 唤醒线 | WAKE1 `SInVC_Chg_Wakeup` | WAKE3 `SInVC_Chg_Wakeup2` |
| 充电许可 | `QCM_QCVDCPremitA = Chg_Wakeup && Out_ezo` | `QCM_QCVDCPremitB = Chg_Wakeup2 && Out_jj3` |
| GB/T 报文通道 | CAN_CTRL_C | CAN_CTRL_B |
| 状态机 | c102（`DC_Interactive`，变量后缀 `_e/_l/_LA`） | c103（`DC_Interactive_k`，后缀无 / `B`） |
| 快充继电器反馈 | `rxPDUDCchargeAPaselaystatus` | `rxPDUDCchargeBPasrelaystatus` |
| 超时常数 | `CRM_TimeoutCntL = 3100`、`CML_TimeoutCntL = 500` | `CRM_TimeoutCntR = 3100`、`CML_TimeoutCntR = 500` |

- **CC2 判定**（009 §10）：AD 值落在 [Low, High] 内，经 Chart 开/关各约 200 ms。阈值按 `LCC2Type/RCC2Type` 选国标 / CCS1 / CCS2 / MCS 四组标定，四组数值完全相同：Low 600、High 2200。
- 另有一组 CC2 诊断（020 §11）：≥ 3150 置「CC2 高」、≤ 3100 解除；≤ 200 置「CC2 低」、≥ 250 解除；Chart 开 10 s、关 2 s。
- `L/R` 后缀对应左/右枪，不是区域。两组超时常数值相同，代码里没有按 AreaType 改超时。

### 2. GB/T 27930 交互状态机（c102 / c103）

顶层：INIT → DC_Interactive → DC_Err。

- **INIT**：Premit 为真时进入 HandShake/HandShakeStart，清除 SPN3901–3907 与各报文使能，`QcmDebugSta = 21`。

**DC_Interactive 子状态与调试码 `QcmDebugStaA/B`**

| 阶段 | 子状态（调试码） | 进入下一步的条件 | 超时（拍 → 秒） |
|---|---|---|---|
| HandShake（QChrgSt 1） | HandShakeStart | 收到 CHM（A `Delay_DSTATE_g1`，B `stCHM_RxFlagB`）→ BHM（22）；或直接收到 CRM=0x00 → BRM | CHM 1000 → 10 s：SPN3901，异常码 1，发 BEM |
| | BHM（22） | CRM=0x00 → BRM（23） | CRM00 3100 → 31 s：SPN3901，码 1，BEM（只在 BHM 内计数） |
| | BRM（23） | CRM=0xAA → HandShakeEnd（24）。A 枪另要求在 BRM 停留 ≥ 20 拍（0.2 s），B 枪无此要求 | CRMAA 500 → 5 s：SPN3902，码 1，BEM |
| QcParCfg（QChrgSt 2） | BCP（31） | 收到 CML（`CmlJudgeRslt = 3`）且在 BCP 停留 A ≥ 200 拍（2 s）/ B ≥ 30 拍（0.3 s）→ BRO_SART（33），BRO=0x00 | CML 500 → 5 s：SPN3903，码 1，BEM |
| | BRO_SART（33） | `JudgeChargeAllow()` 为真 → ClsQcRly（34），请求快充继电器闭合 | 设计上 500 拍（码 6），实际不会触发（见第三章 3.2） |
| | ClsQcRly（34） | ≥ 300 拍（3 s）、`QCM_stQckChrgErr ≠ 1`、快充继电器反馈 ON → BRO_END（35），BRO=0xAA | 无计时 |
| | BRO_END（35） | CRO 收到且 =0xAA → QcParCfgEnd（36） | CRO 512 → 5.12 s，或 BRO 累计 6016 → 60.16 s：SPN3904，码 3，BEM |
| Charging（QChrgSt 3） | BCLBCS_Send（41）→ 下一拍 BSMBCS_BatInfo_Send（42） | 每拍调用 `JudgeChrgStop()`、`TimeOutClear()` | CCS：A 100 拍 / B 500 拍：SPN3905，码 3。实际不会触发（见 3.1） |
| ChrgDataStatistic（QChrgSt 4） | BST（51） | 在 BST ≥ 30 拍且收到 CST → BSD（52），撤销继电器请求 | CST 500 → 5 s：SPN3906，码 7，BEM |
| | BSD（52） | 继电器反馈 OFF 且 ≥ 50 拍 → ReqQcRlyOpen（53） | CSD 1000 → 10 s：SPN3907，码 7，BEM（计时从进入 ChrgDataStatistic 起算） |
| | ReqQcRlyOpen（53） | 收到 CSD → SendDataInfoEnd（54） | — |
| | （54） | ≥ 200 拍 → QcmFinsh（60），QChrgSt 5 | — |

- `JudgeChargeAllow()`：只判 `CML_MinOutputVoltage ≤ 请求最高电压 ≤ CML_MaxOutputVoltage`，不判电流。
- 「收到某报文」= 最近 300 拍（3 s）内收到过（010 §21）；CCS 的接收标志保持 600 拍，但见 3.1。
- **任一阶段**收到 CEM：握手阶段码 2，配置/充电阶段码 4。
- **停充判定结果 ≥ 1**（握手、配置阶段）→ 码 5 + BST。
- **配置阶段枪断开或快充故障** → 码 6 + BST。
- **Charging 阶段的转移**（按优先级）：
  1. CEM → 码 4。
  2. `JudgeChrgStop` 返回 2 → 码 5 + BST。
  3. 返回 1 → 正常进入 BST。
  4. A 枪：枪断开 / `QCM_QCVDCPremitA == OFF` / `QCM_stQckChrgErr == 1` → 码 6 + BST。B 枪：只判枪断开 / `QCM_stQckChrgErrB`。
- **返回 INIT**（正常结束）：Premit 为假、QChrgSt = END、`QCM_stChrgRdy == OFF`、计时 ≥ 100 拍。即必须拔枪或唤醒线消失才能再次充电。
- **GB 版本判定 `GBQCVer()`**（只在 HandShake 内调用）：
  - CHM 版本 = Major << 8 + Minor。
  - 等于 0x534331（5456689）→ `stGBQCVer = 2`（GB2023_GD）。
  - 等于 0x0101（257）→ 1（GB2015）。
  - 其他值保持原值；上电初值 0，按非 2 处理。

**DC_Err**

- **入口**：
  - 异常码 5、6、7 → 先置 BST 使能，再进 AbnrmActnToOpenRly（QChrgSt 11，调试码 122，撤继电器请求）。
  - 异常码 1–4 → 直接进入，不发 BST。
- **AbnrmActnToOpenRly**：
  - 继电器反馈 OFF 且 ≥ 500 拍（5 s）→ QcmFinsh_f（调试码 140，QChrgSt 5）。
  - 期间调用 `JudgeCst()`：异常码 5/6 时等 CST；收到 CST 则停 BST、发 BSD；500 拍未收到 → SPN3906 + BEM。BSD 期间 500 拍未收到 CSD → SPN3907 + BEM。
- **回 INIT**：Premit 为假、END、`stAbnrmActnFinish`、≥ 500 拍，同时清 SPN3906/3907。

**停充判定 `JudgeChrgStop()`**（A 005.c:5351，B 006.c 同构）

| 条件 | `stChrgStpRasn` | 返回 |
|---|---|---|
| 收到 CST，且 `Add_dr4/Add_ljz ≠ 0` | 4 | 1（正常） |
| 收到 CST，且上值 = 0 | 7 | 2（异常） |
| 未收到 CST，且 BMS 侧停充条件连续 ≥ 52 拍（0.52 s） | 1 | 1 |
| 其他 | 不变 | 0 |

- `Add_dr4 = ConditionReached | SuspendsArtificially<<2 | FaultSuspension<<4 | BmsActivelySuspends<<6`，只含 CST 第 1 字节的 4 个原因字段，不含充电机过温、连接器故障、电流/电压异常等其余 8 个字段。
- **BMS 侧停充条件**：
  - A：`DataTypeConversion_odt = QCM_QCFullFlag(上拍) || QCM_CellFaultFlag(上拍) || QCM_ChflgOverChg`（009.c:289，030.c:4281）。
  - B：`DataTypeConversion_ig5` 同构，过充标志为 `Delay1_DSTATE_kc`。
  - 过充标志：充电上电状态机输出 `Ch_flag` 出现 1→0 时置位。A 保持 80 拍（0.8 s），B 保持 200 拍（2 s）。
- 原因 5、6 的分支永远进不去（见 3.3）。

**异常码 `stAbnrmActnReq_LA/LB`**

| 码 | 含义 | 后续 |
|---|---|---|
| 1 | 握手 / 配置报文超时 | BEM |
| 2 | 握手阶段收到 CEM | — |
| 3 | CRO/BRO 超时（CCS 超时也写 3，但不可达） | BEM |
| 4 | 配置 / 充电阶段收到 CEM | — |
| 5 | 停充判定 | BST |
| 6 | 枪断开 / 快充故障 / 许可撤销 | BST |
| 7 | CST / CSD 超时 | BEM |

### 3. 单枪 / 双枪仲裁（c3）

输出：
- `QCM_ChrMode`：0 = 未充，1 = 单枪，2 = 双枪。
- `QCM_TwoGunCurReduce`：请求降流。
- `ChrMode_Step`：步骤码。

**InitMode**
- 只有一枪 Premit 且该枪调试码在 20–40 → OneGun（Step 3）。
- 两枪都 Premit 且调试码都在 20–40 → TwoGun（Step 10）。

**OneGun**
- 某枪到 42（且另一枪 ≤ 42，或处于 Two2One）→ OneChr_Success，ChrMode = 1。
- 两枪都在 20–40 → 转 TwoGun。
- 一枪 ≥ 120 且另一枪 < 20 → Fail。
- 两枪许可都失去，或 ChrOver，且 ≥ 300 拍（3 s）→ InitMode。

**TwoGun**
- init_d：任一枪在 40–42 → Interactive，降流请求 = 1。
- Interactive：两枪都在 40–42，且降流反馈 `CHR_Reduce_CurrFed == 1` → TwoChr，ChrMode = 2。
- TwoChr：一枪 42、另一枪 ≥ 50 → Two2OneReduce（降流）。
- Two2OneReduce：
  - 另一枪到 60/140/≤20 且降流反馈，或在此 ≥ 3000 拍（30 s）→ 内部 OneGun。
  - 之后满足「仅一枪许可」且 ≥ 500 拍（5 s）→ 顶层 OneGun。
- 两枪都 ≥ 50 或都 < 20 → end。

**降流反馈 `CHR_Reduce_CurrFed`**
- 来自 c172（024 §15）：`Switch23_pd`（双充时 = `QCM_TwoGunCurReduce`）上升沿后，等系统状态到 120。
- 代码里借用变量名 `CAMF_Acc_flag` 过渡（029.c:2211 → 030.c:926 → 009.c:251），缓冲名为 `CHR_Reduce_Curr_Fb_Buffer`。

**`QCM_GBQCVerCurSta`**
- 双枪：两枪都是版本 2 才取 2。
- 单枪：任一为 2 就取 2。
- 其他：1。

### 4. 充电电流上限 `QCM_RxImax`（010 §24，010.c:4150–4229）

- **单枪上限**：
  - 初值 500 A；收到 CML 后取 |CML 最大输出电流|。
  - ChrMode 由非 0 变为 0 时复位为 500。
  - 再按版本封顶：版本 2 为 500 A，其他为 400 A。
- **合成**：
  - 双枪：2 × min(A, B)。
  - 只有 A 在 42：取 A；只有 B 在 42：取 B。
  - 其他：400。
  - 再与上一拍 `Product_poz + 30` 取小。
- **输出**：`QCM_RxImax = 结果 × 10`，单位 0.1 A。

### 5. 充电机电流偏移 −400 / −3000

- **接收**：
  - 版本 2：CCS 用 218/228 解包（−3000 A），CML 最大电流用 CML1 报文（×0.1 − 3000）。
  - 版本 1：CCS 用 219/229（−400 A），CML 用 ×0.1 − 400。
  - 选择量是上一拍的 `stGBQCVerA/B`（030.c:4311–4318）。
- **发送**：
  - BCL：版本非 2 用 17U/31U（−400），版本 2 用 18U/32U（−3000）。
  - BCS：版本非 2 用 7U/21U，版本 2 用 8U/22U。
  - BCP：版本非 2 用 15U/29U，版本 2 用 16U/30U。
  - BCP 的最高允许充电电流写死：GB2015 包为 −400 A 编码（原始值 0），GB2023 包为 −500 A（原始值 25000）。

### 6. 发给充电机的 BMS 报文（A：011；B：029）

- **传输**：J1939 TP。`txFEB7_DA_val = 86`（0x56），不是 0xFF，所以走点对点多包（目标地址 0x56），不走 BAM。

| 报文 | 周期（实际） | 主要内容（代码字面） |
|---|---|---|
| BST | 每拍（10 ms），BST 使能时 | 字段见下 |
| BCS（PGN 4352，9 B） | 260 ms | 充电电压 = `rxPDU_InputVoltage`，电流 = 电池总电流，最高单体电压 12 bit，SOC = 显示 SOC 限 0–100，剩余时间 `Switch2_mrv` |
| BHM / BEM | 260 ms | BHM 最高允许电压 = `QCM_stReqChrgVoltMax` |
| BRM（PGN 512，49 B） | 260 ms | 字段见下 |
| BRO / BSD / BSM | 260 ms | BSM 只用 CMU1 的探针号与单体编号 |
| BCP（PGN 1536，13 B） | 510 ms | 字段见下 |
| BCL | 60 ms | 请求电压 `QCM_stReqChrgVoltMax`，请求电流 `MCM_ACCurCmdI_A`，模式字节常数 1 |

- **BRM 字段**：
  - 电池类型：BatType 1 为 3，其他为 6。
  - 868.7 / 887.4。
  - 705.04（BatType 1）/ 729.12（BatType 2、3）/ 486.09（其他）。
  - 版本字段：版本 2 时 49 / 21315 / 90，否则 1 / 1 / 255。
  - VIN 来自 UDS；生产日期等字段为 0。
- **BCP 字段**：
  - 单体最高允许电压：3.65（BatType 1）/ 4.35（其他）。
  - 最高允许电流：常数，见第 5 节。
  - 705.04 / 729.12 / 486.09。
  - 868.7 / 887.4。
  - 最高允许温度：常数 55 ℃。
  - SOC。
  - 当前电压 = `rxPDU_InputVoltage`。
- **BST 字段**（011.c:625–703）：

  | 字段变量 | 内容 |
  |---|---|
  | `Switch_mcd` | 上拍 FullFlag（达到条件） |
  | `Switch_jti` | 绝缘 Lv3 |
  | `Switch_n2m` 与 `Switch_bzqt` | 同为 `MER_ChrTptOverFlt` |
  | `Switch_hyy` | 任一 CMU 故障码 27 |
  | `Switch_bfml` | 总电流过流 Lv2 |
  | `Switch_hg0` | 任一 CMU 故障码 3、22、48 |
  | `Switch_phk` / `Switch1_g1j` | A / B 收到 CST |
  | `Switch_n4l` / `Switch1_hy1` | A / B 枪 CC2 断开 |

- **请求最高电压 `QCM_stReqChrgVoltMax`（A、B 相同，硬编码）**：
  - FcuType 1：886.0 V。
  - BatType 1：868.7 V（= 3.65 × 238）。
  - 其他：887.4 V（= 4.35 × 204）。
- **发给 CMU 的继电器报文**（0x10016827，CAN_CTRL_F，003 §3、011 §7）：
  - 6 个负极继电器状态、6 个 `QCM_BatiRelayCutReq`、`SOutVC_DCChgAPlusRlyCtrl`。
  - 带滚动计数与 CRC8。
  - `Bat_NegRly_1` 写了两次。

### 7. 逐包截止、充满、降流（010 §25–26）

- **截止单体电压**：
  - LFP（BatType 1 或 FcuType 1）为 `CutOFF_CellV_LFP = 3.65`。
  - BatType 2 为 `CutOFF_CellV_NCMYW = 4.28`；3 / 其他为 `CutOFF_CellV_NCMZH = 4.28`。
  - `QC_CutOffCellV_open = 1`，所以用上面的值，不用 `QC_CutOffCellV = 3.5`。
- **单包截止请求 `QCM_BatiRelayCutReq`**：ChrMode 1/2 且该包最高单体 ≥ 截止值时置位。ChrMode 回 0 后计满 300 拍（3 s）清除。
- **单包降流 `QCM_BatiReduceCur`**：截止请求且该包继电器仍闭合时为真；持续 ≥ 2000 拍（20 s）→ `QCM_BatiReduceCurOverTim`。
- **单包隔离**：
  - 024 §16：截止请求且 `Ch_flag == 1` → `cmuNfull_cov = 1`；在指定系统状态下、电流 ≤ 5 A 时断开该包继电器。
  - 满充标志写 EEPROM 地址 27（030 §8）。
- **充满 `QCM_QCFullFlag`**：
  - FcuType 1 时为 `MQC_MaxCellVUse ≥ 截止值`。
  - 否则为「截止请求数 ≥ 有效包数」且 ChrMode 1/2，连续 2 拍。
- **充电用最高单体 `MQC_MaxCellVUse`**：只取继电器闭合的包，充电期间只升不降；闭合包数减少、FullFlag 或 ChrMode = 0 时重置。
- **充电用最低单体 `MQC_MinCellVUse`**：同样只升不降。011.c:615–623 字面如此。
- **充电用最高 / 最低温**：断开的包按 −40 / 215 处理。跳变滤波：差 1 ℃ 连续 1500 拍，或差 > 1 ℃ 连续 30 拍，才接受新值。

### 8. 包间压差 / 总压过压 / 单体故障汇总（011.c:1–90）

- **包间压差**：ChrMode 1/2 且收到报文的包「最大总压 − 最小总压」≥ `QCM_BatCompareV_LFP = 15 V`（BatType 1）或 `_NCM = 10 V`，连续 20 拍（0.2 s）→ `QCM_BatCompareVOverflag`。
- **总压过压**：ChrMode 1/2 且 6 包原始总压最大值 ≥ 868.7 V（BatType 1）或 873.12 V（其他，硬编码，= 4.28 × 204），连续 50 拍（0.5 s）→ `QCM_BatMaxVOverflag`。
  - 这里不看是否收到报文，也不分 4 / 6 包。
- `QCM_CellFaultFlag = 降流超时 || 压差 || 过压`。
- 计数器在条件不成立时当拍清零，即连续计数。

### 9. 充电阶段 c30 / c31（011.c:96–181）

- **c30**（FcuType ≠ 1）：
  - ChrMode 1/2 → wait 10 拍（0.1 s）→ QC_Chr_Step。
  - Step 判定：充电用最低温 ≤ 4 → 1；51 ≤ 最高温 ≤ 54 → 2；其他 → 3。
  - 充满、单体故障或 ChrMode 0 → StandBy。
- **c31**（FcuType 1）：最低温 ≤ −1 → 1；56 ≤ 最高温 ≤ 59 → 2；其他 → 3。
- 只有 Step 3 计算目标电流；Step 1/2 时目标电流为 0。

### 10. 充电倍率查表与电流图谱（010 §27、011 §3）

- **逐包倍率 `QCM_BATiCurCmd`**：
  - 按该包（最高温，SOC）、（最低温，SOC）各查一次，取小。
  - BatType 1 用 `QC_SOCMap_LFP`（7 温度 × 17 SOC，0.1–1.0）；其他用 `QC_SOCMap_NCM`（9 × 23，0.1–1.04）。
  - 继电器断开的包取 1.04，ChrMode 0 取 0。
  - 6 包取最小 → `QCM_BATMinCurCmd`。
  - 表值见 out/010.md §27，与 010.ref 一致。
- **图谱电流**：
  - LFP：`min(SOCCellMinTCur_LFP4(MQC_MaxCellVUse), BATMinCurCmd) × ChargeRateA_LFP(230)`。
  - NCM：`min(SOCCellMinTCur_LFP5(...), BATMinCurCmd) × ChargeRateA_NCM(161)`。
  - FcuType 1：`min(NCM1 表, NCM2 表) × 95`。
  - LFP4 / LFP5 / NCM1 / NCM2 的表值不在 .ref 和 const_params.c 中。
- **故障系数**（由 `QCM_stQckChrgErr` 选择）：

  | `QCM_stQckChrgErr` | 0 | 1 | 2 | 3 | 4 | 5 | 其他 |
  |---|---|---|---|---|---|---|---|
  | 系数 | 1.0 | 0 | 0.5 | 0.6 | 0.7 | 0.8 | 0.9 |

  - `QCM_stQckChrgErr` = 上拍 `inter_ChrgPwrLimitCoeff_Chrg`（故障诊断给出的充电限功率等级，030.c:4285）。
- **总图谱**：`Product_poz = 图谱 × 系数 × 闭合包数`（A）。
- **目标电流**（Step 3 时）：版本 2 为双枪 ≤ 1000 A、单枪 ≤ 500 A；其他版本为双枪 ≤ 800 A、单枪 ≤ 400 A。

### 11. 电流闭环（011.c:183–470，ChrMode 1/2 时执行）

- **实测编码**：(QCM_BatCur + 3200) / 0.1，取最近 25 拍滑动平均。`QCM_BatCur` 为 CMU1–6 电流之和（FcuType 1 用 BDU），充电为负。
- **目标编码**：(3200 − 目标) / 0.1。
- **c29 节拍**：A 态 250 ms → B 态，B 态停留 `20 × 步长` ms（上限 4000 ms）后回 A。
- **进入 B 的第一拍**：
  - 误差 > 20（2 A）时：步长 = (kp 表(误差) × 误差 + 50) / 100，上限 2000（单位 0.1 A）。kp 表 11 点，值未给出。
  - 实测 > 目标 + 20 → 请求 + 步长；实测 < 目标 − 20 → 请求 − 步长。
- **请求 `QCM_CurReq_01`**（0.1 A）：

  | 条件 | 请求值 |
  |---|---|
  | 充满 / 单体故障 / 充电阶段未许可 | 0 |
  | 任一包降流，或双枪降流，或 `QCM_BatFaultCurReduce == 1` | 30（3 A） |
  | 许可连续 ≥ 400 拍（4 s） | 闭环值，≤ 12000（1200 A） |
  | 前 4 s | 200（20 A） |

  - 再限幅到 [10, `QCM_RxImax`]。
  - `QC_MaxCurReqLimUP_open = 1`，所以 `QC_MaxCurReqLimUP = 500` 这一级不生效。
- **输出**：`MCM_ACCurCmdI_A = −(ChrMode 1 ? 请求 : ChrMode 2 ? 请求 × 0.5 : 0) / 10`，单位 A。两把枪的 BCL 都发这个值；双枪时每枪发一半。
- 离开 ChrMode 1/2 时清零。

### 12. 剩余充电时间（010 §5）

- **未进入末段**：
  - 已充 < 5 Ah：(1 − SOC/100) × 额定 Ah / 额定电流 × 60（分钟）。
  - 已充 ≥ 5 Ah：每积满 4 Ah 更新一次 = 剩余 Ah / 当前电流 × 60；SOC > 95 时剩余 Ah 固定为 15。
- **额定值**（按 CMU 通讯故障包数 0…6 取值）：

  | 故障包数 | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
  |---|---|---|---|---|---|---|---|
  | 额定 Ah | 966 | 801.78 | 637.56 | 473.34 | 309.12 | 144.9 | 0 |
  | 额定电流（DoublechgType = 0） | 70 | 58.1 | 46.2 | 34.3 | 22.4 | 10.5 | 0 |
  | 额定电流（DoublechgType ≠ 0） | 100 | 83 | 66 | 49 | 32 | 15 | 0 |

  - FcuType ≠ 0 时额定 Ah 为 95。
  - 额定 Ah 不按 BatType 区分。
- **末段**：最高单体 ≥ 3.65（BatType 1）/ 4.3（BatType 2）/ 4.28（其他），且显示 SOC = 99，且在充电。
  - 此时改用倒计时：BatType 不是 1 也不是 4 → c129，6→1，首段 50 s，之后每 45 s；BatType 1 或 4 → c159，4→1，每 45 s。
- **输出**：经 ±50/s 斜率限制和 1/11 滤波 → `Switch2_mrv`，进 BCS。

### 13. 充电状态 `MultiportSwitch7_l`（009 §16）

- c196 的输入 `UnitDelay_kli` = 上拍 (`BCL_En || BCL_EnB`)，见 030 §4、009.c:965。
- **取值**：

  | 值 | 条件 | 含义 |
  |---|---|---|
  | 1 | 插枪且正在发 BCL | 充电中 |
  | 2 | 插枪、未发 BCL、未结束过 | 插枪未充 |
  | 3 | 插枪、BCL 已停 | 本次已结束 |
  | 0 | 其他 | — |

- 3 的上升沿用作 SOC 更新与 EEPROM 写入事件。

### 14. 电量、Ah 与 EEPROM

| 量 | 算法 | 清零 / 写入 |
|---|---|---|
| 本次充电 Ah `ChgBat_Ah` | 充电中 Σ\|I\| × 0.01/3600 | 无 WAKE1/WAKE3 时输出 0 |
| 放电 Ah `DisChgBat_Ah` | 非充电 Σ\|I\| × 0.01/3600 | KEYON 关时输出 0 |
| 本次充电 kWh（CMU 侧，010 §14） | 每包 I ≤ 0 时 \|I\|·U，4 或 6 包合计 | 状态 0 时清零 |
| 累计充电 kWh（CMU 侧） | EEPROM 19/20/22（24 bit）+ 本次积分 | 状态 3 上升沿写回；积分在「状态 3 持续 800 ms」上升沿清零 |
| 累计充电 kWh（充电机侧，029 §9） | A 枪 CCS 电压×电流 + B 枪 CCS 电压×电流，状态 1 时积分 | EEPROM 23/18/17；状态 3 上升沿写回，790 ms 后清积分。结果 `Delay15_k` 送 TGW |
| 累计放电 / 回收 kWh（009 §17） | 放电 EEPROM 21/16/15 + 净值；回收 EEPROM 26/25/24 | KEYON 断开时写回 |
| 行程放电 kWh | (`DisChgkws_1` + 750) / 3600 | Ready 断开清零 |
| 每台 MCU 充 / 放电 kWh、每包充 / 放电 kWh（030 §10–11） | I·U 积分 | 每次上电初始化清零，不从 EEPROM 恢复（032） |
| 中 / 后桥累计能量（030 §10） | EEPROM 10–13 | 用于轮胎磨损判断 |

### 15. SOC / SOH 仲裁（009 §20，009.c:3380–3600）

- **SOC**：
  - 取 4 包（BatType 1 / 其他）或 6 包（2/3）的 `SOCDisplay` 最小值。CMU 通讯故障或自检 = 0 的包按 255（不参与，除非全部无效）。FcuType ≠ 0 用 `rxCMU1_SOC`。
  - 限幅 0–100，255 保留。
- **SOC 跳变修正 c13 / c719**：
  - `UnitDelay11_hq` 上升沿时记录快照 `B_n.SOC`。
  - c13 处于 _100 态时，显示 SOC = 原 SOC / (快照 × 0.01) + 0.91，即把快照时刻放大到约 100.91，再限 0–100。插枪上升沿退出。
  - c13 的状态输出借用变量名 `Half_Load_Flag_ZF`。
- **SOH**：同样取最小。每包要求自检 ≠ 0 持续 200 ms，否则按 255。
- **输出**：显示 SOC `Switch2_gzw`。
  - 发 CDCU（`SOutVC_SOC`）、BCS、BCP、BSD。
  - 用于回收禁止（> 95）、低 SOC（< 20）、热管理 SOC 滞环（≥ 6 / ≤ 4）。

### 16. 续驶里程（009 §19–21，009.c:4120–4505）

- **发出的值** = `DataTypeConversion5_in` → `SOutVC_RemainMileage`（029.c:2745 → 031.c:211）。
- **能量基数** E = SOH% × SOC% × 基数：
  - 基数按载荷状态取 1020 / 670 / 635 km（非 ZF 用 c109，ZF 用 c110），FcuType ≠ 0 时取 100。
  - AC 或 PTC 功率 > 0 时再减 c627 等级 0 / 5 / 10 / 15。
- **SOC 取值**：充电去抖（500 ms）为假时用事件锁存的 `SOC_g`，为真时用实时显示 SOC。
- **事件后行驶距离**：E 减去这段距离。以下事件清零距离并刷新 `SOC_g`：充电开始、KEYON、载荷变化、km/SOC 比值越界（空载 8.5–11.5，其他 5.5–8.0，开 / 关各 8 s）。
- **后处理**：限 0–1160，1/11 滤波。
- **按 CMU 通讯故障包数降额**：

  | 故障包数 | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
  |---|---|---|---|---|---|---|---|
  | 系数 | ×1 | ×0.83 | ×0.66 | ×0.49 | ×0.32 | ×0.15 | 4095（无效） |

- **低 SOC**：显示 SOC ≤ 3 持续 30 s（Chart 开 30000 ms、关 30000 ms；009.md 写的 300 s / 100 s 不对）→ 该路取 4095。
- **电耗统计**（只用于电耗显示）：
  - c113：每 > 5000 m 用（放电 − 回收）kWh / 距离 × 100 更新。
  - c99：每 60 s 更新。
  - 上电后距离计数 ≤ 6100 m（含 1000 m 偏置）时用启动值 `AvePwrConsum_Start = 109.8`。
  - 平均电耗 `UnitDelay_n` = (电耗 × 0.8 + 109.8 × 0.2) × 0.95。
- **另一个续驶量** `AssyMgt_RemainMileage = SOC% × SOH% × 728（FcuType ≠ 0 时 75）/ (平均电耗/100)`：只有赋值，33 段代码里没有读取。

### 17. 电池放电 / 回收功率限值（025 §2–4）

- **峰值 / 持续放电、峰值 / 持续回收**：取各包 CMU 报文能力值的最小值 × 包数（6 包 ×6；`BatteryFault2_3_flg` 时取包 2–6 最小 ×5；4 包 ×4）。
  - 有包失效时放电改用：Σ 未失效包持续放电 / 10 × `Bat_out_limit_pwrlevel_val`（8），即 80%。
- **回收指令**：

  | 配置 | 公式 |
  |---|---|
  | 6 包 | min（6 包查表倍率）× 161 × min（总压）/ 1000 × `SixBat_Renlimit_pwrlevel_val`（1.5）× 6 |
  | 4 包 | 同上，系数 `FourBat_Renlimit_pwrlevel_val`（2.3）× 4 |

  - 倍率查表用与充电相同的 `QC_SOCMap_*`。
- **回收 SOC 降额**（回收功率 × k/10）：

  | SOC | 100 | 99 | 98 | 97 | 96 | 95 | 其他 |
  |---|---|---|---|---|---|---|---|
  | k | 4 | 5 | 7 | 8 | 9 | 9.5 | 10 |

  - SOC 98 / 97：LFP 取标定 7 / 8，非 LFP 硬编码 7 / 8。
- **`Bat_ChaEnable_flag`**（允许回收充电），以下全部满足：
  - 最高单体 ≤ 4.2 V（NCM，`Ren_MaxCellVoltage_val`）/ 3.45 V（LFP）；回收等级 6 时 NCM 上限改为 4.3。
  - 最低单体 > 2.5 V。
  - 最高温 ≤ 55 ℃。
  - 最低温 ≥ 5 ℃。
  - 无禁止回收标志。
- **峰值 → 持续切换 c737**：
  - 实际功率接近峰值 / 均值 / 持续值分别 ≥ 45 / 50 / 55 s 后，按 `Consttime_val = 60` 线性降到持续值。
  - 低于 0.9 × 持续 5 s，或功率 < −2 kW 2 s 后，恢复峰值。
- **驱动可用功率**：(SOC < 20 ? 持续 : 当前) − 附件功率。
  - SOC < 5 时 × 0.6（`LowSoc_Pwrlimit_Level = 6`）。
  - LFP、最低单体 < 2.75 V 持续 3 s、SOC == 0 时取 16（`LFP_LimitPwr_Const_val`）。
  - 总上限：MotType 3 为 1000，其他为 1300。

### 18. LFP / NCM 低压零扭矩（028 §11，028.c:1236–1331）

- `Product_cwe` = 最低单体电压，`Product_ghe` = 最低温度（024.c:4314–4316 → 010 的 `MultiportSwitch20_g/f`）。
- **c770（NCM）**：(最低温 ≤ 0 且最低单体 ≤ 1.9 V) 或 (最低温 > 0 且最低单体 ≤ 2.2 V)，经 Chart 250 ms。
- **c769（LFP）**：(最低单体 ≤ 0 且最低温 ≤ 1.85) 或 (最低单体 > 0 且最低温 ≤ 2.15)。见 3.6。
- **锁存**：上电进入 init 满 500 拍（5 s）后，条件成立即锁存零扭矩标志，直到 `UnitDelay_ks == 0` 才解除。
- **输出**：`Bat_Typelimit_flag`（BatType 1 取 LFP，否则取 NCM）。全部代码中只有赋值，没有读取。

### 19. 与本域相关的其他接口

- **充电唤醒 `Switch24_e`**：DoublechgType > 0 时 = WAKE1 ‖ (HWType > 0 ? WAKE3 : 热失控 WAKE2)（022 §221）。标定 HWType = 1。
- **结束上电判定**（024.c:877，进入 VdcPDown 的条件之一）：
  - 包 1–4 截止请求 ∧ 包 5、6 截止请求；或 TGW `RemChargFinishCom == 1`；或 `prohibitHv_Chr`。
  - 在 4 包配置下，包 5、6 两项被置为 0。见 3.7。
- **本域没有使用的输入**：`rxCDCU_ChargingModeSelection` 只回传 CDCU（`SOutVC_ChgMode`），不参与停充。`TGW_RemChargCom`、`CDCU_ChargCom` 在 33 段代码里只解包，未见使用。

---

## 二、和规范 V5.3 对照

### 一致

| 规范 | 代码 |
|---|---|
| §4.56 SOC 仲裁：取 6 包最小表显 SOC 发 CDCU / TGW | 取 4/6 包 `SOCDisplay` 最小，发 CDCU / TGW / BMS 报文 |
| §4.57 SOH 仲裁：取最小 | 取最小 |
| §4.71 包间压差 LFP > 15 V / NCM > 10 V 停充 | `QCM_BatCompareV_LFP = 15`、`_NCM = 10`，≥ 阈值持续 0.2 s → 单体故障 → 停充 |
| §4.71 单包到截止电压做单包隔离 | `QCM_BatiRelayCutReq` → CMU 继电器报文 + 024 c185–c190 断开该包（电流 ≤ 5 A） |
| §4.71 用电流积分算单次 Ah、电流×电压算单次能量 | `ChgBat_Ah`；CMU 侧与充电机侧两套 kWh |
| §4.79 SOC < 3% 不显示续航 | SOC ≤ 3 持续 30 s → 4095 |
| STRAT 3.2.9：Tmin ≤ 5 ℃ 时闭环 0 A | c30：最低温 ≤ 4（取整后）→ Step 1，目标 0 |
| §4.78 回收等级 6：SOC > 98 进、< 96 退 | EuAux 热管理使能 `EuAux_brk_SOC_in_Val = 98` / `_out_Val = 96`（数值相同；回收等级 6 本身的进入逻辑不在本域） |
| 快充上下电：充电枪 A+ 唤醒 | WAKE1 / WAKE3 + CC2 构成 Premit |
| 快充预加热：电流需求先配 0 | Step 1（低温）时目标电流 0 |

### 不同（规范值 / 代码值）

| 项 | 规范 V5.3 | 代码 |
|---|---|---|
| §4.71 停充条件 | SOC 100% 停充 | QCM 中没有 SOC = 100 的停充判断。停充由单体截止（所有有效包截止）、单体故障、CST、过充标志触发；SOC 只进倍率表（SOC 100 时倍率 0.1） |
| §4.71 剩余时间 | 查表估算 | 公式：(1 − SOC) × 966 Ah / 额定电流，或剩余 Ah / 实测电流；末段改为 6→1 或 4→1 倒计时；没有查表 |
| STRAT 3.2.9 高温 0 A | Tmax ≥ 50 ℃ 闭环 0 A | 只在 51 ≤ Tmax ≤ 54（c30）或 56–59（c31）时为 0；Tmax ≥ 55 时回到 Step 3，正常给电流 |
| §4.79 首 1 km 电耗 | 固定 120 kWh/100km（TBD） | 启动值 109.8 kWh/100km，用到上电后约 5.1 km（计数含 1000 m 偏置，阈值 6100 m） |
| §4.79 满电续航 | SOC 100% = 600 km（TBD） | SOH 100 × SOC 100 时基数 1020（空载）/ 670（半载）/ 635（满载）km，上限 1160 |
| §4.79 更新方式 | 按六包电流×电压积分每 1 km 更新，瞬时电耗每 10 s | 发出的续航不用电耗积分，用「基数 × SOC × SOH − 事件后行驶距离」。电耗统计每 5 km（c113）/ 60 s（c99）更新，只进电耗显示 |
| §4.79 总电量 | 736 kWh | 728 kWh，只出现在未被使用的 `AssyMgt_RemainMileage` 里 |
| §4.82 放电 / 回馈功率限值 | 六包持续 + 30 s 峰值功率**之和** | 各包能力值的**最小值 × 包数**；失效时为未失效包持续放电之和 × 80% |
| §4.83 充电需求功率 | 电池允许 + DCDC + DCAC + WPTC + 底盘冷却 + PTC + 空调压缩机 | 充电电流目标只由电池倍率图谱 × 包数 × 故障系数构成，本域代码中没看到附件功率补偿项 |
| 快充预加热 | 最低温 < 0 ℃（TBD）进入；按 WPTC 所需功率配置需求电流 | 低温门槛 ≤ 4 ℃（c30）/ ≤ −1 ℃（c31）；低温 Step 1 时目标电流固定 0，没有按 WPTC 功率给电流 |
| §4.72 辅助制动充电模式（欧标）：开关 ON 时真实 SOC 90% 停充 | — | `rxCDCU_ChargingModeSelection` 只被映射成 `SOutVC_ChgMode` 回传 CDCU，没有 90% 停充逻辑 |
| CMU 三级「总压过高」（故障码表 T23） | NCM 880.47 V、LFP 873.5 V | VDC 自身总压过压停充：NCM 873.12 V、LFP 868.7 V（0.5 s）。BCL 请求最高电压 NCM 为 887.4 V，高于这两个门限；LFP 为 868.7 V，等于 VDC 门限 |
| 单体上限 | — | 截止 4.28 V；BCP / BHM 申报 4.35 V（887.4 = 4.35 × 204） |

### 只在代码里有

- GB2023 / GB2015 双版本（CHM 版本 0x534331 / 0x0101），两套电流偏移（−3000 / −400）、两套 BCS / BCP / BCL 打包、两套 CML / CCS 解包。
- 单 / 双枪仲裁 c3、双枪降流握手（`QCM_TwoGunCurReduce` ↔ 降流反馈）、双枪电流上限 2 × min。
- 充电阶段温度窗口 c30 / c31、电流闭环（250 ms 节拍、kp 表步长、前 4 s 固定 20 A、降流时 3 A）。
- 充电故障系数表（`inter_ChrgPwrLimitCoeff_Chrg` → 0 / 0.5 / 0.6 / 0.7 / 0.8 / 0.9 / 1.0）。
- SOC 跳变修正（快照放大到 100%）。
- 两套累计充电 kWh（CMU 侧 EEPROM 19/20/22，充电机侧 EEPROM 17/18/23）。
- LFP / NCM 低压零扭矩 c769 / c770（输出未被使用）。
- 续驶按 CMU 通讯故障包数 ×0.83 / 0.66 / 0.49 / 0.32 / 0.15 降额。

### 只在规范里有

- §4.71 SOC 100% 停充、剩余时间查表。
- §4.72 欧标 90% 停充。
- §4.83 充电需求功率补偿附件、§4.84 回馈同理补偿。本域未见；回收指令里也没看到附件项。
- 快充保温已删、并入远程预热（规范自述），代码中未作对照。

---

## 三、代码里可疑的地方（已回到源码核对）

### 3.1 CCS 超时计数器从不递增，SPN3905 不可达（A、B 两枪）

- 位置：005.c:5619（A 判 `tiCCSTimeOut_f ≥ 100`）、006.c:757（B 判 `tiCCSTimeOut ≥ 500`）。
- 33 段代码中这两个变量只有清零（005.c:5390/5463/5600、006.c:160/528/601/738/923）和比较，没有任何 `+1`。
- Charging 每拍还调用 `TimeOutClear()` 清零。
- 结果：充电中 CCS 丢失不会触发 SPN3905 / 异常码 3。
- 010 里按 600 拍计算的 CCS 接收标志 `stCCS_RxFlag`（A，010.c:3438）和 `Delay_DSTATE_ep`（B，010.c:3642）只有写入、没有读取。

### 3.2 参数检查超时：读、写的是两个不同变量

- 006.c:331–336（A）：`tiChgParChkTiOut_L_e = tiChgParChkTiOutL_l + 1`。
- 006.c:1091–1096（B）：`tiChgParChkTiOut_L = tiChgParChkTiOutL + 1`。
- `tiChgParChkTiOutL_l` 和 `tiChgParChkTiOutL` 在全部代码中从未被赋值，所以计数恒为 1，「≥ 500 → 异常码 6」（006.c:168、931）不可达。
- BRO_SART 和 ClsQcRly 里也不累加 BRO 总计时 `tiBROTiOut`。结果：充电机 CML 电压范围不满足请求电压，或快充继电器一直不闭合时，VDC 自己不会超时退出，只能等 CEM、拔枪或故障。

### 3.3 停充原因 5、6 不可达

- 005.c:5357–5365（A）与 006.c:508 起（B）：三个分支的条件都是 `Add_dr4 != 0`（B 为 `Add_ljz != 0`），只有第一个能进。
- 停充原因只可能是 1、4、7。

### 3.4 双枪仲裁里 A/B 写错一处

- 006.c:1207–1208 `Interactive()`：`(QcmDebugStaB == 42) && ((QcmDebugStaA >= 120) || (QcmDebugStaB < 20))`。
- 前一项已要求 B == 42，`QcmDebugStaB < 20` 不可能成立。对称写法（1206 行）是另一枪 < 20，即这里应为 `QcmDebugStaA < 20`。
- 后果：B 枪在充、A 枪尚未握手（< 20）这一组合不会走「双转单」这条边。

### 3.5 A/B 两枪的许可检查放在不同阶段（交叉）

- A 枪：
  - Charging 阶段检查 `QCM_QCVDCPremitA == OFF`（005.c:5614）。
  - QcParCfg 阶段只查 CC2 与故障，不查 Premit（006.c:177）。
- B 枪：
  - QcParCfg 阶段检查 `QCM_QCVDCPremitB == OFF`（006.c:939）。
  - Charging 阶段不查 Premit（006.c:752）。
- 结果：A 枪在参数配置阶段、B 枪在充电阶段，唤醒线掉了（CC2 仍在）不会触发码 6。

### 3.6 B 枪快充故障输入从未赋值

- 010.c:3551：`QCM_stQckChrgErrB = DW_l.Delay_DSTATE_ph`。
- 全部代码中 `Delay_DSTATE_ph` 没有任何写入（030 末尾只有 A 枪的 `Delay_DSTATE_gf = inter_ChrgPwrLimitCoeff_Chrg`），所以 `QCM_stQckChrgErrB` 恒为初值 0。
- B 枪状态机里「快充故障 → 码 6」（006.c:752、939）和 ClsQcRly 的故障闸门（006.c:1101）对 B 枪不起作用。
- 电流图谱的故障系数用的是 A 枪的 `QCM_stQckChrgErr`，所以总电流仍按限功率等级缩放。

### 3.7 LFP 零扭矩条件里电压、温度对调；且输出无人使用

- 028.c:1236：LFP 条件是 `(最低单体 ≤ 0 && 最低温 ≤ 1.85) || (最低单体 > 0 && 最低温 ≤ 2.15)`。
- NCM 条件（028.c:1284）是 `(最低温 ≤ 0 && 最低单体 ≤ 1.9) || (最低温 > 0 && 最低单体 ≤ 2.2)`。
- 按字面，LFP 只要最低温 ≤ 2.15 ℃ 就会在上电 5 s 后锁存零扭矩。
- 但结果 `Bat_Typelimit_flag` 在全部代码中只有两处赋值（028.c:1328/1330），没有读取，所以这一路目前对扭矩没有作用。

### 3.8 显示 SOC 的无效值 255 被限幅成 100

- 009.c:3585–3596：所有包无效时 `Product1_hx = 255`，赋给 `Switch2_gzw` 后被限幅为 100。
- 结果：
  - 续驶里程里 `Switch2_gzw == 255` 的判断（009.c:4411 起 6 处）不可达。
  - SOC 无效时，CDCU、BCS、BCP 收到 100%。
- SOC 跳变修正的快照 `B_n.SOC` 为 0 时除零，结果同样被限到 100。

### 3.9 续驶无效值被降额系数相乘

- 009.c:4419–4462：1–5 个 CMU 通讯故障时，SOC 低 / 无效分支先取 4095，再乘 0.83 / 0.66 / 0.49 / 0.32 / 0.15。
- 发出的是 3398.9、2702.7 等数，不是无效码 4095。只有 0 个或 6 个故障时才是 4095。

### 3.10 4 包配置下「所有包截止」下电条件恒假

- 024.c:866–881：包 5、6 的截止请求在 `VehConfig_BatType_eunm_SysSt_dy == 0`（BatType 1 与 4/其他，即 4 包）时被置为 0。
- 该式是「包 1 ∧ 包 2 ∧ 包 3 ∧ 包 4 ∧ 包 5 ∧ 包 6」，所以 4 包车这一项永远为假；6 包车才可能成立。
- 包 5 借用了变量名 `NormRdy_Escl_ChkFailr_St`，包 6 借用 `SysStCl_BnRly5_Ctl`。

### 3.11 重新充电计数从不递增

- 006.c:237、998：`stQCReChrgCnt(_o) >= 10` 才走「CRM=0x00 直接进 BRM」的捷径。
- 该计数只在 `enter_atomic_INIT` 清零（005.c:5340、006.c:479），没有递增，分支不可达。

### 3.12 充电机侧 kWh 累计不按枪门控

- 029.c:3074–3127：只要充电状态 = 1，就同时积分 A 枪和 B 枪的 CCS 电压×电流。
- 单枪充电时，另一枪若在本次上电内用过，其最后一帧 CCS 值仍会被持续累加。
- 029.md §9 说「`Compare_ge2g/l3cc` 被改写后下一拍用于选组」不对：010.c:3423/3626 每拍在使用前重新赋值。

### 3.13 A 枪 DC_Err 退出不清 `stAbnrmActnFinish_L_b`（与 B 不对称）

- 010.c:3833 对比 3968–3970。
- 下一次进入 DC_Err 时，guard1（010.c:3926–3928）会把它清 0，所以对退出条件没有实际影响。

### 3.14 其他代码字面事实

- **BCP 最高允许电流写死**：400 A（GB2015）/ 500 A（GB2023），与 CML 实际能力无关。
- **回收功率乘 161**：LFP 也乘 161，充电 LFP 用 230。
- **额定 Ah 不分 BatType**：966（= 6 × 161）。
- **c138 除零**：除以当前电流、6 包全故障时除以额定电流 0，都没有零保护。
- **EEPROM kWh 截断**：按 24 位整数写入，每次写回丢弃小数部分。
- **BCP 单体上限与截止值不一致**：申报 4.35 V，截止用 4.28 V。
- **006.md 对调试码 140 的说法不完整**：006.md 说 140「没有出现」。实际 140 是 DC_Err/QcmFinsh_f 的调试码（010.c:3851、3987），所以 Two2OneReduce 判断 140 是有来源的。

---

## 四、未能确定的

- **实车配置**：`VehConfig_eunm_cal_Open = 1`，BatType / FcuType / CC2Type / DoublechgType 取 EOL 写入值（DID 0xF010）。代码和标定文件不能确定实车值，上文按代码分支逐一列出。
- **未给出值的表**：电流图谱表 `SOCCellMinTCur_LFP4/LFP5`、`SOCCellMaxTCur_NCM1/NCM2`、闭环 kp 表 `chr_kp`、`Map_NCM_PwrLimit` 的数值不在 .ref / const_params.c 中。
- **BRM / BCP 数值对应哪个字段**：705.04 / 729.12 / 486.09 和 868.7 / 887.4 分别填的是 GB/T 27930 哪个字段（额定容量 / 标称能量 / 额定电压 / 最高允许总电压），要看打包函数的字节位置与标准原文对照。本资料不含标准原文，未核。
- **BCL 模式字节的含义**：常数 1，在 GB/T 中的含义未核。
- **超时值与标准是否一致**：CRM00 31 s、CHM 10 s、CRO 5.12 s、BRO 60.16 s 等是否符合 GB/T 27930 各版本要求，本资料无标准原文，未核。
- **快充继电器反馈的编码**：`DataTypeConversion_n0 / _ifr` 用 `== STD_ON(1)` 判闭合。024 中另有「继电器状态 ∉ {2,3}」的判断，PDU 继电器状态 2 bit 的完整编码未见定义。
- **c13 的触发信号**：`UnitDelay11_hq` 的来源与含义，以及 c13 何时进入修正态，未追到。
- **`QCM_stChrgRdy / _l`**：来自速率转换缓冲 `RateTransition_82 / 1_58`，源头未追到。
- **`Ch_flag` 的生成**：来自 007 充电上电状态机（多处置 0/1）；过充标志依赖它的 1→0 边沿，具体在哪个充电步骤置 0 未逐一确认。
- **双枪 / 单枪继电器控制**：024 c542–c545 选择单枪图还是双枪图的依据（DoublechgType 还是插枪数）未在本域核对；单枪图闭合条件不含 `stQChrgRlyReq`。
- **4 包车的下电路径**：充满后是否有其他路径触发下电（`LogicalOperator_npo` 等），属上下电域，未核。
- **`Bat_Typelimit_flag` 的用途**：是否通过 XCP / A2L 作观测量使用，代码看不出。
- **规范 §4.83/4.84 的附件补偿是否在别处实现**：例如在 PDU / DCDC 侧，本域代码中未见，其他段未全部排查。
- **010 的 CMU 侧累计充电 kWh 的使用方**：`DataTypeConversion_pn` 的去向未追到。029 的充电机侧累计 `Delay15_k` 送 TGW。
