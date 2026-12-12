# 03 档位与换挡（WH11_12_15_VDC_V1_1_03L_GLB_BW，模型 1.3167，出厂 V1.1.03L GLB）

## 来源与记法

- 每段笔记：`out/008.md`、`009`、`017`、`025`、`026`、`027`、`028`，另查了 `003`、`004`、`005`、`011`、`030`、`031`。
- 本篇核过的代码：`chunks/008.c`、`009.c`、`017.c`、`022.c`、`025.c`、`026.c`、`027.c`、`028.c`、`011.c`、`029.c`、`030.c`。
- 标定初值取自 `calibrations.tsv`。
- 时间换算：
  - 本篇的状态机都在 step2 里，step2 周期 10 ms（031.md：`cLimit` = 1/5/10/…，基准 1 ms）。
  - Stateflow 的 1 tick = 10 ms，下文写「N tick（秒数）」。
  - `Chart(…, A, B)` 里 A 是接通延时、B 是断开延时，单位 ms（推导见 025.md）。
- 桥的对应关系：
  - TCU1 = 中桥，配 MCU1（两挡箱）。
  - TCU2 = 后桥，配 MCU4（两挡箱）。
  - MCU2、MCU3 是定速比电机，速比 `ConstRatio = 14.58`。
- 挡位编码：
  - 逻辑挡（`E_RND_*`）：N = 0，D = 1，R = 2。
  - TCU 目标挡和当前挡（`SHIFT_GEAR_*`）：N = 0，D1 = 1，D2 = 2，R = 3。
  - 轮边速比（`Gear1Ratio` / `Gear2Ratio`）：1 挡和 R 都是 63.85，2 挡是 16.57。
- 标「未确定」的都是代码里看不出来的内容。

---

## 实现逻辑

### 1. 输入信号

| 量 | 来源 | 说明 |
|---|---|---|
| `rxGear` | GSM 0xC010305 [12\|4]（003） | 换挡器请求。编码靠各状态机推出：0 = 无请求/回中，1 = D，2 = R，3 / 4 = 两个 N 位（规范叫 N1/N2）。3 和 4 分别对应哪一个**未确定** |
| `GSM_RxMasgTiOutFlt_flg` | GSM 接收超时故障（030 故障 78） | 超时阈值不在本篇看到的代码里 |
| `rxCDCU_RcmLevelSwitch` | CDCU 缓速拨杆 | `E_TIPUP = 1`（+），`E_TIPDWN = 2`（−） |
| `BrkSts` | DI02 / DI15 两路制动开关（不去抖） | `EBS_EBC1_RxVld_flg` 为真时，另要求 EBS 制动开关 == 1（009.c 1161–1168） |
| 车速 | 上一拍的 `O_SC_VehSpd_Vehline`（`UnitDelay3_d`，030.c 4292） | Vehline < 0.6 km/h 时被置 0 |
| TCU1 / TCU2 状态 | 0x18032703 / 0x18062703：`CurrentGear`、`OutputRhaft_Rpeed`（×0.5 −1000）、`FailureLevel`、`TransmissionGear_mode`；0x18022703：`ShiftIn_Process_Flag`、`TCUAllow_Shift`、`ShiftStatus`、`TargetGear` | |
| TCU 目标扭矩 / 目标转速 / 控制模式 / 自学习模式 | TCU1 0x18012703、TCU2 0x18042703 | 每个 ID 有两套解码，见「可疑」第 2 条 |

- 发给 TCU 的指令：报文 0x18010327（004.md），里面有 `O_SC_VehShfT1Req` [36\|2]、`T2Req` [38\|2]、`T1Cmd` [40\|4]、`T2Cmd` [44\|4]。

### 2. 物理挡 c21（`PhysicalGear`）

- 输入是请求 `Switch_mwb`，平时等于 `rxGear`。以下两种情况强制为 0：
  - 自学习进行中（`UnitDelay3_g` = 上拍 `O_SC_TCUSLEna`，030.c 4309）；
  - 开门条件成立（见第 5 节）。
- 迁移：
  - Init / N：请求 1 → Transition_A；请求 2 → Transition_B；请求 3 / 4 → N。
  - Transition_A：再收到一拍请求 1，才进 GearSts_D（PhysicalGear = 1）。也就是要**连续两拍**请求 1。
  - Transition_B：对称，连续两拍请求 2 进 R（PhysicalGear = 2）。
  - D：请求 2 / 3 → Transition_C；R：请求 1 / 4 → Transition_C。
  - Transition_C：请求 3 / 4 → N，1 → D，2 → R。
- 超时：在 D 或 R 停留 ≥ `C_PhyGearHoldTime` × 100 tick 后回 Init（PhysicalGear = 0）。
  - `C_PhyGearHoldTime` = **0.2 s**，即 20 tick。
  - 因此 PhysicalGear = 1 / 2 只是一个约 200 ms 的脉冲（009.c 1258、1289）。

### 3. 逻辑挡 c9（`LogicGearA`，GSM 正常时）

已对照 009.c 1690–1830 核实。简写：

- 低速 = 车速 < `C_AllowShfVehSpd`，初值 **0.5 km/h**。由于 Vehline < 0.6 时被置 0，实际等于「车速 == 0」。
- Ready = `SysStCl_Ready_m ≠ 0`。
- GtN = `Cal_HighSpdGearToNEna`（0）或（`GearToNEna_obser` 且 `C_GearToNEna_Manual`（1））。

| 当前 | 条件 | 去向 |
|---|---|---|
| N_init | PhysicalGear == 1 且 BrkSts 且低速且 Ready | D |
| N_init | PhysicalGear == 2，其余同上 | R |
| D | 请求 ∈ {3, 2}，且（BrkSts 或 GtN），且（低速 或 GtN） | A1_fy |
| A1_fy | 请求 0 且（低速 或 GtN） | N |
| A1_fy | 请求 2 且 BrkSts 且低速且 Ready | R |
| R | 请求 ∈ {4, 1} 且 BrkSts 且低速（**没有 GtN 旁路**） | A2_g |
| A2_g | 请求 0 且低速 | N |
| A2_g | 请求 1 且 BrkSts 且低速且 Ready | D |
| D / R | （Ready == 0 且低速），或（插枪 且 Ready == 0），或 `BackN_Flag` == 1（开门） | N |
| N_init / D / R | GSM 故障，且在本状态 ≥ 10 tick（100 ms） | Trans：`LogicGearA = LogicGearB`，记下 `LogicGearA_BeforeFlt` |
| Trans | GSM 恢复 | 按 `LogicGearB` 的 0 / 1 / 2 进 N / D / R |

- GSM 故障 = `GSM_RxMasgTiOutFlt_flg` 或 `C_GSMFail_PlanB_Ena`（0）。
- 代码里**没有**检查油门开度和电机转速。
- 高速挂 N 手势 c23：
  - KEYON 时，`rxGear` 在 3 和 0 之间往返 ≥ 15 次，且在 1500 tick（15 s）内完成 → `GearToNEna_obser = 1`。
  - KEYOFF 时清除。
  - 置位后，D → N 不再要求踩制动和低速。

### 4. GSM 失效 Plan B：拨杆冗余换挡 c10（`LogicGearB`）

已对照 009.c 1838–1945 核实。

- 平时：c10 停在 Trans，`LogicGearB = 0`。
- GSM 故障出现：
  - c10 进 Trans1，计数 `Cnt_GSMFT` 从 0 开始。
  - c9 同一拍进 Trans，`LogicGearA = LogicGearB = 0`。
  - 当拍最终输出取 `LogicGearB`，所以输出为 **N**。
- 故障持续，`Cnt_GSMFT ≥ C_GSMFailMaintTi_Cyc`（**300 tick = 3 s**）后：
  - 按故障前的挡 `LogicGearA_BeforeFlt` 进 N / D / R。
  - 这一步**不检查车速和制动**。
- 进入 N / D / R 后，拨杆的作用：
  - N_init：TIPUP 且 BrkSts 且低速且 Ready → D；TIPDWN（条件同）→ R。
  - D：TIPDWN 且 BrkSts 且低速 → A1_fy；拨杆回 0 → N。
  - R：TIPUP 且 BrkSts 且低速 → A2_g；拨杆回 0 → N。
  - D / R 回 N 的条件（未 Ready、插枪）与 c9 相同。
- GSM 恢复 ≥ 10 tick → 回 Trans（`LogicGearB = 0`）。
- 最终逻辑挡 `AssyMgt_LogicGear_ob`，按优先级：
  1. 自学习中 → 0；
  2. GSM 正常 → `LogicGearA`；
  3. `C_GSMFail_Cal_Ena`（0）→ `C_GSMFail_Cal_Val`；
  4. 其他 → `LogicGearB`。
- 发给 CDCU 的挡位：`TO_CDCU_CMD1` 中逻辑挡 == 2（R）时发 −1（031.md）。

### 5. 开门自动回 N

已对照 009.c 1216–1238、1620–1665 核实。

- 开门条件 = 车速 < 1 km/h，且 `rxOpenStatusofDoor == 1`，且 `rxHalf_lockSwitchStatus && rxLockSwitchStatus`（两个都为真）。
- c7（`BackN_Flag`）：
  - 条件成立 → 输出 1，保持 20 tick（200 ms）→ N_BackFail（输出 0）。
  - 条件消失才回 Init。所以每开一次门只产生一个 200 ms 脉冲。
  - c9 只在 D / R 状态里用这个脉冲回 N。
- 请求置 0：EPB 未驻车（`rxEPB_ParkBraStatus ≠ 1`）且开门条件成立时，`Switch_mwb` 被置 0。c7 不看 EPB。
- 开关：`OpenDoorGearN_val_open` = 1，功能启用。为 0 时改用 `OpenDoorGearN_val`（0）。

### 6. 换挡结果反馈 c123（`ChangeGearSts`，005.md）

| 值 | 含义 | 条件 |
|---|---|---|
| 1 | 成功 | 换挡成功 |
| 2 | 未踩制动 | 未踩制动且低速 |
| 3 | 有车速 | 踩了制动但车速 ≥ 0.5 |
| 4 | 未 Ready | `!lzv`（按用法推断是 Ready） |

### 7. 目标挡计算（D 档时，c58 及前处理，025.c 4300–4520）

**换挡车速**（km/h）：

| 情况 | 升挡 1→2 `O_SC_VehShfUpSpd` | 降挡 2→1 `O_SC_VehShfDownSpd` |
|---|---|---|
| 正常 | `C_SC_VehShfSpd_T1to2_Norm` = **12**，限制在 [10, 25] | `_T2to1_Norm` = **5** |
| 坡道起步难 / 陡坡（`MultiportSwitch_h11`） | `_T1to2_Slope` = **25**（不限幅） | 按其他条件 |
| D2 坡道加速难（`O_SC_SlopeHoldD2AccelUpHard_flg`，`C_SC_SlopeChngVehShfDownSpd_Ena` = 1） | 降挡车速 + 5 = **13** | clamp(`_T2to1_Slope` = 8, 5, 20) = **8** |
| 4Drv2（MotType_cal == 2 或 `C_SC_4Drv2_flg_Ena`（0）） | `_4Drv2` = 12 | `_4Drv2` = 5 |

**c58 状态机**：

- 用的车速是 `O_SC_VehSpd_Use`。`C_SC_UseOutshftSpdForShf_Ena` = 0，所以取 Vehline。
- Init_Judge，只在 D 挡（`DataTypeConversion_ag == 1`）时判断，另要求两电机方向都不是 Backward（或车速 ≤ 5）：
  - 车速 ≤ 降挡车速，且 TCU1 / TCU2 输出轴转速（`DataTypeConversion52 / 57` = `rxTCUx_OutputRhaft_Rpeed`）都 < **105 rpm** → A（Va_Init → 两路 D1，St 18）
  - 车速在（降, 升）之间 → Hold（Vhold_0，两路 D1，St 20）
  - 车速 ≥ 升挡车速 → B（Vb_0，两路 D2，St 30）
- Hold（St 21，保持上一拍目标）：
  - 车速 ≤ 降 且输出轴 < 105 → A（St 11）
  - 车速 > 升 且（`DataTypeConversion81 ≠ 1` 或车速 > 25）→ B（Vb_6，St 36）
  - `DataTypeConversion81` = 上拍 `Veh_CreepEnable_flag`（027.c 4190），即蠕行中时要车速 > 25 才升挡
  - 非 D 挡 → Init，目标 N
- A（降挡侧）：Va_1 → Va_2（`ShfDownCnt` 计数）→ 按上拍 T1 挡出 D1（St 13）或 D2 → Va_4 → Va_5 = D1（St 15）。
- B（升挡侧）：Vb_1 → … → Vb_5，两路 D2（St 31–35）。`ShfUpCntA / B` 计数，中间步的 T2 目标取的是 T1 的上一拍值。
- A、B 的退出：车速回到（降, 升]区间 → Hold；非 D → Init。

**强制目标挡**（025.c 4497–4519），按优先级：

1. 差速锁（`Product_n1 == 1` 去抖 800 ms，且 D 或 R）→ 两路都 = `C_SC_ForceSetDGear_DiffLock` = **1（D1）**。
2. 以下任一 → 两路都 = `C_SC_ForceSetDGear_X` = **2（D2）**：
   - `C_SC_ForceSetDGear_Ena`（0）；
   - `C_DrvFltGearD2_Ena`（1）且 `UseMCUfault_TrqCmd_flg`（c735 手势）；
   - 空载 2 挡起步：`StartAccel_Gear2_Val_flg` = 0 时取 `StartAccel_Gear2_Cal`。
3. 否则取 c58 的结果。

**空载 2 挡起步 `StartAccel_Gear2_Cal`**（025）：

- 条件 =（CDCU 车速检测且 D，或空载）且 D 且无差速锁。
- 空载判定，以下两项都满足：
  - ECAS 轴荷 ≤ `Veh_ECAS_AWeight_Cal` = 6100 kg（有 ZF 时 `ZF_ECAS_AWeight_Cal` = 7350）；`KM_ECAS_Switch_Cal` = 1，所以取 31 号 + 47 号两个轴荷之和；
  - CVW ≤ 15000 kg。
  - 两项都要 > 0，都去抖 2 s；c762 再要 ≥ 20 tick。

**坡道标志**：

- **c15 GearD1，D1 坡道起步难**（027 / 028）：
  - 条件：踏板 > `C_SC_AccPedDeepFlgValue` = 80 %（接通 1 s）、加速度 < 5（单位未确定，接通 1 s）、坡度 > 7.5 %（接通 2 s）。
  - 满足后等 50 tick，且车速 < 25 → Valid。
  - 经 c14 锁存成 `O_SC_SlopeD1StartHard_flg`。
  - 坡度 < `C_SC_CancelKeepD1Slope_3Mot/4Mot` = 5 %（接通 5 s）时清除。
- **c16 GearD2，D2 坡道加速难**（008）：
  - 前提：两 TCU 都在 D2（或一个在 D2、另一个为 0）。
  - 条件：踏板深踩 `Out_og`，且车速不再上升（连续 `C_SC_JudgeVehSpdDown_WaitTi_Cyc` = 20 tick），且车速 < 25；保持 70 tick → `SlopeHoldAccelerateHard_flg`。
  - 退出：车速 > 25，或各自的 200 / 500 tick 超时。
- **陡下坡迟升挡 c3**：`C_SlopeDownShfUpLate_Ena` = 0，**未启用**。

**载荷 / 坡度锁挡 c747 / c748**（008 / 028）：

- 载荷等级被硬编码为 3（`Switch2_hi = 3U`）。
- 等级 3 时：坡度 > 11° 持续 > 300 tick（3 s）→ `LockGear_flg = 1`。
- `LockGear_flg` 只写回自己的 UnitDelay，没有其他地方用它（见「可疑」）。

### 8. 切桥与最终目标挡（026.c 200–300，c59）

**切 T1 的条件**（任一）：

- `C_SC_AlwEcoTrq_CutT1_Ena`（1）且 ECO 断桥标志；
- `C_SC_AlwMTCUFMsgTiOut_CutT1_Ena`（1）且 TCU1 报文超时；
- `C_SC_AlwT1RatioAbno_CutT1_Ena`（1）且 TCU1 速比异常；
- `C_SC_AlwTCUSL_CutT12_Ena`（1）且自学习中。

**切 T2** 同理，开关是 `…MTCURMsgTiOut_CutT1_Ena`（1）和 `C_SC_AlwT2RatioAbno_CutT2_Ena`（1）。

**与电机故障的组合**（`Em1ErrLv3_Flag` / `Em4ErrLv3_Flag`：MCU1 / MCU4 故障等级 3，连续 3 次才置位，c19）：

- 只有 MCU1 三级 → 只切 T1；
- 只有 MCU4 三级 → 只切 T2；
- 两个都三级 → 两个都切。
- MCU2 / MCU3 的三级故障状态机 c45 没有输出，不影响挡位（028.c 18–60）。

**c59（R 档）**：逻辑挡 R，且（MCU1、MCU4 方向都不是 Forward，或车速 ≤ 5）→ 两路目标 = 3（R）。

**最终 `O_SC_Target_Shift_T1 / T2`**：

| 逻辑挡 | 都不切 | 只切 T1 | 只切 T2 | 都切 |
|---|---|---|---|---|
| N / P | N / N | N / N | N / N | N / N |
| D / M / S | 第 7 节结果 | T1 = N | T2 = N | N / N |
| R | c59 结果 | N / R | R / N | N / N |

- 标定覆盖 `C_SC_TargetShfT1/T2_SwtM` = 0，不覆盖。

**0→1 / 0→2 起步标志 c60 / c62**：目标从 0 跳到 1 或 2、目标 ≠ 3、车速 < 3 → 标志 = 1，供第 9 节的起步失败处理用。

### 9. 换挡请求总图 c745（`O_SC_ShfReqCmdProc_St`）

008 / 026 笔记已对照 008.c 核过入口条件。

**时间标定**：

- `C_SC_ShfWaitFailTi_s` = **5 s**（500 tick），单桥换挡超时
- `C_SC_ShfWaitForT1_Ena` / `T2_Ena` = 1，`…Ti_Cyc` = 5 tick，到位后再确认 50 ms
- `C_SC_FaultForceN_Ena` = 1

**Wait → 先 T1（St 100）**，以下全部满足：

- TCU1 允许换挡
- T1 目标 ≠ T1 当前挡，或需要二次换挡（`C_SC_TCUNdTwiceShf_EnaMode` = 1 时取 `TransmissionGear_mode == 2`；`C_SC_VDCAlwT1/T2TwiceShf_Ena` = 1）
- 防错 `MistkProf_Flag` 的条件
- 不是「只切 T2」的情况

**Wait → 直接 T2（St 200）**：

- 只切 T2 且 T2 挡 ≠ 0；或
- T2 有需求、TCU2 允许换挡，且（TCU1 不允许换挡且 TCU1 挡 == 0，或 T1 已在目标挡）。

**两桥互锁**（008.c 1412、1526）：

- T1 启动要求 TCU2 `ShiftIn_Process_Flag == 0`（`DataTypeConversion83_c`）；
- T2 启动要求 TCU1 `ShiftIn_Process_Flag == 0`（`Switch_mlf`，026.c 550–556）。
- 结果：同一时间只有一个桥在换挡，顺序是**先中桥后后桥**。

**T1 流程（101–108）**：

- 发 `T1_Req = 1`、`T1_Cmd = 目标`，置 `ShiftStartFlag`。
- 到位：TCU1 不在换挡中，且当前挡 == 目标，且 ≥ 5 tick → WAIT1（5 tick）→ T1_2（102，成功）。
  - 成功后置 `RecoverTrq = 1`，2 tick 后 `TransToNextConditionA = 1`。
- 超过 500 tick 未到位 → T1_3（103）：`T1_Cmd = 0`，`T1ShiftFailFlag = 1`。之后：
  - T1 挡 == 0 → 104；
  - 仍在原挡且 ≥ 200 tick（2 s）→ 105。
  - 再按 0→1 / 0→2 起步标志给出 Next = 2 或 3。
- T1 结束后：
  - 结果 1 / 2：若 `O_SC_T2AlwShf` → 进 T2 流程，否则 → MakeT1SameAsT2（80）；
  - 结果 3 → T1 失败判定（60–62）。

**T2 流程（200–212）**：结构与 T1 相同，超时 500 tick，失败后 T2_4 / 5 / 6。结束后：

- 成功 → BackToWait；
- 失败 → T2 失败判定（70–72）。车速 < 15 → MakeT1SameAsT2；≥ 15 → BackToWait。
- 结果 2 时（`!LogicalOperator_dn`）→ 起步失败处理（30）。

**起步失败处理（30–41）**，只在两路都是 0→1 / 0→2 起步、且两路都失败时执行：

- 原目标都是 1 → 先发 `T1_Cmd = 2`，T1 到 2 后再发 `T2_Cmd = 2`；
- 原目标都是 2 → 改发 1。
- 每一步超时 600 tick（6 s）。超时则 Cmd = 0 并置失败标志。

**MakeT1SameAsT2（80–88）**：

- T2 挡 == 0，或两挡相同，或 T1 挡 == 0 → `T2ForbidShfToNextFlg = 1`（禁止再进入下一次换挡）。
- 两挡不同、都不为 0、车速 < 15 → 发 `T1_Cmd = T2 当前挡`，T1 跟到 T2 的挡。
- 车速 ≥ 15 → `T1_Cmd = 0`（T1 回 N）。

**强制回 N（Shf_toN_5x，50–56）**：

- 进入条件（任一）：
  - 在 Shf_ing 里 ≥ 1500 tick（15 s），且逻辑挡 N、踩制动（`DataTypeConversion50_e`）、车速 < 5、`C_SC_FaultForceN_Ena`；
  - 起步失败处理或 MakeT1SameAsT2 中，逻辑挡 N、踩制动、车速 < 20。
- 顺序：先 T1 回 N（超时 300 tick），再 T2 回 N（超时 300 tick）。两个都到 N → BackToWait。

**输出覆盖**：`C_SC_VehShfT1Req/T1Cmd/T2Req/T2Cmd_SwtM` = 0，不覆盖。

**TCU1 屏蔽**：`LogicalOperator_dn`（4Drv2）为真时，TCU1 的输入和 Req / Cmd 全按 0 处理。初值下为假。

### 10. TCU ↔ MCU 换挡交互（c610 TCU1 / MCU1，c611 TCU2 / MCU4）

已对照 008.c 2234 起核实。

- **进入**：StandBy → Shift_Status，条件是 `ShfC_TxShiftStartFlag == 1` 或 `O_SC_TCUSLEna`。进入时 `TCUx_State = 1`，IGBT 指令 = 3，控制模式 = 2。
- **换挡阶段**（取自 TCU 的 ShiftStatus 0–4）：

| 状态（`TCUx_Torque_State`） | 进入（阶段） | MCU 输出 |
|---|---|---|
| NO_SHIFT 0 | — | 扭矩 = `MultiportSwitch1_ho[]`（正常扭矩），转速 0 |
| REDUCE_TQ 1 | 阶段 1（或阶段 3 经 ≥ 3 tick 变体） | 扭矩 0（下降斜率由后级限制器给，027：−4000 Nm/s） |
| REMOVE_SH 2（摘挡） | 阶段 2 | 扭矩 0，控制模式取延迟值，转速 = 调速值 |
| ADJUST_SP 3（调速） | 阶段 3 | 扭矩 0，转速指令 = TCU 目标转速（`MultiportSwitch_hlg[5]`）；控制模式按 TCU `MotorControl_Mode`：0 → 3，否则 → 2 |
| PLACE_SHI 4（挂挡） | 阶段 4 | TCU1：转速 = 调速值，扭矩 = `hlg[6]`；TCU2：转速 0，扭矩 0 |
| RETURN_TQ 5 | 挂挡完成（`DataTypeConversion6_pl` / `4_kt`），或自学习中且 ≥ 300 tick | 扭矩 0；≥ 10 tick 后回 StandBy |

- **中止**：TCU `FailureLevel == 3`，或任一状态 ≥ 600 tick（6 s），或阶段回 0 → NO_SHIFT。
- **阶段 4 的扭矩**：
  - `hlg[6]` 在阶段 4 只有 `C_SC_AlwT1ShfSts4TrqEna`（0）打开时才等于 TCU 目标扭矩，所以按初值为 0。
  - 但 028 的后级在 `MCU1_TCU1_ShiftRQ_Switch_val` = 1 且阶段 == 4 时，把 MCU1 指令改为 `rxTC1_targetTorque_lk`（TCU1 目标扭矩）。
  - MCU4 / TCU2 同理，用 `MCU4_TCU2_ShiftRQ_Switch_val` = 1。
- **换挡期间的清扭**（028 c774 / c810）：TCU 换挡状态 ∈ 1..4 时，对应 MCU 的目标扭矩为 0。
- **补扭**（026，最终是否生效还要经后面的仲裁）：
  - 中桥换挡时：
    - MCU4 = `Power_Act_cmd` × 9550 / n4，限制在 [0, `MCU4_TRQ_Limit_Const` = 500 Nm]。`Power_Act_cmd` 是 c606 / c503 在换挡开始时记下的 MCU1 + MCU4 实际功率。
    - MCU2 补功率差，限制在 [0, 220] kW。
  - 后桥换挡时：MCU3 只在 ECO 且 `Delay_DSTATE_ax == 1` 时取 max(…, `ho[3]`)，否则按 TCU2 挡位给值（详见扭矩篇）。
- **TCU3_M2 / TCU4_M3（c716 / c717）**：输入被硬编码为 0，只在 init 和 StandBy 之间切换，不会进入换挡状态（027）。

### 11. 换挡统计

**换挡成功次数 c744**（008 / 028）：

- 每进入一次 TCU 换挡阶段 1–4，该阶段的计数 +1。
- 换挡成功时取 4 个计数的最大值 X（1–5）；失败时 X = 15。
- 输出 `T12_ShfSuccesXTimes` 和状态码（T1：101–105 / 115；T2：201–205 / 215）。
- 结果保持 `C_SC_T12_ShfSucXT_SendCyc_s` = 0.02 s（2 tick）后清零。
- `T12_ShfSuccesXTimes` 放在发送报文字节 58 的高 4 位（001.md）。

**换挡耗时 Chart_fw**：每个阶段 1–4 各计一个时长（ms），锁存到 `ShfProcSts_Ti_*`。

### 12. TCU 自学习

**EOL 例程 c927**（`O_SC_TCUSLEOLMode_st`，026）：

- 前提：KEYON、EPB 驻车、N 挡、两 TCU 当前挡 == 0、未踩制动、踏板 ≤ 5、自学习尚未完成。
  - 「完成」= 两 TCU 的 `SelfLearning_mode` 都 == 3，持续 `C_SC_TCUSLDone_CfmWaitTi_Cyc` = 10 tick。
- 启动：收到 UDS `31 01 C1 00`（`UDS_3101C100_r`）→ EOL_1，`Ena = 1`。
- 结果：
  - 成功（两 TCU 都 == 3）→ `ReqRout = 1`；
  - 失败（任一 TCU 模式 == 2 计满 100 tick，即 1 s）→ `ReqRout = 2`。
- 退出（`ReqRout = 3`），任一：
  - 成功且等满 `C_SC_EOLTCUSL_ExitWaitTi_ok` = 200 tick；
  - 失败且等满 `_notok` = 500 tick；
  - 收到 `31 02 C1 00`；
  - UDS 会话为 1；
  - 总计 12000 tick（120 s）。
- 前提丢失 → ExitErr（6–8），500 tick 后退出。

**手势触发 c12**（025.c 4555–4640）：

- 进入条件：危险报警灯亮、EPB、踩制动、原始踏板 ≥ 5、`rxGear == 4`、自学习未完成。
- `rxGear` 在 4 和 0 之间切换 ≥ 7 次，且在 500 tick 内完成 → `O_SC_TCUSLEna0`。
- 最长保持 `C_SC_VDCAlwTCUSLTi_s` = 120 s。
- 再与 `C_SC_VDCAlwTCUSL_Ena`（1）相与，去抖接通 2 s / 断开 0.5 s。

**`O_SC_TCUSLEna`** = 上述手势结果 且 KEYON 且 EPB 且危险报警灯亮；`C_SC_TCUSLActivMode` = 1 时，再「或」上 EOL 的 Ena。

**自学习期间**：

- 两桥都切断，目标 N；
- 下一拍请求和逻辑挡被强制为 0；
- c610 / c611 进入换挡状态，PLACE 阶段 300 tick 后可进 RETURN_TQ。

### 13. TCU 速比异常（017.c 5633–5800）

- 判据：|电机转速| − 输出轴转速 × 速比，其绝对值 ≥ `C_FD_T12RatioAbno_SpdDiffValue` = **1000 rpm**，且 TCU 不在换挡中、`UnitDelay10_c / 11_h == 0`。
  - 速比：1 挡用 `C_FD_Gear1Ratio` = 63.85，2 挡用 `C_FD_Gear2Ratio` = 16.57，3 挡也用 63.85。
- 按挡位分别计数，计到 300 tick（3 s）后锁存故障。
- `C_FD_T12RatioAbnoClrAuto_SwtM` = 2，所以**不自动清除**。清除条件：KEYOFF，或 `UnitDelay13_i < 1` 累计 ≥ 100（含义未确定）。
- 故障后果：切对应的桥（见第 8 节）；故障码 211 / 212（030）。

---

## 和规范 V5.3 对照

### 一致

| 项 | 规范 | 代码 |
|---|---|---|
| D / R / N 换挡的车速门限 | ≤ 0.5 km/h | `C_AllowShfVehSpd` = 0.5（用 `<`，实际 Vehline 低于 0.6 已归 0） |
| D / R / N 换挡要踩制动、要 Ready | 是 | N → D/R：BrkSts 且 Ready；D → N：BrkSts（GtN 手势可旁路） |
| 换挡失败反馈 | 未踩刹车 / 有车速 / 未 Ready | c123：2 / 3 / 4 |
| 开门回 N | 车速 < 1 km/h、D/R、门开，单次有效 | 车速 < 1、门开且两个锁信号、每次开门一个 200 ms 脉冲，只在 D/R 起作用 |
| 冗余拨杆映射 | N +→D，N −→R，D −→N，R +→N；要踩制动、低速、Ready | 相同（c10）；D/R 回 N 是先拨后松手 |
| 换挡顺序（STRAT 3.2.8） | 先中桥后后桥 | T1（中桥）先，两桥互锁，同时只有一个桥在换 |
| 电机故障定挡（3.2.8） | 只 MCU1 坏 → 中桥 N；只 MCU4 → 后桥 N；两个都坏 → 双桥 N | Em1 / Em4 三级 → 切 T1 / T2 / 都切 |
| 中桥换挡时中桥清扭 | 是 | TCU1 换挡阶段 1–4，MCU1 目标为 0 |
| 中桥失败 → 回 N；后桥失败 → 回 N，回 N 也失败则协调两桥同挡或一桥 N | 是 | 超时发 Cmd 0；MakeT1SameAsT2 让 T1 跟 T2 的挡，或 T1 回 N |
| 速比 | 63.85 / 16.57（STRAT 3.2.5） | 相同 |

### 不同（规范值 vs 代码值）

| 项 | 规范 | 代码 |
|---|---|---|
| D / R / N 换挡的其他前提 | 油门 = 0、电机转速 = 0 | c9 不检查这两项 |
| 制动开关判断 | 「开关1 = 0、开关2 = 1」 | `Sw1 ‖ Sw2`（EBC1 有效时再与 EBS 制动开关相与） |
| N 档 | 要制动 + ≤ 0.5 + Ready | D → N 有 GtN 手势旁路（15 s 内 3 ↔ 0 往返 15 次），可在有车速、不踩制动时回 N；R → N 没有这个旁路 |
| D/R/N 退出条件 | 「GSM 故障」 | GSM 故障后逻辑挡先变 N，3 s 后自动恢复故障前的挡 |
| 冗余换挡的进入 | GSM 丢失 **≥ 10 s** 且车速 < 0.5 | `C_GSMFailMaintTi_Cyc` = 300 tick = **3 s**；恢复故障前挡位时**不看车速** |
| 冗余换挡的退出 | 车速 > 1 km/h，或 GSM 恢复 | 只有 GSM 恢复；没有车速退出 |
| 开门锁信号 | 「半锁和全锁信号**无效**」 | `rxHalf_lockSwitchStatus && rxLockSwitchStatus`（两个都为真）。信号极性未确定 |
| 开门回 N 的前提 | Ready | c7 不看 Ready；c9 只在 D/R 状态用。请求置 0 另外要求 EPB 未驻车 |
| 负载等级定初始挡（3.2.8） | 载重 3 级 × 坡度 → LS1/2/3；LS2、LS3 起步 D1，LS1 起步 D2；map A / B | 载荷等级硬编码为 3；`LockGear_flg` 不被使用；目标挡只看车速门限（5 / 12 km/h 等）。空载 2 挡起步（ECAS ≤ 6100 kg 且 CVW ≤ 15000 kg → D2）在作用上接近「LS1 起步 D2」，代码里没有 LS 名字 |
| 电机故障定挡（3.2.8） | MCU2 或 MCU3 任一严重故障 → 双桥 N | c45（MCU2 / MCU3 三级）没有输出，不影响挡位 |
| 中桥换挡时后桥补扭 | 后桥临时承担 `Trq_Mcu1 + Trq_Mcu2` | MCU4 按换挡开始时 MCU1 + MCU4 的实际功率折算扭矩，上限 500 Nm；MCU2 补功率差，上限 220 kW |
| 后桥换挡时 MCU3 补扭 | 是 | 只在 ECO 且 `Delay_DSTATE_ax == 1` 的分支里有 |
| 车速来源（3.2.8） | 优先 EBS 前轮平均；与 TCU 输出轴算的车速差 > 2 km/h 时再和电机转速比，仍 > 2 则用 TCU 输出轴 | 优先 TCU2 输出轴 → TCU1 → MCU2 / 14.58（按 TCU 故障码 512 / 1024 切换）；只在特定条件下用 EBS 前轴（025 §5）；没有 2 km/h 比较 |
| §4.93 跛行 | TCU1 故障 → MCU1 不响应 | 没有找到直接对应的逻辑。TCU1 `FailureLevel == 3` 会中止 c610 换挡；速比异常 → 切 T1 → TCU1 不在挡时 MCU1 取 0 |

### 只在代码里有

- 物理挡要连续两拍确认，且只保持 200 ms 脉冲（`C_PhyGearHoldTime` = 0.2 s）。
- GtN 手势（c23）。
- 差速锁强制 D1；D2 坡道加速难时降挡车速提到 8、升挡车速为 13；D1 坡道起步难时升挡车速为 25。
- 蠕行中要车速 > 25 才升挡；c58 降挡还要求输出轴转速 < 105 rpm。
- `UseMCUfault_TrqCmd_flg` 手势强制 D2（c735：危险报警灯亮，`RcmLevelSwitch` 在 2 和 0 之间切换 ≥ 20 次，8000 tick 内完成）。
- 起步失败时改发另一挡（目标 1 失败改 2，目标 2 失败改 1）。
- Shf_ing 卡住 15 s 时强制回 N；MakeT1SameAsT2；`T2ForbidShfToNextFlg`。
- 二次换挡（`TransmissionGear_mode == 2`）。
- 换挡成功次数和各阶段耗时统计。
- TCU EOL 自学习例程（UDS `31 01 C1 00` / `31 02 C1 00`，120 s 上限）和手势触发自学习。
- TCU 速比异常诊断（1000 rpm / 3 s）。

### 只在规范里有

- §4.36 L4 自动驾驶挡位控制：代码里没有 ADCU 的挡位信号，只有扭矩请求类信号。
- 仪表弹窗文字（由 CDCU 负责，VDC 只发状态码）。
- 3.2.8 的 map A / map B（油门 + 车速双参数）：代码里只看到车速门限。
- §4.32 车门开启禁止行驶的「8 s 内拨片 + 连续 18 次解除门开限速」：代码里没有找到 8 s / 18 次这组参数。c735 用的是拨片 −、≥ 20 次、8000 tick，触发的是扭矩 / D2 功能，两者是否对应未确定。

---

## 代码里可疑的地方

1. **3 挡速比判据复用 1 挡速比**（017.c 5635–5664 TCU1，5738–5765 TCU2）
   - `Compare_gvvd = |MCU1 转速| − OutputRhaft × C_FD_Gear1Ratio`，同一个值同时用于挡 == 1（`Switch_fal`）和挡 == 3（`Switch_pau`）；TCU2 侧 `LogicalOperator17_cx` 和 `LogicalOperator5_h1` 也一样。代码里没有 Gear3Ratio 标定。
   - 若 3 = R，扭矩换算里 R 也用 63.85（025），数值上一致。
   - 但电机转速取了绝对值、输出轴转速没有取。若输出轴转速在 R 下是负值，差值会被放大，可能误报。输出轴转速是否带符号**未确定**。
   - 当前挡借用了变量名 `AirPrs1IncreaseAbnormal`。

2. **TCU 目标转速两种换算**（003.c 5588 / 5653，025.c 1–45）
   - 0x18042703 由 245、246 两个函数解析：`rxTCU2_targetSpeed` = raw × 0.25 − 1000，`rxTCU2_targetSpeed_a` = raw × 0.5 − 16000。TCU1 的 0x18012703（242 / 243）也一样。
   - 025 用全局变量 `CAMF_Acc_flag` 二选一。这个变量在 011.c 1254–1264 被赋为 TCU DBC 版本选择：`!C_PC4In_TCUDBCVer_Swt` 且（`VehConfig_TCUdbc_eunm_cal` = 1 或 …）。按初值为真，选 ×0.5 −16000 那套。
   - 它在 029.c 404 又被赋为 `Ready == 1 && mode == 3`（含义与名字相符）。
   - 一个名字两种用途。025 用的是哪次赋值，取决于执行顺序；按 011 → 025 同在 step2 的顺序是 DBC 选择，但**未完全确定**。
   - 目标扭矩、控制模式、自学习模式也用同一个变量选择报文源。

3. **`LockGear_flg` 算出来但没有使用**（008.c 3514 起，028.c 3510）
   - 只写回 `UnitDelay1_DSTATE_ne`，没有别处读取，也没有发到 CAN。
   - 同时载荷等级被硬编码为 `Switch2_hi = 3U`，c747 的所有分支都强制进 `Load_MoreThan33`。
   - c748 等级 3、坡度 ≤ 3° 时输出 `LoadSlopeLevel = 2`，不是 1。

4. **c58 的 T2 目标取了 T1 的上一拍值**
   - Hold → B（025.c 4419–4420）以及 B 子图中间各步，T1、T2 都取 `UnitDelay_DSTATE_oc4`（T1 上一拍）。A 子图里 T2 用的是自己的 `UnitDelay1_DSTATE_az`。

5. **GSM 故障时行驶中会先挂 N，3 s 后自动恢复**（009.c 1758–1945）
   - 故障一出现，输出 `LogicGearB = 0`，持续 300 tick；然后按 `LogicGearA_BeforeFlt` 恢复，不检查车速和制动。
   - 规范要求 GSM 丢失 10 s、且在停车状态下才允许冗余换挡。

6. **D → N 和 R → N 的旁路不对称**
   - D → A1_fy 允许 GtN 旁路（`DataTypeConversion == 1`）；R → A2_g 只认 `BrkSts && MultiportSwitch_hke`（009.c 1734、1775）。

7. **物理挡保持计时**
   - D / R 停留 ≥ 0.2 s 无条件回 Init（009.c 1258、1289）。逻辑挡因此必须在这 200 ms 内满足制动、车速、Ready，否则这次推杆无效。
   - 这是有意的脉冲设计还是缺陷，**未确定**。

8. **起步失败处理改发另一挡**（008，St 31–36）
   - 两路目标都是 1 且都失败时改发 2；都是 2 时改发 1。写法如实记录，设计意图未确定。

9. **TCU2 状态图与 TCU1 不对称**（008，c611）
   - PLACE_SHI 状态下 TCU2 的转速、扭矩都为 0，TCU1 却用调速值和 `hlg[6]`。
   - TCU2 图里回扭状态名是 `IN_TCU1_SHIFT_PROCESS_RETURN__b`。
   - PLACE → RETURN 的使能：TCU1 / TCU2 用 `O_SC_TCUSLEna`，TCU3 / TCU4 用 `DataTypeConversion_hhb`。

10. **阶段 4 的扭矩有两条路**
    - c610 给 `hlg[6]`，但 `C_SC_AlwT1ShfSts4TrqEna` = 0，所以为 0。
    - 028 的后级在 `MCU1_TCU1_ShiftRQ_Switch_val` = 1 时改用 TCU 目标扭矩。最终以后级为准；两处标定的取值互相矛盾。

11. **TCU3 / TCU4 状态机永远进不了换挡状态**
    - c716 / c717 的输入 `oa`、`as`、`hhb` 被硬编码为 0（027 §23）。

12. **开关名与用途不符**
    - 切 T2 的报文超时开关叫 `C_SC_AlwMTCURMsgTiOut_CutT1_Ena`，名字以 `CutT1` 结尾（026.c 220）。

13. **c927 成功锁存不清零**
    - `UnitDelay_DSTATE_hv` 只加不减，封顶 1，看到的代码里没有清零（026）。

14. **自学习的踏板条件相反**
    - 手势 c12 要求原始踏板 ≥ 5（`DataTypeConversion_kt >= 5.0F`，025.c 4581）；EOL 例程 c927 要求踏板 ≤ 5。两者条件相反，如实记录。

15. **门开清扭的判断**（026 §11）
    - 只有「门开且危险报警灯**未亮**」才清扭矩。规范是「门开禁止行驶，开双闪可解除并限速 15 km/h」；代码里这一处没有看到 15 km/h 限速。

---

## 未能确定的

- `rxGear` 3 和 4 分别对应 N1 / N2 的哪个位置，以及 0 是否表示「回中」。
- `GSM_RxMasgTiOutFlt_flg` 的超时时间。
- c58 的 105 rpm 输出轴门限：按 r = 0.495 m × 0.377 约合 19.6 km/h，设计意图未确定。
- `ChangeGearSts` 判断里 `lzv` 是否就是 Ready。
- TCU 输出轴转速是否带符号（影响可疑第 1 条）。
- `UnitDelay13_i`（速比故障的清除条件）的含义。
- c15 加速度门限 5 的单位。
- `CAMF_Acc_flag` 在 025 使用时取的是哪一次赋值（可疑第 2 条）。
- TCU `MotorControl_Mode` 和 VDC 控制模式 2 / 3 各自代表转速模式还是扭矩模式（代码里没有命名）。
- c744 计数的含义：同一阶段进入多次，是否就是 TCU 重试。
- 后桥换挡时 MCU3 补扭的完整条件：`Delay_DSTATE_ax` 的来源不在本篇看过的代码里。
- c735 手势与规范「拨片 + 18 次 / 8 s」是否是同一功能。
- `CDCU_SpeedDetComd`（参与空载 2 挡起步条件）是什么模式；初值 0，开关 0。
