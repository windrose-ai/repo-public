# 07 通信、诊断、附件与其他（合并稿）

模型 `WH11_12_15_VDC_V1_1_03L_GLB_BW`，模型版本 1.3167，出厂 V1.1.03L GLB。

来源：

- 分段笔记 `out/000–006、008、009、023、028–032.md`。
- 原代码 `chunks/NNN.c`，标定 `calibrations.tsv`。
- 规范 `spec_v53_front.txt`、`spec_v53_tail_note.md`。

写法约定：

- 「已核」表示本次合并时对过 chunk 原代码。其余内容取自分段笔记。
- 标定值写作 `名字 = 值`，取自 calibrations.tsv。
- 「拍」指所在任务的一个周期。

---

## 一、实现逻辑

### 1. 任务调度与时间基准

`initialize()` 里设了 `cLimit[0..8] = 1, 5, 10, 20, 50, 100, 200, 500, 1000`（031）。基准节拍的数值代码里没写；按 step2 的 Stateflow 用「100 拍/秒」计时反推，基准是 1 ms。

| 任务 | 周期 | 本域内容 |
|---|---|---|
| step0 | 1 ms | 网关转发；`J1939_Poll()`；每拍打开 4 路 5 V 电源（PWR5V3–5V6）；从 0xAF05C01E 读 14 字节到 `ECUSN`，从 0xAF010000 读 15 字节到 `ECU_BT_Num10DeviceTime`（008） |
| step1 | 5 ms | `CtrlH5ms` → OSEK NM、CAN A 总线关闭处理、CAN A 总线关闭 DTC（002、006）；末尾 CAN B–F 收发开关、软复位入口（009） |
| step2 | 10 ms | 硬线采集，大部分 CAN 收发，附件、能量统计、EEPROM、FCU，以及 `UDS_DTC_CurrentStatus[]` 映射（009–030） |
| step3 | 20 ms | CAN FD 到 TGW/CDCU 的报文发送，XBR（0x0C040B2B）（031） |
| step4 | 50 ms | LIN IBS 调度，TCO1、EEC2，UDS「10 01」软复位（031） |
| step5 | 100 ms | 发往 D/E/F 的指令帧打包，CMU/FC/HCU 解包（031） |
| step6 | 200 ms | XBR（0x0C040BA0） |
| step7 | 500 ms | 空函数 |
| step8 | 1 s | 0x18EAFFFF 请求；读 DID F010、F802（031） |

另有 CCP：在 1 ms 计数上每满 10、20、100、200 ms 触发一次 `F_ECOCCP_CcpDaqEvent`，通道依次为 0、1、2、3（002）。

### 2. CAN 网络划分与收发

#### 2.1 各路用途

用途按代码里收发的 ID 和变量名归纳。VDC 自己的源地址是 0x27。

| 控制器 | 内容 |
|---|---|
| CAN_A | 整车/底盘 J1939：EBS、ECAS、EPB、DCM、BDCU、CDCU、ADCU/CAMF、TGW、EHPS。TGW/CDCU/CMU 汇总报文走 CAN FD（扩展帧，带 BRS）。OSEK NM 也在这一路 |
| CAN_B | 直流充电 B 枪（GB/T 27930）。J1939 节点源地址 0xF4（031） |
| CAN_C | 直流充电 A 枪。节点同上 |
| CAN_D | 驱动：MCU1–4（源地址 0x74–0x77）、TCU（0x03）、GSM（0x05） |
| CAN_E | PDU（0x78）、DCDC1（0x6F）、DCDC2（0xD6）、水泵 DCAC（0x6E）、油泵 DCAC（0x71）、WPTC（0x79/0x60）、压缩机 BLR（0x7A/0x7B）、三通阀（0x81/82/86/87）、MCU（0x66）、FC2（0xA5） |
| CAN_F | CMU1–6（0x68–0x6D，另有 0xA6）、FC1（0x65）、HCU 氢系统（0x89）、MCU（0x7F） |

#### 2.2 CAN_A 发送（已核调用位置与周期）

**8 字节 J1939 帧**

| ID | 代码名或 PGN | 周期 | 内容要点 |
|---|---|---|---|
| 0x0CF00400 | VDC_EEC1 | 20 ms | 扭矩 % +125；转速 /0.125 |
| 0x18FF1D31 | VDC_CAMF | 20 ms | `CAMF_ACC_MTRQ_Total`/10；(x+20000)/10 |
| 0x18FEF100 | VDC_CCVS | 100 ms | 车速 /(1/256)；驻车位、制动位。离合位、PTO 状态写 0（见第三节） |
| 0x18FCC231 | VDC_HSS1 | 100 ms | 各水泵、风扇、PTC、压缩机供电使能；`VDC_CrashStatus_flag_e`；紧急车门 |
| 0x18F00010 | PGN 0xF000，源 0x10 | 100 ms | 整帧常数 |
| 0x18F00503 | PGN 0xF005，源 0x03 | 100 ms | 挡位 +125；b1–2 写死 14.58（分辨率 0.001） |
| 0x18FE4A03 | PGN 0xFE4A，源 0x03 | 100 ms | `Trans_Rdy_ForBrkRelease` |
| 0x18F06A27 | VDC_ADCU | 100 ms | 油门 /0.4、Ready、逻辑挡、CAMF 标志 |
| 0x0CF00300 | PGN 0xF003，源 0x00 | 50 ms | 油门 /0.4；b2 写死 100 |
| 0x0CFE6CEE | VDC_TCO1，源 0xEE | 50 ms | 输出轴转速 /0.125；车速 /(1/256)；b0–3 写 0xFFFF |
| 0x0CF00203 | PGN 0xF002，源 0x03 | 10 ms | 换挡进行中标志 = TCU1 或 TCU2 的 `ShiftIn_Process_Flag` |
| 0x18FF20EF | — | 10 ms | 扭矩 % 等 |
| 0x18FEDF00 | PGN 0xFEDF，源 0x00 | 250 ms（`Chart_250MS` 使能） | b0 = `Switch4_jy` + 125（编码问题见第三节） |
| 0x18FEDFEF | PGN 0xFEDF，源 0xEF | 250 ms | b0 = `Switch2_go` + 125，限 0–255 |

`Switch4_jy`、`Switch2_go` 的取值：`ZFType ≠ 0` 时为常数 7，否则为实际回收 %（029）。

**XBR 与请求帧**

- XBR 有两帧（031、029）：
  - 0x0C040B2B 每 20 ms，0x0C040BA0 每 200 ms。
  - 减速度编码 = (x + 15.687)/(1/2048)。校验和由 `MATLABFunction3_zf(..., ID, ...)` 计算。
  - 激活条件：`RunawayXBR_Decel_Stop_val = 0`，所以由 `UnitDelay_30 == 1` 决定。
  - 激活时请求 −`XBR_Deceleration_Const_val`（= 0.8），控制模式 2；未激活时两项都为 0。
- 0x18EAFFFF（step8，在 `PackAndTxData_CVW_RQ_MODE` 为真时发）：数据为 0x70 0xFE 0x00…，按 J1939 Request 格式读是请求 PGN 0xFE70。对应的回复 0x18FE700B 由函数 259 解包。

**J1939 BAM**（030、002）

- KM / ZF 二选一：`VehConfig_ZFType = 0` 时运行 KM 图 c122，`= 1` 时运行 ZF 图 c93。
- KM：
  - TP.CM 用 0x18ECFF00：控制字节 32，长度 28 字节，4 包，PGN `PGN_Number_KM = 65251`。
  - TP.DT 用 0x18EBFF00：b6–7 = `EM1_Ref_Eng_Torque_KM`。
- ZF：
  - TP.CM 用 0x18ECFFEF。PGN 65251 为 35 字节 5 包；PGN 65249 为 19 字节 3 包。
  - TP.DT 用 0x18EBFFEF，字段 `CFG_EM1_Sta_2..6`。

**CAN FD 帧（step3、step4、step2）**

| ID | DLC | 周期 | 缓冲 |
|---|---|---|---|
| 0x18FF3D27 | 48 | 100 ms | VDC_CMU_Status_c |
| 0x18FF5627 | 64 | 100 ms | VDC_TGW1（包数字段：BatType ∉ {1, 4} 时为 6，否则为 4） |
| 0x18FF7D27 | 64 | 100 ms | VDC_TGW4（缓冲名 `SendCANMessage`） |
| 0x18FF3B27 | 64 | 100 ms | VDC_CMU_Vol |
| 0x18011727 | 24 | 100 ms | VDC_TO_CDCU_CMD1（挡位：`LogicGear1 == 2` 时发 −1） |
| 0x18F60C27 | 64 | 100 ms | VDC_CMU_Status |
| 0x18F00F27 | 16 | 100 ms | VDC_VehicleStatus |
| 0x18FF1A27 | 24 | 100 ms | VDC_TOCDCU |
| 0x18FF3C27 | 64 | 100 ms | VDC_CMU_Temp |
| 0x18FF1827 | 8 | 200 ms | VDC_FeedSETToTGW（带校验和） |
| 0x18F01527 | 16 | 200 ms | VDC_ExtremeValue1 |
| 0x18F01927 | 8 | 200 ms | VDC_FaultAlarm |
| 0x18FF5727 | 64 | 1 s | VDC_TGW2 |
| 0x18FF5827 | 64 | 1 s | VDC_TGW3_i |
| 0x18F60D27 | 64 | 50 ms | 内部状态/调试缓冲（`flSig2DataOnly33U`） |
| 0x18FF5927 | 48 | 事件 | VDC_TGW3：CMU 追溯码或 `rxBDU_MessageCount` 变化时发（029） |
| 0x18F01127 | 64 | 10 ms | VDC_MCU，含急加速、急减速、急转弯标志（029） |

#### 2.3 CAN_A 接收（主要报文）

- **TGW**：
  - 0x18FF18FB 远程设置（`rx0x90_*`）：加热、限速、启动限制、远程充电。
  - 0x18FFF025 TGW 的 NM。
  - 0x18FEF3FB 经纬度，×1e‑7 −210。
  - 0x18FBF6FB GNSS 精度；0x18F02DFB 加速度；0x18F02AFB 角速度。
  - 0x18FEE6EE 时间日期；0x18FEC1EE 高分辨率总里程。
  - 0x18F627FF VIN，CAN FD 48 字节。
- **CDCU**：
  - 0x18FF1241 开关帧：驾驶模式、回收拨杆、充电模式、`ChargCom` 等。
  - 0x18FF6017。
- **BDCU**：0x18FF1921（远程高压请求、PTC/压缩机请求、电源状态）；0x18FF3021（环境温度、双闪、PTC 状态、空调高压）。
- **EBS**：0x18F0010B EBS1；0x18FEBF0B 轮速；0x18FEAD0B 各轮制动压力；0xCFEFF0B EM1；0xC00000B TSC1（源 0x0B）；0x8FE6E0B 四轮轮速；0x18F0090B VDC2（转角、横摆、横向和纵向加速度）。
- **ECAS**：0x18FEEA2F 轴荷；0x18FE582F 气囊压力；0x18FE700B 车重。
- **其他**：
  - EPB 0x18FE1250；车门 DCM 0x18FDA54F。
  - ADCU 0x18FF3531（同一 ID 被函数 260、268 各解一遍）、0xCFF542A、0xC00002A。
  - SJB 0x181C7454（CAN FD 64 字节）、0x18FF3354、0x18FF2359。
  - EHPS DM1 0x18FECA13；ECAS DM1 0x18FECA2F。
  - 0xCF01350 俯仰、横滚；0x18FEAE41 气压。

收发规则（003）：

- 所有接收函数先查 `F_ASW_GetCANRxDisFlg`，再按 Intel 字节序解包，物理值 = raw × factor + offset。
- 解包时不校验 checksum 和 rolling counter，只把它们另存。
- 报文有效性由通用图判断：rolling counter 连续 50、100 或 300 拍不变就判为失效，即 0.5 s、1 s、3 s（006）。

#### 2.4 D/E/F 路发送（已核调用位置）

| ID | 路 | 周期 | 内容 |
|---|---|---|---|
| 0x18017427/7527/7627/7727 | D | 10 ms | MCU1–4 指令，见下 |
| 0x18010327 | D | 10 ms | 给 TCU：油门、制动 %、驾驶模式、T1/T2 换挡请求与目标挡，[48|16] = 65535 |
| 0x18020327/30327/40327 | D | 100 ms | 转发 ESC 数据：横向/纵向加速度、横摆、车速。轮速只发高字节，低字节写 0 |
| 0x18FEF100 | D/E/F 各一份 | 100 ms | CCVS：离合 = 3，字节 6 = 0xFF |
| 0x18017827 | E | 100 ms | 给 PDU：DCDC1/2 使能、各继电器、绝缘禁止、油泵使能和转速 |
| 0x18017927 | E | 100 ms | [16|8] 写死 28.0（/0.2）；`Therm_DCDC2_Vol`；转发 CMU1–6 负极继电器状态 |
| 0x18F00C27/0D27 | E | 100 ms | 压缩机 BLR1/2：转速 /50、使能、HV 状态、功率限值 |
| 0x18F00A27/0B27 | E | 100 ms | WPTC1/2：使能、功率 /0.1、出水温度设定 −40 |
| 0x18FF7E27 | E | 100 ms | 三通阀 L/R/F/B 使能和开度。CRC8 的初值字节为 57（029） |
| 0x18FF0127 / 0x18FF0427 | F / E | 100 ms | FC1 / FC2 指令 |
| 0x18F30027 | F | 100 ms | FCU 阀门开 |
| 0x18FF0227 / 0x18FF1C27 | F / E | 100 ms | CMU1 SOC /0.1，其余字节写 0 |
| 0x10016827 | F | 10 ms | 电池继电器：`Bat_NegRly_1..6`、`QCM_BatxRelayCutReq`、`DCChgAPlusRlyCtrl` |

MCU1–4 指令帧（004、029）：

- 滚动计数 0..14；checksum 由 `MATLABFunction_Checksum` 算出（CRC8，多项式 0x1D）。
- 扭矩 = (T + 3000) × 10。
- 转速 = (n + 16000) × 2，限 −8000..10000。MCU2 和 MCU3 的转速指令写死为 0 rpm（raw 32000）。
- B7 = 转速控制使能 + 碰撞指令 + 调速模式 + 载荷状态 + 224，所以 bit5–7 恒为 1。

#### 2.5 网关转发

step0 原样转发，发送前检查目标路的 TxDis 标志（008）。

- CAN_A → D、E、F：0x18FEE6EE、0x18FEC1EE。每个 ID 各有 3 个接收槽，一个槽对应一路转发目标。
- CAN_F → CAN_A：
  - CMU1–6 的 0x1808276n、0x1807276n。
  - HCU 的 0x18F30189/289/389/489/689。
  - FC1 的 0x18102465、0x18102965。
- CAN_E → CAN_A：FC2 的 0x181024A5、0x181029A5。

诊断转发在 `EcoCANRxTrigger*` 里做（002）：

- 请求方向：源地址 0xF1 的 0x18DA<目标>F1 从 CAN_A 转出。
  - 转 CAN_F：目标 0x69–0x6D、0xA6、0x89、0x65、0x7F、0x68。
  - 转 CAN_E：目标 0x78、0x6E、0xA5、0x66、0x6F、0x70。
  - 转 CAN_D：目标 0x05、0x74–0x77、0x03。
  - 功能寻址 0x18DBFFF1 同时转到 D、E、F。
- 响应方向：0x18DAF1<源> 转回 CAN_A。
- 转发时复制原 ID、原长度、原 ext/remote 属性，数据只复制 8 字节。

#### 2.6 OSEK NM 与唤醒、休眠（006、023，已核参数）

**参数**

- `NMAddr = 0x18FFF000 + 39 = 0x18FFF027`，`NodeAddr = 0x27`。
- `TTYP = 100`、`TMAX = 260`、`TError = 1000`、`TWBS = 5000`，单位按 1 ms 计。

**接收**

- 只收 CAN_A 上满足 `(ID & 0xFFFFFF00) == 0x18FFF000` 的 8 字节扩展帧，写入环形缓冲后交给 `fOsekNM`。
- 「网络有 NM」滤波由 `NM_CntDelay_ClearFcn_Val_open = 5` 选档，即「其他 → 300 拍」= 1.5 s。
- 唤醒脉冲：awake1 每次上升最多给一次 20 拍（100 ms）脉冲。

**唤醒源（或）**

- NM 唤醒脉冲。
- KEYON：ADC > 8 V，下降沿去抖 100 ms。
- WAKE1 充电唤醒、WAKE2 电池热失控、WAKE3 充电唤醒 2，各去抖 100 ms。
- 远程下电下降沿展宽：`rmt_down_down_Val = 0`，即 5 拍。

**模式图 c356**

| 当前 | 条件 | 去向 |
|---|---|---|
| init | 有唤醒源 | awake |
| init | 无唤醒源满 3800 拍（19 s） | sleep |
| awake | 四项睡眠许可都为真，且再过 `Tiwait_NM_down × 200` 拍（`Tiwait_NM_down = 3.0`，即 3 s） | sleep |
| sleep | 有唤醒源 | awake |

- 睡眠许可依赖 SysStCl 状态（117/118/0/121、153）。
- 硬线输入有约 4.3 s 的关延时。

**CAN A 应用报文开关**：NM 进入 3 或 4 后，先等 `TiWait_open_CANA = 0.08 s`，再等 `NMCtrl_tOffSetAppCAN_A = 0`，然后在非 bus-off 时调用 `F_ASW_EnableCAN(CAN_A)`。CAN B–F 的开关在 step1 末尾按 `!DataStoreRead1_d2` 处理（009）。

#### 2.7 总线关闭恢复与 DTC

| 路 | 判定 | 快恢复 | 慢恢复 | 次数 |
|---|---|---|---|---|
| CAN_A（c325，5 ms 拍） | `CANA_Error_State == 7`；随即 `NM_SetState(LIMPHOME)` | 等 10 拍（50 ms）恢复一次 | 每 38 拍（190 ms）一次 | 快恢复满 5 次转慢恢复；Tx/Rx 计数一变即回 init，计数清 0 |
| CAN_B–F（`Chart_b4`，c132，step2） | 错误状态 == 7 | 5 拍 + 1 拍 | 19 拍 + 1 拍 | 快恢复满 5 次转慢恢复，慢恢复不限次数 |

DTC：

- 各路计数 `≥ CANx_Busoff_cnt_val`（A–F 都是 7）时置位并锁存（002、013）。
- 清零条件：KEYON、充电唤醒、热失控唤醒、充电唤醒 2 都为假（CAN A 还要求 `SysStCl_mode ≠ 9`），或计数 == 0。
- CAN A 的结果写入 `UDS_DTC_CurrentStatus[114]`（变量名 `CANFD7_Busoff`）。其他路写入下标 110–113、115。
- 初始化时打开 `RECOVER_BUSOFF_BSW_EN_AUTO` 宏，关掉 C/B/F/E/D 五路底层的自动恢复（031）。

#### 2.8 LIN（031、002）

**LIN_A：IBS 蓄电池传感器，step4**

- 17 槽循环，每槽 50 ms，一轮 850 ms，全部用增强校验。
- 槽 1：主机发 ID 0x11，6 字节 IBS 参数。所有 `*_open = 1`，所以用代码里的默认值：额定容量 60 Ah、UMin 11.9 V、UMax 12.9 V、TempUpred 255、Technology 0、Change 0。
- 偶数槽发帧头 0x21–0x28，下一槽收应答：
  - 0x21：电流（分段换算，±1230 A 量程）、电压 ×0.001。
  - 0x22：SOC ×0.1、温度。
  - 0x23：起动电压与电流。
  - 0x24：SOH、硫化。
  - 0x25：内阻。
  - 0x26：Ah 与静态电流。
  - 0x27：寿命计数。
  - 0x28：额定参数回读。
- 超时时 `LINBattrxSOC_LVch_OB = 255`。

**LIN_B → LIN_A 回环**：3 槽循环，在 LIN_B 收 ID 1，把每个字节 +1 后从 LIN_A 以 ID 0 发出。变量名 `TestLINARx0x01_*`。

#### 2.9 被解了两次、换算不同的报文（已核选择条件）

| ID | 函数 | 两套换算 | 下游怎么选 |
|---|---|---|---|
| 0x18042703 TCU2 `targetSpeed` | 245 / 246 | ×0.25 −1000 / ×0.5 −16000 | 025.c:16 按 `CAMF_Acc_flag` 选 |
| 0x18012703 TCU1 | 242 / 243 | 两套变量 | 同上 |

`CAMF_Acc_flag` 在 011.c:1263 被赋值为「TCU DBC 版本」：`VhCfg_TCUdbc_eunm_wrt ≠ 0 || C_PC4In_TCUDBCVer_Cal ≠ 0`。它的标定初值 `VehConfig_TCUdbc_eunm_cal = 1`，实际用 F010 byte6。

| ID | 函数 | 两套换算 | 下游怎么选 |
|---|---|---|---|
| 0x1812F456 CCS 电流 | 218/228（−3000 A）、219/229（−400 A） | 电流偏移不同 | 按国标版本选 |

国标版本的选法：`Compare_ge2g = (Delay_DSTATE_i0 == 2)`（010.c:3423），`Delay_DSTATE_i0 = stGBQCVerA`（030.c:4311）。即 GB/T 2023 用 −3000 A 那套，其他版本用 −400 A。B 路用 `stGBQCVerB` 同样选。

0x1808F456（CML）也有两份，换算相同。

### 3. UDS 与 CCP

#### 3.1 应用层能看到的服务

UDS 栈本身在底层软件里，模型只装了回调。

| 服务 | 代码里做的事 |
|---|---|
| 0x10 | `UDS_Session_Neg_RespCallback_Install`：前提不满足时回 NRC 0x22 |
| 0x11 | 先回调 `UDS_ECU_Reset_Bef_Resp_Callback`，前提不满足时回 NRC 0x22。复位回调 `UDS_ECU_Reset_Callback` 见 3.4 |
| 0x14 | Stateflow c68 只给 `x_h` 计数；前提不满足时回 NRC 0x22。实际清 DTC 的动作代码里看不到 |
| 0x28 | 默认会话：清两个禁止标志。非默认会话且前提满足：ctrlType 0 清、3 置位、其他保持；commType bit0 管应用报文，bit1 管 NM。前提不满足：回 NRC 0x22 |
| 0x2F | DID 0x8100–0x8105、0xFD01、0xFD02，见 3.3 |
| 0x31 | 见 3.2 |
| 0x85 | 前提不满足时回 NRC 0x22 |
| 0x22 / 0x2E / 0x27 / 0x3E | 模型里没有对应回调。F184 等 DID 在代码里查不到 |

DID 读取（031，已核）：

- step8 用 `F_Abstr_Diagnostic_ReadEEPromDataByDID` 读两个 DID：
  - 0xF010，20 字节。
  - 0xF802，17 字节，即 VIN，写入 `VDC_UDS_VIN_1..17`，用于充电 BRM 报文。
- F010 各字节对应的配置（009/011 已核）：

| 字节 | 配置 |
|---|---|
| 0 | BatType |
| 1 | MotType |
| 2 | EPType |
| 3 | FcuType |
| 4 | LCC2Type |
| 5 | RCC2Type |
| 6 | TCUdbc |
| 7 | CMUFltCodeVer |
| 8 | AreaType |
| 9 | DoublechgType |
| 10 | HWType |
| 11 | TireRadius |
| 12 | ZFType |
| 13 | LtSnsr |
| 14 | CANThreewv |
| 15–19 | 未使用 |

- `VehConfig_eunm_cal_Open = 1`、`Eol2_Config_word_write_val = 1`，所以配置用 F010 写入的值，不用标定初值。
- 标定初值仅作参考：BatType 3、MotType 3、FcuType 0、ZFType 0、AreaType 0、TireRadius 2、TCUdbc 1。

**前提条件 `UDS_22_F_feed_Ob`**（013.c:3586，已核）：

- 车速 `> Uds_SpeedMax_val = 3.0 km/h`，或 KL30 `< 18.0 V`，或 KL30 `> 32.0 V`，任一成立就判为「条件不满足」。
- 0x10、0x11、0x14、0x85、0x31 的多数 RID、F002 直接用它。
- 0x28 用它的缓存值 `UDS_22_F_feed1`。
- 0x2F 用另一个判据 `LogicalOperator1_k4q`，含义未从代码看出。

#### 3.2 0x31 例程（002、004、023）

**通用模板**：适用于 C100–C106、C110、C1AA、C1AB。

1. option 长度 ≥ 1：回 NRC 0x13。
2. RID 或 type 不符：回 NRC 0x31。
3. 条件标志为真：回 NRC 0x22。
4. 以上都通过：回肯定响应，带 1 字节结果。

**各 RID**

| RID | 内容 |
|---|---|
| C100–C106、C110 | type 2、3 回 `ConstB.*` 常量；`Cxxx_flg` 交给别处使用 |
| C1AA / C1AB | 「闭合 / 断开继电器时的绝缘」例程。DC 充电 A/B 继电器状态、`rxPDU_InsulationStatus` 加 0.5 s / 2 s 确认后，结果为 0/1/2。条件标志 = 确认标志 ‖ `UDS_22_F_feed_Ob` |
| F100（OTA） | type 3、type 2 各有一个 2500 拍的确认图；结果取决于 `SysStCl_mode == 17`、`SysStCl_state == 191` |
| C1FF（OTA 高压上/下电） | option 0 回 `[0, x]`（上电），option 1 回 `[1, x]`（下电）；请求要持续 8 s 才确认（c577/c576） |
| F002 | 回 `UDS_22_F_feed_Ob ? 1 : 0` |
| F1A0、FF00、FF01 | rid 符合且 type == 1 时回无数据肯定响应，否则 NRC 0x31 |

`Recover_Default_Session_Callback` 把 12 个 `*_flg` 全部置为 2。

#### 3.3 0x2F IO 控制（004、002，0x8101 已核 004.c:5667–5750）

| DID | 控制对象 | 生效值 |
|---|---|---|
| 0x8100 | 电机水泵 | `UDS_2F_EmPmp_val = 50` |
| 0x8101 | 电机风扇 | `UDS_2F_EmFan_val = 50` |
| 0x8102 / 0x8103 | 电池水泵 1 / 2 | `UDS_2F_Batt_Pump1/2_val = 50` |
| 0x8104 / 0x8105 | 电池风扇 1 / 2 | `UDS_2F_Batt_Fan1/2_val = 50` |

处理顺序：

1. `check_res = ((did == 0x81xx) == (ctrlparam == 3))`；为真时输出 = `ctrl_state` bit0。
2. 无条件调用 `F_Abstr_Diagnostic_IOControlPostiveResponse`。
3. 再判 NRC：0x31（长度 < 2 且 `!check_res`）、0x13（长度 ≥ 2）、0x22（`LogicalOperator1_k4q`）。
4. 都没触发时，通过 `Subsystem_d2` 写入生效值。0x8100 不走 `Subsystem_d2`。

0xFD01 / 0xFD02：先回上一周期的输出，再按同样的相等判断设开关，并直接调用 `F_Abstr_HLSO_SwitchSet(LSO01/LSO02, …)`。

#### 3.4 0x11 复位与「10 01」软复位（已核）

**0x11**（005.c:586–614）：

- 计算 `Sum = timedelay_val + F_Abstr_GetSysTime()`，`timedelay_val = 200000`。
- 然后 `while` 忙等，直到当前时间超过 Sum。
- 等完后，若前提满足且 type 为 1 或 3，调用 `F_Abstr_SoftReset()`；若前提不满足，回 NRC 0x22。
- `GetSysTime` 的时间单位代码里没写。

**step4 软复位**（031.c:991–1006）：

- 槽 `SvcCANDrtSlt0x791_0_2_19U` 收到字节 `[0] = 2`、`[1] = 0x10`、`[2] = 1` 时置位标志。
- 下一次 step4（50 ms 后）检测到上升沿，调用 `F_Abstr_SoftReset()`。

**step1 末尾**：`TmpRTBAtGeneralPowerControlOutp` 为真时也调用 `F_Abstr_SoftReset()`（009）。

#### 3.5 UDS 数据缓冲（002、030）

大端序：

| 缓冲 | 内容 |
|---|---|
| `BattVolt` | KL30 / 0.1 |
| `VehSpeed` | `AssyMgt_VehSpd_Ob` / 0.05625 |
| `Odometer` | `Divide_gg` = HR 总里程 × 5 / 1000（km，030） |
| `Time[8]` | TGW 时间日期 |

- 校验位缓冲 `Checksum_TCU_MCU`、`Checksum_PDU`、`Checksum_Other` 写死为 0。
- DTC 当前状态数组 `UDS_DTC_CurrentStatus[0..273]` 按固定下标映射（030 第 14 节）：
  - 下标 16–23 本段未见赋值；114 由 002 的 CAN A 总线关闭赋值。
  - 下标 230–257 多处重复使用同一来源，239–241 和 253–255 是常量。
- 钥匙下降沿（`PwrMCU_flgKeyOn` 由 1 变 0）时调用 `F_Abstr_Diagnostic_WriteBackDTCToEEProm()`（023）。

### 4. 附件

#### 4.1 DCDC

- 发给 PDU 的 0x18017827 带 `SOutVC_DCDC1Enable`、`SOutVC_DCDC2Enable`。使能逻辑属上下电部分，本文没有展开。
- 0x18017927：
  - 字节 2 写死 28.0 V（raw 140）。按变量位置看可能是 DCDC1 电压设定，代码里没有命名。
  - 字节 3 为 `Therm_DCDC2_Vol`/0.2。
- DCDC1/2 状态解包（003）：电流 ×0.1、电压 ×0.2、温度、故障位。
- 送 CDCU 的低压告警 `Out_ox`（029.c:2426，已核）：`SInVC_KEYON_vol_obser < 18 V` 且 IBS 电压 `< 18 V`，持续约 5 s。
- `LogicalOperator2_k2j` = 车速 ≥ 5 且 `rxPDU_DCDC1Wake_Sts == 3`。

#### 4.2 空压机与干燥器（c5、c6，005、009，阈值已核 009.c:2146–2217）

**气压来源**

- 两路气压由 ADC 查 23 点表，结果 ×10。
- 一路传感器故障时用另一路代替。
- `Max_l5s` = 两路中较大者。
- `AreaType == 1` 时传感器值加 `AirPress_Cal = 25`。当前 AreaType 为 0，不加。

**启停阈值**（`*_open = 1`，所以用硬编码值）

| 模式 | 启动 | 停止 | 强制停 |
|---|---|---|---|
| 常规 | 任一路 < 95 | 两路都 > 130 | `Max_l5s > 135` |
| 经济 | 任一路 < 85 | 两路都 > 105 | `Max_l5s > 110` |

- 只有 `AreaType == 1` 时才改用标定量：`StartPress_Cal = 110`、`StartPress_Cal_2 = 110`、`EndPress_Cal_2 = 130`。
- 常规模式开泵还要求 SysStCl 状态为 27 或 33，或模式为 3。
- 泵转速请求只有 0 和 1500 两种值。

**经济模式切换（c5）**

| 当前 | 条件 | 去向 |
|---|---|---|
| Normal | 60 s 压降 < 5 | Trans1 |
| Trans1 | 再满 300 s，压降仍 < 5，且车速 > 60 | Economic |
| Trans1 | 压降 ≥ 5 | Normal |
| Economic | 车速 ≤ 60，或压降 ≥ 8，或 R 挡 | Normal |
| Economic | 踩制动 | ModeA |
| ModeA → ModeB → Normal | 松开制动后再踩一次 | — |
| Trans_Mode2 | 满 60 s | Economic |

**排气-再生序列**：DryExh 1 s → DryExh + DryReg 45 s → DryExh 2 s → 全关。在 AirPressWorkTimeLong 状态下中间一步改为 20 s。

**故障策略**

- 两路传感器都故障（FRAirFaultSts）：不看气压，按车速、制动、制动踏板开度分档定时开泵。
- 气压故障（AirPressWorkTimeLong）：约「开 30 s / 停 40 s」循环。

#### 4.3 油泵（c661，029）

- 条件 = `SysStCl_Ready == 1` 且 `mode == 3`。成立时开泵，转速 1500、使能 1。
- 条件失去后，若 state ∉ {110, 111}，先延时 50 拍（500 ms），再回 Init。
- `UnitDelay4_103` 为真时强制转速 1500、使能 1。
- 结果放进 VDC_TO_PDU：B4 bit3 为使能，B6–B7 为转速。

#### 4.4 PTC、三通阀、水泵、风扇、HVIL 输出（030）

**PWM 通道**

| 通道 | 输出 |
|---|---|
| HSO02 | 电机风扇 |
| HSO01 | 电机水泵 |
| LSO01 | 电池水泵 2，占空比 = 100 − x |
| LSO02 | 电池水泵 1，占空比 = 100 − x |
| HSO05 | 电池风扇 1 |
| HSO06 | 电池风扇 2；FcuType > 0 时改为 HCU 辅助泵 |
| LSO04 | 三通阀 |
| OPWM_LSO03 | HVIL，频率 `C_HVILOutFreq_Val`；`C_HVILOutFreq_Swt = 0`，所以频率为 0 |

- 会话为默认会话（`UDS_Current_Session == 1`）时，各 PWM 通道才走「`*_val_open` / 标定值」覆盖分支。

**开关通道**

| 通道 | 输出 |
|---|---|
| LSO11 | 电池冷却风扇继电器 |
| HSO08 | 干燥器排气阀 |
| HSO07 | 再生阀 |
| HSO10 / HSO09 / HSO03 | `Wake19` / `Wake47` / `Wake46` |

- PTC、WPTC 继电器位在 VDC_TO_PDU 的 B4。PTC 继电器的判定逻辑本文没有追。

#### 4.5 冷却液位（009）

- DI13 `SInVC_MCU_Wat_Low`、DI14 `SInVC_Bat_Wat_Low`，各去抖 10 ms。
- 电池液位：`Chart(!Bat_Wat_Low)`。车速 > 0.5 时用开 60 s / 关 10 s，否则用开 20 s / 关 10 s。
- 结果写入 CDCU 报文 CMD1 的 `DriveLiqudLvLOW`、`BMSLiqudLvLOW`，以及 DTC 下标 49、50。

#### 4.6 ePTO

代码里搜不到 ePTO、PTO 相关符号。

### 5. 低压蓄电池（KL30）SOC 与定时唤醒（023、030，标定已核）

**SOC 来源**

- 优先用 LIN IBS 的 SOC。
- 以下情况改用备用 SOC `KEY30_SOC_cov_Ob`：KL30 电压低、IBS 超时、或 AreaType == 3。
- 备用 SOC 的算法：
  - KL30 电压查 12 点表 `SysStCtl_KEY30_ocv_bp/cur`：电压 19.0–25.2 V 对应 0–94 %。
  - 滞回：≤ 60 置位，≥ 90 清除。
  - 再经 `Chart_jn` 延时（开 59.99 s / 关 90 ms）。
  - 结果只有两个值：置位时 59，否则 94。

**判据**

- KL30 低：`SInVC_K30_vol_limit_Val = 23.6 V`，持续 60 s。
- IBS SOH 低：`LINBattSOH_limit_Val = 50`。
- IBS 充放电电流：`LINBattCurrent_Ch_limit_Val = 1.0 A`、`LINBattCurrent_Dis_limit_Val = −1.5 A`，各持续 600 s。

**补电请求（023 第 9.5 节）**，以下全部满足并持续 1 s：

- `KEY30_SOC_F_Ob < Bat1_SOC_Lv_chr_open (= 60)`。注意 `KEY30_SOC_F_Ob` 只有 40 和 100 两个值。
- 各包最小单体电压 > `CellVol_LV_chr = 2.5 V`。
- 动力电池 SOC > `CMU_SOC_limit_CHrlv = 5`。
- 无 KEYON、无充电唤醒，PowerStatus == 0。

**定时唤醒**

| 图 | 等待 | 标定 |
|---|---|---|
| c646 / c678 下电后等待 | SOC > 60 时 `Ti_poweroff_up_Wait = 3600 s`，否则 3 s | — |
| c645 / c677 不休眠周期 | `Ti_nosleepCycle_Wait = 7200 s` | `_open = 0`，所以不用 `_Val = 120` |
| c644 / c660 下次唤醒间隔 | `Ti_KEY30_SOC` = 查表(`KEY30_SOC_init`) × 60 × 60 | `KEY30_SOC_init_val_open1/2 = 0`，所以两个系数都取 60 |

查表数值不在 calibrations.tsv 里。

**两套并行实现**

- 023 一套：`KEY30_SOC_*`，12 点表，KL30 偏置 `SInVC_K30_vol_obser_Val = 0.0`。
- 030 一套：`*_vlg`，9 点表，偏置 `SInVC_K30_vol_obser_Val_Vlg = 0.6 V`。

**钥匙去抖与下电存储（023）**

- 钥匙去抖：上升立即生效，下降延时。`BtwncurType = 0`，所以用 `PwrMCU_tDbncKeyOff_val_1/_4 = 20.2 / 3.52 s`（输出 `PwrMCU_flgKeyOn`）和 `_val_3/_5 = 20.0 / 3.5 s`（输出 `debounce_l`）。
- `PwrMCU_flgKeyOn` 由 1 变 0 时写 DTC。
- 下电：`PwrMCU_tShutDownDelay_val = 0.5 s` 后得到 `PwrMCU_flgKeyOff`。
  - 其上升沿，且 `PwrMCU_flgEnRestoreStoreNVM_val = 1` 时，调用 `F_Abstr_MemRam2Nvm()`。
  - 再过两拍调用 `F_Absrt_Power_SysPowerOff(500)`。
- 上电初始化时调用 `F_Abstr_MemNvm2Ram()`（031）。
- 复位软件使能 `PwrMCU_flgResetSWEn_val = 0`，所以 `LogicAND1` 恒为假。

### 6. EEPROM 使用（028、029、030，地址已核标定）

| 地址 | 内容 | 写入时机 |
|---|---|---|
| 0、1 | 限速状态、限速值 40/60（`EEPROM_SpdLimit_flag = 1`，用状态机的值） | `DataTypeConversion_czu` 上升沿 |
| 2 | `TGW_RemStartLimitStatus` | KEYON_cov 下降沿 |
| 3 | `EEprom1_sigal_8`（`LogicalOperator19_c`） | (ku == 6 ‖ ku == 2) 下降沿 |
| 4 | `EEprom1_sigal_9`（`DataTypeConversion17_hb`，充满相关） | 充电唤醒 `Switch24_e` 下降沿 |
| 5 | `EEprom1_sigal_10` | KEYON_cov 下降沿 |
| 10/11、12/13 | 中桥、后桥累计能量（低、高字节） | HSS1_Ready（fkd）下降沿 |
| 14 | 轮胎磨损标志 | 同上 |
| 15/16/21 | 累计放电 kWh（3 字节，地址 21 为 255 时按 0 计） | KEYON 断开 |
| 17/18/23 | 累计直流充电 kWh | ChgSts == 3 的上升沿 |
| 24/25/26 | 累计回收 kWh | KEYON 断开 |
| 27 | CMU1–6 满充继电器标志（bit0–5） | KEYON_cov 下降沿、状态 26 结束、`Switch24_e` 下降沿 |

- `EEPROM19/20/22` 有地址标定，但本次没看到使用。
- `EEPROM7`（地址 6）的写入内容没看出。

### 7. 统计量

**能量（009、030）**

- 单包功率 = I × U，要求 I 在 0–1500 内、U ≤ 1000。按 4 包或 6 包求和；FcuType ≠ 0 时用 BDU 的电流和电压。
- 本次行程放电 kWh = (`DisChgkws_1` + 750) / 3600。750 kW·s 是硬编码偏置。
- 电机侧 `MCU_kwh_feedback` = Σ T·n/9550。MotType == 3 时按 3 台（MCU1、2、4）算。
- 每公里能耗、每分钟能耗：`ComputeMileageRange` 两个实例。每分钟实例的计数到 3000（2 拍加 1）时触发。
- 百公里电耗：状态名为 Update_1km，实际阈值是 5000 m；另有 60 s 更新一次的版本。
- 续驶与 SOC/SOH 仲裁属能量管理，见 009 第 18–21 节，这里不展开。

**里程（030）**

- 车轮半径：`TireRadius = 2` 时为 0.495 m（档 0/1/2/其他 = 0.52/0.498/0.495/0.51）。`Wheel_RadiusCtrl_Cal = 0`，所以不用 `Wheel_radius_val`。
- 车速 = TCU2 输出轴转速 × r × 0.377。
- 009 的 SysAssyMgt 另用 TCU1 输出轴 × 0.51 × 0.377，系数硬编码。
- `Subtotal_mileage` 在转速 > 2 rpm 时累计。

**轮胎磨损（030）**

- 中桥 = MCU1 + MCU2，后桥 = MCU3 + MCU4（MotType == 3 时只有 MCU4）。
- 各桥能量 / `EE_Mot3_Tire_multiple_Cal (= 50)`，再加上 EEPROM 里的累计值。
- 差值（uint16）> `Tire_wear_ON_Max_Engy = 20` 时锁存为真，等于时保持，小于时清除。
- `EE_Mot3_Tire_wear_ON_Cal = 1`，所以结果输出；`EE_Mot3_Tire_Test_Cal = 0`。

**上电清零（032）**

- 以下累加器在 `initialize()` 里清 0，不从 EEPROM 恢复：电池放电、充电 kWh，`Subtotal_mileage`，`Delay2/3/1_*`。
- 电机桥累计能量和第 6 节的累计 kWh 从 EEPROM 读回再累加。

### 8. 纵向加速度、质量估算（028、030）

**纵向加速度**

- `Vf_VehLgtAcc_Cal_2`：两组 5 点去极值的车速和相减，× (1/3) × 100 / 40 / 3.6，再与上一拍取平均。
- `Vf_VehLgtAcc_Cal`：(v − 95 拍前的 v) / 3.6，经 `MovingAverage` 后 / 9.8。
- `Sub_Accele_Sta_260310A`：5 拍差分 / 0.05 s，再做 5 点去极值平均 → `VehLongAccel`。

**整车加速度 `Veh_accel`**

- `Accel_dt_Filter_flag = 1`，所以 a = (v − 80 拍前的 v) / (dt × 20)。
- 前级先过 LPF(0.01)；`Veh_Accel_Filter_flag = 0` 时取这一级结果。最后再过系数 0.5 的 LPF。

**质量 `Veh_Mass`**

```
Veh_Mass = (|扭矩% × 360| / MultiportSwitch16_p − Fs_mode(deltafalllimit_j)) / (|Veh_accel| + 0.49)
```

- `MultiportSwitch16_p` 在本段之后才被赋值，来源见第三节。

**重载识别 c763**

- 俯仰角经滤波 ≥ `Heavy_load_Const_val = 3.8`，持续 `Heavy_load_Consttime_Val = 5 s`。
- 只在 Eco 模式下输出 `Heavy_PoDu_enable_val`，用于选 MCU4 越线转速。

### 9. 海拔（c767/c768，028，输入已核 025.c:28–29）

- 输入：`Product_ej = rxTGW_Longitude`，`Product_lx0 = rxTGW_Latitude`。
- 每行驶 6000 m 触发一次，查 18 个硬编码经纬度小矩形，给 `SOutVC_altitude_Current_val` 赋值。
  - 经度范围 90–107，纬度范围 37–44.3。
  - 取值 759–2209（单位代码里没写）。
  - 不落在任何矩形时为 0。
- 上坡、下坡判断都用「本次值 − 上次值 > 0」。

### 10. 急驾驶识别（c764–c766，028）

| 类型 | 条件 | 输出 |
|---|---|---|
| 急加速 | 油门 ≥ `Sharp_acceleration_Pedal = 80`，或加速度 > `Sharp_acceleration_Accel = 1.0` | `Sharp_acceleration_flg` |
| 急减速 | 不踩油门且制动 ≥ `Sharp_deceleration_PdlPos = 26`，或减速度 > `Sharp_deceleration_Accel = 1.5` | `Sharp_deceleration_flg` |
| 急转弯 | 1000 × 曲率 ≥ `Sharp_turn_Ena_Min = 5`，车速 > 5 | `Sharp_turn_flg` |

- 各条件持续 ≥ 5 拍才成立。
- 三个标志放在 VDC_MCU 帧（0x18F01127）的 b58–b59。

### 11. 碰撞、翻滚（c739，027，已核 027.c:4831–4929）

**判据**

- 纵向加速度 > 34.3（约 3.5 g）或横向加速度 > 19.6（约 2 g），结果保持至少 10 拍。
- 俯仰角或横滚角 > 35°，持续 3000 ms。

**屏蔽**：标定 `LongitudinalAcc/LateralAcc/EPB_PitchAngle/EPB_RollAngle_Switch_flag` 都为 1，对应的 `*_Const_val` 都为 0。四项判断都被常数 0 替代，所以碰撞检测实际不触发。

**输出**：`Veh_CrashStatus_flag`。纵向判断的结果借用变量名 `Veh_Bat_RunawayWarin_c` 存放。

### 12. 限速标志与 EEPROM（c812，028）

- `Empty_Accel_Gear2_flg == 1` 进入 TGW_En。
- 在 TGW_En 内，`SInVC_limit_flag2` 为 40 或 60 时转到对应的限速状态。
- 结果写入 EEPROM 地址 0 和 1。
- TGW 远程启动限制写入地址 2（023 第 9.7 节、030）。

### 13. 燃料电池 FCU1/FCU2 与氢系统（006、028、029）

**报文**

- FC1 在 CAN_F（0x181024/25/29/3065），FC2 在 CAN_E（…A5）。
- HCU 在 CAN_F（0x18F30189–0x18F30789）：高压、中压、SOC、错误等级、阀门、10 个储罐温度、6 个氢浓度、单次和累计氢耗、版本。

**上电链 Fcu1up（c120）/ Fcu2up（c136）**

- 顺序：FcuStdChk → HvOnChk → ForbidChk → Hv_VolChk → Bat_EnableChk → SysPrePaChk → HcuFaultChk → Hms_StateChk → RunStateChk → BatSocChk。
- 每步超时进入对应的 *Failr 状态并停留。超时标定：`tiWaitFcuToPDown = 2`、`tiWaitSysPrePaToPDown = 10`、`tiWaitVavOpenToPDown = 3`、`tiWaitRunStateToPDown = 10`（单位 s）。
- 失败锁存：c134…c126、c121、c471–c479，`Wake46` 为假时清除。

**下电**

- 负载归零：FC 输出电流 ≤ `FC_Outputcurrent_limit = 5` 且 runningstatus == 4，或超时 `tiWaitToFCU1LoadZeroPDown = 300 s`。
- 关阀：HCU_Status == 1，或超时 `tiWaitHcuVavCloseToPDown = 300 s`。
- 紧急停机：`tiWaitEmergstopToPDown = 10 s`。

**允许条件**

- 电池：最高单体 ≤ 4.1 V（≥ 4.15 V 取消），最低单体 > 2.5 V，CMU1 温度 6–52 °C 带滞回，`rxCMU1_FaultLevel == 0`。
- SOC：≤ `SInVC_BATSoc_low = 85` 置真，≥ `SInVC_BATSoc_high = 90` 置假。
- PDU 电压：≤ 800 V 允许，≥ 845 V 禁止。

**功率请求**（029）

- 优先级：HCU SOC ≤ `Hcu_Soc_Low_Val = 20` → `Fcu_HcuSoc_power_LimUP = 20`；否则 CMU1 SOC ≥ `SInVC_BATSoc_high_Val = 20` → `Fcu_BATSoc_power_LimUP = 20`。
- `SysFcu12Cl_powreq_path_S = 1`，所以直接输出这两个标定值。

**手动开关**：`FCU_Hand_Switch_open = 0`。Init → Fcu1up 的转移要求手动开关 == 1。

### 14. 隐藏手势与计数器

| 图 | 触发 | 窗口 | 结果 |
|---|---|---|---|
| c23（009） | KEYON 下请求在 3 与 0 之间往复 15 次 | 1500 拍（15 s） | `FltDeleteEna_ax`；与 `C_GearToNEna_Manual = 1` 组合后允许不受车速限制回 N（`Cal_HighSpdGearToNEna = 0`） |
| c163（023） | `ds == 164` 时挡位 0→3 切换 10 次 | 6000 次执行 | `FltDeleteEna_a` |
| c736（028，已核 028.c:760–811） | Ready（h5t == 1）+ 双闪 + CDCU 拨杆「+」（== 1）18 次 | 8000 拍 | `FltDeleteEna` → 清限速、打滑标志 |
| c735（025，已核） | 同条件但拨杆「−」（== 2）20 次 | 8000 拍 | `FltDeleteEna_l` → `UseMCUfault_TrqCmd_flg` |
| c209 MRMode3（006） | 双闪 + `rxGear == 4` + 拨杆 = 1 + EBS 制动 + 油门 ≥ 80 %，保持 2000 拍（约 20 s） | — | 进入维修模式。之后按油门踩踏次数 1–6 选电池包 1–6，`Reparing_Cnt` 上限 6000 拍 |

---

## 二、和规范 V5.3 对照

规范 §7 的通信矩阵、LIN 矩阵和 UDS 规范只写了「参考」文件名，正文没有内容。所以 CAN ID、周期、UDS 服务和 DID 都没有规范可对。

### 1. 一致

| 规范 | 代码 |
|---|---|
| 唤醒源：ON 档硬线、充电 A+、热失控硬线（「唤醒」节） | KEYON、WAKE1/3 充电唤醒、WAKE2 热失控，都是唤醒源 |
| 智能补电：蓄电池 SOC < 60 % 或电压 < 23.6 V 开始；动力电池 SOC < 5 % 禁止 | `Bat1_SOC_Lv_chr_open = 60`、`SInVC_K30_vol_limit_Val = 23.6`（持续 60 s）、`CMU_SOC_limit_CHrlv = 5` |
| §4.47：蓄电池 < 18 V 报馈电 | `Out_ox`：KEYON 引脚电压 < 18 V 且 IBS 电压 < 18 V，约 5 s |
| §4.48 经济模式切换：> 60 km/h、5 min 压降 < 50 kPa；经济模式压降 < 0.8 bar/min；车速 < 60、压降 ≥ 50 kPa、制动、倒车回常规 | c5：车速 > 60、300 s、压降 < 5；退出：≤ 60、压降 ≥ 8（60 s 窗口）、R 挡、制动序列。按 0.1 bar 单位数值相符 |
| §4.48 经济模式停泵 > 10.5 bar | 经济模式停止阈值 105（0.1 bar 单位时为 10.5 bar） |
| §4.50 油泵：Ready 即开 | Ready == 1 且 mode == 3 时开，1500 rpm |
| 冷却液位：采集电机回路液位，发 CDCU 显示 | DI13 电机液位、DI14 电池液位都采集，发 CDCU 并记 DTC |
| §4.95 碰撞检测（暂屏蔽）：纵向 > 3.5 g、横向 > 2 g、俯仰/横滚 ≥ 35° 持续 3 s | 阈值 34.3、19.6、35°、3000 ms 一致；四个 Switch_flag 把它屏蔽 |
| §4.98 CCVS：Clutch Switch 0x3、PTOGovernorState 0x1F | D/E/F 三路 CCVS 一致 |
| 远程限速 40/60 km/h，记忆到下次 Ready | c812 + EEPROM 地址 0、1 |
| 远程启动限制下个上电周期生效 | EEPROM 地址 2，在 KEYON_cov 下降沿写入 |
| §4.44 门信号失效时：双闪 + 拨片「+」≥ 18 次解除 | c736：双闪 + 拨杆 == 1，计到 18 次 |

### 2. 不同

| 项目 | 规范 | 代码 |
|---|---|---|
| 任意报文唤醒 | 任何 CAN 或 LIN 报文都能唤醒 | NM 只认 CAN_A 上 0x18FFF0xx 的 NM 帧 |
| 休眠延时 | 网络休眠 10 s（TBD）后休眠 | init 态无唤醒源 19 s 后睡；awake 态在睡眠许可满足后再等 3 s |
| 定时唤醒补电 | T-GW 每 12 h（TBD）唤醒 | VDC 自己计时：下电后 3600 s（SOC ≤ 60 时 3 s）、不休眠周期 7200 s、按 SOC 查表 × 3600 |
| LIN | 两张调度表 PLIN1_1、PLIN1_2；IBS1/2 两个；LIN 还唤醒 PDU/CMU/GASM | 一张 17 槽表、一个 IBS。另有 LIN_B → LIN_A 回环测试 |
| §4.47 DCDC 电压 | DCDC1、DCDC2 都出 24 V | 0x18017927 字节 2 写死 28.0 V；DCDC2 电压为变量 `Therm_DCDC2_Vol`。字节 2 的含义未从代码确认 |
| §4.48 常规模式气压 | 任一回路 < 8.5 bar 启动，> 11.0 bar 停 | 常规模式启动 95、停止 130（0.1 bar 单位时为 9.5 / 13.0 bar），另有 135 强制停 |
| §4.48 首次上高压启动 | 每次 ON → HV 都启动气泵 | 代码里没看到无条件的首次启动，常规模式开泵要求气压 < 阈值且状态 27/33 或模式 3 |
| §4.48 干燥器排气 | 干燥阀、再生阀排气 5 s | 1 s + 45 s + 2 s（AirPressWorkTimeLong 下中间一步为 20 s） |
| §4.98 CCVS | 离合 0x3、PTO 0x1F | CAN_A 上的 CCVS（000.c:3632 起）离合位写 0、字节 6 的 PTO 状态写 0（已核） |
| §4.44 门信号失效解除的时间窗 | 8 s 内 ≥ 18 次 | 8000 拍（step2 下为 80 s）；c735 还有一套「−」20 次的手势 |
| §4.79 续驶 | 总电量 736 kWh；首 1 km 用 120 kWh/100 km | 公式常数 728（FcuType ≠ 0 时 75）；`Standard_AvePwrConsum = AvePwrConsum_Start = 109.8` |
| §4.97 轴荷 | 用 ECAS 轴荷算整车轴荷 | ECAS 轴荷只用于续驶的载荷分档（c109/c110，`ECASAxle_val_open = 1` 只用位置 31）；质量另按扭矩/加速度估算。没看到「整车轴荷」输出 |

### 3. 只有代码有

- **通信**：
  - J1939 BAM 配置报文（KM 28 字节；ZF PGN 65251 35 字节、PGN 65249 19 字节）。
  - XBR 两帧，热失控相关，−0.8 m/s²。
  - CVW 请求 0x18EAFFFF。
  - VDC 以源地址 00/03/10/EE/EF/31/2B/A0 发送的 J1939 帧。
  - 诊断网关转发表。
  - CCP DAQ。
- **UDS**：全部内容，包括 0x10/11/14/28/2F/31/85 回调、F010/F802、前提「车速 > 3 km/h 或 KL30 不在 18–32 V」、`10 01` 软复位。
- **附件、统计与其他**：
  - 低压 SOC 备用算法（59/94），以及 023、030 两套 KEY30 实现。
  - 轮胎磨损（中、后桥能量差）。
  - 海拔查表（18 个经纬度矩形）。
  - 急加速、急减速、急转弯识别；重载识别。
  - 纵向加速度、整车质量估算。
  - FCU/HCU 全部逻辑。
  - 隐藏手势 c23、c163、c735、c209。
  - LIN 回环测试；4 路 5 V 电源每 1 ms 置 ON；ECU 序列号从 Flash 读取。

### 4. 只有规范有

- §4.99 ePTO 上装继电器 1、2：代码里没有 ePTO 符号。
- 休眠条件中的「BDCU_Rem_HVReq、CDCU_ChargCom、TGW_Rem_BMSHeater、TGW_RemChargCom 都不为 0x1」：本域笔记没看到这四项进入 NM 睡眠许可。远程空调、PTC、加热、低压补电请求进入了 `rmt_down` 逻辑。
- §4.92 热失控紧急车门的分档限速：本域笔记里只看到 HSS1 的 `VDC_EmergencyDoorControl` 位，判定逻辑本文没有追。

---

## 三、代码里可疑的地方

所有条目都写明 chunk 号和变量名。标「已核」的条目本次对过原代码。

1. **0x2F 先回肯定响应，再判否定响应**（004 `UDS_IO_Ctrl_0x0x8100..8105_Req_Callback`，已核 004.c:5694–5735；002 0xFD01/FD02 同样写法）。
   - `F_Abstr_Diagnostic_IOControlPostiveResponse` 在 NRC 0x31/0x13/0x22 判断之前无条件调用，同一请求可能同时发出肯定响应和否定响应。
   - 输出在 NRC 判断之前就已改写：`Drive_Fan_Ctrl_out = ctrl_state & 1`。
2. **0x2F 的 DID 检查用了相等比较**（同上）。
   - `check_res = ((did == 33025) == (ctrlparam == 3))`：did 不符、ctrlparam 也不等于 3 时，结果同样为真，输出会被改写。
   - FD01/FD02 的回包回的是改变之前的值。
3. **0xFD01/FD02 与 PWM 输出写同一组输出口**（002.c:4073、4106；030.c:1032、1048，已核）。
   - IO 控制调用 `F_Abstr_HLSO_SwitchSet(LSO01/LSO02, …)`。
   - step2 每拍又调用 `F_Abstr_OPWM_Set(OPWM_LSO01/LSO02, …)` 驱动电池水泵 2/1。
4. **0x11 复位回调里忙等**（005.c:586–614，已核）。
   - `while (!(GetSysTime − (timedelay_val + now) ≤ 0x7FFFFFFF))` 阻塞执行，`timedelay_val = 200000`。
   - 前提不满足时也先忙等，等完才回 NRC 0x22。
   - type 2 不复位。
   - 只有 `Sum_hc == 0` 时跳过等待，此时 `RelationalOperator_f31` 沿用上一次的值。
5. **任何「02 10 01」都会软复位 ECU**（031.c:991–1006，已核）。
   - 槽 `SvcCANDrtSlt0x791_0_2_19U` 收到 UDS 默认会话请求即复位，下一次 step4 执行。
   - 这条路径不检查 `UDS_22_F_feed_Ob`（车速 > 3 km/h、KL30 范围）和当前会话。
6. **0x18FEDF00 字节 0 的编码问题**（000.c:3459–3466 `flSig2DataCnn36U`，已核）。
   - 偏移 +125 的 8 bit 字段，代码按 int8 饱和到 [−253, 2]：输入 > 2 一律写 127（物理 +2），< −125 的值写成补码后被读成正值。
   - 同 PGN 的 0x18FEDFEF（001.c:4452）用的是 uint8 [−125, 130]，是正确写法。
   - 当前 ZFType = 0，`Switch4_jy` = 实际回收 %。
7. **CAN_A 上 CCVS 的离合位、PTO 状态都写 0**（000.c:3632 起 `flSig2DataCnn39U`，已核）。
   - D/E/F 三份写 3 和 0x1F。
   - 规范 §4.98 要求 0x3 和 0x1F。
8. **VDC 以源地址 0xEE 发 TCO1**（0x0CFE6CEE，step4 每 50 ms，031.c:674）。
   - 同一路上 VDC 也接收源地址 0xEE 的 0x18FEC1EE、0x18FEE6EE，并转发到 D/E/F。
   - 车上是否另有一个 0xEE 节点，代码里看不出。
9. **接收报文不校验 checksum 和 CRC**（003 解包模板）。
   - 只解出 checksum 另存，有效性只看 rolling counter 是否变化。
   - 发出方向的 MCU、三通阀帧都算了 CRC8。
10. **变量名被复用**。
    - `CAMF_Acc_flag` 在 011.c:1263（TCU DBC 版本）、029.c:404（油泵 Ready && mode == 3）、029.c:504、1699、2211 被赋予不同含义（已核）。025.c:16 用它在 0x18042703 两种换算间选择。按文件顺序，011 在 025 之前重新赋值，所以选到的是 TCU DBC 版本；这依赖执行顺序。
    - `Compare_ge2g`、`Compare_l3cc`：029 笔记说「下一拍用改写后的值」。实际上 010.c:3423、3626 每拍先按国标版本重新赋值，029.c:3078 选电流组时用的是国标版本判定（已核）。
    - `CMUFaultLevel` 被赋值为 `VDC_CrashStatus_flag`（030 第 1 节）。`VDC_CrashStatus_flag` 在 029 又被借来存 CMU 故障等级（029.c:3996–4033）。
    - `Veh_Bat_RunawayWarin_c` 存的是碰撞的纵向加速度判断结果（027.c:4843）。
    - `Oil_Pump_Enable`、`Switch2_cmq` 在 030 被借来存 PWM 占空比；`Oil_Pump_Enable` 同时又写进 VehicleStatus 报文。
11. **CAN A 总线关闭的名字不一致**（002 `ASW_H5ms_7597_265/267`）：计数变量叫 CANA，输出叫 `CANFD7_Busoff`，写入 DTC 下标 114。
12. **bus-off 恢复图先加后清**（005 `Chart_b4`、006 c325）：在 quick_2/slow_2 状态遇到 `CAN_active_flag`，先 `cnt++` 再清 0。006 里 `temporalCounter_i1_ch >= 1.0F` 是浮点数和整数计数比较。
13. **NM 常量条件**（006 `fOsekNM`）：`if (((uint8_T)1U) == 0)` 永远走 `NM_TalkNM`；`… && (0 != ((uint8_T)1U))` 最后一项恒真。
14. **0x31 例程的边界问题**。
    - F100 type 2 分支里，`mode != 17` 的判断位于 `mode == 17` 分支内，永远为假（002）。
    - C1FF：option 字节不是 0 或 1 时，既不回肯定响应也不回 NRC；option 长度为 0 时沿用上一次的 `RoutineControlRequest1_o5`（002）。
    - `LogicalOperator11_ne = ((mode == 5) && (mode == 6)) || UDS_22_F_feed_Ob`，前半恒假（023）。
15. **VDC_TGW4 的 Inport18 不饱和**（001 `flSig2DataOnly43U`）：直接转 int8 写进 b14 bit6–7 和 b15 bit0–5，可能与 b15 bit6–7 的 Inport19 重叠。
16. **VDC_CMU_Status 的平均值和总和会被 65535 污染**（029 第 7 节）：某个 CMU 的 `SelfcheckStatus == 0` 时，它的值按 65535 参与计算。
17. **常数代替信号**。
    - 0x18017927 字节 2 写死 28.0（005）。
    - 0x18F00503 传动比写死 14.58（001）。
    - 0x0CF00300 字节 2 写死 100。
    - 0x18F00010 整帧都是常数。
    - MCU2/3 转速指令写 0 rpm（004）。
    - `Checksum_TCU_MCU/PDU/Other` 写 0（002）。
18. **无符号相减回绕**。
    - c5 压降用 uint8 相减，压力上升时回绕成大数，可能被判为压降 ≥ 5/8（009 第 13 节）。
    - 轮胎磨损中桥 − 后桥用 uint16 相减，后桥较大时回绕，满足「> 20」（030 第 10 节）。
19. **到不了的分支**。
    - c6 FRAirFaultSts 排气再生序列里，先判 > 10，所以 > 30/50/70 三支永远进不去（005）。
    - c812 在 TGW_En 内「== 2 → limit_Standby」，外层先判 == 2 已回 init（028）。
20. **海拔上坡、下坡判断不对称**（028 c768）：两个标志都来自「差值 > 0」，没有「差值 < 0」的判断。
21. **加速度的量纲问题**。
    - `Vf_VehLgtAccS_Cal` 没有除以时间（030）。
    - `Veh_accel` 用 80 拍差分，却除以 dt × 20（028）。
    - `Veh_Mass` 的分母 `MultiportSwitch16_p` 在赋值之前就被使用（028）。
22. **FCU2 复用 FCU1 的量**（006、028、029）。
    - c136 的进入和下电条件用的是 `tran_FCU1InitToPdown_Ob`、`tran_FCU1PdownToInit_Ob`。
    - Fcu2up 退出用 `tran_FCU1UpToPdown_Ob`。
    - FCU2 的自检结果写进名为 `Fcu1up…Failr_St` 的变量。
23. **FCU 功率请求量纲不一致**（029 第 3 节）：`path_S = 1` 时输出原始标定值，path_S = 0 时输出功率 / 10。
24. **「电池 SOC 高」阈值偏低**：`SInVC_BATSoc_high_Val = 20`，即 CMU1 SOC ≥ 20 % 就判为「高」。名称与数值是否对应，代码里看不出。
25. **测试代码仍在运行**（031 step4）：LIN_B → LIN_A 回环 `TestLINARx0x01_*` 每轮执行。
26. **5 V 电源没有关断分支**（008 step0）：4 路 5 V 电源每 1 ms 置 ON。规范「休眠」条件要求 5 V 输出为无输出。
27. **KL30 低压 SOC 管理有两套并行实现**（023 与 030 `_vlg`）：查表点数不同（12 / 9），电压偏置不同（0.0 / 0.6 V）。
28. **IBS 默认参数是 12 V 电池的数值**（031）：UMin 11.9 V、UMax 12.9 V、60 Ah；而 UDS 前提和告警按 18–32 V 判断。IBS 实际装在哪一节电池上，代码里看不出。
29. **充电桩 TP.CM 帧只存不组包**（004 `flData2SigCnn301U`）：0x1CECF456 只把 8 字节原样保存。
30. **c107 油门等级 Level5 → Level4 的条件写成「> 85」**（009 第 21 节）：油门 > 90 时在 L4 与 L5 之间来回切换。

---

## 四、未能确定的

- **时间单位**：
  - 基准节拍 1 ms 是反推的，代码里没直接写。
  - `F_Abstr_GetSysTime()` 的单位不知道，所以 0x11 忙等 200000 对应多长时间不能确定。
  - c6 空压机图和充电图的 tick 周期是按所在 step2 推的。
- **0x791 软复位槽**：`SvcCANDrtSlt0x791_0_2_19U` 属于哪一路 CAN，以及是标准帧还是扩展帧，槽配置不在代码里。
- **底层软件中的 UDS**：0x22/0x2E/0x27/0x3E 的 DID 表、安全访问算法、会话超时，以及 F184 等 DID 都在底层软件，本代码看不到。0x14 实际清 DTC 的动作也看不到。
- **0x2F 的条件判据** `LogicalOperator1_k4q` 的含义没看出。
- **默认会话下的 PWM**：030 的 PWM 只在 `UDS_Current_Session == 1` 时走标定覆盖分支；这与 0x2F 生效值 `Subsystem_d2` 的先后关系没有理清。
- **单位与含义**：
  - 气压值 × 10 之后的单位，以及 95/130/85/105 是否对应 0.1 bar，都是推断。
  - 0x18017927 字节 2 的 28.0 是否为 DCDC1 电压设定，代码里没有命名。
  - 海拔表的单位。
- **查表数值**：`rtCP_KEYON_ocv1_*`（下次唤醒间隔）、`rtCP_AD1/AD2_*`（气压）的表值不在 calibrations.tsv，const_params.c 里是 pooled 名，没能对应上。
- **XBR 激活条件**：`UnitDelay_30` 对应哪个信号（按名称可能是热失控），没有追到来源。
- **车上的总线布局**：CAN_A 上的 CCVS 与 D/E/F 上的 CCVS，哪一份进行驶记录仪，代码里看不出。
- **PTC 继电器**：BDCU 请求和 PTC IGBT 故障的处理逻辑（规范 §4.51/4.52）本域没追。
- **热失控紧急车门**：判定逻辑本域没追。
- **CDCU_ChargCom、TGW_RemChargCom**：是否进入休眠许可，没追。
- **FcuType 屏蔽**：029.ref 里 `VehConfig_FcuType = 0`，但代码中没看到用 FcuType 屏蔽 FCU 状态机；手动开关标定为 0。实车 F010 byte3 的值不知道。
- **未用到的存储**：EEPROM 地址 6、19、20、22 的用途；F010 byte 15–19 的用途。
- **重复解析的 ID**：0x18FF3531（ADCU）、0xCFF542A、0x18FFF025 都有两条接收路径，下游各用哪一份没有逐个核对。
- **`rxGear` 编码**：0/3/4 各代表哪个挡位（关系到手势 c23、c163、c209），代码里看不出。
