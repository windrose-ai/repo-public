# 01 上下电 / 整车电源状态机（WH11_12_15_VDC_V1_1_03L_GLB_BW，模型 1.3167，出厂 V1.1.03L GLB）

来源：`out/000–032.md` 分段笔记；`calibrations.tsv`；`chunks/*.ref`；`chunks/*.c`（本文对关键点回到代码核过，标「已核」）；规范 `spec_v53_front.txt`（V5.3 §4.1–4.52，每节只截了前约 500 字）和 `spec_v53_tail_note.md`。

只写这些文件里有的事实。查不到的写「未能确定」。

## 0. 计时与换算

- 任务周期（031）：step0 1 ms、step1 5 ms、step2 10 ms、step3 20 ms、step4 50 ms、step5 100 ms、step6 200 ms、step8 1000 ms。
- 主状态机 c156（SysStCl）、HV_On 子系统、KL30/SOC 子系统都在 step2 里，用 `M->Timing.clockTick2` 计时，1 tick = 10 ms。
  - `temporalCounter ≥ tiXxx × 100` 中的 `tiXxx` 单位是秒。
  - `Chart(M, 条件, Tm, Tm1)` 是通断延时：Tm 置位延时，Tm1 复位延时，单位 ms。
- OSEK 网络管理 `CtrlH5ms → fOsekNM` 在 5 ms 任务里（006），那里 1 拍 = 5 ms。
- 状态编号：
  - `B_n.DataTypeConversion_ds`（下文写 ds）= 上一拍的 `SysStCl_state` 数值。
  - `B_n.DataTypeConversion1_ku`（下文写 ku）= 上一拍的 `SysStCl_mode` 数值。
  - 枚举的数值表不在这些 C 文件里（定义在头文件里）。
  - 已知编号只来自 `spec_v53_tail_note.md`（读 SLX 所得），见下表。

| 编号 | 名称（来自 tail note） |
|---|---|
| mode 2 | Normup |
| mode 3 | NormRdy |
| mode 6 | VdcChup |
| mode 10 | VdcThermRwy |
| mode 13 | NormPart |
| state 92 | 远程空调 |
| state 95 | 远程 WPTC |
| state 98 | 远程空调 + PTC + WPTC |
| state 100 | ThermRwyDcdc_Chk |
| state 101 | ThermRwyPart_Down |
| state 102 | ThermRwyDown |

- 下面几组编号是按失败锁存小图的名字对出来的（024 §10）：
  - ds 42–46 = Normup 各步失败
  - ds 70–75 = ChUp 各步失败
  - ds 160/161/162/164 = NormRdy 各步失败
- 其余编号（14、26、27、33、57、63、66、113、114、118、120、121、130、171、182、183、191、194、201–209、226、233、236 等）只能按代码里的用法描述，不知道名称。

---

## 一、实现逻辑

### 1. 硬线唤醒、钥匙、网络管理

- **KEYON**（009）：
  - ADC `ABS_ADC_AI_KEYON` 换算成电压，大于 8.0 V（硬编码）判为 ON。
  - 去抖规则：上升沿立即生效，下降沿延时 100 ms。
- **硬线唤醒**（009）：
  - WAKE1 `SInVC_Chg_Wakeup`（充电 A+）
  - WAKE2 `SInVC_Bat_Runaway`（热失控）
  - WAKE3 `SInVC_Chg_Wakeup2`
  - 三路都是下降沿延时 100 ms。
- **充电唤醒 `Switch24_e`**（022，已核）：
  - 双枪配置（`DoublechgType_eunm_SysSt_cal_c > 0`）：= WAKE1 ∨ (`HWType > 0` ? WAKE3 : **WAKE2 热失控**)。
  - 单枪配置：= WAKE1。
- **热失控确认 `DataTypeConversion41`**（022:5565–5581，已核）：
  - 定义：= WAKE2 硬线 ∧ 任一包的 `inter_nForbidHVFlgA_Chrg/Dchrg`（A 类禁止上高压标志）。
  - 双枪且 `HWType == 0` 时恒为 0；FcuType > 0 时也恒为 0。
  - 024、023 的笔记写的是「含义未从代码看出」，以这里为准。
- **`SInVC_KEYON_cov`**（023 §9.2）：
  - KEYON 经 100 ms 开延时后置 1。
  - 钥匙断开后，再保持 50 次执行（约 0.5 s）才回 0。
- **钥匙下降沿去抖与下电**（023 §5–7）：

  | 去抖量 | 选用的标定 | 值 |
  |---|---|---|
  | `debounce_l` | `PwrMCU_tDbncKeyOff_val_3` / `_val_5` | 20.0 s / 3.5 s |
  | `PwrMCU_flgKeyOn` | `PwrMCU_tDbncKeyOff_val_1` / `_val_4` | 20.2 s / 3.52 s |

  - 选哪一档由 `LogicalOperator1_oe` 决定。`BtwncurType_eunm_SysSt = 0`，所以 `_val`（300 s）和 `_val_2`（290 s）不用。
  - `PwrMCU_flgKeyOn` 由 1 变 0 时，写 DTC 到 EEPROM。
  - 经过 `PwrMCU_tShutDownDelay_val` = 0.5 s 后，`PwrMCU_flgKeyOff` 置 1。
  - `PwrMCU_flgEnRestoreStoreNVM_val` = 1，所以此时执行 `F_Abstr_MemRam2Nvm()`。
  - 再过两拍调用 `F_Absrt_Power_SysPowerOff(500)`。
  - 复位使能 `PwrMCU_flgResetSWEn_val` = 0，所以 `LogicAND1` 恒为假。
- **包继电器断开许可 `tran_PDownBnRlyCutChkOk_ob`**（024 §9）：`debounce_l` 的下降沿，或 `TmpRTBAtHV_OnInport174`（flgWaitBusSleep_1_UP）的上升沿。
- **OSEK NM**（006 §7）：
  - 初始化参数：NM 地址 0x18FFF027；TTYP 100、TMAX 260、TError 1000、TWBS 5000（按 1 ms 计数）。
  - 唤醒源 = NM 可用 ∨ KEYON ∨ WAKE1 ∨ WAKE2 ∨ WAKE3 ∨ 远程下电脉冲。
  - c356 `CANA_NM_Mode`：
    - init 态无唤醒源满 3800 拍（19 s）→ sleep。
    - awake 态四项睡眠许可全真，且满 `Tiwait_NM_down` × 200 拍 → sleep。`Tiwait_NM_down` = 3.0 s。
  - 睡眠许可要求 SysStCl ∈ {117, 118, 0, 121}。硬线/锁存标志为 1 时只在 121 给许可；充电那一项另外允许 153。
  - NM 报文滤波档位 `NM_CntDelay_ClearFcn_Val_open` = 5，对应 300 拍（1.5 s）。
  - CAN A 应用报文使能：等 `TiWait_open_CANA` = 0.08 s，再等 `NMCtrl_tOffSetAppCAN_A` = 0 s。
- **唤醒线输出**（024 §18、030 §5）：

  | 输出 | 来源 | 硬件口 |
  |---|---|---|
  | `SOutVC_Wake19` | `SysStCl_Wake19` | HSO10 |
  | `SOutVC_Wake47` | `SysStCl_Wake47` | HSO09 |
  | `SOutVC_Wake46` | `SysStCl_Wake46` | HSO03 |

  - 从各报文超时判断的使能信号看（014、016、020）：
    - Wake19 对应 CMU1、CMU2；6 包配置时也对应 CMU3。
    - Wake47 对应 CMU4–6；4 包配置时也对应 CMU3。
    - Wake46 对应 PDU、MCU1–4、TCU1/2。
- **Wake46 下电延时**（014 §9）：
  - `SysStCl_Wake46_down_Val_open` = 1，即保持 10 个周期。
  - 计数器清零的代码不在 014 段。
- **两块上电后才开始计的判断**（012 §15）：`Ch_kl15_HV_ok`、`Ready_CC2_Hv_ok`。算出后变量被复用覆盖，去向未能确定。

### 2. 低压蓄电池（KL30）SOC、定时补电、下电后计时（023 §2、§4；030 §7）

- **KL30 电压 → SOC**（023）：
  - 查表 `SysStCtl_KEY30_ocv_bp` → `SysStCtl_KEY30_ocv_cur`（12 点）：
    - 19.0/19.2/19.6/20.0/20.6/21.2/21.6/23.6/23.8/24.2/24.5/25.2 V
    - → 0/10/20/30/40/50/55/60/70/90/92/94 %
  - 偏置 `SInVC_K30_vol_obser_Val` = 0.0。
- **低 SOC 滞回**：SOC ≤ 60 置位，≥ 90 清除。再经 `Chart_jn(59990 ms, 90 ms)`，得到备用 SOC `KEY30_SOC_cov_Ob`，取值 59 或 94。
- **KL30 电压低**：
  - 电压 ≤ `SInVC_K30_vol_limit_Val` = 23.6 V，持续 60 s，置 `SInVC_K30_vol_limit_ok`。
  - 清除条件：总线睡眠、硬线上升沿，或满 `Ti_K30_vol_limit` = 5400 s。
- **IBS SOH 低**：
  - SOH ≤ `LINBattSOH_limit_Val` = 50，且 `Delay8_i == 90`，持续 `Ti_LINBattSOH_limit` = 7200 s。
  - 再经开/关延时，两侧都是 600 s（`LINBattrxSOH_Time_Up/Down_Val`）。
- **IBS 电流**：
  - 0 ≤ I ≤ `LINBattCurrent_Ch_limit_Val` = 1.0 A，持续 `TiWait_LINBattCurrent_Ch_Val` = 600 s → c649 把 SOC 改为 95。
  - I ≤ −1.5 A，持续 600 s → 回到 LIN SOC。
- **最终 SOC `KEY30_SOC_Ob`**：
  - KL30 电压不低、IBS 无超时、`AreaType ≠ 3` 时：用 LIN SOC；SOH 低时用 c649 的值。
  - 否则用 59/94 备用值。
- **c646 下电后等待**：
  - 条件：`SysStPower_off_up` ∧ 钥匙关。
  - 等待时间：KEY30_SOC > 60 时为 `Ti_poweroff_up_Wait` = 3600 s，否则 3.0 s（硬编码）。
  - 到时后输出一个脉冲。
- **c645 不休眠周期**：
  - 条件：`Tran_KEY30_SOC_up` ∧ 钥匙关。
  - 等待时间：SOC > 60 时为 `Ti_nosleepCycle_Wait` = 7200 s，否则 3.0 s。
- **采样 SOC 与唤醒间隔**：
  - 上面两个脉冲或 `Invoke_flgNew` → `Delay_DSTATE_ke`，保持档位 `Invoke_KEY30_SOC_Ob_Val` = 0，即 5 周期。
  - 采样得到 `KEY30_SOC_init_Ob`。
  - `Ti_KEY30_SOC_Ob` = 查表 `rtCP_KEYON_ocv1`（13 点）× 60 × 60。`KEY30_SOC_init_val_open1/2` = 0，所以 K1、K2 都是 60。
  - 表值（`rtcp_alias.txt` → const_params.c）：断点 `rtCP_pooled_xDxzO6y7PK28` = SOC 0/10/20/30/40/50/55/59.99/60/70/90/95/100；表值 `rtCP_pooled_lT3mKtIsEH4I` = 2.0 ×8，然后 0 ×5。
  - 所以 SOC < 60 时 `Ti_KEY30_SOC` = 2 × 3600 = 7200 s（2 h）；SOC ≥ 60 时 = 0，c644 的 A → B 条件（Ti > 0）不成立。
- **c644 KEY30_SOC_A/B/C**：
  - A（输出 1）→ B（输出 0）：`Ti_KEY30_SOC > 0` ∧ `PowerStatus == 0` ∧ 无硬线唤醒。
  - B → C（输出 1）：等 T 秒。KEY30_SOC < 95 时 T = `Ti_KEY30_SOC_F`（c648 锁存值，初值 0.05），否则 T = 3.0 s。
  - B/C → A：`RateTransition16 == 1` 或硬线上升沿，且在本态已满 5 tick。
  - 输出 `KEY30_SOC_F_Ob`：`PowerStatus == 0` 且 c644 输出为 0 时 = 40，其余 = 100。该值送入 `DataTypeConversion5_a5`，供低压补电使用。
- **低压补电请求**（023 §9.5、024 §3）：
  - **启动** `tran_LvChRmtReq_cov_1`，下列条件同时满足并持续 100 tick（1 s）：
    - 钥匙关、无充电唤醒、无热失控确认、`Delay4_a ≠ 1`、`PowerStatus == 0`
    - `DataTypeConversion5_a5 < Bat1_SOC_Lv_chr_open` = 60
    - 各包最小单体电压 > `CellVol_LV_chr` = 2.5 V
    - 动力 SOC `Switch2_gzw` > `CMU_SOC_limit_CHrlv` = 5.0
  - **结束** `DataTypeConversion44_i`：SOC ≥ `Bat1_SOC_Lv_chr_close` = 95，或任一前提不满足。
  - **注意**：`DataTypeConversion5_a5` 只有 40 和 100 两个值，所以「< 60」「≥ 95」实际比较的是 c644 的状态，不是连续的 SOC。
- **030 段另有一套 `_vlg` 实现**，结构相同，但参数不同：
  - 电压→SOC 用 9 点表，偏置 `SInVC_K30_vol_obser_Val_Vlg` = 0.6 V：断点 `_bp01Data_m`（`rtCP_pooled_iLTgXHkFxVyq`）= 23.2/23.6/23.8/24.4/24.9/25.1/25.2/25.6/25.8 V，表值 `_tableData_i`（`rtCP_pooled_2WWrO4UrA2qk`）= 0/10/20/40/60/70/89/90/100 %。
  - 唤醒间隔用 9 点表：断点 `_bp01Data_d`（同 `rtCP_pooled_2WWrO4UrA2qk`）= SOC 0/10/20/40/60/70/89/90/100；表值 `_tableData_j`（`rtCP_pooled_bZ1QsEMDBIvd`）= 2/2/1.5/1/0.5/0.5/0.5/0/0 h（×3600 s）。
  - 它的输出送到哪里，未能确定。

### 3. 主状态机 c156（024 §9 调用，子状态在 007）

c156 的顶层状态：`VdcInit`、`VdcStandby`、`VdcChup`、`VdcDisCh`（含 Normup / NormRdy / NormPart / RmtUp / ThermRwy）、`VdcPDown`、`VdcOta`、`Batpckflt_Repair`。

#### 3.1 VdcInit（入口 `enter_internal_VdcInit`）

- **进入时的动作**：
  - Ch_flag、Rmt_flag、Wake46、PDUInsln、ChpRly、Aux/Main_Drv、Dcdc、McuFastDisch、Pdu_KL30、Comp/Wptc/fanpump、Tq_Zeroflag 全部清 0。
  - ForbidCmd = 1，FcuForbidCmd = 1。
  - Wake19 = 1，Wake47 = 1。
- **转移**（已核 024:1658–1700）：
  1. → VdcStandby（StdDefault），条件为以下任一：
     - `LogicalOperator2_fur`：充电唤醒 ∧ 任一枪 CC2 有效 ∧ 无热失控 ∧ `Delay4_a ≠ 1` ∧ OTA 条件不成立（023:4360）
     - `LogicalOperator2_bgz`：远程空调 / 远程加热 / 低压补电请求，且 `PowerStatus == 0`
     - `LogicalOperator2_it`：`KEYON_cov == 1` ∧ 无热失控 ∧ 无充电唤醒 ∧ `Delay4_a ≠ 1` ∧ OTA 条件不成立
     - `LogicalOperator_g5s`：热失控确认 ∧ `DataTypeConversion25_e ≠ 1`
  2. → VdcOta / OtaInit：`tran_VdcInit2VdcOtaMod_Ob`。见 3.7。
  3. → Batpckflt_Repair：UDS 会话 ≠ 1，且以下全部满足（见 3.8）：
     - `UDS_3101C110_r` 或 `UDS_3103C110_r`
     - `DataTypeConversion6_o0 == 0`
     - 车速 < 3.0
     - `Delay3_jj ≠ 1`
     - 无热失控确认
     - 非 `prohibitHv_Chr`
  4. 以上都不满足时留在 Init：
     - `InitVdc_1`：Wake19 = Wake47 = 1。
     - `tran_PDownBnRlyCutChkOk_ob` → `InitVdc_2_1`：BnRly1–6 = 0。
     - 满 `tiWaitBnEnable` = 0.5 s → `InitVdc_2_2`：Wake19 = Wake47 = 0。
     - `Compare_f5m`（5 ms 任务的 `CtrlH5msOutport6`）→ 回到 `InitVdc_1`。

#### 3.2 VdcStandby（007 §3，入口子态 StdDefault）

- **顶层转移**（按优先级）：
  1. `RelationalOperator_hfs`（**ds == 57**，已核 024:112）→ VdcChup / ChUpBnRlyChk：Ch_flag = 1，BnRly1–6 = 1。
  2. `LogicalOperator2_cmg` → VdcPDown。
  3. `RelationalOperator_kwn`（**ds == 14**，已核 023:4385）且在 Standby 满 35 tick（350 ms）→ VdcNormup / IGBTChk。
- **StdDefault 的去向**：
  - `bgz` → RmtStd
  - `gnh`（= `it` ∨ `g5s`）→ NormStd
  - `fur` → ChStd
- **进入各 xCUChk 时**：Wake19/47/46、Pdu_KL30、Comp/Wptc/fanpump 使能全部置 1。
- **失败判定的统一写法**：（在本态满 `Switch10_py` 秒 ∧ 对应故障条件）或 满 `tiNormupToPDown` = 2.0 s。
  - `Switch10_py` = `tiStdToPDown` = 1.5 s。条件是 `Compare_oumu`，在这里它等于 `FcuType == 0`（023:3062）；否则为 3.0 s（硬编码）。
  - xCUChk 的超时是 `tixCUToPDown` = 5.0 s。
- **NormStd（正常待机）检查链**：

  | 步骤 | 通过条件 |
  |---|---|
  | xCUChk | `LogicalOperator1_cah` 全自检：PDU 自检；MCU1/2/4 `MotornState == 1`；MCU3 按 MotType；TCU；CMU1–6（该包高压禁止时按通过处理） |
  | FltChk | `LogicalOperator_mzg` = 非 prohibitHv ∧（FcuType ≠ 0 或 故障包数 < 4/6） |
  | AcenbChk | BDCU 压缩机请求 == 0 |
  | PtcenbChk | 前后 PTC 请求都为 0 |
  | PowerChk | —— |

  - AcenbChkFailr 等到请求为 0 后继续；PtcenbChkFailr 无条件进 PowerChk。
- **ChStd（充电待机）检查链**：

  | 步骤 | 通过条件 / 动作 |
  |---|---|
  | xCUChk | `egp`：去掉 MCU/TCU 项的自检 |
  | FltChk | `MultiportSwitch_dp`（非 prohibitHv_Chr，并入各包故障）；进入下一步时 PDUInsln = 1 |
  | PDUIsnCtChk | `RelationalOperator_pp` = **true（常量）** |
  | BattReqChk | `Switch1_mi`：有包未充满 ∧ `17_hb == 0` |
  | EpbChk | `RelationalOperator_kmh` = **true（常量）** |
  | GearChk | `DataTypeConversion6_o0 == 0` |
  | VehicleChk | `RelationalOperator_a2g`：按 TCU / EBS 黄灯条件选出车速（或 0），≤ 3 |
  | PowerChk | —— |

  - `LogicalOperator_iox`（热失控确认 ∨ FCU 条件）→ 切到 NormStd。
- **RmtStd（远程待机）**：
  - RmtStdChk ∧（`LogicalOperator1_evm` ∨ `LogicalOperator2_ida`）→ RmtStdPowerChk，Rmt_flag = 1。
  - `LogicalOperator_avp`（ds == 81 ∨ 热失控确认 ∨ KEYON）→ 切到 NormStd。

#### 3.3 VdcNormup：正常上高压（007 §5，已核 NormupBnRlyChk 007:1581）

- **上电链**：

  | 步骤 | 动作 | 通过条件 | 失败 / 超时 |
  |---|---|---|---|
  | 1 IGBTChk | —— | `DataTypeConversion3_lu`：MCU1/2/4 `IGBTState == 0`；MCU3 只在 MotType ∉ {1,2,3} 时判 | `tiIGBTChkWaitToPDown`（值未找到） |
  | 2 ChpRlyChk | ChpRly = 0 | 充电继电器 A/B 都为 0 | 1.5 s ∧ 任一为 1，或 2 s → ChpRlyChkFailr；**Failr 无条件进下一步** |
  | 3 BnRlyChk | 分批闭合包继电器 | `MultiportSwitch3_dm` | 超时 `MultiportSwitch2_ph`，见下 |
  | 4 PduadhnChk | —— | 主驱、辅驱继电器状态都 ∉ {2, 3}（`SInVC_MnDrRlySts_const1/2` = 2/3） | 1.5 s 或 2 s |
  | 5 Aux_Drv_RlyChk | 子态 A 满 20 tick 进 B，Aux_Drv_Rly = 1 | PDU 辅驱继电器状态 == 1，且满 40 tick（0.4 s） | `tiNormPreChTimeout` = 1.6 s |
  | 6 DC_OutVChk | 子态 A 满 `tiEnableToDC` = 0.5 s 后 Dcdc_Ctl = 1 | DCDC1、DCDC2 输出 > 25.0 V（硬编码），且满 `tiDCWaitToNext` = 1.0 s；进入下一步时 ForbidCmd = 0 | `tiDCWaitToPDown` = 2.5 s |
  | 7 Main_Drv_RlyChk | Main_Drv_Rly = 1，FcuForbidCmd = 0 | PDU 主驱继电器状态 == 1；进入下一步时 Rmt_flag = 0 | 1.6 s |
  | 8 NormupPowerup | —— | `LogicalOperator1_prc` → VdcNormRdy，见 3.4 | —— |

- **步骤 3 分批闭合的细节**：
  - 闭合顺序按包总压排序。锁存时机：Wake46 上升沿后计数到 35（023 §9.10）。
  - t = 0 时先闭合第 1 名（`BnRlyN_flag1`）。
  - 计时达到 `MultiportSwitch_pc[0..4]` 时，依次扩到前 2/3/4/5/6 名（`Add_atr`/`Add1_d0e`/`Add2_fk`/`Add3_nb`/`Add4_ox`）。
  - `pc` 的取值：
    - `Rly_Close_pack_curr_VAL` = 1，且（`cmu123456full_cov_rly_ok_read` 或 `Delay24_DSTATE`（当前有包充满）为真）时，`pc` = `tiRly1..5Close` = 5.1/10.1/15.1/20.1/25.1 s。
    - 否则 `pc` 全为 0，6 包同时闭合。
  - 超时 `MultiportSwitch2_ph` = `pc[4]` + 5：一般情况 5.0 s，分批时 30.1 s；`VAL == 0` 时为 3.0 s。
- **顶层转移**：
  - `Switch9_gp`、`Switch1_jkq` 或 `LogicalOperator_fsf`（热失控确认 ∧ ds ∈ {26, 27}）→ VdcPDown。
  - `LogicalOperator_do3`（远程 ∧ 钥匙关 ∧ ds == 26 ∧ 无热失控）→ VdcRmtUp，Rmt_flag = 1。
  - `LogicalOperator1_pwu` → VdcNormPart。
- **`Switch1_jkq`**（024 §12），任一成立即为真：
  - 热失控确认 ∧ ds == 26
  - prohibitHv
  - 无热失控时以下任一：OTA 下电条件、包压差切电流、（插枪 ∧ 充电唤醒 ∧ 车速 ≤ 3）

#### 3.4 VdcNormRdy：Ready（007 §5；已核 024:366–440、007:1515）

- **进入条件 `LogicalOperator1_prc`**，以下全部满足：
  - `tran_input_Brake_stateOk`（c639：BrkSts == 1 后保持，ds 为 0/114、插枪或 UDS 绝缘例程进行中时复位）
  - 非 `DataTypeConversion46_b`（= TGW 远程启动限制 `TGW_RStartLitSts_F_cov == 1` ∧ `DataTypeConversion27_g == 1`）
  - 两枪 CC2 都无效
  - UDS 会话 ≠ 1 时，C1AA/C1AB 绝缘例程都没有在进行
- **检查链**：

  | 步骤 | 通过条件 | 失败 |
  |---|---|---|
  | NormRdyFltChk | `DataTypeConversion9_n == 0` | —— |
  | NormRdy_AirPChk | 两路气压任一 ≥ `NormRdyAirBrkP` = 700.0（= 700 kPa = 7.0 bar，换算见下） | （满 `tiAirPToPDown` = 60 s ∧ 两路都低），或满 2 s |
  | Gear_Chk | `DataTypeConversion6_o0 == 0` | —— |
  | Escl_Chk | AIF 条件 ∧ ESCL == 0 | —— |
  | NormRdyOk | Tq_Zeroflag = 0 | —— |

  - Gear_Chk：`tran_NormRdy_Gear_ChkOk_Val` = 0；`DisPDownCMUFltChk_OilCtl` 为真时跳过本项。
  - 气压换算（已核）：`DataTypeConversion_ldv` = `CDCUAir_press1`、`DataTypeConversion1_kg` = `CDCUAir_press2`（023:32–33）= `rxServiceBrakeAirPressureCircui(_a) << 3`，即原始字节 × 8（009:947–948）。原始值来自 CAN ID 0x18FEAE41 的 byte2 / byte3，偏移 0（003.c `FxData2SigCnn206U`）。0x18FEAE 是 J1939 PGN 65198（Air Supply Pressure），该标准规定这两个 SPN 为 8 kPa/bit；这一条依据来自 J1939 标准，不在这些文件里。按此 700 = 700 kPa = 7.0 bar。
  - Escl_Chk：AIF 条件只在 `AreaType == 2` 时要求 BDCU AIF == 1。**ESCL 取值时 `SysSt_C_ESCL_val_open` = 1，用的是标定值 `SysSt_C_ESCL_val` = 0。**
  - 各 *Failr 态在条件恢复后都会继续往下走。
- **对外 Ready `DataTypeConversion2_a5`**（已核 024）= 以下任一：
  - ds ∈ {33, 100, 101}
  - c636：ku 由 3 变为 13 后保持，直到 ku ≠ 13
  - `LogicalOperator1_krc`（`Ready_cmuflt_open` = 1 时用的那一路）
  - `UnitDelay4_36` = `VDC_HSS1_Ready` 取这个值。
- **顶层转移**：
  - `Switch9_gp` 或 `Switch9_mx`（热失控确认 ∨ prohibitHv）→ PDown。
  - `DataTypeConversion9_f` → NormPart。
  - `LogicalOperator2_edv`（UDS 绝缘例程 ∨ OTA 条件 ∨ 插枪，且车速 ≤ 3）→ 回 Normup。
- **VdcNormPart**：
  - `Switch9_gp`/`Switch9_mx`，或满 `tiNormPartToPDown` = 5.0 s → PDown。
  - `LogicalOperator2_bcp` → Normup。

#### 3.5 VdcChup：充电上高压（007 §4，已核 024:823、1470–1478）

- **上电链**：

  | 步骤 | 动作 | 通过条件 | 失败 / 超时 |
  |---|---|---|---|
  | ChUpBnRlyChk | BnRly1–6 = 1 | `MultiportSwitch3_cf` | 1.5 s 或 2 s |
  | PduadhnChk | —— | 辅驱、充电 A、充电 B 都 ∉ {2, 3} | 1.5 s 或 2 s |
  | PDUIsnOnChk | —— | `LogicalOperator_c3x` = `Switch21_l1 == 1` ∨ `Switch22_d4 == 1`（快充继电器请求 `stQChrgRlyReq_a` / `stQChrgRlyReq`）；进入下一步时 PDUInsln = 0、ChpRly = 1 | `tiPDUIsnWaitToPDown`（值未找到） |
  | ChpRlyChk | —— | `LogicalOperator_igo` | 1.5 s 或 2 s |
  | Aux_Drv_RlyChk | Aux_Drv_Rly = 1 | 辅驱状态 == 1 | 1.6 s |
  | DC_OutVChk | 0.5 s 后 Dcdc_Ctl = 1 | DCDC1、DCDC2 > 25 V 且满 1 s | 2.5 s |
  | ChUpPowerup | —— | —— | —— |

  - 充电链不闭合主驱继电器。
- **ChUpPowerup**：
  - PreT1：BnRly1–6 = 1，ForbidCmd = 0，Dcdc_Ctl = 1。
  - PreT1 → PreT2 的条件 `RelationalOperator_hiy` = (`ChupPreTStaflag_Val_open` == 1)；PreT9 → PreT6 的条件 `RelationalOperator1_ci0` = (`ChupPreTendflag_Val_open` == 1)。条件是 `PreTChflag_Val_open` = 0（已核 024）。
  - 三个标定都是 0，所以**按当前标定停在 PreT1**。PreT2–PreT10 的循环不可达：断开 / 重合包继电器、DCDC 开 / 关、超时 PreT8。
  - PreT1 本身没有超时。
- **顶层转移**：
  - `LogicalOperator_cq`（钥匙 ON ∧ 无充电唤醒 ∧ 各包未充满……）→ VdcNormup。
  - 以下任一 → VdcPDown：
    - `LogicalOperator3_in`
    - `LogicalOperator_ien`（热失控确认 ∧ ds == 66）
    - `LogicalOperator3_cl`（双枪降电流 / CMU 故障 / 远程启动限制计数变化，且无热失控）
- **充电正继电器输出 ChpRly1/2**（024 §17）：
  - 单枪用 c542/c543。
  - 双枪用 c544/c545，闭合还要求电流 ≤ 5 A 且 ds ∈ {63, 113, 120, 64, 65, 66}。
  - MCS 用 c547：`MCS_ChpRly_Ctl_val` = 0，即未用。
  - UDS 会话 ≠ 1 时由 C1AA/C1AB 例程控制。`ChpRly1/2_Ctl_val_open` = 0。
- **PDU 绝缘检测输出 PDUInsln `MultiportSwitch8_f2`**：
  - 插枪且区域 ∈ {1, 2, 3} 时 = 1。
  - 否则看 `Switch23_pd` 或 `SysStCl_PDUInsln`。
  - `PDUInsln_Ctl_val_open` = 0，`PDUInsln_Ctl_val_Ch_open` = 0。

#### 3.6 VdcPDown：下高压（007 §8，已核 007:2556–2736）

- **PDownDefault 分支**：
  - `LogicalOperator_b0` = `O_FD_CMUAll_RxMsgTiOutFlt_flg`（所有 CMU 报文丢失）→ **急停** PDownLoad_StpChk：
    - ChpRly / Aux / Main / Dcdc 同时置 0，ForbidCmd = FcuForbidCmd = 1。
    - 主驱状态 == 0 且满 `tiWaitUrgentPDownPrcs` = 0.5 s → VoltChk；满 5 s → xCUSlp。
  - `LogicalOperator_hj`（任一 MCU IGBT 开管）→ PDownTqChk，Tq_Zeroflag = 1。
  - 否则 → PDownThermMStpChk，ForbidCmd = FcuForbidCmd = 1。
- **正常链**：

  | 步骤 | 动作 | 离开条件 |
  |---|---|---|
  | 1 TqChk | Tq_Zeroflag = 1 | `LogicalOperator_p0`（IGBT 关、MCU1/2/4 转速/扭矩 ≤ 2.0、车速 ≤ 5 或 15 km/h 10 s 延时……），或（`LogicalOperator8_duf` ∧ 满 `tiWaitPDownTqChk` = 90 s） |
  | 2 ThermMStpChk | —— | 附件全停 `LogicalOperator_pwi`（WPTC1/2、BLR1/2 压缩机、PTC1–3、BDCU 压缩机），或满 `tiWaitThermMStp` = 5.0 s；离开时 Dcdc_Ctl = 0 |
  | 3 Dcdc_DcacChk | —— | 满 `tiWaitPDownPrcs` = 1.0 s |
  | 4 CurrChk | —— | `LogicalOperator5_ft`（各包 \|I\| ≤ 5 A……），或满 `tiWait_PDownCurrChk` = 5.0 s；离开时 **Aux_Drv = 0、Main_Drv = 0 同时**；`LogicalOperator_dpb` → PDownBn_RlyPartFltChk |
  | 5 Pdu_RlyChk | 子态 Pdu_Rly_A 满 100 tick（1 s）→ B，ChpRly = 0 | 见下 |
  | 6 Bn_RlyChk | —— | `LogicalOperator_bwdp`（包继电器状态全断），或满 1.0 s → VoltChk |
  | 7 VoltChk | McuFastDisch = 1 | `LogicalOperator_cyv`（任一 MCU 输入高压 ≤ 60.0 V，硬编码），或满 `tiWaitFastDisch` = 3.0 s → xCUSlp |

  - `LogicalOperator8_duf` 只在 EBS 黄灯 == 1 时成立。
  - 步骤 5 Pdu_RlyChk 的去向：
    - `MultiportSwitch1_f2` → Bn_RlyChk，**BnRly1–6 = 0**。
    - 否则 `LogicalOperator_l31`（PDU 全部继电器 = 0）→ VoltChk。**这条路不断开包继电器。**
    - `temporalCounter_i2_g` 满 `tixCUToPDown` = 5 s → xCUSlp。
  - `MultiportSwitch1_f2` 的取值（024 §13）：
    - `PDU_rly_LostCom_open` = 1，所以 `MultiportSwitch27_e` = PDU1 报文超时锁存 `MultiportSwitch_ies`。
    - PDU 通讯正常时：f2 = PDU 继电器全 0 ∧（任一包充满 ∨ prohibitHv ∨ prohibitHv_Chr ∨ OTA ∨ 热失控确认 ∨ 任一包故障）。
    - PDU 通讯丢失时：f2 = `PDU_rly_LostCom_114_Ob`。`PDU_rly_LostCom_Val` = 1，计数门限 11 tick（110 ms）。
- **xCUSlp**：
  - Comp / Wptc / fanpump 使能 = 0。
  - `LogicalOperator5_npm`（（非 prohibitHv ∧ 非 prohibitHv_Chr）∨（钥匙关 ∧ 无充电唤醒））→ PDownVdcSlp。
  - 否则在 xCUSlp_1 收到 `tran_PDownBnRlyCutChkOk_ob` → xCUSlp_2，只改 state，不动 BnRly。
- **PDownVdcSlp**：
  - Wake46 = 0，Pdu_KL30 = 0。
  - PDownVdc_1：Wake19/47 = 1。收到 `tran_PDownBnRlyCutChkOk_ob` → PDownVdc_2：**BnRly1–6 = 0**。
  - 满 `tiWaitBnEnable` = 0.5 s → Wake19/47 = 0。
  - `Compare_f5m` → 回 PDownVdc_1。
- **PDownBn_RlyPartFltChk**（按优先级）：
  1. `tran_PDownBn_RlyTRwyChkOk123456` → VdcThermRwy。
  2. `LogicalOperator16_lu` → VdcNormup。
  3. 满 `Switch2_o5w` → Pdu_RlyChk。双枪时为 `tiWait_120_Cut_CurrPDown` = 60 s，单枪时为 `tiWait_PDown120Chk` = 10 s。
  4. `LogicalOperator14_dq`（无热失控、充电唤醒 + 插枪……）→ VdcChup，BnRly1–6 = 1。
- **离开 VdcPDown**（→ VdcInit），任一成立即可：
  - `LogicalOperator2_ak`：钥匙 ON ∧ 无热失控 ∧ 无充电唤醒 ∧ 非 prohibitHv ∧ ds ∈ {118, 121}
  - `LogicalOperator11_le`：远程高压请求
  - `LogicalOperator3_ko`：热失控确认 ∧ … ∧ ds ∈ {118, 121}
  - `LogicalOperator3_fj`：充电唤醒 ∧ 非 prohibitHv_Chr ∧ ds ∈ {118, 121}
- **MCU 主动放电**（024 §18）：MCU1/2/4 的 `MotorFailure_class ≠ 3` 时，`MCUn_Discha_flag` = `SysStCl_McuFastDisch`。MCU3 另外要求 MotType ∉ {1, 2, 3}。

#### 3.7 远程上电 VdcRmtUp 与 OTA

- **VdcRmtUp**（007 §5；条件来自 023 §9.9、024 §12）：
  - 远程空调请求 `RelationalOperator5_fm`，以下全部满足：
    - `rxBDCU_RemHVReq == 1` ∧（PTC 请求 ∨ 压缩机请求）
    - 未限制（`Delay6_b ≠ 1`）
    - 钥匙关、无充电唤醒、无热失控确认、`PowerStatus == 0`
  - 远程电池加热：TGW `rx0x90_TGW_Rem_BMSHeater == 1`，经 c162 处理后得到 `SInVC_TGWRmtBatHeater_cov`。`TwaitRmtBatHt_st` = 0.6 s。
  - 子态与超时：

    | 子态 | 超时 | 超时后 |
    |---|---|---|
    | RmtAcChk | `tiWaitRmtAcPrtcn` = 1800 s | RmtAcDownChk1，RmtAcPtcLimt_flag = 1 |
    | RmtWptcChk | `tiWaitRmtWptcPrtcn` = 10800 s | RmtWptcDownChk1，RmtWptcLimt_flag = 1 |
    | RmtAcPtcWptcChk | `tiWaitRmtTimeout` = 14400 s | RmtTimeOutChk |

  - 顶层转移：`LogicalOperator_jgz`（钥匙 ON ∧ 无充电唤醒 ∧ 无热失控）→ Normup。
  - 远程路径的走法：Standby / RmtStd → （ds == 14）→ Normup → （ds == 26 ∧ Rmt_flag）→ RmtUp，即先完整上高压，再进远程子态。
- **OTA**（024 §9、023 §8）：
  - **进入条件** `tran_VdcInit2VdcOtaMod_Ob`：
    - UDS 会话 ≠ 1
    - `tran_PDown_OtainChkOk`：F100 例程 ∧ `DataTypeConversion6_o0 == 0` ∧ ku ≠ 9 ∧ 非 prohibitOta ∧ 车速 < 3 ∧ `Delay3_jj ≠ 1`
    - 无热失控确认 ∧ `Compare_ahb` ∧ `tran_VdcInit2VdcRmtMod_Ob`
  - **子态**：
    - OtaInit：唤醒线全部置 1。
    - VdcOtaLvM：额外使能 Comp / Wptc / fanpump。
    - VdcOtaHvM：Ota_Hvup 链（xCU → Flt → Acenb → Ptcenb → IGBT → BnRly → Pduadhn → Aux → DC → Main），每步超时 `tiWaitPDownPrcs` = 1 s。
    - VdcOtaOffM：Wake46 = 0。
  - **C1FF 上电 / 下电请求**：需要持续 800 tick（8 s）才生效（c577/c576）。
  - **退出 HvM** 的条件：`Ota_exit`、`Ota_HV_poweroff`、热失控确认、`prohibitOta`，或电池最高温 `Bat_MaxTVal ≥ 45 ℃`（硬编码）。
  - 各 `Ota*_val_open` 标定全为 0。

#### 3.8 电池包故障维修 Batpckflt_Repair 与 MRMode3

- **Batpckflt_Repair**（007 §7、024 §9、024:1612–1621）：
  - **BatpckfltInit**：唤醒线全部置 1。
    - `fur`（充电唤醒 + 插枪……）→ Batpckflt_Hvup。
    - `LogicalOperator2_kq` → BatpckfltOffM。
  - **Batpckflt_Hvup 链**：xCUChk → UdsChk → ChStd 那套检查 → BnRlyChk → Pduadhn → PDUIsnOn → ChpRly → Aux → DC_OutV → OkChk。
    - UdsChk 的条件 `Compare_h1su`：UDS 3101C101–C106 中恰好有 1 个在激活，即单包强制。
    - 每步超时 `tiWaitPDownPrcs` = 1 s。
  - **转 Hvdown** `MultiportSwitch11_nz`：
    - 会话 ≠ 1 时 = `UDS_3102C110_r` ∨ 热失控确认 ∨ 无充电唤醒 ∨ prohibitHv_Chr。
    - 会话 1 时恒为真。
  - **退出**：`Compare_ir3`（ds == 236）→ VdcInit。
- **6 包继电器的 UDS 强制**：`UDS_3101C10N_r_F` 时，BnRlyN 取 UDS 结果（c191 等）。
- **允许故障包切入**（014 §6）：
  - 模式选择 `Switch1_kq`：
    - `C_FD_CxManuRepairMode_SwtM` = 0，所以模式 1 不用。
    - 模式 2：档位 `rxGear == 5` 累计 1000 tick（10 s）。
    - 模式 3 要求 `C_FD_CxManuRepair_SwtM3_Ena`，其值为 0，即未用。
  - `C_FD_EOL_C1..C6_ManuRepair_flg` 全为 0。
  - 压差条件：`C_FD_NoChkVolDiff_AlwCxCutIn` = 1，所以不检查压差（门限 `C_AlwCutInFltPackVoltDiff` = 7.0 V 不起作用）。
- **MRMode3**（c209，013 §18、006 §5）：
  - 进入：双闪 + 档位 4 + `RcmLevelSwitch` + 制动 + 油门组合，满 1000 tick；在 Enter 内再满 2000 tick。
  - 之后按油门踩踏次数 1–6 选包，等对应继电器到位。
  - 只有模式 3 使能时才作用到切入；当前标定未使能。

#### 3.9 热失控 VdcThermRwy（007 §5）

- 进入：由 PDownBn_RlyPartFltChk 经 `tran_PDownBn_RlyTRwyChkOk123456` 进入。
- ThermRwyPart_Down：Dcdc = 0，Tq_Zeroflag = 1。热失控包的继电器已断开且满 1 s → ThermRwyDcdc_Chk（state 100）。
- ThermRwyDcdc_Chk：Dcdc = 1，ForbidCmd = 0，Tq_Zeroflag = 0。此时 Ready 输出含 ds 100/101。
- 满 `tiWaitTRwy` = 1800 s，或热失控包数达到 4/6（`LogicalOperator4_ob`）→ ThermRwyDown（102），TRwyFlt_Flag3 = 1。
- 新增热失控包 `LogicalOperator3_ce` → 回 ThermRwyPart_Down。
- ds == 102（`RelationalOperator1_pj`）→ VdcPDown。

#### 3.10 包继电器 BnRly1–6 输出（024 §16）

- **CtlA → B（闭合）**：`SysStCl_BnRlyN == 1` ∧ 该包无故障 ∧ 无热失控 ∧ 未充满。
- **CtlB → A（断开）**，任一成立即可：
  - （故障、热失控或充满）∧ 电流 ≤ 5 A ∧ ds ∈ {113, 101, 120}
  - 上一条的电流与故障条件 ∧ ds == 130 ∧ 故障包数 ≠ 4/6
  - `SysStCl_BnRlyN == 0`
- 4 包配置时，包 5、6 固定为 0。
- 包 1 的热失控输入是 `Switch16_aj`：FcuType > 0 时取 BDU，否则取 CMU1。

#### 3.11 失败锁存与禁止（024 §10、018、030）

- **锁存模板**：ds 等于失败步骤号并持续 50 tick（0.5 s）→ 置 1；在 Wake46 有效期间保持。
- **汇总**：
  - Normup 失败（42–46）→ c137 NormupProhibit。
  - ChUp 失败（70–75）→ c139 ChProhibit。
  - NormRdy 失败（160–164）→ 各自锁存。
- **故障码**：
  - 030：213–217 = Normup，218–223 = ChUp。
  - 018：5610–5615 = ChUp 各步。
- **包间压差 c155**：门限 `SysStCtl_PackV_Val_H/L` = 5.0 / 2.0 V，B1 态保持 300 tick（3 s）。但 `SysStCtl_PackVol_Fault_cal = false` 是硬编码，所以整块不起作用（见第三节）。

---

## 二、和规范 V5.3 对照

规范正文每节只截到约 500 字，后半部分的步骤（例如快充 h 步以后、刷卡下电 f 步以后）读不到。读不到的部分写「规范截断」。

| # | 项目 | 规范 V5.3 | 代码 | 结论 |
|---|---|---|---|---|
| 1 | 唤醒源 | ON 档、充电 A+、热失控硬线、任意报文 | KEYON（>8 V）、WAKE1/2/3、NM 报文、远程下电脉冲 | 一致。双枪且 `HWType == 0` 时 WAKE2 被当作充电唤醒（022） |
| 2 | 网络休眠时间 | 唤醒后 10 s（TBD）网络一直休眠则 VDC 休眠；ON 档无唤醒 10 s 后 | NM init 态无唤醒源满 19 s → sleep；awake 态许可满足后 `Tiwait_NM_down` = 3 s；钥匙去抖 20 s / 3.5 s | 不同：10 s 对 19 s / 3 s |
| 3 | 休眠条件含远程请求 ≠ 0x1 | BDCU_Rem_HVReq、CDCU_ChargCom、TGW_Rem_BMSHeater、TGW_RemChargCom | 睡眠许可按 SysStCl ∈ {117, 118, 0, 121} 和 rmt_down 判。逐项对应关系未追 | 未能确定 |
| 4 | 上高压顺序 | 自检 → 无二三级故障、整车端继电器断开、主负未粘连、高压用电器未使能 → 吸合主负 → 未粘连 → 辅驱（PDU 预充）→ DCDC1/2 → 主正 | IGBT 关 → 充电继电器断开 → 包继电器（6 个主负）→ 主/辅驱状态 ∉ {2, 3} → 辅驱 → DCDC1/2 > 25 V → 主驱 | 顺序一致。代码多一个 IGBT 检查。充电继电器检查失败后**仍继续**（ChpRlyChkFailr 无条件进 BnRlyChk），规范要求先检查断开 |
| 5 | 高压用电器未使能 | 上电前检查 | NormStd 的 AcenbChk / PtcenbChk 要求压缩机、PTC 请求为 0；PtcenbChkFailr 无条件放行 | 部分一致：PTC 请求不挡上电 |
| 6 | 预充时间 | §5：预充 300 ms 不满足 → 禁上高压 | 辅驱闭合等待 `tiNormPreChTimeout` = 1.6 s，超时 → Failr → NormupProhibit | 不同：300 ms 对 1.6 s |
| 7 | 主负分包 / 6 个主负粘连 | §4.88：按 CMU 主负状态 + PDU 母线电压判 6 个主负粘连 | 包继电器按包总压排序分批闭合（5.1–25.1 s，仅在有充满记录时）；BnRlyChk 判 `MultiportSwitch3_dm` 编码 | 分批闭合在规范里没有。粘连判断细节未追 |
| 8 | 正常下高压顺序 | 电机关机 → 断主正（600 ms）→ 停 DCDC 和高压电器、AC/PTC 禁止 → 停使能 100 ms 且 PTC/压缩机停机（3 s）→ 断辅驱（600 ms）→ 断 PTC/WPTC 继电器 → …（规范截断） | 扭矩清零等 IGBT 关 → ForbidCmd = 1、等附件停（5 s）→ 停 DCDC → 等 1 s → 等电流 ≤ 5 A（5 s）→ **主驱、辅驱同时断** → 1 s 后断充电继电器 → MCU 放电到 ≤ 60 V（3 s） | 不同：①规范先断主正再停 DCDC，代码先停 DCDC 再同时断主驱、辅驱；②600 ms / 100 ms / 3 s 分别对应代码的 Pdu_RlyChk 总超时 5 s、1 s、5 s；③代码在 TqChk 没有 2 s 强制（只有 EBS 黄灯时才有 90 s） |
| 9 | 下电后放电 | §4.55：MCU 放电到 < 60 V | VoltChk：`McuFastDisch` = 1，任一 MCU 输入电压 ≤ 60 V，或 3 s | 一致（代码用的是「任一 MCU」） |
| 10 | 主负断开时机 | 远程关空调：延迟 10 min 断主负；快充插枪下电：主负不断开 | 正常下电只在 PDownVdcSlp 收到 `tran_PDownBnRlyCutChkOk_ob` 后断（钥匙/网络唤醒消失后 20 s 或 3.5 s，或总线睡眠上升沿）。故障、充满、禁止时在 Pdu_RlyChk → Bn_RlyChk 立即断。代码里没有找到 10 min（600 s / 60000 tick）的主负延时 | 10 min 延时：规范有、代码未见 |
| 11 | 运行异常下电（3 级故障） | 线性清扭矩 → 停 IGBT → 断主正 → 停空压机/压缩机/PTC/DCDC → 断辅驱 → 断 PTC/WPTC → 断主负（不延时） | prohibitHv → PDown。主负经 f2 在 Bn_RlyChk 立即断。另有急停分支（全部 CMU 报文丢失）：PDU 继电器与 DCDC 同时断 | 主负不延时一致。顺序同第 8 行 |
| 12 | 踩刹车上 Ready | HV、未插枪、踩刹车；MCU/TCU 自检；单个储气筒 ≥ 6 bar（描述写 ≥ 0.6 MPa）；无二/三级故障；转向柱锁解锁；酒精锁通过；远程启动限制 0x0 | 刹车 ✓；两枪都无 ✓；MCU/TCU 自检在 NormStd xCUChk ✓；气压**任一路** ≥ 700 kPa（7.0 bar）；FltChk 用 `DataTypeConversion9_n`；ESCL 被标定旁路（`SysSt_C_ESCL_val_open` = 1，值 0）；AIF 只在 `AreaType == 2` 时查；远程启动限制 ✓（KEYON_cov 下降沿存 EEPROM3，下一个上电周期生效） | 气压：不同，6 bar（0.6 MPa）对 7.0 bar；「任一路」与「单个储气筒」的对应未能确定。ESCL：规范要求，当前标定未执行 |
| 13 | Ready 失败处理 | —— | AirPChk 超时实际是 2 s（60 s 那一项不起作用）；各 Failr 态在条件恢复后都继续 | 代码有、规范未见 |
| 14 | 充电枪插入下高压 | Ready 下 CC 有效 → 1 s 内 0 扭矩 → IGBT 关 → HV → 2 s 无反馈则强制断主正 → 断主正（600 ms）→ …；主负不断开，随后充电上电 | NormRdy → Normup（插枪 ∧ 车速 ≤ 3）→ PDown（`Switch1_jkq`）→ 正常链；PartFltChk 的 `LogicalOperator14_dq` 可直接回 VdcChup 并 BnRly = 1 | 1 s、2 s：代码未见。主负不断开那条路是否走 PartFltChk，取决于 `LogicalOperator_dpb`，未能确定 |
| 15 | 蓄电池智能补电 | T-Box 每 12 h 唤醒；SOC < 60% 或端电压 < 23.6 V 开始；动力电池 SOC > 5%（< 5% 禁止）；…（规范截断） | 门限 60（`Bat1_SOC_Lv_chr_open`）、23.6 V（`SInVC_K30_vol_limit_Val`，需持续 60 s）、动力 SOC > 5.0 都有；停止 95；另要求最小单体 > 2.5 V；VDC 侧计时 3600 s / 7200 s；唤醒间隔查表：SOC < 60 时 2 h，≥ 60 时 0（不进入补电计时） | 门限一致。12 h 是 T-Box 侧，代码里没有 12 h。2.5 V、95 在规范可读部分没有 |
| 16 | 远程空调上电 / 下电 | BDCU 0x1 上电、0x2 下电；先 PDUKL30 供电使能和反馈 | `rxBDCU_RemHVReq == 1` 且 PTC/压缩机请求。代码另有 30 min 限时（RmtAcPtcLimt）和 4 h 总限时；`SysStCl_Pdu_KL30` 输出，是否检查反馈未追 | 30 min、4 h：代码有、规范可读部分未见 |
| 17 | 远程预热 | §4.66：加热满 3 h 仍不到 → 结束，1 s 后下高压 | `tiWaitRmtWptcPrtcn` = 10800 s | 3 h 一致。1 s 未追 |
| 18 | 远程刷写上下电 | 平台评估蓄电池电量，决定是否上 HV 给蓄电池充电 | VdcOta：UDS F100 / C1FF 例程，请求需持续 8 s；车速 < 3；电池最高温 ≥ 45 ℃ 时退出 | 45 ℃、8 s：代码有、规范可读部分未见。触发方式（平台评估 vs UDS 例程）的对应未能确定 |
| 19 | 快充上下电 | A+ 唤醒 → PDUKL30 → 唤醒 PDU/CMU → 无二三级故障 → 继电器断开 / 主负未粘连 → 主负 → 辅驱（预充）→ DCDC1/2 → …（规范截断） | ChStd 检查链 → ds == 57 → ChUp：包继电器 → 粘连 → PDU 绝缘 → 充电继电器 → 辅驱 → DCDC → PreT1 | 顺序一致。代码的 EpbChk、PDUIsnCtChk 是常量通过 |
| 20 | 快充预加热 | 插枪且最低温 < 0 ℃：主负 → 辅驱 → DCDC → 水泵 → WPTC → 电流需求 0 → 快充继电器 → **断主负** → 按 WPTC 功率要电流 → … | ChUpPowerup 的 PreT2–PreT10 有「断包继电器（PreT4）/ 重合（PreT10）、DCDC 开关」的结构，但被标定 `ChupPreTStaflag_Val_open` = 0 关掉。代码名称没有写 PreT 就是预加热 | 未能确定是否对应。按当前标定，这段不可达 |
| 21 | 插枪时禁止绝缘监测 | §4.53：插枪时禁 PDU 绝缘检测，桩自检完再恢复 | PDUInsln：插枪且区域 ∈ {1, 2, 3} 时 = 1；PDUIsnOnChk 在快充继电器请求后置 0 | 逻辑形状一致。PDUInsln = 1 是不是「禁止」，代码里没有写 |
| 22 | EOL 上下电（预留） | EOL 发高压请求 | c156 没有 EOL 模式。只有 `C_FD_EOL_Cx_ManuRepair_flg`（全为 0）和 UDS 维修例程 | 规范预留，代码未见独立实现 |
| 23 | 感应下高压 | HV 下 5 min 未上 Ready → 下 KL15、HV | 023 算了 `Out_d0b = Chart_ec(KEYON_cov ∧ 无充电唤醒, 300000 ms)`，但除初始化外没有任何地方读它 | 300 s 计时有，但没有接到下电逻辑 |
| 24 | 热失控 | §4.92：限速、停车时序 | VdcThermRwy：断热失控包后恢复 DCDC、允许扭矩，Ready 保持（ds 100/101），30 min 后下电 | 时序不同，限速部分不在本领域 |
| 25 | 电池包故障维修 / MRMode3 | 规范可读部分没有 | Batpckflt_Repair（UDS 3101C110）+ MRMode3（踩油门次数选包） | 代码有、规范未见 |
| 26 | 包间压差切电流 c155 | §4.71：压差 LFP > 15 V / NCM > 10 V 停充（充电领域） | c155 门限 5/2 V，但被硬编码关掉 | 代码中不起作用 |

---

## 三、代码里可疑的地方

| # | 段 | 位置 / 变量 | 事实 |
|---|---|---|---|
| 1 | 024 | `SysStCtl_PackVol_Fault_cal = false;`（024:2546） | 每拍写死为 false，所以 `Cmu1..6_PackVol_Fault_cal` 恒为 0，包间压差故障和 c155 `Fault_CutCurr` 永远不触发。`Sys_PackVol_Fault_CutCurr_cov` 用的还是故障**下降沿**。名字带 `_cal`，但它不是标定量（不在 calibrations.tsv 里） |
| 2 | 024 / 007 | `RelationalOperator_hiy`、`RelationalOperator1_ci0`（经复用的局部变量 `NormRdy_Escl_ChkFailr_St`） | 只取标定 `ChupPreTStaflag_Val_open` / `ChupPreTendflag_Val_open`（都是 0；`PreTChflag_Val_open` = 0），所以 ChUpPowerup 的 PreT2–PreT10、PreT8 全部不可达。PreT1 没有超时。007 笔记说的「反复循环」按当前标定不会发生 |
| 3 | 023 / 024 | `RelationalOperator_pp = true`、`RelationalOperator1_n4 = false`、`RelationalOperator_kmh = true`、`RelationalOperator1_b3v = false` | ChStd（以及 Batpckflt_Hvup）的 PDUIsnCtChk、EpbChk 两步是常量通过，对应的 *Failr 不可达 |
| 4 | 024 | `LogicalOperator_c3x = (Switch21_l1 == 1) ∨ (Switch22_d4 == 1)`（024:823）；单枪时 `Switch21_l1 = 0`、`Switch22_d4 = 0`（023:1470–1478） | 单枪配置（`DoublechgType_eunm_SysSt_cal_c == 0`）下 ChUpPDUIsnOnChk 的前进条件恒假，只能超时（`tiPDUIsnWaitToPDown`）。Batpckflt_Hvup 也用这个变量。实际配置取写入值 `_wrt`（`VehConfig_eunm_cal_Open` = 1），是不是单枪未能确定 |
| 5 | 007 | `IN_NormRdy_AirPChk`（007:1515） | 失败条件「满 60 s ∧ 两路都低」或「满 2 s」，2 s 先到，`tiAirPToPDown` = 60 s 实际不起作用 |
| 6 | 024 | ESCL：`SysSt_C_ESCL_val_open` = 1、`SysSt_C_ESCL_val` = 0 | Ready 的 ESCL 检查被标定旁路，恒视为已解锁 |
| 7 | 007 | `IN_NormupChpRlyChkFailr` | 充电继电器检查失败后无条件进入 BnRlyChk，继续闭合包继电器 |
| 8 | 007 | `IN_PDownxCUSlp` 子态 xCUSlp_1 → xCUSlp_2（007:2730） | 收到 `tran_PDownBnRlyCutChkOk_ob`（边沿脉冲）只改 `SysStCl_state = PDownVdcSlpDownChk`，不断 BnRly。之后进 PDownVdc_1 还要再等一次这个边沿才断包继电器 |
| 9 | 007 | `IN_PDownPdu_RlyChk`（007:2633） | PDU 通讯正常且无故障/充满/禁止时，走 `LogicalOperator_l31` → VoltChk，不经过 Bn_RlyChk。包继电器只在后面的 PDownVdcSlp 断开 |
| 10 | 007 | `IN_PDownTqChk`（007:2656） | 超时 `tiWaitPDownTqChk` = 90 s 只在 `LogicalOperator8_duf`（EBS 黄灯 == 1 等）成立时才算。否则只能等 `LogicalOperator_p0`，没有别的超时 |
| 11 | 007 | Batpckflt_Hvup 失败态 | 用的是 OTA 的状态常量 `IN_OtaUpChkFailr`，写出的 state 是 `SysStCl_BatpckfltChkFailr` |
| 12 | 007 | Aux_Drv 子态 `temporalCounter_i1_ol >= 20.0F` | 浮点常量和整数计数器比较 |
| 13 | 024 | UDS_3101C101..106 的 if/else（024:1576–1610） | 两个分支都给 `Switch12_odr`/`Switch_e2g`/`Switch_ncp`/`Switch_gsh`/`Switch_h`/`Switch_k53` 赋 0，之后又被覆盖，是死代码 |
| 14 | 023 | `B_n.LogicalOperator11_ne = ((SysStCl_mode_Delay_kd == 5) && (SysStCl_mode_Delay_kd == 6)) \|\| UDS_22_F_feed_Ob` | 前半恒假 |
| 15 | 023 | `B_n.Out_d0b`（300000 ms 开延时） | 算出后，除 032 初始化外没有任何读取 |
| 16 | 023 | `PwrVCU_DownPre_flg_ok_1`、`tran_NormRdyPDownCMUFltChk_Ob` 的 Off 态 | 有一条与前一分支条件相同的 Wait 分支，永远走不到 |
| 17 | 023 | `PwrMCU_flgResetSWEn_val` = 0；`DW_l.UnitDelay7_DSTATE_e`、`UnitDelay7_DSTATE` 每周期写 0 | `LogicAND1` 恒假；`PwrMCU_flgKeyOff` 里经 `UnitDelay1_DSTATE_m` 的那一路是常量 |
| 18 | 023 / 024 | 局部变量复用：`LogicalOperator2_fur`（023:4360 = 充电唤醒 + 插枪；024:2803 又写成 ku == 2）、`tran_LvChRmtReq_cov`（024 里用作 MotType ∉ {1,2,3}，也就是「有 MCU3」）、`Delay1_h44`、`Compare_pt2q`（023 = !prohibitHv，024:2802 = ds == 114）、`LogicalOperator_npo`（023 = !充电唤醒，024 后面又改两次）、`Compare_oumu` | 按变量名读会读错。024 笔记把 c156 调用时的 `fur` 写成「ku == 2」，把 IGBT 检查里的 MCU3 条件写成「远程补电时」，按代码顺序都不对 |
| 19 | 022 | `Switch24_e` | 双枪且 `HWType == 0` 时，把 WAKE2（热失控硬线）当作充电唤醒，同时 `DataTypeConversion41` 恒为 0（热失控确认失效） |
| 20 | 023 / 030 | KEY30_SOC 两套实现 | 023 用 12 点 OCV 表 + 偏置 0.0 + 13 点间隔表；030 `_vlg` 用 9 点表 + 偏置 0.6 V + 9 点间隔表。哪套驱动补电请求：023 的进 `DataTypeConversion5_a5`，030 的去向未能确定 |
| 21 | 023 | `KEY30_SOC_F_Ob` 只有 40 / 100 | 补电门限 60 / 95 比较的不是真实 SOC |
| 22 | 024 | 硬编码量 | DCDC 25.0 V、MCU 高压 60.0 V、电流 5.0 A / 10.0 A / 20 A、转速扭矩 2.0、车速 3.0 / 5.0 / 15、TCU 故障码 512 / 1024、OTA 电池温度 45 ℃、`Switch10_py` 备选 3.0 s、KEYON 8.0 V |
| 23 | 013 / 014 | 各 CMU 的 `SInVC_CMUxBatCurr` | 装的是包电压，而且编号错位；`O_FD_max_CMU1to6BatCurr_abs` 装的是最小包电压（影响维修切入的压差判断，但当前被 `C_FD_NoChkVolDiff_AlwCxCutIn` = 1 旁路） |
| 24 | 015 | CMU6 维修模式 `Switch1_kq == 2` 分支 | 分支为空，沿用前值。014 段 CMU1–5 的模式 2 是「档位 5 满 10 s」 |
| 25 | 031 | step4 UDS | 收到 CAN 0x791 数据 `02 10 01`（UDS 默认会话请求）就调用 `F_Abstr_SoftReset()`，在任何电源状态下都会复位 ECU |
| 26 | 006 | `if (((uint8_T)1U) == 0)` | NM 的 Talk / Silent 选择是常量，永远 Talk |
| 27 | 012 | `Ch_kl15_HV_ok`、`Ready_CC2_Hv_ok` | c693 / c692 的结果写进被复用的变量（`MultiportSwitch3_ai_idx_0`、`ThermEuAux_st_2_fan`）后被覆盖 |
| 28 | 023 笔记更正 | 「合闸时间数组只有 5 个，包有 6 个」 | 按 NormupBnRlyChk（007:1592–1641），第 1 名在 t = 0 用 flag1 闭合，5 个时间对应第 2–6 名，数量是对得上的，不算缺陷 |

---

## 四、未能确定的

- **SysStCl_state / SysStCl_mode 的枚举数值表**：C 文件里没有。除第 0 节表里的编号外，ds 14、26、27、33、57、63、66、113、114、118、120、121、130、171、183、191、194、201–209、226、233、236，以及 ku 1、5、8、9、17 的名称都不知道。因此「ds == 14 / 57 就是 NormStd / ChStd PowerChk」只是推测，本文没有采用。
- **找不到值的标定**：`tiIGBTChkWaitToPDown`、`tiPDUIsnWaitToPDown` 的数值不在 calibrations.tsv，也不在任何 .ref 里。
- **实际车辆配置**：`VehConfig_eunm_cal_Open` = 1，配置取写入值 `_wrt`（来自 DID F010，见 031 §10），不取标定值。所以以下配置实车是多少不知道：
  - 4 包 / 6 包（BatType）
  - 单枪 / 双枪（DoublechgType）
  - FcuType、AreaType、HWType、MotType
- **几个信号的物理含义和单位**：
  - 气压 8 kPa/bit 依据的是 J1939 标准，代码里只能看到 ×8，没有写单位。
  - `DataTypeConversion6_o0`（`DataTypeConversion6_cx`，按用法像挡位）、`DataTypeConversion9_n`（NormRdyFltChk）的含义。
  - `prohibitHv`（`Delay8_DSTATE_b2` ∨ `DataTypeConversion8_py`）、`prohibitHv_Chr` 的上游。
  - `rxPowerStatus_TOVDC_e`、`RateTransition16`、`TmpRTBAtCtrlH5msOutport6`（`Compare_f5m`）的物理含义。
- **SJB 供电反馈**：规范要求先发 PDUKL30 供电使能并收到反馈。代码有输出 `SysStCl_Pdu_KL30`（c623），也有反馈信号 `PDUKL30PowerFeedback`（004 解包），但 c156 是否检查反馈，未追到。
- **插枪下电是否保留主负**：取决于 `LogicalOperator_dpb` 和 PDownBn_RlyPartFltChk 的路径，未逐项还原。
- **NM 睡眠许可与规范远程请求的对应**：规范列的 BDCU_Rem_HVReq / CDCU_ChargCom / TGW 各项 ≠ 0x1，和代码的睡眠许可没有逐项对上。
- **规范截断部分**：快充、刷卡、手动下电、智能补电的后半段读不到，无法对照。
- **Wake46_down 计数器的清零位置**：不在 014 段（014 §9）。
- **c644 B 态的含义**：B 态输出 0，使 `KEY30_SOC_F_Ob` = 40，从而满足补电「< 60」条件。B 态的 T 秒是不是「补电时长」，代码里没有名字说明。
