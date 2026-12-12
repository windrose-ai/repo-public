# 02 扭矩链（WH11 VDC，模型 WH11_12_15_VDC_V1_1_03L_GLB_BW，版本 1.3167）

## 来源和约定

- 代码笔记：`out/008.md`、`009.md`、`025.md`–`028.md` 是主体。另外用到 `000/003/004.md`（CAN 解包/打包）、`029.md`（MCU 指令帧、XBR）、`031.md`（任务周期）。
- 标定值的来源：
  - `calibrations.tsv`（1,541 个标定量的初值）
  - 各 chunk 的 `.ref`（非标定常量，例如 `ConstRatio`、`bridge_Zeroflag`）
- 规范的来源：
  - `spec_v53_front.txt`（V5.3 §4.1–4.52，每节只有截断的描述、进入和退出条件）
  - `spec_v53_tail_note.md`（§4.28 以后的摘要，以及对 1.3229 / 1.3180 模型的追踪）
- 时间换算：
  - 扭矩链整体在 `step2` 里，周期 10 ms（`031.md`：cLimit[2] = 10 个基准节拍，基准 1 ms）。
  - `Trq_Shift` 子系统在 step2 里无条件执行（`025.c` 第 188 行起是无条件块），所以 `Trq_Shift_ELAPS_T = 1`。
  - 下文 1 tick = 10 ms。
  - `Chart(..., A, B)` 的 A 是接通延时（ms），B 是断开延时（ms），推导见 `025.md` 概览。下文写作 Chart[A/B]。
- 车型配置：
  - `.ref` 里的初值是：`VehConfig_MotType_eunm = 3`（三电机分支）、`VehConfig_BatType_eunm = 3`（6 包）、`VehConfig_ZFType_eunm = 0`、`VehConfig_TireRadius = 2`（0.495 m）。
  - 但 `Eol_Config_word_write_val = 1`、`VehConfig_eunm_cal_Open = 1`，所以运行时用的是 EOL / EEPROM 写入值（`*_cal_*` / `*_wrt`）。
  - 实车的写入值不在这些文件里。下文凡是“三电机 / 四电机”的分支，实车走哪一支**未能确定**。
- 速比：`Gear1Ratio = 63.85`（TCU D1 或 R）、`Gear2Ratio = 16.57`（TCU D2）、`ConstRatio = 14.58`（MCU2 / MCU3 定速比）。
  - MCU1 经 TCU1、MCU4 经 TCU2 输出（`025.md` §9：轮端扭矩除以 TCU 挡位速比）。
  - MCU2 / MCU3 是定速比电机。
- 查表的数值：
  - 代码里引用的命名表（如 `rtCP_MCU1_4MapR_Torq_0722_table`）在 `const_params.c` 里都是 `rtCP_pooled_*`。
  - 名字到 pooled 的映射头文件不在本目录。所以除 `.ref` 里给出数值的表（`ECO`、`AccArb_pedal`、`Veh_SpdR`、`Veh_TcuSpd`、`TrqEngRecySld5`、`TorqueRate`、`QC_*`），**其余表值和表名对不上号**。

---

## 一、实现逻辑（按信号流向）

### 1. 输入处理

**加速踏板**（`009.md` §6，step2）
- 两路 ADC 的标定：
  - AD1：限幅 [900, 3100]，开度 = (AD − 900) / 2200 × 100 %
  - AD2：限幅 [450, 1500]，开度 = (AD − 450) / 1050 × 100 %
- 两路取较小者，得 `Acc_Pedal_Percent`。
- `Acc_pedal_val_open = 1`，所以用实测值。

**制动有效**
- `BrkSts`（`009.md` §6）：
  - EBC1 有效时 = EBS 制动开关 == 1 且（硬线 Sw1 或 Sw2）
  - EBC1 无效时 = Sw1 或 Sw2
  - 两路硬线不去抖。
- 扭矩链实际用的制动标志是 `DataTypeConversion50_e = Switch_iyf`（`022.c` 第 5528–5533 行，`025.c` 第 2210 行）：
  - EBS 报文离线（300 tick 没收到，经 Chart[1190/20]）时 = `BrkSts`
  - 否则 = 制动踏板位置 > 30 % 或 `rxEBSBrakeSwitch == 1`

**油门 + 制动同时踩**（`009.md` §6）
- 油门 > 20 % 且 `BrkSts`，经约 1000 ms 开延时 → `MultiportSwitch13_bm = 1`。
- 这个信号后面在哪里用，本组笔记里没有追到。

**车速 `O_SC_VehSpd_Vehline`**（`025.md` §5）
- 速度源按优先级：
  1. TCU2 输出轴（TCU 故障码不是 512 / 1024 时）
  2. TCU1 输出轴
  3. `rxMCU2_Motor2Speed / 14.58`
- 换算：× 轮半径 × 0.377。
- 改用 EBS 前轴车速的条件：KEYON 断开超过 6000 ms 等，且 EBS 黄灯未亮。
- 后处理依次是：
  1. ≤ 0.7 置 0
  2. 上升限 50 (km/h)/s，下降限 150 (km/h)/s
  3. 1/11 一阶滤波
  4. < 0.6 置 0

### 2. 驾驶模式与踏板曲线（`025.md` §8，代码 `025.c` 第 2214–2275 行）

**模式 `Switch1_g1c`**（`Drvmode_val_flag = 0`，不强制），按顺序判断：

| 值 | 模式 | 条件 |
|---|---|---|
| 3 | 静音 / 降噪 | N/D 挡、KEYON、`rxCDCU_DriveModeSW == 3` |
| 1 | ECO | SOC ≤ 10，或 DriveModeSW == 1（N/D 挡、KEYON） |
| 2 | Sport（动力） | DriveModeSW == 2（N/D 挡、KEYON） |
| 0 | 正常 | 其他 |

**踏板曲线**
- SOC ≤ 10，或 c815 输出 = 1 时，踏板查 ECO 表；否则用原始踏板。
- c815 输出 1 的条件：`rxCDCU_DriveModeSW ≠ 0`，且 `time_wait` 每次调用 +`STEP_TIME`（0.5），累计到 `KeVSMR_t_TimeDely`（2.0）。
- ECO 表：x = 0, 5, …, 100 %；y = 0, 0, 5, 8, 12, 15, 18, 21, 25, 30, 34, 39, 44, 49, 54, 59, 66, 73, 80, 90, 100。

**踏板滤波**
- `Pedal_Filter_Sequence_flag = 1`。两路一阶滤波，系数分别为 1/11 和 0.2；哪一路对应 flag = 1 未核。
- 以下情况踏板置 0：
  - 制动 `50_e == 1`
  - `XBR_Deceleration_flag == 1`
- 上限 = `AccPedal_lookup_tableMax_val` = 100。
- 结果为 `Switch4_pzz`（下文“踏板%”）；`Divide2_ouf = 踏板% / 100`。

### 3. 各电机基础扭矩 MAP（`025.md` §9，`Trq_MCUx_flag1`）

**MCU1 / MCU4**（轮端 MAP ÷ TCU 速比，每个 TCU 分两台电机，所以再 ÷ 2）。优先级如下，命中即停：
1. R 挡 → `MCU1_4MapR_Torq_0722`（踏板 × `Veh_SpdR` 0–60 km/h）
2. `DW_l.Delay_DSTATE ≠ 0` → `MCU1_4MapLimit_15km`（15 km/h 限速 MAP）
   - `Delay_DSTATE` 的来源（`027.md` §12），以下任一成立即置位：
     - DTC 功率限制 == 3，或滑移限制
     - 差速锁 c761（`Product_n1 ≠ 0`，Chart[200/100]）
     - 危险报警灯 == 1 且车门开
   - 故障清除手势 `UnitDelay19` 为真时，`Delay_DSTATE` 清 0。
3. CDCU 车速检测 → `MCU1_4MapD_CDCU_Spd`
4. 无 EEPROM 限速、且 `Veh_LimitSpd_flag ≠ 3` 时，再按以下顺序选：
   1. CAMF ACC（`Switch1_br`）→ `AutoDrv_mode_MapD_Max`
   2. 三电机单电机 ECO（车速 ≥ `Vehspd_Eco_MapD_Sing_Trq_Val` = 30）
   3. 否则按驾驶模式选表：
      - 正常：`Vehicle_DrvNormal_Switch_Cal = 0` → `MCU1_4_MapD`
      - ECO：`Vehicle_DrvECO_Switch_Cal = 0` → ECO_1220 表
      - Sport：MotType == 3 或 `MCU4_D_42_Sport_En_val`（= 0）→ `MCU4_D_42_Sport_1205A`，否则 → `MCU1_4MapD_Torque6_35_Spor`
      - Papo（坡道，`PapoTrq_Switch = 0`）→ Papo 表
      - 模式 3（区域 2/3，`Noise_reduction_mode_val = 1`）→ 降噪表 × 踏板%
5. 有限速时：
   - `Veh_LimitSpd_flag == 3`（热失控）→ 40 km/h 表
   - 否则按 EEPROM 值：40 / 60 / 80 / 85 km/h 表

**挡位速比**
- R 挡且挡 3 → 63.85；D1 → 63.85；D2 → 16.57。
- 非 D 挡、又不是（R 且挡 3）时为 0。

**MCU2 / MCU3**（÷ 14.58），优先级相同：
- R → `MCU2/3_MapR_260kw`
- 15 km/h 限速
- ACC → `MCU2_MapD_260kw1/3`（不乘踏板）
- 降噪 → `JIangzao_MAP_0519C`
- 其他 → `MCU2_MapD_260kw` × 踏板%
- Sport 且非 ACC 时，两台都改用 `MCU2_MaxPwr_Balance_1`。

**功率比例**
- `Four_Mot_Percent` / `Three_Mot_Percent` = 总功率上限 / ΣP，封顶 1。
- 三电机时用 Three 比例，否则用 Four 比例。结果是 `MultiportSwitch1_ho[0..3]`（MCU1, MCU4, MCU2, MCU3）。

**总功率上限 `Switch_eb1`**（`025.md` §4）
- = min(BMS 驱动功率, 1000 kW（三电机）或 1300 kW)，下限 0。
- BMS 驱动功率的算法：
  - 基数：6 包时取各包峰值 / 持续能力的**最小值 × 包数**。
  - 峰值 / 持续切换（c737）：
    - 实际功率 > 0.9 × 峰值持续 4500 tick（45 s）→ 开始降到持续值
    - 或 > 平均值持续 5000 tick（50 s）→ 开始降
    - 或 > 0.9 × 持续值持续 5500 tick（55 s）→ 开始降
    - 降的速度：每拍降（峰 − 持续）× 0.01 / `Consttime_val`（60）
  - SOC < 20 时用持续值。
  - 再减去附件功率。
  - SOC < 5 时 × `LowSoc_Pwrlimit_Level` / 10，即 × 0.6。
  - LFP 低单体电压时：单体 < 2.75 V 持续（Chart[3000/2500]），且 SOC == 0 → 16 kW。

### 4. 换挡期间扭矩补偿（`026.md` §4，`Trq_MCUx_flag6`；换挡状态机见 `008.md` §6）

**MCU1**
- TCU1 换挡中时，取 TCU1 换挡图给的 `ReED_MCU1_Torque_cmd`。
- TCU2 换挡中、且 TCU1 在 D2、TCU2 在 D1 时：
  - 踏板 < 80 %：限制在 [0, 500]
  - 踏板 ≥ 80 %：× 0.8
- 最后上限 `M1_DrvTrqMax_Limit_initial_Val` = 500。

**MCU2**（TCU1 换挡中做功率补偿）
- 补偿功率 = MCU1 与 MCU4 的实际功率之和 − MCU4 当前功率，限制在 [0, 220] kW。
- 再换算成扭矩：× 9550 / n2，且不超过 `ho[2]`。
- 默认值：常数 **2.0 Nm**。
- ECO 助力：车速 < 30（`eco_Pwr_boost_VehSpd`，Chart 1500 ms），`eco_Pwr_boost_Switch_Cal = 1` 时用 `MCU2_MapD_170` 表。

**MCU4**
- TCU1 换挡中：= `Power_Act_cmd` × 9550 / n，限制在 [0, `MCU4_TRQ_Limit_Const` = 500]。
- 不在换挡中、两 TCU 都在 D2 时记录 `ho[1]`；否则保持上一拍值，限制在 [0, `Startup_Trqlimit_val` = 480]，再限制在 [0, 540]。
- 车速 > 15 且滑移限制 → 0。

**MCU3**
- 默认 **2.0 Nm**。
- 踏板 ≥ 80 % 时 × 0.8。

**TCU 换挡状态机**（c610 / c611，`008.md` §6）
- 状态顺序：NO_SHIFT → REDUCE_TQ（扭矩 0）→ REMOVE_SH（转速模式）→ ADJUST_SP（调速）→ PLACE_SHI → RETURN_TQ。
- 各状态超时 600 tick（6 s）回 NO_SHIFT；PLACE→RETURN 用 300 tick（3 s）。
- MCU2 / MCU3 的 c716 / c717：输入被硬编码为 0，只有 init ↔ StandBy 两态（`027.md` §23）。

### 5. 蠕行（`026.md` §6）

**允许条件**（全部满足）
- R 或 D 挡，且车速 < 8 km/h（`CreepOutVehSpdD/R_Val` = 8）
- EBS 气压条件：任一轮缸压力 ≥ 45（`EBS_APreHiRF_LW_val`，单位未写），且制动踏板 > 5 % 时，判为踩制动 → 不允许
- 挡位组合满足
- `MCU1_Slope_Mode == 0`、KEYON、`Veh_CreepEnable_Switch_falg = 1`
- 无差速锁、EPB == 0、踏板 ≤ 5 %

**目标扭矩**
- 比例 k = 1 − (v × 系数 − Min) / (Max − Min)，限制在 [0, 1]。各路的满扭矩车速 / 归零车速（按标定换算）：

| 路 | 系数 | Min / Max | 满扭矩 ≤ | 归零 ≥ | 最大扭矩 |
|---|---|---|---|---|---|
| A（平路） | 336 | 1100 / 1700 | 3.27 km/h | 5.06 km/h | 90 Nm |
| B（坡道） | 336 | 1200 / 1700 | 3.57 km/h | 5.06 km/h | 90 Nm |
| D2 | 88 | 220 / 460 | 2.5 km/h | 5.23 km/h | 90 Nm |
| R / RD2 | 336 | 100 / 1800 | 0.30 km/h | 5.36 km/h | 90 Nm |
| 定速比（MCU2/3） | 76 | 60 / 380 | 0.79 km/h | 5.0 km/h | 80 Nm |

- 坡道路 B 的进入条件（c499）：滤波俯仰角 ≥ 1.5（`Papo_Creep_Const_val`），持续 6 s（`PC_Consttime_Val`）。
- 分到电机：
  - MCU4 侧 = 路值 / 2
  - MCU1 侧 = 路值（三电机 ECO 起步时限 80 Nm）
  - MCU2 / MCU3 = `Switch2_pdm * 0.0F`（见可疑项）
- 蠕行刚结束且踏板 > 5 时，`Time_Delay_Chart` 输出为真，MCU1 / MCU4 扭矩至少 `CreepMax_Calculate_Const` = 60 Nm。

### 6. ACC（CAMF）扭矩（`026.md` §8，`025.md` §9）

**CAMF 报文**（4U，`000.md`）
- `rxCAMF_WhlTorqReq_Nm` = raw − 20000 Nm。
- 另有使能、踏板请求、扭矩释放三类位。

**CAMF 接管 `Switch1_br`**（全部满足）
- 滤波踏板 ≤ 5
- `CAMF_flag_1 == 1`
- 制动 50_e == 0
- KEYON
- 无扭矩释放请求

**分配**
- CAMF 在线判定：800 tick（8 s）未收到即离线，请求按 0 处理。
- 基本分配：请求 / 3 或 / 4，再 / 各自速比，且不超过该电机的 flag6。
- 四电机分档（`Sys_T4_Level_Switch_Val = 1`），阈值 3800 / 5200 / 7600 Nm：

| 请求 | 分配 |
|---|---|
| ≤ 5200 | 只用 MCU2 + MCU3，各分一半 |
| 5200 < 请求 ≤ 7600 | MCU1 + MCU2 + MCU3，各 1/3 |
| > 7600 | 四台各 1/4 |

- 三电机：请求 ≤ 4600 Nm（`T3_ACCTrq_DistributionLevel1_Val`）时，只用 MCU2 + MCU4，各分一半。
- 反馈总和上限 `CAMF_TorqueMax_Total_val` = 45000 Nm。

### 7. ECO 断桥 / 单电机（`026.md` §7、§9）

**四电机 c525**（ECO、KEYON、CAMF 未接管、两 TCU 都在 D2，且 ≥ 20 tick）

| 状态 | TCU1 切 / TCU2 切 | 工作电机 | 进入条件 |
|---|---|---|---|
| State2 | 1 / 1 | MCU2、MCU3 | 轮端 ≤ 10000 Nm 且功率 ≤ 340 kW |
| State3 | 0 / 1 | 三台 | 上一条不满足 |
| State4 | 0 / 0 | 四台 | 功率 > 480 kW，或踏板 > 80 % 持续 1.1 s |

- 车速 ≤ 5（`drvVeh_linspdStop_Val`）时退出。

**三电机 c520**
- 条件：Total3 ≤ 9300 Nm、功率 ≤ 200 kW，且（车速 > 50（`C_AllowCutT2VehSpd`）、Total3 > 6500、踏板滞回 35 / 60 % 这组条件为 0）。
- 成立时 `TCU2_Cutoff_flag_val = 1`。

**单电机全切**（全部满足）
- Total3 ≤ 3400 Nm
- 踏板 0 – 45 %（三电机）/ 56 %（四电机）
- ECO、车速 60–96 km/h、空载、CAMF 未接管
- 效率条件：`Product_ja` ≤ 190、MCU2 温度 ≤ 120 ℃、低功率 ≤ 180 kW（三电机）/ 170 kW（四电机）
- 去抖：接通 1600 ms / 断开 2400 ms

**三电机能量管理**（`ThreeMot_EnergyMange_Switch_val = 1`）
- MCU2 = Total3 / 2 / 14.58，MCU4 = Total3 / 2 / 16.57，MCU1 = MCU3 = 0。

**四电机能量管理**
- `FourMot_EnergyMange_Switch_val = 0`，开关为 0 时这条分支成立（`026.md` §9 前提写的是“== 0”）。

### 8. 故障重分配与 ASR（`026.md` §10，代码 `026.c` 第 3534–3630 行）

**故障 ECO**
- `Fault_Eco_Ena_SwitchOn = 0`，整条关闭。
- 若打开，阈值是 4000 / 7200 / 9100 Nm，车速 ≥ 50。

**ASR 介入 `Switch1_gtc`**
- ZF：踏板 > 5（`ASR_Accpedal_Limt`）且 `rxEM1_OvrCtrl_Mode_Driving` ∈ {2, 3}
- 非 ZF：`rxEngineOverrideControlMode_AE` ∈ {2, 3}
- `ASR_Stop_val_flag = 0`，不强制。

**ASR 扭矩**（每电机）
- ZF：(raw − 125) %（换算后的值等于 125 时按 0）/ 100 × 40000 / 速比和。
- 非 ZF：同样的百分比换算，× 36000，与上一拍轮端总指令（`UnitDelay2_DSTATE_g`，`027.c` 第 1093–1097 行每拍重写）取小，再 / 速比和。
- 速比和：
  - 四电机：16.57 × 2 + 14.58 × 2 = 62.3
  - 三电机：16.57 × 2 + 14.58 = 47.72

**作用方式**
- 介入时 `SysABS_val_flag = 0`，所以 **flag2 直接 = ASR 扭矩**，不和驾驶员需求取小。
- MCU1 / MCU4 只在对应 TCU 挡 1–3 时有值。
- SOC < 30（`Soc_Low_flag_val`）时，flag2 ≤ flag6。

### 9. 最终选择、开门、半轴（`026.md` §11）

**选择优先级**（以 MCU2 为例）
1. ACC
2. Sport 且 D → flag6
3. `New_Eco_Strategy_Flag_val`（`New_Eco_Strategy_Switch_flag = 0`）
4. ECO 断桥值
5. 模式 0 的 T3_Normal
6. 其他 → flag6

**制动 / 蠕行**
- 制动（50_e == 1）时，flag2 取 0。
- 再与蠕行值、c500 输出取最大。

**中 / 后桥零扭矩标志**
- `SysMid_Veh_Zeroflag` / `SysRear_Veh_Zeroflag` 成立且非 ASR 时，对应电机 = **2.0 Nm**。

**开门**
- 门开标志 `DooropenZero_Trqflag` = `rxOpenStatusofDoor == 1`（`011.c` 第 1169 行；`026.c` 第 2439–2455 行）。
- 5 号半轴锁、或故障清除手势为真时，门开标志 = 0。
- `Veh_TRQ_Clear_2_flag` 只在“门开且危险报警灯 = 0”时为假。此时四台电机的驱动扭矩全部 = 0。
- 门开且报警灯亮时：扭矩不清零，改走 15 km/h MAP（见 §3）。

**故障清除手势 c736**（`028.c` 第 750–800 行）
- 进入：h5t == 1、回收拨片 == 1、危险报警灯 == 1。
- 拨片在 1 / 0 之间往复，`Cnt_al` ≥ 18，且 `Cnt4` < 8000 次调用（按 10 ms 一次约 80 s）→ `FltDeleteEna = 1`。
- 结果：开门零扭矩和 15 km/h 限速都解除。
- h5t == 0 时清除。

**半轴锁（COP）**
- `rxCOP_HalfShaftCTNmb_1..5`，且危险报警灯、`COP_HalfShaft_CTM_Switch = 1`、`Eol_HalfshaftCut_SchOn = 1` 时，对应电机扭矩 = 0。

**齿隙保持**
- MCU2 / MCU3 在 R / D 挡时至少 `Veh_Tooth_Torque_Min_Cal` = 2.0 Nm。
- `ToothBrkPedal_Switch_val = 1`，所以“踩制动时给 2 Nm”这条分支关闭。

### 10. 驱动限制（`027.md` §3–§6，§12）

**清扭条件**（驱动扭矩置 0）
- 公共条件（任一）：`St_Tq_Zero_flg`（整车状态机的扭矩清零）、`DTC_Pwr_Limit_flag == 1`、TCU 自学习使能。
- 超速（硬编码）：|n1|、|n4| ≥ 10800 rpm；|n2|、|n3| ≥ 9800 rpm。
  - 按 r = 0.495 m 换算：MCU1 / MCU4 在 D2 时 10800 rpm ≈ 121.6 km/h；MCU2 / MCU3 的 9800 rpm ≈ 125.4 km/h。
- VOSM1 / VOSM4：|n| ≥ 9300 rpm、车速 ≤ 100、两 TCU 不同时在 D2。
  - D1 下 9300 rpm ≈ 27.2 km/h。
- 故障等级 3 仲裁 `Drv_set_ZreoTrq_flg`：
  - TCU2 或 MCU4 → 清 MCU4
  - MCU3 → 清 MCU3
  - MCU2 → 清 MCU2
  - TCU1 或 MCU1 → 清 MCU1
- 中 / 后桥打滑清扭（c612 / c613）：
  - 判据：速度差 ≥ 5 km/h（`MidBridge_slip_Veh_val`），回落后保持 1.2 s，车速 < 25。
  - `bridge_Zeroflag = 1` 时，这个结果被强制为 0。

**电机过温降额**
- 温度 ≥ 130 ℃ 锁存，< 100 ℃ 解锁。
- 锁存期间系数：130 ℃ → 1，140 ℃ → 0，线性。
- `Torque_TemtErr_Switch_Cal = 1`。
- 驱动扭矩和制动回收扭矩都乘这个系数。

**低 SOC / 低温低压**
- 条件：SOC < 5（`SOC_limit_Start_val`），或 `DTC_Pwr_Limit_flag == 2`。
- 成立时扭矩 × grad / 10。grad 按 SOC 取：0 → 7，1 → 7.5，2 → 8，3 → 8.5，4 → 9，5 → 9.5，其他 → 10。
- 再与 6 或 10 取小（低温 / 低压 Chart[5000/150] 成立时为 6）：
  - NCM：(T < 0 且单体 ≤ 2.5 V)，或 (0–15 ℃ 且 < 3.0 V)，或 (≥ 15 ℃ 且 < 3.2 V)
  - LFP：2.3 / 2.7 / 3.0 V
- LFP / NCM 欠压锁零扭矩 c769 / c770（`028.md` §11）：持续 500 tick 后进入，直到下电才退出。

**最高车速表**（`027.md` §2、§6）
- `EOL_Spdlimit_Switch_flag = 1` 时按 AreaType 取模式：0 / 1 → 不处理；2 → 85 或 90 km/h 表；其他 → 100 km/h 表。
- 各比例 `OS_Spd_*_limt_Perct` = 1.0。
- `VehConfig_AreaType_eunm_cal = 0`，但实车用的是 EOL 写入值，未知。

**远程限速**（TGW 40 / 60，`028.md` §14、`025.md` §9）
- c812 记下 `SInVC_limit_flag2` 的值（40 / 60）。
- `DataTypeConversion_czu`（上一拍 `SysStCl_state ≠ 0`，`025.c` 第 180 行、`023.c` 第 2576 行）出现上升沿时，写 EEPROM 地址 0 / 1。
- 读回后使能且值 ∈ {40, 60, 80, 85} 时，走对应限速 MAP。

### 11. 回收（`025.md` §3、§7，`027.md` §13–§20）

**回收功率**
- 6 包：min(查表系数) × 161 × min(总压) / 1000 × 1.5 × 6。
- SOC 降额：

| SOC | 系数 |
|---|---|
| 100 | 0.4 |
| 99 | 0.5 |
| 98 | 0.7（LFP）/ 0.7（非 LFP，硬编码 7） |
| 97 | 0.8（LFP）/ 0.8（非 LFP，硬编码 8） |
| 96 | 0.9 |
| 95 | 0.95 |
| 其他 | 1.0 |

- BMS 回收峰值 / 持续切换 c738：3000 / 4000 / 5500 tick（30 / 40 / 55 s）。
- 最终上限 880 kW；制动回收另限 700 kW（`CL_MaxBrk_Pwr`）。

**允许回收充电 `Bat_ChaEnable_flag`**（全部满足）
- 单体 ≤ 4.2 V（NCM）/ 3.45 V（LFP）
- 最低单体 > 2.5 V
- 温度 ≤ 55、≥ 5（信号名未写明）
- 未禁止回收

**回收前提**
- 踏板滞回：≤ 5 % 置位，≥ 8 % 复位。
- SOC ≤ 95。
- 任一 TCU 在 D2，等。

**滑行回收**
- 车速：≥ 8 km/h 置位，< 6 复位，且 < 116（硬编码）。
- 不踩制动、非 CAMF。

**制动回收**
- 车速 4 ≤ v < 116。
- 踩制动，或 FSRA 减速请求。

**拨片档位 c742**（Level 0–5）
- 每次进入 ENABLE，档位清 0。
- TIPUP +1 / TIPDWN −1，限制在 0..5（`BMS_Level_limit_flag = 0`，最高档 = 5）。

**Level 6 c750**
- SOC ≥ 95 进入，≤ 94 退出。
- TIPUP 时：`DisableDelay(Rcm == 1 且 Cnt_e == 255)` → level 6。
- 退出：Rcm == 2，或 SOC < 94 且 Rcm == 1。
- `Product_hv` = level 的前提：MotType == 1、或 ZFType == 1、或 `Anyone_BrkSystem_Switch_flag`（= 0）。

**滑行扭矩**
- 表选择：`Slid_Energy_Recovery_Val = 2` → `Slid_New_Map_0205B`（非 2 / 3 电机型）；三电机用 `M3_Slid_Energy_Recovery_Val = 0` → `Slid_4`。
- 按档位限幅（每电机）：

| 档 | 限幅（Nm） |
|---|---|
| 1 | 30（ECO 时 45） |
| 2 | 90 |
| 3 | 150 |
| 4 | 190 |
| 5 | 280 |

- 单机下限：max(170 kW × 9550 / (n + 1), 280)。

**制动回收扭矩**
- 按模式选表：ECO → `Brk_Eco*`；Sport → `Brk_Normal3`；其他 → `Brk_Normal2`。
- 按 EBS `EM1_ActualPct` 比例分配（40000 Nm 基准）。
- MCU1 / MCU4 只在 D2 时参与。

**叠加与门控**
- `Assisted_Brk_Add_Switch_flag = 1`，MotType == 1 或 ZF 时，制动与滑行取大。
- 电机转速 < 300 rpm（`Renrecovery_Mot_Spd_limit_val`）时回收为 0。

**AutoBRK（CAMF 负扭矩）**
- |min(CAMF 请求, 0)| / 62.3（四电机）或 / 47.72（三电机）。
- `AutoBRK_TorqueStartflag_val = 1`，与当前回收取大。
- 只在 5 < SOC < 90 时给 `CAMF_Auto_Brk_TRQ_val`。

### 12. 坡道（`027.md` §21、§26，`025.md` §11）

**防溜坡 c618**
- 进入（Chart[200/10]，任一）：
  - D1：n1 / n4 < −200，或 n2 / n3 < −45 rpm
  - D2：−70 / −60
  - R：> 200 / > 45
- 其他前提：踏板 ≤ 5、未踩制动、EPB ≠ 1、车速 < 2（Chart[100/10]）。
- 持续 `Slope_Consttime_Val` = 20 s 后进入 Slop_Stop。
- 退出（任一）：
  - 扭矩指令 − 实际 > 0 且踏板 > 15
  - EBS 气压（`Brk_ExitSlopeSwitch_Cal = 1`）
  - EPB 或 N 挡
- 输出：`MCU1/4_Slope_Mode` 等，打到 MCU 帧 bit17。

**MCU2 防溜 `MCU2_Slope_Mode_flag`**
- 条件：D 挡、c821 为 ON、方向为 Backward（n2 < −200）、踏板 ≤ 5、未踩制动、EPB ≠ 1。

**HSA c609**
- 进入：俯仰角 ≥ 8、车速 < 2。
- 释放踏板阈值：D2 为 15 / 25 %，D1 为 22 / 35 %。
- `HSA_BrkPedalStopflag_val = 1`，所以视为一直踩着制动。
- 车速 ≥ 0.5 时释放标志 = 1。

**Papo（坡道模式）**
- 进入：车速 ≤ 20、Sport、滤波俯仰 ≥ 8.8，持续 1.5 s。

### 13. 热失控（`025.md` §10，`027.md` §24，`029.md` XBR）

**来源**
- `BatRunaway_flag_val = 0`、`BatRunaway_Switch_flag = 0` → 用 `Product_bf`（CMU 热失控汇总，`009.md` §23）。
- 去抖 200 ms。

**车速 > 40 km/h 时（c614）**

| 状态 | 进入条件 | 输出 |
|---|---|---|
| Standby | 热失控 | 告警 1 |
| Enable_1 | Standby 中 12000 tick（120 s） | `Veh_LimitSpd_flag = 3`（40 km/h 表） |
| Enable_2 | Enable_1 中车动 6000 tick（60 s） | XBR = 1 |

**车速 ≤ 40 km/h 时（c616）**
- 直接限 40 km/h；车动 60 s 后 XBR = 1。

**c615**：不可达（见可疑项）。

**XBR 指令**
- 减速度 −0.8（`XBR_Deceleration_Const_val`），控制模式 2。
- XBR 标志为真时，踏板置 0。

**紧急门控 c617**
- 车速 < 20（Chart[300/200]）→ 状态 1。
- 车速 < 6 且在状态 1 已 ≥ 250 tick（2.5 s）→ 状态 2。

### 14. 末级滤波、斜率、限幅与发送（`028.md` §13，`004.md` §3，`029.md` §5）

**回收路径**
- LPF(0.03)，限 0..500（`Ren_TrqMax_Limit`），再过斜率表 `rtCP_Rate2_*`。

**驱动路径**
- 上限：
  - MCU1 / MCU4：500（`DrvTrqMax_Limit`）
  - MCU2 / MCU3：480（`DrvTrqMax2_Limit`）
  - Sport 且两挡都 D2：500（`DrvTrqLimit_MCUx_Max_Race`）
- 换挡中：MCU1 / MCU4 的目标置 0。
- 斜率选择：
  - MCU1：`TCU_MCU1_Rate_Accele_En_Val = 1`（D2 用限制器 k），D1 用 `TCU_MCU1_D1_Rate_Accele_En_Val = 1`（限制器 jm）
  - MCU2：En = 10 → 限制器 e
  - MCU3：En = 10 → 限制器 do
  - MCU4：En = 3 → 限制器 hsh
  - 这些限制器各用哪张斜率表，未能对上。
- `TorqueRate` 表（每 10 ms 步长，以当前值查表）：

| 当前值（Nm） | 0 | 20 | 40 | 60 | 100 | 200 | 300 | 400 | 500 | 600 | 700 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 步长 | 1 | 3 | 7 | 12 | 22 | 65 | 85 | 96 | 99 | 100 | 100 |

- 踏板 < 5 %（`AccPedal_StopTrq_val`，`Pedal_Stop_val_flag = 1` 时判断）：MCU2 / MCU3 直接用 flag4，不经过滤波和斜率。
- 换挡第 4 阶段：`MCU1/4_TCUx_ShiftRQ_Switch_val = 1` 时，改用 TCU 目标扭矩。

**合成与发送**
- `Trq_MCUx_flag8` = 驱动 − 回收。MCU1 / MCU4 限制在 [−500, |上限|]。
- 越线速度控制（`Switch1_afz`），或差速锁（`Out_n`，Chart[600/600]）时，扭矩置 0，MCU1 / MCU4 改走转速模式。
- 发送帧：0x18017427 / 0x18017527 / 0x18017627 / 0x18017727。
  - 扭矩 = (T + 3000) × 10，范围 −3000…3553.5 Nm。
  - MCU1 / MCU4 转速 = (clamp(n, −8000, 10000) + 16000) × 2。
  - **MCU2 / MCU3 的转速字节是常量**（`029.c` 第 760–775 行用 `ConstB.*`，`004.md`：raw 32000 = 0 rpm）。

---

## 一之二、查表实际数值

### 来源和读法

- 表名映射：`rtcp_alias.txt`，取自 `WH11_12_15_VDC_V1_1_03L_GLB_BW_private.h`。
- 数值：`const_params.c`。
- 二维踏板表的调用方式都是 `look2_iflf_linlca(踏板%, 车速, AccArb_pedal, 轴, table, maxIndex, 21U)`，所以：
  - 下标 = 踏板下标 + 21 × 车速下标
  - 踏板轴 0, 5, …, 100 %
- 车速轴：
  - 21 × 26 表用 `Veh_TcuSpd` = 0, 5, …, 125 km/h
  - 21 × 13 表用 0, 5, …, 60 km/h
  - 一维 26 点表用 0, 5, …, 125 km/h
  - 回收 25 点表用 `Veh_LineSpd` = 0, 5, …, 120 km/h
- 单位：
  - MCU1 / MCU4 的表是**轮端** Nm，代码里再 ÷ 2 ÷ TCU 速比。
  - MCU2 / MCU3 的表 ÷ 14.58。
  - 回收的 `Brk_*`、`Slid_Mot*_OuBiao*` 是每电机 Nm。
  - `Slid_2/3/4/5`、`Slid_New_Map`、`Slid_AUS_*`、`TrqEngRecySld5` 是轮端 Nm。
- **缺一张**：正常模式默认用的 `MCU1_4_MapD`（`Vehicle_DrvNormal_Switch_Cal = 0` 时，`025.c` 第 3590–3593 行）是全局数组，不是 rtCP 表。它不在 `const_params.c`、`calibrations.tsv` 和 .ref 里，**数值未能确定**。
  - 只有开关 ≠ 0 时，才用 `MCU1_4MapD_Torque_1`。

### 1. MCU1 / MCU4 驱动 MAP（轮端 Nm）

下面每格是“100 % 踏板 / 50 % 踏板”的值。

| 表（使用条件） | 0 | 5 | 10 | 15 | 20 | 25 | 30 | 50 | 70 | 100 | 120 | 125 km/h |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **STRAT V1.0 D Map1** | 33000 / 18000 | 33000 | 33000 | 33000 | 33000 | 33000 / 18000 | 27000 | 16000 | 12000 | 6000 | 3000 | 0 |
| `MCU1_4MapD_Torque_1`（正常，开关 ≠ 0 时） | 19000 / 9900 | 25000 / 12870 | 31000 / 15750 | 33000 / 18000 | 33000 / 18000 | 33000 / 18000 | 27000 / 13500 | 16000 / 8980 | 12000 / 6520 | 6000 / 3200 | 3000 / 1700 | 0 |
| `MCU1_4_D_TRQ_0520_ECO_1220`（ECO 默认，开关 = 0） | 32000 / 16560 | 32000 | 32000 | 32000 | 31600 / 16200 | 30000 / 15300 | 27000 / 13500 | 16000 / 8000 | 12000 / 6200 | 7550 / 4000 | 4500 / 2250 | 0 |
| `MCU1_4_D_TRQ_0520_ECO_2502`（ECO，开关 ≠ 0） | 18000 / 9360 | 25000 | 31000 | 32000 | 31600 | 30000 | 27000 | 16000 | 12000 | 7550 | 4500 | 0 |
| `MCU4_D_42_Sport_1205A`（Sport：MotType == 3 或 `MCU4_D_42_Sport_En_val`） | 42000 / 21600 | 42000 | 40000 | 36500 | 32000 | 28000 | 25500 | 18800 | 13500 | 9000 | 5160 | 0 |
| `MCU1_4MapD_Torque6_35_Spor`（Sport：其他车型） | 35000 / 18900 | 34000 | 33000 | 32000 | 31000 | 28000 | 25000 | 18800 | 13500 | 9000 | 5160 | 0 |
| `MCU1_D_42_Sport_1205A`（MCU1 Sport 且非 Papo） | 42000 / 20700 | 42000 | 31500 | 27500 | 25800 | 25000 | 24500 | 18800 | 13500 | 9000 | 5160 | 0 |
| `MCU1_4MapD_CDCU_Spd`（CDCU 车速检测） | 16000 / 8000 | 15000 | 14000 | 13000 | 12000 | 11000 | 10000 | 6000 | 2000 | 0（自 80 起） | 0 | 0 |
| `Spd_Limit80km_Max`（EEPROM 限 80） | 同 ECO_1220；75 km/h 11000 / 5420 | | | | | | | | | 0（自 80 起） | | |
| `Spd_Limit85km_Max1`（EEPROM 限 85） | 同 ECO_1220；80 km/h 10000 / 5220 | | | | | | | | | 0（自 85 起） | | |

- `MCU1_4MapD_Torque_1` 从 15 km/h 起与 STRAT D Map1 逐点相同（50 % 踏板 15–25 km/h 也是 18000）。只有 0–10 km/h 不同：代码 19000 → 25000 → 31000 爬升，STRAT 写 33000。
- ECO_1220 低速 32000，30 km/h 起与 STRAT 相同，高速段更大（100 km/h 7550 对 6000，120 km/h 4500 对 3000）。
- Sport 表 0–5 km/h 是 42000，比 STRAT 的 33000 大。

### 2. 倒车 / 限速 MAP（21 × 13，轮端 Nm，100 % / 50 % 踏板）

| 表 | 0 | 5 | 10 | 15 | 20 | 25 | 30 | 35 | 40 | 50 | 55 | 60 km/h |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **STRAT R Map1** | 26000 | 24000 | 20000 | 16000 | 0 | | | | | | | |
| `MCU1_4MapR_Torq_0722`（R 挡） | 36000 / 18000 | 31000 / 15500 | 23000 / 11500 | 5000 / 2500 | 0 | 0 | | | | | | |
| `MCU1_4MapLimit_15km`（15 km/h 限速） | 26000 / 13000 | 24000 / 12000 | 20000 / 10000 | 0 | 0 | | | | | | | |
| `MCU1_4MapD_Torque_40km_250702C`（热失控 / EEPROM 40） | 33000 / 18000 | 33000 | 33000 | 27000 | 22500 | 19500 | 8100 | 3150 | 0 | | | |
| `MCU1_4MapD_Torque_60km_250702C`（EEPROM 60） | 33000 / 18000 | 33000 | 33000 | 27000 | 22500 | 19500 | 17500 | 14380 | 12820 | 8100 | 3150 | 0 |

- 两张 40 / 60 km/h 表的踏板轴是 0–100 % 步长 5，车速轴 0–60 km/h。
- **R 挡**：
  - 代码的 R 表最大 36000 Nm，15 km/h 时仍有 5000，20 km/h 起为 0。
  - STRAT R Map1 是 26000，20 km/h 起为 0。
  - 规范要求 15 km/h（TBD）。
- STRAT R Map1 的前三点（26000 / 24000 / 20000）出现在 `MCU1_4MapLimit_15km`，但那张表在 15 km/h 就归 0。

### 3. MCU2 / MCU3 一维 MAP（÷ 14.58，0–125 km/h；除注明外都乘踏板%）

| 表 | 关键点 |
|---|---|
| `MCU2_MapD_260kw`（= 260kw1 / 3 / 7，同一 pooled） | 0–65 km/h 5800 → 70: 5700 → 100: 3600 → 120: 1600 → 125: 0 |
| `MCU2_MapD_170`（ECO 助力） | 0–60 km/h 4000 → 100: 3600 → 120: 1600 → 125: 0 |
| `MCU2_MapD_250108A`（ECO MAP2 测试） | 0: 7200 → 50: 5700 → 100: 3770 → 120: 2550 → 125: 0 |
| `MCU2_MaxPwr_Balance_1/2/3`（同一 pooled；Sport / 四电机 ECO） | 0–55 km/h 8000 → 60: 7500 → 100: 4200 → 120: 3450 → 125: 0 |
| `MCU2_MapR_260kw` = `MCU3_MapR_260kw` | 0: 3000，5: 3000，10: 2500，15: 2000，20 起 0 |
| `MCU2_MapLimit_15km` | 0: 3000，5: 3000，10: 1600，15 起 0 |
| `MCU2_MapD_260kw_40`（0–60 km/h 轴） | 0–10: 3000 → 15: 2700 → 25: 2100 → 35: 600 → 40 起 0 |
| `MCU2_MapD_260kw_60` | 0–15: 3000 → 30: 2100 → 50: 900 → 55: 600 → 60: 0 |
| `MCU2_SpdMax_80km` / `85km1` | 5800 平台，分别在 80 / 85 km/h 归 0 |
| `JIangzao_MAP_0519C` = `0519C1`（降噪） | 0–15: 5000 → 50: 3500 → 100: 3000 → 120: 1500 → 125: 0 |
| `AutoDrv_mode_MapD_Max`（ACC，轮端，不乘踏板） | 0–20: 32000 → 25: 27500 → 50: 16000 → 100: 7000 → 120: 5000 → 125: 0 |
| `Noise_Reduce_pwrLimit_Table`（模式 3，MCU1 / MCU4，× 踏板%） | 0: 30000 → 15: 13500 → 50: 7000 → 100: 6000 → 120: 3000 → 125: 0 |
| `Papo_mode_MapD_Max_1`（坡道，× 踏板%） | 0–10: **63000** → 15: 38000 → 30: 20200 → 100: 5500 → 120: 1500 → 125: 0 |
| `MCU_MapD_Tot`（`MapD_Tot_Sing_Trq`） | 0–15: 24000 → 50: 20100 → 100: 10550 → 120: 6000 → 125: 0 |

### 4. 最高车速限速表（按本电机转速，系数 1 → 0）

- 四个电机的表值都是 [1, 0]，即在两个转速断点之间线性从 1 降到 0。
- 断点（`027.c` 第 374–405、479–506、626–653、742–771 行）：

| 模式 | MCU1 / MCU4 rpm | 折算 km/h（D2，16.57，r = 0.495） | MCU2 / MCU3 rpm | 折算 km/h（14.58） |
|---|---|---|---|---|
| 85 km/h | 7150 → 7320 | 80.6 → 82.5 | 6300 → 6470 | 80.6 → 82.8 |
| 90 km/h | 7450 → 7740 | 83.9 → 87.2 | 6600 → 6840 | 84.5 → 87.5 |
| 100 km/h | 8300 → 8600 | 93.5 → 96.9 | 7400 → 7600 | 94.7 → 97.3 |

- 换算式：v = n / 速比 × r × 0.377，与代码车速式相同。
- 实际归 0 的车速比表名低约 3–4 km/h。
- 120 km/h 没有对应表。

### 5. 回收曲线

**制动回收**（每电机 Nm，`Veh_LineSpd` 0–120 km/h）

| 表（使用模式） | 0 | 10 | 20 | 30 | 40 | 60 | 80 | 100 | 120 |
|---|---|---|---|---|---|---|---|---|---|
| `Brk_Normal2`（正常）= `Brk_Normal3`（Sport）= `Auto_Brk_Map`（同一 pooled） | 0 | 220 | 350 | 410 | 410 | 330 | 240 | 160 | 50 |
| `Brk_Eco`（ECO，非满载） | 0 | 250 | 370 | 420 | 410 | 370 | 290 | 210 | 80 |
| `Brk_Eco1`（ECO 满载，`Full_Load_RenEcoMAP_Stch_val = 1`） | 0 | 260 | 465 | 495 | 500 | 470 | 355 | 245 | 85 |
| `Brk_Eco2` | 0 | 260 | 455 | 465 | 460 | 395 | 295 | 215 | 80 |

- STRAT 制动回收 Map 是 Eco / Sport / Normal 三列，峰值约 490 / 460 / 480，120 km/h 时 80 / 40 / 50。
- 代码：
  - Sport 与 Normal 共用一张表，峰值 410，120 km/h 时 50。
  - ECO 系列峰值 420–500，120 km/h 时 80–85。

**滑行回收**（轮端 Nm）

| 表 | 关键点 |
|---|---|
| **STRAT 滑行** | 70 km/h 最大 20000，120 km/h 为 0 |
| `TrqEngRecySld5`（.ref，选项 0） | 与 STRAT 一致：70 km/h 20000，120 km/h 0 |
| **`Slid_New_Map_0205B`**（`Slid_Energy_Recovery_Val = 2`，**当前选中**，MotType ∉ {2, 3}） | 5: 10200 → 30–45: **18600**（最大）→ 70: 12500 → 100: 5200 → 115: 2300 → 120: 0 |
| **`Slid_4`**（三电机，`M3_Slid_Energy_Recovery_Val = 0`，**当前选中**） | 30–45: 18600 → 70: 13300 → 100: 7600 → 120: 0 |
| `Slid_2` | 50–55: 15200 最大 → 120: 0 |
| `Slid_3` | 45–60: 17600 最大 → 120: 0 |
| `Slid_5` | 40–60: 15500 最大 → 120: 0 |
| `Slid_AUS_68T` = `AUS_68T1` | 20–50: 18700 最大 → 120: 0 |
| `Slid_AUS_68T_2` | 10–40: 28800 最大 → 120: 0 |
| `D1_Slid_AUS_68T`（任一 TCU 在 D1 时） | 10–20: 40000 → 35: 19800 → 40–75: 18800 → 120: 0 |

- **当前选中的滑行表最大值在 30–45 km/h，不是 STRAT 的 70 km/h / 20000。** 只有未选中的 `TrqEngRecySld5` 与 STRAT 一致。

**欧标恒功率 / Level 6 表**（每电机 Nm，0–120 km/h）

| 表 | 峰值 |
|---|---|
| `Slid_Mot4_50kw` | 15 km/h 105.6 |
| `Slid_Mot4_100kw` | 20 km/h 158.4 |
| `Slid_Mot4_150kw` | 20 km/h 236.9 |
| `Slid_Mot4_190kw` | 20 km/h 256.5 |
| `Slid_Mot4_280kw` | 15 km/h 377.2 |
| `Slid_Mot3_50kw` | 15 km/h 140.8 |
| `Slid_Mot3_100kw` | 20 km/h 211.2 |
| `Slid_Mot3_150kw` | 20 km/h 315.8 |
| `Slid_Mot3_190kw` | 20 km/h 342.0 |
| `Slid_Mot3_280kw` | 15 km/h 502.9 |

- 所有表 120 km/h 时为 0。
- Level 6 用 `Slid_Mot4/Mot3_OuBiao_1218_*`，几个变体峰值 136–220 Nm（Mot4）/ 182–294 Nm（Mot3）。

**`SlidRen_TotalPwr`**（SOC → kW，开关 `Slid_ReferSOC_Switch_flag = 0`，未启用）

| SOC | 0 | 3 | 5 | 10 | 20 | 30 | 40–60 | 70 | 80 | 90 | 95 | 100 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| kW | 100 | 220 | 330 | 400 | 450 | 500 | 550 | 500 | 400 | 200 | 0 | 0 |

### 6. 电池功率限制表

**`Map_NCM_PwrLimit`**（30 × 10，输出 × 100 = `QCM_Bat_Drv_Pwr_Perc_Cal` %）
- x 轴 1650–3000，按数值看是单体电压 mV；`025.md` 记的是“最低温 × 1000”，代码里输入的含义未核实。
- y 轴 −25…65（温度）。

| y 区段 | 0.2 起点 | 1.0 起点 |
|---|---|---|
| ≤ 0 | 2200 | 2450（0 ℃ 时 2500） |
| 1–10 | 2300 | 2550 |
| 11–20 | 2400 | 2700 |
| ≥ 21 | 2550 | 2700 |

- `QCM_Bat_Drv_Pwr_Perc_Cal` 在扭矩链里怎么用，没有追到。
- 回收用的 `QC_SOCMap_LFP` / `QC_SOCMap_NCM` 来自 .ref，见 `025.md` §3（LFP 0.1–1.0，NCM 0.1–1.04）。

### 7. 斜率表（每 10 ms 步长，Nm，以当前输出查表）

| 用途（按 028 的选择标定） | 表 | 断点 → 步长 | 折算 |
|---|---|---|---|
| MCU1 D2（`TCU_MCU1_Rate_Accele_En_Val = 1` → 限制器 k）、MCU1 D1（`TCU_MCU1_D1_Rate_Accele_En_Val = 1` → jm） | `RateReq_tableData_nm` / `_o`（值相同） | 0 / 20 / 40 / 60 / 100 / 200 / 300 / 400 / 500 / 600 Nm → 1 / 2 / 4 / 7 / 12 / 21 / 32 / 42 / 50 / 51 | 0 Nm 时 100 Nm/s，≥ 500 Nm 时约 5000 Nm/s |
| MCU2 D2（En = 10 → e） | `Rate1_tableData_l` | 0 / 10 / 20 / 30 / 60 / 80 / 100 / 120 / 150 / 180 / 300 / 400 / 600 → 1 / 1 / 2 / 3 / 5 / 7 / 9 / 11 / 13 / 15 / 9 / 2 / 1 | 最大 15 Nm / 10 ms（180 Nm 处），400 Nm 以上回到 1–2 |
| MCU3 D2（En = 10 → do） | `Rate1_tableData_n0` | 同断点 → 1 / 1 / 2 / 3 / 4 / 5 / 5 / 6 / 6 / 6 / 5 / 3 / 1 | 最大 6 Nm / 10 ms |
| MCU4（`TCU_MCU4_Rate_Accele_En_Val = 3` → hsh） | `RateReq_tableData_fj` | 0…600 Nm → 1 / 2 / 4 / 6 / 7 / 11 / 15 / 21 / 25 / 26 | 最大 26 Nm / 10 ms |
| 回收 MCU1 / 2 / 3 / 4（Rate2：ni / pu / j0 / j1） | `Rate2_tableData`、`_c`、`_g`、`_m`（值相同） | 0…600 → 1 / 1 / 2 / 3 / 4 / 5 / 6 / 7 / 11 / 7 / 6 / 3 / 1 | 最大 11 Nm / 10 ms（150 Nm 处） |
| `TorqueRate`（.ref，选项 5 / 6） | — | 0…700 Nm → 1…100 | 见 §14 |

- 限制器名（k、jm、e、do、hsh）到 `UnitDelay4_DSTATE_<名>` 的对应，按 `028.md` 的命名推得（`028.c` 第 1551、1680、2250、2632、2910 行）。

### 8. 其他

- 越线速度 / 差速锁转速指令（踏板 0–100 % → rpm）：
  - `CrossDetLine_40km_Cmd1`：0 → 4000 线性（50 %），之后 4050；代码另限 3300。
  - `Cmd2`（ZF）：最大 4200（75 % 起）。
  - `Diff_LockSta_Speed_Cmd1`：0 → 5000 线性（50 %），之后 5050。
- `Fs_mode`（10–90 → 1995.7–4254.1）：用于全切 MCU2 扭矩和整车质量估算。
- `Effi_MAP_1` 与 `Effi_MAP_2` 是**同一个 pooled 数组**：
  - 转速轴 250–11000，扭矩轴 20–550，值是效率 %。
  - 单电机判据 `Effi_MAP_2(n3, T2 + T3) − Effi_MAP_1(n2, T2)` 实际是在同一张图上查两个工作点。

---

## 二、和规范 V5.3 对照

| 规范条目 | 规范内容 | 代码 | 结论 |
|---|---|---|---|
| §驾驶模式 正常/经济/动力/静音 | CDCU 选；SOC < 10 % 自动经济；静音 = DriveModeSW 0x3（欧标） | DriveModeSW 1 / 2 / 3 → ECO / Sport / 模式 3；**SOC ≤ 10** → ECO；模式 3 只在区域 2/3 且 `Noise_reduction_mode_val` 时用降噪 MAP | 基本一致；边界 < 与 ≤ 不同；“区域 2/3”在规范里没写 |
| 规范前提“非 R 档” | 非 R 档 | 代码要求 N 或 D 挡 | 一致 |
| §倒车车速 15 km/h（TBD） | 限 15 | R 表 `MCU1_4MapR_Torq_0722` 是 36000 / 31000 / 23000 / 5000，20 km/h 起为 0；`MCU2/3_MapR_260kw` 也是 20 km/h 起为 0。STRAT R Map1 是 26000 起、20 km/h 为 0 | 不同：代码在 15–20 km/h 之间才归 0，峰值 36000 对 26000 |
| §最高车速 120 km/h，扭矩为 0 | 120 | 没有 120 km/h 的判断。代码里有：超速 rpm（10800 / 9800，D2 约 121.6 / 125.4 km/h）；85 / 90 / 100 km/h 限速表（只在 AreaType ≥ 2 时启用）；D 挡 MAP 车速轴到 125 km/h，有一张 120 km/h 时 4500、125 km/h 时 0 | 不同 |
| §远程限速 40/60，下次 Ready 执行 | TGW 发，记忆 | c812 记录 40 / 60；整车状态 ≠ 0 的上升沿写 EEPROM；读 EEPROM 走 40 / 60 表；另有 80 / 85 两档 | 大体一致；80 / 85 规范没写 |
| §蠕行 | 3 % 坡内 5 km/h；制动 > 50 kPa 或踩油门退出 | 满扭矩 ≤ 3.3 km/h，约 5.06 km/h 归 0；允许车速 < 8；最大 90 Nm / 电机；EBS 轮缸 ≥ 45（单位未写）且踏板 > 5 % 退出；踏板 > 5 % 退出 | 车速约 5 km/h 一致；压力 45 对 50（单位不明） |
| STRAT 蠕行 200 Nm（或 40 Nm）、斜率 100 Nm/s | — | 最大 90 Nm（定速比 80 Nm），按速度比例 k，无 100 Nm/s 表述 | 不同 |
| §驱动扭矩 | 无二三级故障、EPB 释放、AUTOHOLD | 代码按挡位、踏板、故障等级 3 清扭；二级故障的处理见 §4.46 行 | 部分 |
| §Tip in / Tip out（1 s 内交替） | 控扭防抖 | 代码里没有找到对应变量或逻辑（按 tipin/tipout 等名字搜索为 0） | 规范有、代码无（按名字没找到） |
| §加速踏板误触抑制（< 500 ms） | 不出扭矩 | 没找到 | 规范有、代码无（按名字没找到） |
| §行驶中误触（ADCU 报前方有人、2 s） | — | `rxADCU_MotorTorqueReq` 等只解包和初始化，扭矩链里没有用到 | 规范有、代码无 |
| §高速误触（> 90 km/h、3 s） | — | 没找到 | 规范有、代码无（按名字没找到） |
| §线控扭矩 L2/L4 | 前提 Ready、D、无踏板、驻车释放、无故障；轮边扭矩按速比换算；退出 = 使能 0 / 踩踏板 / 动力故障 | `Switch1_br`：踏板 ≤ 5、`CAMF_flag_1`、无制动、KEYON、无释放请求；按 3 / 4 台和速比分配；CAMF 8 s 离线判定；总上限 45000 Nm | 一致。EPB、D 挡、动力故障是否在 `CAMF_flag_1` 里没追到；8 s 离线规范没写 |
| §ASR | EBS 0x2/0x3 + 百分比 → 降扭；0x0 或 ECS OFF 退出 | ZF：踏板 > 5 % 且 mode 2/3；非 ZF：mode 2/3。flag2 直接 = EBS 百分比 × 40000（36000）/ 速比和，不与需求取小。ECS OFF 开关在本链里没看到 | 进入一致；“降扭”在 ZF 路径上不保证（直接取 EBS 值）；ECS OFF 未找到 |
| §ASR“VDC 自判打滑先清扭” | — | c612 / c613 能判打滑，但 `bridge_Zeroflag = 1` 把清扭结果屏蔽；打滑只影响 MCU1 的斜率选择 | 不同（被屏蔽） |
| §制动时扭矩响应 | 制动有效即停发正扭矩 | 制动时踏板 = 0、flag2 = 0；但与蠕行值、c500、`CreepMax_Calculate_Const`（60）取大；零扭矩标志给 2.0 Nm | 基本一致；有小扭矩残留路径 |
| §制动踏板优先（§4.45：同时踩或制动 ≥ 20 %） | 按制动回收曲线 | 制动标志 = 踏板 > **30 %** 或 EBS 制动开关（EBS 在线时）；另有“油门 > 20 % 且制动”1 s 标志，用途未追到 | 阈值不同（20 % 对 30 %） |
| §能量回收 | 档位 ≠ 0 且油门 0 → 按滑行曲线 | 踏板 ≤ 5 % 置位 / ≥ 8 % 复位；车速 8 / 6 – 116；SOC ≤ 95；需 TCU 在 D2 等 | 一致；车速、SOC、挡位条件规范没写 |
| §4.78 拨片 0–5 级，每次上电归 0；默认 正常 2 / 经济 5 / 动力 0 | — | 0–5、进入 ENABLE 清 0 一致；**没有按驾驶模式给默认档** | 默认档：规范有、代码无 |
| §4.78 等级 6：SOC > 98 % 且长按 ≥ 2 s；< 96 % 或“−”退出 | — | SOC ≥ 95 进入、≤ 94 退出；长按用 `Cnt_e == 255` + `DisableDelay`，时长未定；退出是 Rcm == 2 或 SOC < 94 且 Rcm == 1；且只在 MotType == 1 或 ZF 时生效 | 阈值不同（98/96 对 95/94） |
| §驱动限制 电机 / 电池 / 车速 | 任一限 | 三类都有 | 一致 |
| §4.82 放电功率 = 六包持续 + 30 s 峰值之和 | 求和 | 各包能力取**最小值 × 包数**；故障包剔除时用 Σ（未失效包持续值）/ 10 × 8 | 算法不同 |
| §4.46 二级故障限 50 % | — | 没找到 50 %。`DTC_Pwr_Limit_flag`：1 → 清扭；2 → SOC grad；3 → 15 km/h MAP | 不同或未找到 |
| §扭矩仲裁 | ASR > 油门 > CAMF（台架用例 V1.4：ABS 清零 > AEB > ASR > L4 > 油门 > ACC） | 踏板 > 5 % → CAMF 失权；ASR 激活时 flag2 = ASR 值，覆盖驾驶员和 ACC；制动 → 0 | ASR > 油门 > CAMF 一致；ABS 清零、AEB 未找到 |
| §四驱 | 单电机够就单电机，逐台加，平均；50:50；> 75 % 时启小电机 36 % | 只在 ECO + D2 下断桥：State2（MCU2 + MCU3）、State3（三台）、State4（四台）按 10000 Nm / 340 kW / 480 kW / 80 % 踏板；正常模式四台按功率比例；三电机能量管理 MCU2 / MCU4 50:50 | 分级思路一致；阈值和 36 % 不同 |
| §线控转速（删除） | 删除 | MCU2 / MCU3 转速字节常量；MCU1 / MCU4 只在换挡、差速锁、越线控制时用转速模式 | 一致 |
| §防溜坡 | D1 −200 / −45，D2 −70 / −60，R 200 / 45 rpm；周期 20 s；退出 = 扭矩 > 驻坡、N、驻车 / 制动、关管、20 s | 阈值、20 s 完全一致；退出看扭矩差 > 0 且踏板 > 15、EBS 气压、EPB、N | 一致；“排除差速 / 过检、IGBT 开管”前提在笔记里没看到 |
| §车门开启禁止行驶 | 门开不出扭矩；双闪解除并限 15 km/h；门信号失效时双闪 + 8 s 内拨片“+” ≥ 18 次解除，下电失效 | 门开且报警灯灭 → 扭矩 0；报警灯亮 → 15 km/h MAP；c736：h5t、拨片 1、报警灯，≥ 18 次，窗口 8000 次调用（约 80 s） | 一致，但窗口 8 s 对约 80 s |
| §门开自动回 N（< 1 km/h、单次） | — | c7：< 1、门开、半锁 + 全锁、EPB 未驻车 → 200 ms 回 N 脉冲 | 一致（换挡域） |
| §4.92 热失控 | > 40：2 min 后仍 > 40 则限 40，再 1 min 停车；20–40：直接限 40，1 min；< 20：1 min 停车；< 20 解锁、< 6 开门 | > 40：120 s 后限 40（不复查车速）→ 车动 60 s 后 XBR −0.8；≤ 40：直接限 40 → 60 s XBR；< 20 不单独处理；门控 < 20 / < 6 一致 | 时长一致；“仍 > 40”复查、< 20 分支不同 |
| §4.93 跛行 ≤ 15 km/h | TCU / MCU 三级故障 5 s | 15 km/h MAP 的触发里没有跛行条件；故障 3 级是清对应电机扭矩 | 未找到 |
| §4.94 差速锁 < 1 km/h、限 15 km/h、转速模式 | — | 差速锁：车速 ≤ 25（`Diff_LockState_VehSpd`）、D1 / R、转速表 `Diff_LockSta_Speed_Cmd1`；15 km/h MAP（c761） | 阈值不同（1 对 25） |
| §4.96 过检模式 0–40 km/h | — | 越线速度控制 `CrossDetLine` 转速表，上限 3300 rpm（ZF 时 4200） | 对应关系未核实 |
| STRAT 3.2.8 换挡补扭 | 中桥换挡时后桥承担；后桥换挡时 Mcu3 补扭 | TCU1 换挡：MCU2 功率补偿、MCU4 按 `Power_Act_cmd`；TCU2 换挡：MCU2 / MCU3 的 c716 / c717 不进换挡态，MCU3 补扭路径未看到 | 部分 |
| §回收时 VDC 把可用扭矩发 EBS、由 EBS 分配（STRAT） | — | 制动回收按 EBS `EM1_ReqTorque_Torque_Limit_Br`（−125 %）× 40000 分配 | 一致 |

---

## 三、代码里可疑的地方（均已对照 chunk 原文）

1. **三电机时 MCU3 槽位是常数 2.0 乘比例**
   - 位置：`025.c` 第 4164 行，`B_n.MultiportSwitch1_ho[3] = Three_Mot_Percent * 2.0F;`
   - 四电机时同位置是 `Four_Mot_Percent * Abs3_dt`。
2. **`Divide2_ouf < 15.0F` 恒为真**
   - 位置：`025.c` 第 3996、4086 行。
   - `Divide2_ouf = Switch4_pzz / 100.0F`（第 3132 行），踏板 ≤ 100 % → 值 ≤ 1。
   - 结果：`MCU2_AccPedalRate_val` / `MCU3_AccPedalRate_val`（= 2.0）永远不起作用。
3. **`bridge_Zeroflag = 1`（.ref）屏蔽中 / 后桥打滑清扭**
   - 位置：`027.c` 第 449、596、715 行，`Veh_LimitSpd_flag_lm = 0`。
4. **MCU2 / MCU3 转速指令为常量**
   - 位置：`029.c` 第 760–775 行用 `ConstB.DataTypeConversion2_lii / 3_fnp`；`004.md` 记为 raw 32000 = 0 rpm。
   - 只有 MCU1 / MCU4 发 `ReED_MCUx_Speed_cmd`。
5. **MCU2 / MCU3 蠕行恒为 0**
   - 位置：`026.c` 第 4512、4684 行，`UkYk1_ke = Switch2_pdm * 0.0F;`
   - 例外：`RelationalOperator9_a3` 情况走 `ConstRatio_CrpTrq`。
6. **ASR 不与驾驶员需求取小**
   - 位置：`026.c` 约第 3620 行。`SysABS_val_flag = 0` 时 `Trq_MCU1_flag2 = Switch1_cm`。
   - ZF 路径的 `Switch1_cm` 只由 EBS 百分比算出，可能高于驾驶员需求。
   - 非 ZF 路径与上一拍总指令取小（`026.c` 第 3584–3601 行；`027.c` 第 1093–1097 行每拍重写 `UnitDelay2_DSTATE_g`）。
   - 更正：`026.md` 写的“只会变小、没有复位”不对，027 每拍重写了这个量。
7. **ASR 百分比的“125 → 0”判断在减偏移之后**
   - 位置：`025.c` 第 71–76 行先 `raw − 125`；`026.c` 第 3546、3556、3577 行再判断 `== 125.0F → 0`。
   - 被置 0 的实际是 raw 250（+125 %），不是 raw 125。
8. **零扭矩 / 默认值用 2.0 Nm，不是 0**
   - 中 / 后桥零扭矩标志成立时 = 2.0（`026.md` §11）。
   - MCU2 / MCU3 的 flag6 默认 2.0（§4）。
   - `MCU1_4MapLimit_15km = 2.0F`（`026.c` 第 3531 行）。
9. **踏板上限条件永假**
   - 条件：`(Switch1_g1c == 3) && (Switch1_g1c == 0)`（`025.md` §8）。
   - 结果：`Noise_reduction_PedalMax_val` 不会生效。
10. **c815“2 s”去抖实际是按调用次数**
    - 位置：`025.c` 第 2214–2258 行。每次调用 `time_wait += Constant6`（`STEP_TIME` 0.5），到 `Constant4`（2.0）即 ON。
    - 按 10 ms 调用，约 4–5 次（40–50 ms）。
    - 并且 DriveModeSW 为 1、2、3 都会走 ECO 踏板曲线（只看 ≠ 0），Sport 和静音也一样。
    - 同样写法的还有 c821、`time_debounce`（方向判定）。
11. **热失控 c615 不可达**
    - `025.md` §10：c615 没有离开 init 的迁移；最终 switch 没有 case 3，case 1 永远不会被选中。
12. **c614 Enable_1 后不再复查车速**
    - `Out_m3` 是锁存值，规范要求 2 min 后“仍 > 40”才限速。
13. **c736 解除窗口 8000 次调用（约 80 s），规范写 8 s**
    - 位置：`028.c` 第 769、774 行。
14. **Level 6 前提和 MotType 挂钩**
    - `Product_hv` = level 需要 MotType == 1 或 ZFType == 1 或 `Anyone_BrkSystem_Switch_flag ≠ 0`（= 0）。
    - 按 .ref 初值（MotType 3、ZF 0），level 6 不会生效。实车值取决于 EOL 写入。
15. **故障包剔除写死包 1**
    - `BatteryFault2_3_flg` 时，固定取包 2–6 × 5，不看哪个包坏（`025.md` §2）。
16. **故障清除手势同时清掉 15 km/h 限速**
    - `UnitDelay19` 为真时 `Delay_DSTATE` = 0，差速锁、滑移、DTC == 3 触发的 15 km/h 限速一并失效（`027.md` §12）。
17. **c107 油门等级 Level5 降级条件写成“> 85”**
    - `009.md` §21，属续驶估算，不在扭矩输出路径上。
18. **MCU2 在 `UseMCUfault_TrqCmd_flg` 下用 `Product4_fd` 没除速比**
    - 同块另一分支是 `Product4_fd / 14.58`（`026.md` §11）。
19. **MCU2 / MCU3 的换挡状态机 c716 / c717 输入硬编码 0**
    - 永远不进换挡态（`027.md` §23）。
20. **MCU3 在 ECO 起步分支取的是 MCU2 的 `ho[2]`**
    - `026.md` §4。
21. **c812 的“== 2 → limit_Standby”迁移不可达**
    - `028.md` §14。
22. **变量名复用，名字与用途无关**
    - `MCU1_4MapLimit_15km`、`MCU1_4MapD_CDCU_Spd` 等在 028 被赋为车速历史值，在 `025.c` 第 4141 行又被当作功率和。
    - `DataTypeConversion5_aw` 既是限速模式，又是 Level 6 标志。
    - 读代码时不能按名字理解。

---

## 四、未能确定的

- **实车配置**：`Eol_Config_word_write_val = 1`，用的是 EOL 写入的 MotType / BatType / ZFType / AreaType / TireRadius。写入值不在文件里，所以下列问题都定不了：
  - 实车走三电机还是四电机分支
  - 是否启用 85 / 90 / 100 km/h 限速表
  - Level 6 是否可用
- **MAP 数值**：已按 `rtcp_alias.txt` 补齐，见“一之二”。
  - 仍缺正常模式默认 MAP `MCU1_4_MapD` 的数值（全局数组，不在本目录任何文件里）。
  - 限制器名到斜率表的对应是按 `028.md` 的命名推得。
- **几个关键信号的上游**：
  - `St_Tq_Zero_flg`（整车状态机哪些状态清扭）
  - `DTC_Pwr_Limit_flag`（故障码到 1 / 2 / 3 的映射）
  - `SysMid/Rear_Veh_Zeroflag`
  - `CAMF_flag_1` 的完整条件（是否含 EPB、D 挡、动力故障）
  - 这些在本组笔记里没有追到。
- **几个量的语义**：
  - `UnitDelay_ks`：= `(h5t == 1)`；h5t 来自 c636 或 `SysStCl_state` ∈ {33, 100, 101}。确切语义（Ready / KEYON）未定，笔记里按 KEYON 用。
- **单位**：
  - `EBS_APreHiRF_LW_val` = 45，单位不知道。
  - XBR 减速度 0.8 的单位按 J1939 定义应为 m/s²，代码里没写。
- **长按时长**：Level 6 长按用 `Cnt_e`（`RollgCntr_p`，到 255）和 `DisableDelay` 的参数实现，实际时长没算出。
- **限制器和函数体**：
  - 斜率表已解析，见“一之二” §7。
  - `TCU_Rate_1_4s_NewShift2` 用的 `rtCP_RateReq_*` 实例（`_k` / `_c`）没有逐个对应。
  - `Rate1_4Torque_Const_flag` 在 calibrations.tsv 和 .ref 里都没有，所以 320 Nm/s 与 4.5 /步 两套斜率里实际用哪一套，不能确定。
  - `MCU_Slip_Limit_Val`（5 s 使能）的输入 `Slip_limit_flag` 上游没追到。
- **用途没追到的信号**：
  - 油门 + 制动 > 20 % 的 `MultiportSwitch13_bm`
  - c518 电机轮换状态机（没有派生输出）
- **规范侧**：
  - §4.41 四驱：180 kW / 100 kW 分别对应 MCU1–4 的哪几台，规范和代码都没写清。
  - 规范 §4.31–4.33 误触抑制、§4.30 Tip in/out：只按变量名搜索，没找到；不排除以无关名字实现。
- **版本差异**：本代码是 1.3167。`spec_v53_tail_note.md` 的模型追踪是 1.3229 / 1.3180，两者之间扭矩链有没有改动，没有比对。
