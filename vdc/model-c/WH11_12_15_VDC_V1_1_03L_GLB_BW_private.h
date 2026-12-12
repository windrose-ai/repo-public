#ifndef RTW_HEADER_WH11_12_15_VDC_V1_1_03L_GLB_BW_private_h_
#define RTW_HEADER_WH11_12_15_VDC_V1_1_03L_GLB_BW_private_h_
#include "rtwtypes.h"
#include "multiword_types.h"
#include "zero_crossing_types.h"
#include "WH11_12_15_VDC_V1_1_03L_GLB_BW.h"
#include "dsp_rt.h"
#ifndef UCHAR_MAX
#include <limits.h>
#endif

#if ( UCHAR_MAX != (0xFFU) ) || ( SCHAR_MAX != (0x7F) )
#error Code was generated for compiler with different sized uchar/char. \
Consider adjusting Test hardware word size settings on the \
Hardware Implementation pane to match your compiler word sizes as \
defined in limits.h of the compiler. Alternatively, you can \
select the Test hardware is the same as production hardware option and \
select the Enable portable word sizes option on the Code Generation > \
Verification pane for ERT based targets, which will disable the \
preprocessor word size checks.
#endif

#if ( USHRT_MAX != (0xFFFFU) ) || ( SHRT_MAX != (0x7FFF) )
#error Code was generated for compiler with different sized ushort/short. \
Consider adjusting Test hardware word size settings on the \
Hardware Implementation pane to match your compiler word sizes as \
defined in limits.h of the compiler. Alternatively, you can \
select the Test hardware is the same as production hardware option and \
select the Enable portable word sizes option on the Code Generation > \
Verification pane for ERT based targets, which will disable the \
preprocessor word size checks.
#endif

#if ( UINT_MAX != (0xFFFFFFFFU) ) || ( INT_MAX != (0x7FFFFFFF) )
#error Code was generated for compiler with different sized uint/int. \
Consider adjusting Test hardware word size settings on the \
Hardware Implementation pane to match your compiler word sizes as \
defined in limits.h of the compiler. Alternatively, you can \
select the Test hardware is the same as production hardware option and \
select the Enable portable word sizes option on the Code Generation > \
Verification pane for ERT based targets, which will disable the \
preprocessor word size checks.
#endif

#if ( ULONG_MAX != (0xFFFFFFFFU) ) || ( LONG_MAX != (0x7FFFFFFF) )
#error Code was generated for compiler with different sized ulong/long. \
Consider adjusting Test hardware word size settings on the \
Hardware Implementation pane to match your compiler word sizes as \
defined in limits.h of the compiler. Alternatively, you can \
select the Test hardware is the same as production hardware option and \
select the Enable portable word sizes option on the Code Generation > \
Verification pane for ERT based targets, which will disable the \
preprocessor word size checks.
#endif

#include "dspsrt_rt.h"

extern const real_T rtCP_pooled_nIocLRPodjDL[23];
extern const real_T rtCP_pooled_bwuCSJqiOMer[23];
extern const real_T rtCP_pooled_MjyCw59EyLgU[23];
extern const real_T rtCP_pooled_YzIXNQZGPADW[18];
extern const real_T rtCP_pooled_lJjXNaOidmpj[18];
extern const real_T rtCP_pooled_w7Je9psON9Q9[18];
extern const real_T rtCP_pooled_dpPmUfLjZtph[18];
extern const real_T rtCP_pooled_ZdjnSNukVqpD[18];
extern const real_T rtCP_pooled_Itpco8270N5b[18];
extern const real_T rtCP_pooled_7FqFkjVt5Hv8[17];
extern const real_T rtCP_pooled_vh2WycdTMeOP[17];
extern const real_T rtCP_pooled_HnMZ7d42cnJq[17];
extern const real_T rtCP_pooled_LueW59G2iRxn[4];
extern const real_T rtCP_pooled_KhyfO7S85Pb8[4];
extern const real_T rtCP_pooled_v7fw8zYuNwmI[3];
extern const real_T rtCP_pooled_sk57fotqG820[3];
extern const real_T rtCP_pooled_zfw4kV9MECNv[7];
extern const real_T rtCP_pooled_OgQvreK8jZmT[7];
extern const real_T rtCP_pooled_UPpa7koQnKkd[8];
extern const real_T rtCP_pooled_s7mo8dyiydyd[8];
extern const real_T rtCP_pooled_EBaPAl3VUeDR[25];
extern const real_T rtCP_pooled_X2ZJn1579WIA[25];
extern const real_T rtCP_pooled_uyPqR3CErLvC[8];
extern const real_T rtCP_pooled_9ppnzkcw0g5y[10];
extern const real_T rtCP_pooled_fGDE8wb2BrH7[10];
extern const real_T rtCP_pooled_ZkXrYCVupUAp[13];
extern const real_T rtCP_pooled_U9eNJOPRFQs5[13];
extern const real_T rtCP_pooled_MLk1Uh7ccGQz[10];
extern const real_T rtCP_pooled_lrQs9L9cWbQc[10];
extern const real_T rtCP_pooled_KedrAFbxuQ9I[10];
extern const real_T rtCP_pooled_okR2QqInMvqy[13];
extern const real_T rtCP_pooled_Ck8vVx7ltt1J[13];
extern const real_T rtCP_pooled_BNwxszvilIxQ[13];
extern const real_T rtCP_pooled_cUr98OGx4rXu[13];
extern const real32_T rtCP_pooled_M20aim68GEwr[11];
extern const real32_T rtCP_pooled_Y8gZi02MH8YZ[11];
extern const real32_T rtCP_pooled_HRBPu49b6v0k[144];
extern const real32_T rtCP_pooled_6PqvpyFOLbmZ[12];
extern const real32_T rtCP_pooled_IwdPaJo4o6IM[12];
extern const real32_T rtCP_pooled_6fWoDGJ0Aqm3[4];
extern const real32_T rtCP_pooled_CVdouYPHAoBk[4];
extern const real32_T rtCP_pooled_p5fEQTSkzB5U[4];
extern const real32_T rtCP_pooled_w7cfwOLxr3KM[4];
extern const real32_T rtCP_pooled_AAQXC2eMx9Lf[19];
extern const real32_T rtCP_pooled_vJdQ44Y1Z0gX[19];
extern const real32_T rtCP_pooled_lT3mKtIsEH4I[13];
extern const real32_T rtCP_pooled_xDxzO6y7PK28[13];
extern const real32_T rtCP_pooled_bZ1QsEMDBIvd[9];
extern const real32_T rtCP_pooled_2WWrO4UrA2qk[9];
extern const real32_T rtCP_pooled_RyRsiBfoGMAr[17];
extern const real32_T rtCP_pooled_zu7i5dZhq6Tn[18];
extern const real32_T rtCP_pooled_p8zii2QMuPHt[18];
extern const real32_T rtCP_pooled_Q2fSY1i6Ee07[20];
extern const real32_T rtCP_pooled_Mh4919xuxMLp[20];
extern const real32_T rtCP_pooled_fO89yaSa6NUZ[21];
extern const real32_T rtCP_pooled_E3DbjmYX12l9[21];
extern const real32_T rtCP_pooled_tw16tYYx2ecB[21];
extern const real32_T rtCP_pooled_Y1cPDYRzaj44[2];
extern const real32_T rtCP_pooled_ioXNljU9WJAv[2];
extern const real32_T rtCP_pooled_Tn653H7xh9aS[2];
extern const real32_T rtCP_pooled_cBS1Xf8HQ2h5[2];
extern const real32_T rtCP_pooled_WFCVlvdWAr4J[2];
extern const real32_T rtCP_pooled_IyU6HeuljsK4[2];
extern const real32_T rtCP_pooled_iY2EB17bJzrh[2];
extern const real32_T rtCP_pooled_SYnLK3SGZpQa[378];
extern const real32_T rtCP_pooled_XeAVPziI7tPW[14];
extern const real32_T rtCP_pooled_UnOpWBsW931w[27];
extern const real32_T rtCP_pooled_4bMCNQGDipSP[26];
extern const real32_T rtCP_pooled_8ep6DxVmBpzA[26];
extern const real32_T rtCP_pooled_NjXBob3q6xU2[26];
extern const real32_T rtCP_pooled_Nh0WHoLZAsIc[26];
extern const real32_T rtCP_pooled_ooX1kyunZydr[26];
extern const real32_T rtCP_pooled_Aomb0xTEgHkT[546];
extern const real32_T rtCP_pooled_gs4U3nviZ6K3[26];
extern const real32_T rtCP_pooled_pcMDSFhkFP2i[26];
extern const real32_T rtCP_pooled_KASxH5Sr5KmC[13];
extern const real32_T rtCP_pooled_2JEqsoXKuy8q[13];
extern const real32_T rtCP_pooled_QBYAwNweQMWq[546];
extern const real32_T rtCP_pooled_M5Uku6K3BAG5[546];
extern const real32_T rtCP_pooled_dMlxfcA1KJYS[273];
extern const real32_T rtCP_pooled_jy4ltnCz65VB[546];
extern const real32_T rtCP_pooled_Zxei0dklbSnb[546];
extern const real32_T rtCP_pooled_gQm2AuWFO2sz[546];
extern const real32_T rtCP_pooled_2V4xxT2n5mIg[546];
extern const real32_T rtCP_pooled_P0H6IJKnGXOE[546];
extern const real32_T rtCP_pooled_NjyEYlGePJHa[26];
extern const real32_T rtCP_pooled_FsGqnxFjz6tC[26];
extern const real32_T rtCP_pooled_pSBMCT3ODKqo[25];
extern const real32_T rtCP_pooled_NU3ROv5nqF1K[25];
extern const real32_T rtCP_pooled_XKvI0ZYOJyL8[25];
extern const real32_T rtCP_pooled_ryuubQbcXhrj[25];
extern const real32_T rtCP_pooled_S5KwmpGDlhxy[25];
extern const real32_T rtCP_pooled_AcJFP2ZBTHMX[25];
extern const real32_T rtCP_pooled_SLbdxBuinUJt[25];
extern const real32_T rtCP_pooled_uWoBKQh5P8dx[25];
extern const real32_T rtCP_pooled_cBie5jftMYAD[25];
extern const real32_T rtCP_pooled_eSKRDyvXjH9a[25];
extern const real32_T rtCP_pooled_P04eHHX8kd0z[14];
extern const real32_T rtCP_pooled_SRFqJVpurnoN[14];
extern const real32_T rtCP_pooled_I6NKx6m4nYuo[25];
extern const real32_T rtCP_pooled_OpuUaC9xbCgB[25];
extern const real32_T rtCP_pooled_lE46FTdqzVUz[25];
extern const real32_T rtCP_pooled_Kr1O5TjRW7Td[25];
extern const real32_T rtCP_pooled_4A6a1bFqdKDK[25];
extern const real32_T rtCP_pooled_yXbCrWwLRjX8[25];
extern const real32_T rtCP_pooled_x39dKH929qsA[25];
extern const real32_T rtCP_pooled_NLl1B9gBogny[25];
extern const real32_T rtCP_pooled_pFo0QefY4FZp[25];
extern const real32_T rtCP_pooled_2XNXFX63XjO8[25];
extern const real32_T rtCP_pooled_ac8RdtIByeqa[25];
extern const real32_T rtCP_pooled_pczjZF0uKeY4[25];
extern const real32_T rtCP_pooled_2EqofHlQ3mGr[25];
extern const real32_T rtCP_pooled_lAppbhSF50Wf[25];
extern const real32_T rtCP_pooled_3aBTnwlQUmcC[25];
extern const real32_T rtCP_pooled_Qico1pMO1E2o[25];
extern const real32_T rtCP_pooled_7n0gHv4p9oWM[25];
extern const real32_T rtCP_pooled_5k4gKsk2Q0Pz[25];
extern const real32_T rtCP_pooled_ssIXypaTiB9h[25];
extern const real32_T rtCP_pooled_yuxvvtkwKLPo[300];
extern const real32_T rtCP_pooled_N2v2AV3Nnkq4[30];
extern const real32_T rtCP_pooled_3eOg1S1Nyn2F[10];
extern const real32_T rtCP_pooled_O6kKDBrWHLwj[273];
extern const real32_T rtCP_pooled_OclDxD28i4LE[273];
extern const real32_T rtCP_pooled_l74PnTv08O09[546];
extern const real32_T rtCP_pooled_2phcRbWpiRDg[26];
extern const real32_T rtCP_pooled_YVJFBUyHGq3F[26];
extern const real32_T rtCP_pooled_IR8EQShR1KoK[49];
extern const real32_T rtCP_pooled_p3RU44cieFlb[49];
extern const real32_T rtCP_pooled_sSYWDbjWjZlk[26];
extern const real32_T rtCP_pooled_SN1YhUjyGbF9[273];
extern const real32_T rtCP_pooled_fjOrdj6bEvkh[26];
extern const real32_T rtCP_pooled_1jzBPXyeR1UO[13];
extern const real32_T rtCP_pooled_AJLO1MJLE5vg[13];
extern const real32_T rtCP_pooled_DU8IWwsTXr7z[13];
extern const real32_T rtCP_pooled_57TTseB1D0sp[21];
extern const real32_T rtCP_pooled_K1VLFIZDkJvG[9];
extern const real32_T rtCP_pooled_cYXDgLZI9pXk[9];
extern const real32_T rtCP_pooled_T7POCD5Zco99[26];
extern const real32_T rtCP_pooled_SjmzHxrJDeUy[25];
extern const real32_T rtCP_pooled_4KJ522w66FMg[13];
extern const real32_T rtCP_pooled_QNQFbq4Br2M0[10];
extern const real32_T rtCP_pooled_nfQefKuVFvKy[10];
extern const real32_T rtCP_pooled_suMS29ewGYHU[13];
extern const real32_T rtCP_pooled_xF8oriKtbxxB[13];
extern const real32_T rtCP_pooled_lSp0cmA4Tksx[13];
extern const real32_T rtCP_pooled_TwPsjN3cmtTl[13];
extern const real32_T rtCP_pooled_8aGqGfju8Xp6[10];
extern const real32_T rtCP_pooled_DXUNpkEHB4ll[13];
extern const real32_T rtCP_pooled_N4AVkZsnO9IM[11];
extern const real32_T rtCP_pooled_iLTgXHkFxVyq[9];
extern const uint32_T rtCP_pooled_QnXXFDXve5GX[2];
extern const uint32_T rtCP_pooled_z2bTg4rX81t4[2];
extern const uint32_T rtCP_pooled_JBWt8Yjsn8e6[2];
extern const uint32_T rtCP_pooled_iq4iS455eDLr[2];
extern const uint32_T rtCP_pooled_gfvBWkz9Y93H[2];
extern const uint32_T rtCP_pooled_2yqPo1KPBgB0[2];
extern const uint32_T rtCP_pooled_Y8htestvgG7l[2];
extern const uint8_T rtCP_pooled_2a92vWH5IVau[8];
extern const uint8_T rtCP_pooled_e6HU8n7YauPz;

#define rtCP_AD1_tableData             rtCP_pooled_nIocLRPodjDL
#define rtCP_AD1_bp01Data              rtCP_pooled_bwuCSJqiOMer
#define rtCP_AD2_tableData             rtCP_pooled_nIocLRPodjDL
#define rtCP_AD2_bp01Data              rtCP_pooled_MjyCw59EyLgU
#define rtCP_ChgT3_ad_EcoTron1_tableDat rtCP_pooled_YzIXNQZGPADW
#define rtCP_ChgT3_ad_EcoTron1_bp01Data rtCP_pooled_lJjXNaOidmpj
#define rtCP_ChgT3_ad_PT1000_EcoTron1_t rtCP_pooled_w7Je9psON9Q9
#define rtCP_ChgT3_ad_PT1000_EcoTron1_b rtCP_pooled_dpPmUfLjZtph
#define rtCP_ChgT3_ad_tableData        rtCP_pooled_YzIXNQZGPADW
#define rtCP_ChgT3_ad_bp01Data         rtCP_pooled_ZdjnSNukVqpD
#define rtCP_ChgT3_ad_PT1000_tableData rtCP_pooled_w7Je9psON9Q9
#define rtCP_ChgT3_ad_PT1000_bp01Data  rtCP_pooled_Itpco8270N5b
#define rtCP_ChgT2_ad_EcoTron1_tableDat rtCP_pooled_YzIXNQZGPADW
#define rtCP_ChgT2_ad_EcoTron1_bp01Data rtCP_pooled_lJjXNaOidmpj
#define rtCP_ChgT2_ad_TR29_EcoTron1_tab rtCP_pooled_7FqFkjVt5Hv8
#define rtCP_ChgT2_ad_TR29_EcoTron1_bp0 rtCP_pooled_vh2WycdTMeOP
#define rtCP_ChgT2_ad_PT1000_EcoTron1_t rtCP_pooled_w7Je9psON9Q9
#define rtCP_ChgT2_ad_PT1000_EcoTron1_b rtCP_pooled_dpPmUfLjZtph
#define rtCP_ChgT2_ad_tableData        rtCP_pooled_YzIXNQZGPADW
#define rtCP_ChgT2_ad_bp01Data         rtCP_pooled_ZdjnSNukVqpD
#define rtCP_ChgT2_ad_TR29_tableData   rtCP_pooled_7FqFkjVt5Hv8
#define rtCP_ChgT2_ad_TR29_bp01Data    rtCP_pooled_HnMZ7d42cnJq
#define rtCP_ChgT2_ad_PT1000_tableData rtCP_pooled_w7Je9psON9Q9
#define rtCP_ChgT2_ad_PT1000_bp01Data  rtCP_pooled_Itpco8270N5b
#define rtCP_ChgT4_ad_EcoTron1_tableDat rtCP_pooled_YzIXNQZGPADW
#define rtCP_ChgT4_ad_EcoTron1_bp01Data rtCP_pooled_lJjXNaOidmpj
#define rtCP_ChgT4_ad_PT1000_EcoTron1_t rtCP_pooled_w7Je9psON9Q9
#define rtCP_ChgT4_ad_PT1000_EcoTron1_b rtCP_pooled_dpPmUfLjZtph
#define rtCP_ChgT4_ad_tableData        rtCP_pooled_YzIXNQZGPADW
#define rtCP_ChgT4_ad_bp01Data         rtCP_pooled_ZdjnSNukVqpD
#define rtCP_ChgT4_ad_PT1000_tableData rtCP_pooled_w7Je9psON9Q9
#define rtCP_ChgT4_ad_PT1000_bp01Data  rtCP_pooled_Itpco8270N5b
#define rtCP_ChgT1_ad_EcoTron1_tableDat rtCP_pooled_YzIXNQZGPADW
#define rtCP_ChgT1_ad_EcoTron1_bp01Data rtCP_pooled_lJjXNaOidmpj
#define rtCP_ChgT1_ad_TR29_EcoTron1_tab rtCP_pooled_7FqFkjVt5Hv8
#define rtCP_ChgT1_ad_TR29_EcoTron1_bp0 rtCP_pooled_vh2WycdTMeOP
#define rtCP_ChgT1_ad_PT1000_EcoTron1_t rtCP_pooled_w7Je9psON9Q9
#define rtCP_ChgT1_ad_PT1000_EcoTron1_b rtCP_pooled_dpPmUfLjZtph
#define rtCP_ChgT1_ad_tableData        rtCP_pooled_YzIXNQZGPADW
#define rtCP_ChgT1_ad_bp01Data         rtCP_pooled_ZdjnSNukVqpD
#define rtCP_ChgT1_ad_TR29_tableData   rtCP_pooled_7FqFkjVt5Hv8
#define rtCP_ChgT1_ad_TR29_bp01Data    rtCP_pooled_HnMZ7d42cnJq
#define rtCP_ChgT1_ad_PT1000_tableData rtCP_pooled_w7Je9psON9Q9
#define rtCP_ChgT1_ad_PT1000_bp01Data  rtCP_pooled_Itpco8270N5b
#define rtCP_BLR1_compActSpd2min3_table rtCP_pooled_LueW59G2iRxn
#define rtCP_BLR1_compActSpd2min3_bp01D rtCP_pooled_KhyfO7S85Pb8
#define rtCP_BLR1_compActSpd2min2_table rtCP_pooled_v7fw8zYuNwmI
#define rtCP_BLR1_compActSpd2min2_bp01D rtCP_pooled_sk57fotqG820
#define rtCP_BLR1_compActSpd2min1_table rtCP_pooled_LueW59G2iRxn
#define rtCP_BLR1_compActSpd2min1_bp01D rtCP_pooled_KhyfO7S85Pb8
#define rtCP_BLR1_compActSpd2min_tableD rtCP_pooled_v7fw8zYuNwmI
#define rtCP_BLR1_compActSpd2min_bp01Da rtCP_pooled_sk57fotqG820
#define rtCP_AD1_tableData_f           rtCP_pooled_nIocLRPodjDL
#define rtCP_AD1_bp01Data_l            rtCP_pooled_bwuCSJqiOMer
#define rtCP_AD2_tableData_e           rtCP_pooled_nIocLRPodjDL
#define rtCP_AD2_bp01Data_b            rtCP_pooled_MjyCw59EyLgU
#define rtCP_Diff_Bms_Tem_Pwm_left_tabl rtCP_pooled_zfw4kV9MECNv
#define rtCP_Diff_Bms_Tem_Pwm_left_bp01 rtCP_pooled_OgQvreK8jZmT
#define rtCP_Diff_Bms_Tem_Pwm_right_tab rtCP_pooled_UPpa7koQnKkd
#define rtCP_Diff_Bms_Tem_Pwm_right_bp0 rtCP_pooled_s7mo8dyiydyd
#define rtCP_Diff_Bms_Tem_Pwm_left_ta_p rtCP_pooled_UPpa7koQnKkd
#define rtCP_Diff_Bms_Tem_Pwm_left_bp_e rtCP_pooled_s7mo8dyiydyd
#define rtCP_HighVolTP_Vol1_tableData  rtCP_pooled_EBaPAl3VUeDR
#define rtCP_HighVolTP_Vol1_bp01Data   rtCP_pooled_X2ZJn1579WIA
#define rtCP_HighVolTP_Vol_tableData   rtCP_pooled_EBaPAl3VUeDR
#define rtCP_HighVolTP_Vol_bp01Data    rtCP_pooled_X2ZJn1579WIA
#define rtCP_HighVolTP_Vol1_tableData_g rtCP_pooled_EBaPAl3VUeDR
#define rtCP_HighVolTP_Vol1_bp01Data_j rtCP_pooled_X2ZJn1579WIA
#define rtCP_HighVolTP_Vol_tableData_a rtCP_pooled_EBaPAl3VUeDR
#define rtCP_HighVolTP_Vol_bp01Data_a  rtCP_pooled_X2ZJn1579WIA
#define rtCP_Diff_Dc_Tem_Pwm_tableData rtCP_pooled_uyPqR3CErLvC
#define rtCP_Diff_Dc_Tem_Pwm_bp01Data  rtCP_pooled_s7mo8dyiydyd
#define rtCP_Diff_Dc_Tem_Pwm_tableData_ rtCP_pooled_UPpa7koQnKkd
#define rtCP_Diff_Dc_Tem_Pwm_bp01Data_d rtCP_pooled_s7mo8dyiydyd
#define rtCP_Diff_Em_Tem_Pwm_tableData rtCP_pooled_UPpa7koQnKkd
#define rtCP_Diff_Em_Tem_Pwm_bp01Data  rtCP_pooled_s7mo8dyiydyd
#define rtCP_Diff_Mcu_Tem_Pwm_tableData rtCP_pooled_UPpa7koQnKkd
#define rtCP_Diff_Mcu_Tem_Pwm_bp01Data rtCP_pooled_s7mo8dyiydyd
#define rtCP_HighVolTP_Vol1_tableData_f rtCP_pooled_EBaPAl3VUeDR
#define rtCP_HighVolTP_Vol1_bp01Data_d rtCP_pooled_X2ZJn1579WIA
#define rtCP_HighVolTP_Vol1_tableData_o rtCP_pooled_EBaPAl3VUeDR
#define rtCP_HighVolTP_Vol1_bp01Data_dp rtCP_pooled_X2ZJn1579WIA
#define rtCP_RateReq_tableData         rtCP_pooled_9ppnzkcw0g5y
#define rtCP_RateReq_bp01Data          rtCP_pooled_fGDE8wb2BrH7
#define rtCP_RateReq_tableData_c       rtCP_pooled_9ppnzkcw0g5y
#define rtCP_RateReq_bp01Data_k        rtCP_pooled_fGDE8wb2BrH7
#define rtCP_Rate1_tableData           rtCP_pooled_ZkXrYCVupUAp
#define rtCP_Rate1_bp01Data            rtCP_pooled_U9eNJOPRFQs5
#define rtCP_RateReq_tableData_a       rtCP_pooled_MLk1Uh7ccGQz
#define rtCP_RateReq_bp01Data_g        rtCP_pooled_fGDE8wb2BrH7
#define rtCP_RateReq_tableData_df      rtCP_pooled_lrQs9L9cWbQc
#define rtCP_RateReq_bp01Data_gj       rtCP_pooled_fGDE8wb2BrH7
#define rtCP_RateReq_tableData_fj      rtCP_pooled_KedrAFbxuQ9I
#define rtCP_RateReq_bp01Data_p        rtCP_pooled_fGDE8wb2BrH7
#define rtCP_RateReq_tableData_b       rtCP_pooled_MLk1Uh7ccGQz
#define rtCP_RateReq_bp01Data_f        rtCP_pooled_fGDE8wb2BrH7
#define rtCP_RateReq_tableData_nm      rtCP_pooled_MLk1Uh7ccGQz
#define rtCP_RateReq_bp01Data_c        rtCP_pooled_fGDE8wb2BrH7
#define rtCP_RateReq_tableData_i       rtCP_pooled_lrQs9L9cWbQc
#define rtCP_RateReq_bp01Data_b        rtCP_pooled_fGDE8wb2BrH7
#define rtCP_RateReq_tableData_k       rtCP_pooled_KedrAFbxuQ9I
#define rtCP_RateReq_bp01Data_m        rtCP_pooled_fGDE8wb2BrH7
#define rtCP_Rate1_tableData_n         rtCP_pooled_okR2QqInMvqy
#define rtCP_Rate1_bp01Data_k          rtCP_pooled_U9eNJOPRFQs5
#define rtCP_Rate1_tableData_d         rtCP_pooled_Ck8vVx7ltt1J
#define rtCP_Rate1_bp01Data_d          rtCP_pooled_U9eNJOPRFQs5
#define rtCP_Rate1_tableData_b         rtCP_pooled_BNwxszvilIxQ
#define rtCP_Rate1_bp01Data_f          rtCP_pooled_U9eNJOPRFQs5
#define rtCP_Rate1_tableData_e         rtCP_pooled_cUr98OGx4rXu
#define rtCP_Rate1_bp01Data_m          rtCP_pooled_U9eNJOPRFQs5
#define rtCP_RateReq_tableData_o       rtCP_pooled_MLk1Uh7ccGQz
#define rtCP_RateReq_bp01Data_pj       rtCP_pooled_fGDE8wb2BrH7
#define rtCP_RateReq_tableData_bx      rtCP_pooled_lrQs9L9cWbQc
#define rtCP_RateReq_bp01Data_a        rtCP_pooled_fGDE8wb2BrH7
#define rtCP_RateReq_tableData_l       rtCP_pooled_KedrAFbxuQ9I
#define rtCP_RateReq_bp01Data_kc       rtCP_pooled_fGDE8wb2BrH7
#define rtCP_Rate1_tableData_nc        rtCP_pooled_okR2QqInMvqy
#define rtCP_Rate1_bp01Data_a          rtCP_pooled_U9eNJOPRFQs5
#define rtCP_Rate1_tableData_c         rtCP_pooled_Ck8vVx7ltt1J
#define rtCP_Rate1_bp01Data_fx         rtCP_pooled_U9eNJOPRFQs5
#define rtCP_Rate1_tableData_f         rtCP_pooled_BNwxszvilIxQ
#define rtCP_Rate1_bp01Data_b          rtCP_pooled_U9eNJOPRFQs5
#define rtCP_Rate1_tableData_i         rtCP_pooled_cUr98OGx4rXu
#define rtCP_Rate1_bp01Data_fd         rtCP_pooled_U9eNJOPRFQs5
#define rtCP_Rate1_tableData_c0        rtCP_pooled_ZkXrYCVupUAp
#define rtCP_Rate1_bp01Data_p          rtCP_pooled_U9eNJOPRFQs5
#define rtCP_RateReq_tableData_p       rtCP_pooled_MLk1Uh7ccGQz
#define rtCP_RateReq_bp01Data_e2       rtCP_pooled_fGDE8wb2BrH7
#define rtCP_RateReq_tableData_lb      rtCP_pooled_lrQs9L9cWbQc
#define rtCP_RateReq_bp01Data_l        rtCP_pooled_fGDE8wb2BrH7
#define rtCP_Rate1_tableData_a         rtCP_pooled_okR2QqInMvqy
#define rtCP_Rate1_bp01Data_fv         rtCP_pooled_U9eNJOPRFQs5
#define rtCP_Rate1_tableData_k         rtCP_pooled_Ck8vVx7ltt1J
#define rtCP_Rate1_bp01Data_ki         rtCP_pooled_U9eNJOPRFQs5
#define rtCP_Rate1_tableData_nc2       rtCP_pooled_BNwxszvilIxQ
#define rtCP_Rate1_bp01Data_n          rtCP_pooled_U9eNJOPRFQs5
#define rtCP_Rate1_tableData_l         rtCP_pooled_cUr98OGx4rXu
#define rtCP_Rate1_bp01Data_e          rtCP_pooled_U9eNJOPRFQs5
#define rtCP_RateReq_tableData_la      rtCP_pooled_MLk1Uh7ccGQz
#define rtCP_RateReq_bp01Data_d        rtCP_pooled_fGDE8wb2BrH7
#define rtCP_RateReq_tableData_ka      rtCP_pooled_lrQs9L9cWbQc
#define rtCP_RateReq_bp01Data_dq       rtCP_pooled_fGDE8wb2BrH7
#define rtCP_Rate1_tableData_b4        rtCP_pooled_Ck8vVx7ltt1J
#define rtCP_Rate1_bp01Data_de         rtCP_pooled_U9eNJOPRFQs5
#define rtCP_Rate1_tableData_fm        rtCP_pooled_BNwxszvilIxQ
#define rtCP_Rate1_bp01Data_kz         rtCP_pooled_U9eNJOPRFQs5
#define rtCP_Rate1_tableData_m         rtCP_pooled_cUr98OGx4rXu
#define rtCP_Rate1_bp01Data_nj         rtCP_pooled_U9eNJOPRFQs5
#define rtCP_Rate1_tableData_n0        rtCP_pooled_okR2QqInMvqy
#define rtCP_Rate1_bp01Data_l          rtCP_pooled_U9eNJOPRFQs5
#define rtCP_Rate1_tableData_o         rtCP_pooled_okR2QqInMvqy
#define rtCP_Rate1_bp01Data_mc         rtCP_pooled_U9eNJOPRFQs5
#define rtCP_Rate1_tableData_h         rtCP_pooled_Ck8vVx7ltt1J
#define rtCP_Rate1_bp01Data_au         rtCP_pooled_U9eNJOPRFQs5
#define rtCP_Rate1_tableData_ov        rtCP_pooled_BNwxszvilIxQ
#define rtCP_Rate1_bp01Data_j          rtCP_pooled_U9eNJOPRFQs5
#define rtCP_Rate1_tableData_j         rtCP_pooled_cUr98OGx4rXu
#define rtCP_Rate1_bp01Data_c          rtCP_pooled_U9eNJOPRFQs5
#define rtCP_chr_kp_tableData          rtCP_pooled_M20aim68GEwr
#define rtCP_chr_kp_bp01Data           rtCP_pooled_Y8gZi02MH8YZ
#define rtCP_SOCCellMaxTCur_NCM2_tableD rtCP_pooled_HRBPu49b6v0k
#define rtCP_SOCCellMaxTCur_NCM2_bp01Da rtCP_pooled_6PqvpyFOLbmZ
#define rtCP_SOCCellMaxTCur_NCM2_bp02Da rtCP_pooled_IwdPaJo4o6IM
#define rtCP_SOCCellMaxTCur_NCM1_tableD rtCP_pooled_HRBPu49b6v0k
#define rtCP_SOCCellMaxTCur_NCM1_bp01Da rtCP_pooled_6PqvpyFOLbmZ
#define rtCP_SOCCellMaxTCur_NCM1_bp02Da rtCP_pooled_IwdPaJo4o6IM
#define rtCP_SOCCellMinTCur_LFP4_tableD rtCP_pooled_6fWoDGJ0Aqm3
#define rtCP_SOCCellMinTCur_LFP4_bp01Da rtCP_pooled_CVdouYPHAoBk
#define rtCP_SOCCellMinTCur_LFP5_tableD rtCP_pooled_p5fEQTSkzB5U
#define rtCP_SOCCellMinTCur_LFP5_bp01Da rtCP_pooled_w7cfwOLxr3KM
#define rtCP_SInVC_LowVolTPSnsr1_P_cal_ rtCP_pooled_AAQXC2eMx9Lf
#define rtCP_SInVC_LowVolTPSnsr1_P_ca_p rtCP_pooled_vJdQ44Y1Z0gX
#define rtCP_SInVC_LowVolTPSnsr1_P_ca_l rtCP_pooled_AAQXC2eMx9Lf
#define rtCP_SInVC_LowVolTPSnsr1_P_ca_m rtCP_pooled_vJdQ44Y1Z0gX
#define rtCP_KEYON_ocv1_tableData      rtCP_pooled_lT3mKtIsEH4I
#define rtCP_KEYON_ocv1_bp01Data       rtCP_pooled_xDxzO6y7PK28
#define rtCP_KEYON_ocv1_tableData_j    rtCP_pooled_bZ1QsEMDBIvd
#define rtCP_KEYON_ocv1_bp01Data_d     rtCP_pooled_2WWrO4UrA2qk
#define rtCP_ExhTSnsr2_bp01Data        rtCP_pooled_RyRsiBfoGMAr
#define rtCP_ExhTSnsr1_bp01Data        rtCP_pooled_RyRsiBfoGMAr
#define rtCP_H_Fuel_BatOutTemp_1_tableD rtCP_pooled_zu7i5dZhq6Tn
#define rtCP_H_Fuel_BatOutTemp_1_bp01Da rtCP_pooled_p8zii2QMuPHt
#define rtCP_H_Fuel_RAInTemp_1_tableDat rtCP_pooled_zu7i5dZhq6Tn
#define rtCP_H_Fuel_RAInTemp_1_bp01Data rtCP_pooled_p8zii2QMuPHt
#define rtCP_SINVC_Press_Snsr1_1_tableD rtCP_pooled_Q2fSY1i6Ee07
#define rtCP_SINVC_Press_Snsr1_1_bp01Da rtCP_pooled_Mh4919xuxMLp
#define rtCP_SINVC_Press_Snsr2_1_tableD rtCP_pooled_Q2fSY1i6Ee07
#define rtCP_SINVC_Press_Snsr2_1_bp01Da rtCP_pooled_Mh4919xuxMLp
#define rtCP_H_Fuel_BatInTemp_1_tableDa rtCP_pooled_zu7i5dZhq6Tn
#define rtCP_H_Fuel_BatInTemp_1_bp01Dat rtCP_pooled_p8zii2QMuPHt
#define rtCP_H_Fuel_RAOutTemp_1_tableDa rtCP_pooled_zu7i5dZhq6Tn
#define rtCP_H_Fuel_RAOutTemp_1_bp01Dat rtCP_pooled_p8zii2QMuPHt
#define rtCP_CrossDetLine_40km_Cmd1_tab rtCP_pooled_fO89yaSa6NUZ
#define rtCP_CrossDetLine_40km_Cmd1_bp0 rtCP_pooled_E3DbjmYX12l9
#define rtCP_CrossDetLine_40km_Cmd2_tab rtCP_pooled_tw16tYYx2ecB
#define rtCP_CrossDetLine_40km_Cmd2_bp0 rtCP_pooled_E3DbjmYX12l9
#define rtCP_MCU1_SpdMax_limit_tableDat rtCP_pooled_Y1cPDYRzaj44
#define rtCP_MCU1_SpdMax_limit_bp01Data rtCP_pooled_ioXNljU9WJAv
#define rtCP_MCU1_SpdMax_limit_tableD_a rtCP_pooled_Y1cPDYRzaj44
#define rtCP_MCU1_SpdMax_limit_bp01Da_h rtCP_pooled_Tn653H7xh9aS
#define rtCP_MCU1_SpdMax_limit_tableD_n rtCP_pooled_Y1cPDYRzaj44
#define rtCP_MCU1_SpdMax_limit_bp01Da_l rtCP_pooled_cBS1Xf8HQ2h5
#define rtCP_MCU2_SpdMax_limit_tableDat rtCP_pooled_Y1cPDYRzaj44
#define rtCP_MCU2_SpdMax_limit_bp01Data rtCP_pooled_WFCVlvdWAr4J
#define rtCP_MCU2_SpdMax_limit_tableD_i rtCP_pooled_Y1cPDYRzaj44
#define rtCP_MCU2_SpdMax_limit_bp01Da_f rtCP_pooled_IyU6HeuljsK4
#define rtCP_MCU2_SpdMax_limit_tableD_d rtCP_pooled_Y1cPDYRzaj44
#define rtCP_MCU2_SpdMax_limit_bp01Da_p rtCP_pooled_iY2EB17bJzrh
#define rtCP_MCU3_SpdMax_limit_tableDat rtCP_pooled_Y1cPDYRzaj44
#define rtCP_MCU3_SpdMax_limit_bp01Data rtCP_pooled_WFCVlvdWAr4J
#define rtCP_MCU3_SpdMax_limit_tableD_l rtCP_pooled_Y1cPDYRzaj44
#define rtCP_MCU3_SpdMax_limit_bp01Da_f rtCP_pooled_IyU6HeuljsK4
#define rtCP_MCU3_SpdMax_limit_tableD_o rtCP_pooled_Y1cPDYRzaj44
#define rtCP_MCU3_SpdMax_limit_bp01Da_l rtCP_pooled_iY2EB17bJzrh
#define rtCP_MCU4_SpdMax_limit_tableDat rtCP_pooled_Y1cPDYRzaj44
#define rtCP_MCU4_SpdMax_limit_bp01Data rtCP_pooled_ioXNljU9WJAv
#define rtCP_MCU4_SpdMax_limit_tableD_c rtCP_pooled_Y1cPDYRzaj44
#define rtCP_MCU4_SpdMax_limit_bp01Da_j rtCP_pooled_Tn653H7xh9aS
#define rtCP_MCU4_SpdMax_limit_tableD_n rtCP_pooled_Y1cPDYRzaj44
#define rtCP_MCU4_SpdMax_limit_bp01Da_m rtCP_pooled_cBS1Xf8HQ2h5
#define rtCP_Effi_MAP_1_tableData      rtCP_pooled_SYnLK3SGZpQa
#define rtCP_Effi_MAP_1_bp01Data       rtCP_pooled_XeAVPziI7tPW
#define rtCP_Effi_MAP_1_bp02Data       rtCP_pooled_UnOpWBsW931w
#define rtCP_Effi_MAP_2_tableData      rtCP_pooled_SYnLK3SGZpQa
#define rtCP_Effi_MAP_2_bp01Data       rtCP_pooled_XeAVPziI7tPW
#define rtCP_Effi_MAP_2_bp02Data       rtCP_pooled_UnOpWBsW931w
#define rtCP_MCU2_MapD_260kw7_tableData rtCP_pooled_4bMCNQGDipSP
#define rtCP_MCU2_MapD_260kw7_bp01Data rtCP_pooled_8ep6DxVmBpzA
#define rtCP_JIangzao_MAP_0519C1_tableD rtCP_pooled_NjXBob3q6xU2
#define rtCP_JIangzao_MAP_0519C1_bp01Da rtCP_pooled_8ep6DxVmBpzA
#define rtCP_MCU2_MapD_260kw3_tableData rtCP_pooled_4bMCNQGDipSP
#define rtCP_MCU2_MapD_260kw3_bp01Data rtCP_pooled_8ep6DxVmBpzA
#define rtCP_MCU2_MapLimit_15km1_tableD rtCP_pooled_Nh0WHoLZAsIc
#define rtCP_MCU2_MapLimit_15km1_bp01Da rtCP_pooled_8ep6DxVmBpzA
#define rtCP_MCU3_MapR_260kw_tableData rtCP_pooled_ooX1kyunZydr
#define rtCP_MCU3_MapR_260kw_bp01Data  rtCP_pooled_8ep6DxVmBpzA
#define rtCP_MCU2_MapD_260kw_tableData rtCP_pooled_4bMCNQGDipSP
#define rtCP_MCU2_MapD_260kw_bp01Data  rtCP_pooled_8ep6DxVmBpzA
#define rtCP_JIangzao_MAP_0519C_tableDa rtCP_pooled_NjXBob3q6xU2
#define rtCP_JIangzao_MAP_0519C_bp01Dat rtCP_pooled_8ep6DxVmBpzA
#define rtCP_MCU2_MapD_260kw1_tableData rtCP_pooled_4bMCNQGDipSP
#define rtCP_MCU2_MapD_260kw1_bp01Data rtCP_pooled_8ep6DxVmBpzA
#define rtCP_MCU2_MapLimit_15km_tableDa rtCP_pooled_Nh0WHoLZAsIc
#define rtCP_MCU2_MapLimit_15km_bp01Dat rtCP_pooled_8ep6DxVmBpzA
#define rtCP_MCU2_MapR_260kw_tableData rtCP_pooled_ooX1kyunZydr
#define rtCP_MCU2_MapR_260kw_bp01Data  rtCP_pooled_8ep6DxVmBpzA
#define rtCP_MCU1_D_42_Sport_1205A_tabl rtCP_pooled_Aomb0xTEgHkT
#define rtCP_MCU2_SpdMax_85km1_tableDat rtCP_pooled_gs4U3nviZ6K3
#define rtCP_MCU2_SpdMax_85km1_bp01Data rtCP_pooled_8ep6DxVmBpzA
#define rtCP_MCU2_SpdMax_80km_tableData rtCP_pooled_pcMDSFhkFP2i
#define rtCP_MCU2_SpdMax_80km_bp01Data rtCP_pooled_8ep6DxVmBpzA
#define rtCP_MCU2_MapD_260kw_60_tableDa rtCP_pooled_KASxH5Sr5KmC
#define rtCP_MCU2_MapD_260kw_60_bp01Dat rtCP_pooled_2JEqsoXKuy8q
#define rtCP_Spd_Limit85km_Max1_tableDa rtCP_pooled_QBYAwNweQMWq
#define rtCP_Spd_Limit80km_Max_tableDat rtCP_pooled_M5Uku6K3BAG5
#define rtCP_MCU1_4MapD_Torque_60km_250 rtCP_pooled_dMlxfcA1KJYS
#define rtCP_MCU1_4MapD_Torque_60km_2_m rtCP_pooled_E3DbjmYX12l9
#define rtCP_MCU1_4MapD_Torque_60km_2_b rtCP_pooled_2JEqsoXKuy8q
#define rtCP_MCU1_4MapD_Torque6_35_Spor rtCP_pooled_jy4ltnCz65VB
#define rtCP_MCU4_D_42_Sport_1205A_tabl rtCP_pooled_Zxei0dklbSnb
#define rtCP_MCU1_4_D_TRQ_0520_ECO_2502 rtCP_pooled_gQm2AuWFO2sz
#define rtCP_MCU1_4_D_TRQ_0520_ECO_1220 rtCP_pooled_2V4xxT2n5mIg
#define rtCP_MCU1_4MapD_Torque_1_tableD rtCP_pooled_P0H6IJKnGXOE
#define rtCP_Noise_Reduce_pwrLimit_Tabl rtCP_pooled_NjyEYlGePJHa
#define rtCP_Noise_Reduce_pwrLimit_Ta_i rtCP_pooled_8ep6DxVmBpzA
#define rtCP_MCU2_MapD_170_tableData   rtCP_pooled_FsGqnxFjz6tC
#define rtCP_MCU2_MapD_170_bp01Data    rtCP_pooled_8ep6DxVmBpzA
#define rtCP_Slid_Mot3_OuBiao_1218_tabl rtCP_pooled_pSBMCT3ODKqo
#define rtCP_Slid_Mot4_OuBiao_1218_tabl rtCP_pooled_NU3ROv5nqF1K
#define rtCP_Slid_Mot3_OuBiao_1218_ta_l rtCP_pooled_XKvI0ZYOJyL8
#define rtCP_Slid_Mot4_OuBiao_1218_ta_m rtCP_pooled_ryuubQbcXhrj
#define rtCP_Slid_Mot3_OuBiao_1218_ta_i rtCP_pooled_S5KwmpGDlhxy
#define rtCP_Slid_Mot4_OuBiao_1218_ta_d rtCP_pooled_AcJFP2ZBTHMX
#define rtCP_Brk_Normal2_tableData     rtCP_pooled_SLbdxBuinUJt
#define rtCP_Brk_Normal3_tableData     rtCP_pooled_SLbdxBuinUJt
#define rtCP_Brk_Eco_tableData         rtCP_pooled_uWoBKQh5P8dx
#define rtCP_Brk_Eco2_tableData        rtCP_pooled_cBie5jftMYAD
#define rtCP_Brk_Eco1_tableData        rtCP_pooled_eSKRDyvXjH9a
#define rtCP_SlidRen_TotalPwr_tableData rtCP_pooled_P04eHHX8kd0z
#define rtCP_SlidRen_TotalPwr_bp01Data rtCP_pooled_SRFqJVpurnoN
#define rtCP_Slid_AUS_68T1_tableData   rtCP_pooled_I6NKx6m4nYuo
#define rtCP_Slid_5_tableData          rtCP_pooled_OpuUaC9xbCgB
#define rtCP_Slid_4_tableData          rtCP_pooled_lE46FTdqzVUz
#define rtCP_Slid_AUS_68T_2_tableData  rtCP_pooled_Kr1O5TjRW7Td
#define rtCP_Slid_AUS_68T_tableData    rtCP_pooled_I6NKx6m4nYuo
#define rtCP_Slid_3_tableData          rtCP_pooled_4A6a1bFqdKDK
#define rtCP_Slid_New_Map_0205B_tableDa rtCP_pooled_yXbCrWwLRjX8
#define rtCP_Slid_2_tableData          rtCP_pooled_x39dKH929qsA
#define rtCP_Slid_Mot3_280kw_OuBiao_122 rtCP_pooled_NLl1B9gBogny
#define rtCP_Slid_Mot4_280kw_OuBiao_122 rtCP_pooled_pFo0QefY4FZp
#define rtCP_Slid_Mot3_190kw_OuBiao_122 rtCP_pooled_2XNXFX63XjO8
#define rtCP_Slid_Mot4_190kw_OuBiao_122 rtCP_pooled_ac8RdtIByeqa
#define rtCP_Slid_Mot3_150kw_OuBiao_122 rtCP_pooled_pczjZF0uKeY4
#define rtCP_Slid_Mot4_150kw_OuBiao_122 rtCP_pooled_2EqofHlQ3mGr
#define rtCP_Slid_Mot3_50kw_OuBiao_1226 rtCP_pooled_lAppbhSF50Wf
#define rtCP_Slid_Mot4_50kw_OuBiao_1226 rtCP_pooled_3aBTnwlQUmcC
#define rtCP_Slid_Mot3_100kw_OuBiao_122 rtCP_pooled_Qico1pMO1E2o
#define rtCP_Slid_Mot4_100kw_OuBiao_122 rtCP_pooled_7n0gHv4p9oWM
#define rtCP_Slid_Mot3_OuBiao_1218_ta_m rtCP_pooled_5k4gKsk2Q0Pz
#define rtCP_Slid_Mot4_OuBiao_1218_ta_j rtCP_pooled_ssIXypaTiB9h
#define rtCP_Slid_Mot3_OuBiao_1218_ta_e rtCP_pooled_pSBMCT3ODKqo
#define rtCP_Slid_Mot4_OuBiao_1218_ta_f rtCP_pooled_NU3ROv5nqF1K
#define rtCP_Slid_Mot3_OuBiao_1218_ta_c rtCP_pooled_XKvI0ZYOJyL8
#define rtCP_Slid_Mot4_OuBiao_1218_ta_c rtCP_pooled_ryuubQbcXhrj
#define rtCP_Slid_Mot3_OuBiao_1218_ta_a rtCP_pooled_S5KwmpGDlhxy
#define rtCP_Slid_Mot4_OuBiao_1218_ta_b rtCP_pooled_AcJFP2ZBTHMX
#define rtCP_Map_NCM_PwrLimit_tableData rtCP_pooled_yuxvvtkwKLPo
#define rtCP_Map_NCM_PwrLimit_bp01Data rtCP_pooled_N2v2AV3Nnkq4
#define rtCP_Map_NCM_PwrLimit_bp02Data rtCP_pooled_3eOg1S1Nyn2F
#define rtCP_MCU1_4MapR_Torq_0722_table rtCP_pooled_O6kKDBrWHLwj
#define rtCP_MCU1_4MapLimit_15km_tableD rtCP_pooled_OclDxD28i4LE
#define rtCP_MCU1_4MapD_CDCU_Spd_tableD rtCP_pooled_l74PnTv08O09
#define rtCP_AutoDrv_mode_MapD_Max_tabl rtCP_pooled_2phcRbWpiRDg
#define rtCP_AutoDrv_mode_MapD_Max_bp01 rtCP_pooled_8ep6DxVmBpzA
#define rtCP_MCU2_MaxPwr_Balance_1_tabl rtCP_pooled_YVJFBUyHGq3F
#define rtCP_MCU2_MaxPwr_Balance_1_bp01 rtCP_pooled_8ep6DxVmBpzA
#define rtCP_AngleToPercentage_tableDat rtCP_pooled_IR8EQShR1KoK
#define rtCP_AngleToPercentage_bp01Data rtCP_pooled_p3RU44cieFlb
#define rtCP_AngleToPercentage_tableD_e rtCP_pooled_IR8EQShR1KoK
#define rtCP_AngleToPercentage_bp01Da_e rtCP_pooled_p3RU44cieFlb
#define rtCP_Papo_mode_MapD_Max_1_table rtCP_pooled_sSYWDbjWjZlk
#define rtCP_Papo_mode_MapD_Max_1_bp01D rtCP_pooled_8ep6DxVmBpzA
#define rtCP_MCU1_4MapD_Torque_40km_250 rtCP_pooled_SN1YhUjyGbF9
#define rtCP_MCU1_4MapD_Torque_40km_2_p rtCP_pooled_E3DbjmYX12l9
#define rtCP_MCU1_4MapD_Torque_40km_2_a rtCP_pooled_2JEqsoXKuy8q
#define rtCP_MCU2_MaxPwr_Balance_2_tabl rtCP_pooled_YVJFBUyHGq3F
#define rtCP_MCU2_MaxPwr_Balance_2_bp01 rtCP_pooled_8ep6DxVmBpzA
#define rtCP_MCU2_MapD_250108A_tableDat rtCP_pooled_fjOrdj6bEvkh
#define rtCP_MCU2_MapD_250108A_bp01Data rtCP_pooled_8ep6DxVmBpzA
#define rtCP_MCU2_MapD_260kw_40_tableDa rtCP_pooled_1jzBPXyeR1UO
#define rtCP_MCU2_MapD_260kw_40_bp01Dat rtCP_pooled_2JEqsoXKuy8q
#define rtCP_MCU2_MaxPwr_Balance_3_tabl rtCP_pooled_YVJFBUyHGq3F
#define rtCP_MCU2_MaxPwr_Balance_3_bp01 rtCP_pooled_8ep6DxVmBpzA
#define rtCP_Rate1_tableData_ig        rtCP_pooled_AJLO1MJLE5vg
#define rtCP_Rate1_bp01Data_mci        rtCP_pooled_DU8IWwsTXr7z
#define rtCP_Rate1_tableData_bl        rtCP_pooled_AJLO1MJLE5vg
#define rtCP_Rate1_bp01Data_lt         rtCP_pooled_DU8IWwsTXr7z
#define rtCP_Rate1_tableData_ij        rtCP_pooled_AJLO1MJLE5vg
#define rtCP_Rate1_bp01Data_lq         rtCP_pooled_DU8IWwsTXr7z
#define rtCP_Rate1_tableData_cu        rtCP_pooled_AJLO1MJLE5vg
#define rtCP_Rate1_bp01Data_o          rtCP_pooled_DU8IWwsTXr7z
#define rtCP_Rate1_tableData_et        rtCP_pooled_AJLO1MJLE5vg
#define rtCP_Rate1_bp01Data_i          rtCP_pooled_DU8IWwsTXr7z
#define rtCP_Diff_LockSta_Speed_Cmd1_ta rtCP_pooled_57TTseB1D0sp
#define rtCP_Diff_LockSta_Speed_Cmd1_bp rtCP_pooled_E3DbjmYX12l9
#define rtCP_Fs_mode_tableData         rtCP_pooled_K1VLFIZDkJvG
#define rtCP_Fs_mode_bp01Data          rtCP_pooled_cYXDgLZI9pXk
#define rtCP_MCU_MapD_Tot_tableData    rtCP_pooled_T7POCD5Zco99
#define rtCP_MCU_MapD_Tot_bp01Data     rtCP_pooled_8ep6DxVmBpzA
#define rtCP_Auto_Brk_Map_tableData    rtCP_pooled_SLbdxBuinUJt
#define rtCP_D1_Slid_AUS_68T_tableData rtCP_pooled_SjmzHxrJDeUy
#define rtCP_Rate1_tableData_jd        rtCP_pooled_4KJ522w66FMg
#define rtCP_Rate1_bp01Data_dr         rtCP_pooled_DU8IWwsTXr7z
#define rtCP_Rate1_tableData_mt        rtCP_pooled_AJLO1MJLE5vg
#define rtCP_Rate1_bp01Data_mp         rtCP_pooled_DU8IWwsTXr7z
#define rtCP_RateReq_tableData_b2      rtCP_pooled_QNQFbq4Br2M0
#define rtCP_RateReq_bp01Data_gr       rtCP_pooled_nfQefKuVFvKy
#define rtCP_Rate1_tableData_nj        rtCP_pooled_suMS29ewGYHU
#define rtCP_Rate1_bp01Data_lk         rtCP_pooled_DU8IWwsTXr7z
#define rtCP_Rate1_tableData_fs        rtCP_pooled_xF8oriKtbxxB
#define rtCP_Rate1_bp01Data_cz         rtCP_pooled_DU8IWwsTXr7z
#define rtCP_Rate2_tableData           rtCP_pooled_lSp0cmA4Tksx
#define rtCP_Rate2_bp01Data            rtCP_pooled_DU8IWwsTXr7z
#define rtCP_Rate1_tableData_at        rtCP_pooled_TwPsjN3cmtTl
#define rtCP_Rate1_bp01Data_l4         rtCP_pooled_DU8IWwsTXr7z
#define rtCP_Rate1_tableData_f1        rtCP_pooled_4KJ522w66FMg
#define rtCP_Rate1_bp01Data_jt         rtCP_pooled_DU8IWwsTXr7z
#define rtCP_RateReq_tableData_il      rtCP_pooled_QNQFbq4Br2M0
#define rtCP_RateReq_bp01Data_gi       rtCP_pooled_nfQefKuVFvKy
#define rtCP_RateReq_tableData_as      rtCP_pooled_8aGqGfju8Xp6
#define rtCP_RateReq_bp01Data_gw       rtCP_pooled_nfQefKuVFvKy
#define rtCP_RateReq_tableData_e       rtCP_pooled_QNQFbq4Br2M0
#define rtCP_RateReq_bp01Data_fk       rtCP_pooled_nfQefKuVFvKy
#define rtCP_RateReq_tableData_kl      rtCP_pooled_8aGqGfju8Xp6
#define rtCP_RateReq_bp01Data_grd      rtCP_pooled_nfQefKuVFvKy
#define rtCP_Rate1_tableData_m3        rtCP_pooled_DXUNpkEHB4ll
#define rtCP_Rate1_bp01Data_ag         rtCP_pooled_DU8IWwsTXr7z
#define rtCP_Rate2_tableData_c         rtCP_pooled_lSp0cmA4Tksx
#define rtCP_Rate2_bp01Data_l          rtCP_pooled_DU8IWwsTXr7z
#define rtCP_Rate1_tableData_ih        rtCP_pooled_TwPsjN3cmtTl
#define rtCP_Rate1_bp01Data_c1         rtCP_pooled_DU8IWwsTXr7z
#define rtCP_Rate1_tableData_f3        rtCP_pooled_4KJ522w66FMg
#define rtCP_Rate1_bp01Data_nz         rtCP_pooled_DU8IWwsTXr7z
#define rtCP_RateReq_tableData_k1      rtCP_pooled_QNQFbq4Br2M0
#define rtCP_RateReq_bp01Data_j        rtCP_pooled_nfQefKuVFvKy
#define rtCP_RateReq_tableData_nz      rtCP_pooled_8aGqGfju8Xp6
#define rtCP_RateReq_bp01Data_db       rtCP_pooled_nfQefKuVFvKy
#define rtCP_RateReq_tableData_ir      rtCP_pooled_QNQFbq4Br2M0
#define rtCP_RateReq_bp01Data_om       rtCP_pooled_nfQefKuVFvKy
#define rtCP_RateReq_tableData_pd      rtCP_pooled_8aGqGfju8Xp6
#define rtCP_RateReq_bp01Data_m2       rtCP_pooled_nfQefKuVFvKy
#define rtCP_Rate1_tableData_ih0       rtCP_pooled_DXUNpkEHB4ll
#define rtCP_Rate1_bp01Data_pg         rtCP_pooled_DU8IWwsTXr7z
#define rtCP_Rate2_tableData_g         rtCP_pooled_lSp0cmA4Tksx
#define rtCP_Rate2_bp01Data_o          rtCP_pooled_DU8IWwsTXr7z
#define rtCP_Rate1_tableData_ic        rtCP_pooled_TwPsjN3cmtTl
#define rtCP_Rate1_bp01Data_jf         rtCP_pooled_DU8IWwsTXr7z
#define rtCP_Rate1_tableData_d2        rtCP_pooled_4KJ522w66FMg
#define rtCP_Rate1_bp01Data_bq         rtCP_pooled_DU8IWwsTXr7z
#define rtCP_RateReq_tableData_nw      rtCP_pooled_QNQFbq4Br2M0
#define rtCP_RateReq_bp01Data_p5       rtCP_pooled_nfQefKuVFvKy
#define rtCP_Rate1_tableData_ol        rtCP_pooled_xF8oriKtbxxB
#define rtCP_Rate1_bp01Data_ja         rtCP_pooled_DU8IWwsTXr7z
#define rtCP_Rate1_tableData_p         rtCP_pooled_AJLO1MJLE5vg
#define rtCP_Rate1_bp01Data_co         rtCP_pooled_DU8IWwsTXr7z
#define rtCP_Rate1_tableData_je        rtCP_pooled_lSp0cmA4Tksx
#define rtCP_Rate1_bp01Data_ka         rtCP_pooled_DU8IWwsTXr7z
#define rtCP_RateReq_MCU1_tableData    rtCP_pooled_N4AVkZsnO9IM
#define rtCP_Rate2_tableData_m         rtCP_pooled_lSp0cmA4Tksx
#define rtCP_Rate2_bp01Data_a          rtCP_pooled_DU8IWwsTXr7z
#define rtCP_Rate1_tableData_lq        rtCP_pooled_TwPsjN3cmtTl
#define rtCP_Rate1_bp01Data_fo         rtCP_pooled_DU8IWwsTXr7z
#define rtCP_Fs_mode_tableData_n       rtCP_pooled_K1VLFIZDkJvG
#define rtCP_Fs_mode_bp01Data_m        rtCP_pooled_cYXDgLZI9pXk
#define rtCP_KEYON_ocv1_tableData_i    rtCP_pooled_2WWrO4UrA2qk
#define rtCP_KEYON_ocv1_bp01Data_m     rtCP_pooled_iLTgXHkFxVyq
#define rtCP_SOCCellMinTCur_LFP1_maxInd rtCP_pooled_QnXXFDXve5GX
#define rtCP_SOCCellMinTCur_LFP_maxInde rtCP_pooled_QnXXFDXve5GX
#define rtCP_SOCCellMinTCur_LFP1_maxI_b rtCP_pooled_QnXXFDXve5GX
#define rtCP_SOCCellMinTCur_LFP_maxIn_h rtCP_pooled_QnXXFDXve5GX
#define rtCP_SOCCellMinTCur_LFP1_maxI_l rtCP_pooled_QnXXFDXve5GX
#define rtCP_SOCCellMinTCur_LFP_maxIn_g rtCP_pooled_QnXXFDXve5GX
#define rtCP_SOCCellMinTCur_LFP1_maxI_a rtCP_pooled_QnXXFDXve5GX
#define rtCP_SOCCellMinTCur_LFP_maxIn_e rtCP_pooled_QnXXFDXve5GX
#define rtCP_SOCCellMinTCur_LFP1_maxI_i rtCP_pooled_QnXXFDXve5GX
#define rtCP_SOCCellMinTCur_LFP_maxIn_j rtCP_pooled_QnXXFDXve5GX
#define rtCP_SOCCellMinTCur_LFP1_max_bs rtCP_pooled_QnXXFDXve5GX
#define rtCP_SOCCellMinTCur_LFP_maxIn_n rtCP_pooled_QnXXFDXve5GX
#define rtCP_SOCCellMaxTCur_NCM2_maxInd rtCP_pooled_z2bTg4rX81t4
#define rtCP_SOCCellMaxTCur_NCM1_maxInd rtCP_pooled_z2bTg4rX81t4
#define rtCP_SOCCellMinTCur_NCM_maxInde rtCP_pooled_JBWt8Yjsn8e6
#define rtCP_SOCCellMinTCur_NCM1_maxInd rtCP_pooled_JBWt8Yjsn8e6
#define rtCP_SOCCellMinTCur_NCM_maxIn_l rtCP_pooled_JBWt8Yjsn8e6
#define rtCP_SOCCellMinTCur_NCM1_maxI_e rtCP_pooled_JBWt8Yjsn8e6
#define rtCP_SOCCellMinTCur_NCM_maxIn_n rtCP_pooled_JBWt8Yjsn8e6
#define rtCP_SOCCellMinTCur_NCM1_maxI_f rtCP_pooled_JBWt8Yjsn8e6
#define rtCP_SOCCellMinTCur_NCM_maxIn_h rtCP_pooled_JBWt8Yjsn8e6
#define rtCP_SOCCellMinTCur_NCM1_maxI_j rtCP_pooled_JBWt8Yjsn8e6
#define rtCP_SOCCellMinTCur_NCM_maxIn_i rtCP_pooled_JBWt8Yjsn8e6
#define rtCP_SOCCellMinTCur_NCM1_maxI_g rtCP_pooled_JBWt8Yjsn8e6
#define rtCP_SOCCellMinTCur_NCM_maxIn_c rtCP_pooled_JBWt8Yjsn8e6
#define rtCP_SOCCellMinTCur_NCM1_maxI_d rtCP_pooled_JBWt8Yjsn8e6
#define rtCP_SOCCellMinTCur_LFP1_maxI_g rtCP_pooled_QnXXFDXve5GX
#define rtCP_SOCCellMinTCur_LFP_maxI_js rtCP_pooled_QnXXFDXve5GX
#define rtCP_SOCCellMinTCur_LFP1_maxI_e rtCP_pooled_QnXXFDXve5GX
#define rtCP_SOCCellMinTCur_LFP_maxIn_c rtCP_pooled_QnXXFDXve5GX
#define rtCP_SOCCellMinTCur_LFP1_maxI_n rtCP_pooled_QnXXFDXve5GX
#define rtCP_SOCCellMinTCur_LFP_maxI_cy rtCP_pooled_QnXXFDXve5GX
#define rtCP_SOCCellMinTCur_LFP1_maxI_h rtCP_pooled_QnXXFDXve5GX
#define rtCP_SOCCellMinTCur_LFP_maxIn_b rtCP_pooled_QnXXFDXve5GX
#define rtCP_SOCCellMinTCur_LFP1_maxI_j rtCP_pooled_QnXXFDXve5GX
#define rtCP_SOCCellMinTCur_LFP_maxI_gt rtCP_pooled_QnXXFDXve5GX
#define rtCP_SOCCellMinTCur_LFP1_max_gl rtCP_pooled_QnXXFDXve5GX
#define rtCP_SOCCellMinTCur_LFP_maxIn_i rtCP_pooled_QnXXFDXve5GX
#define rtCP_Effi_MAP_1_maxIndex       rtCP_pooled_iq4iS455eDLr
#define rtCP_Effi_MAP_2_maxIndex       rtCP_pooled_iq4iS455eDLr
#define rtCP_MCU1_D_42_Sport_1205A_maxI rtCP_pooled_gfvBWkz9Y93H
#define rtCP_Spd_Limit85km_Max1_maxInde rtCP_pooled_gfvBWkz9Y93H
#define rtCP_Spd_Limit80km_Max_maxIndex rtCP_pooled_gfvBWkz9Y93H
#define rtCP_MCU1_4MapD_Torque_60km_2_g rtCP_pooled_2yqPo1KPBgB0
#define rtCP_MCU1_4MapD_Torque6_35_Sp_g rtCP_pooled_gfvBWkz9Y93H
#define rtCP_MCU4_D_42_Sport_1205A_maxI rtCP_pooled_gfvBWkz9Y93H
#define rtCP_MCU1_4_D_TRQ_0520_ECO_25_d rtCP_pooled_gfvBWkz9Y93H
#define rtCP_MCU1_4_D_TRQ_0520_ECO_12_o rtCP_pooled_gfvBWkz9Y93H
#define rtCP_MCU1_4MapD_Torque_1_maxInd rtCP_pooled_gfvBWkz9Y93H
#define rtCP_MCU1_4MapD_Torque_33_maxIn rtCP_pooled_gfvBWkz9Y93H
#define rtCP_SOCCellMinTCur_NCM_maxIn_d rtCP_pooled_JBWt8Yjsn8e6
#define rtCP_SOCCellMinTCur_NCM1_maxI_c rtCP_pooled_JBWt8Yjsn8e6
#define rtCP_SOCCellMinTCur_NCM_maxIn_p rtCP_pooled_JBWt8Yjsn8e6
#define rtCP_SOCCellMinTCur_NCM1_maxI_h rtCP_pooled_JBWt8Yjsn8e6
#define rtCP_SOCCellMinTCur_NCM_maxIn_m rtCP_pooled_JBWt8Yjsn8e6
#define rtCP_SOCCellMinTCur_NCM1_maxI_n rtCP_pooled_JBWt8Yjsn8e6
#define rtCP_SOCCellMinTCur_NCM_maxI_d2 rtCP_pooled_JBWt8Yjsn8e6
#define rtCP_SOCCellMinTCur_NCM1_maxI_m rtCP_pooled_JBWt8Yjsn8e6
#define rtCP_SOCCellMinTCur_NCM_maxIn_j rtCP_pooled_JBWt8Yjsn8e6
#define rtCP_SOCCellMinTCur_NCM1_maxI_o rtCP_pooled_JBWt8Yjsn8e6
#define rtCP_SOCCellMinTCur_NCM_maxIn_f rtCP_pooled_JBWt8Yjsn8e6
#define rtCP_SOCCellMinTCur_NCM1_max_jt rtCP_pooled_JBWt8Yjsn8e6
#define rtCP_Map_NCM_PwrLimit_maxIndex rtCP_pooled_Y8htestvgG7l
#define rtCP_MCU1_4MapR_Torq_0722_maxIn rtCP_pooled_2yqPo1KPBgB0
#define rtCP_MCU1_4MapLimit_15km_maxInd rtCP_pooled_2yqPo1KPBgB0
#define rtCP_MCU1_4MapD_CDCU_Spd_maxInd rtCP_pooled_gfvBWkz9Y93H
#define rtCP_MCU1_4MapD_Torque_40km_2_m rtCP_pooled_2yqPo1KPBgB0
#define rtCP_Constant_Value_nwy        rtCP_pooled_2a92vWH5IVau
#define rtCP_Constant1_Value_dsx       rtCP_pooled_e6HU8n7YauPz
#define rtCP_Constant1_Value_jm5       rtCP_pooled_e6HU8n7YauPz
#define rtCP_Constant1_Value_al0r      rtCP_pooled_e6HU8n7YauPz
#define rtCP_Constant1_Value_k44       rtCP_pooled_e6HU8n7YauPz
#define rtCP_Constant1_Value_hh2       rtCP_pooled_e6HU8n7YauPz
#define rtCP_Constant2_Value_kyy       rtCP_pooled_e6HU8n7YauPz
#define rtCP_Constant1_Value_c0o       rtCP_pooled_e6HU8n7YauPz
#define rtCP_Constant1_Value_pnr       rtCP_pooled_e6HU8n7YauPz
#define rtCP_Constant1_Value_h5y       rtCP_pooled_e6HU8n7YauPz
#define rtCP_Constant1_Value_bwq       rtCP_pooled_e6HU8n7YauPz
#define rtCP_Constant1_Value_dlzbk     rtCP_pooled_e6HU8n7YauPz

void Chart_c(boolean_T *Out, DW_Chart *localDW);
void Chart_b(boolean_T *Out, DW_Chart *localDW);
void Chart_j(RT_MODEL * const M, DW_Chart *localDW);
void Chart_n(RT_MODEL * const M, DW_Chart *localDW);
void Chart(RT_MODEL * const M, boolean_T Cond, uint16_T Tm, uint16_T Tm1,
           boolean_T *Out, DW_Chart *localDW);
void Chart_ed(DW_Chart_o *localDW);
void Chart_h(DW_Chart_o *localDW);
void Chart_ew(RT_MODEL * const M, DW_Chart_o *localDW);
void Chart_i0(RT_MODEL * const M, DW_Chart_o *localDW);
void Chart_b4(RT_MODEL * const M, boolean_T CAN_error_flag, boolean_T
              CAN_active_flag, real_T *BusOff_Slow_enable, real_T
              *BusOff_Quick_enable, real_T *Busoff_cnt, DW_Chart_o *localDW);
void TaskTi_j(boolean_T *Ena_k, DW_TaskTi *localDW);
void TaskTi_e(boolean_T *Ena_k, DW_TaskTi *localDW);
void TaskTi(uint16_T Input, boolean_T *Ena_k, DW_TaskTi *localDW);
void RollgCntr_fs(uint8_T *Cnt);
void RollgCntr_n(uint8_T *Cnt);
void RollgCntr(uint8_T CntLim, uint8_T *Cnt);
void Chart1_c(DW_Chart1 *localDW);
void Chart1_cx(DW_Chart1 *localDW);
void Chart1(uint16_T *i, DW_Chart1 *localDW);
void Chart54_n(DW_Chart54 *localDW);
void Chart54_e(DW_Chart54 *localDW);
void Chart54_nt(RT_MODEL * const M, DW_Chart54 *localDW);
void Chart54_eg(RT_MODEL * const M, DW_Chart54 *localDW);
void Chart54(RT_MODEL * const M, uint8_T Cnt, uint8_T Cnt_delay, real_T *flg_fc,
             DW_Chart54 *localDW);
void TimeOutJudge_on(boolean_T *TimeOut, DW_TimeOutJudge *localDW);
void TimeOutJudge_by(boolean_T *TimeOut, DW_TimeOutJudge *localDW);
void TimeOutJudge(boolean_T Enable_a, boolean_T MsgRecieve, uint16_T DelayTime,
                  uint16_T Threshold, boolean_T *TimeOut, DW_TimeOutJudge
                  *localDW);
void Chart100_p(DW_Chart100 *localDW);
void Chart100_j(DW_Chart100 *localDW);
void Chart100_m3(RT_MODEL * const M, DW_Chart100 *localDW);
void Chart100_o(RT_MODEL * const M, DW_Chart100 *localDW);
void Chart100(RT_MODEL * const M, uint8_T Cnt, uint8_T Cnt_delay, real_T
              *MsgVldFlg_ec, DW_Chart100 *localDW);
void Chart95_cy(DW_Chart95 *localDW);
void Chart95_o(DW_Chart95 *localDW);
void Chart95_p(RT_MODEL * const M, DW_Chart95 *localDW);
void Chart95_j(RT_MODEL * const M, DW_Chart95 *localDW);
void Chart95(RT_MODEL * const M, uint8_T Cnt, uint8_T Cnt_delay, real_T
             *MsgVldFlg_hq, DW_Chart95 *localDW);
void TimeOutJudge_h(boolean_T *TimeOut, DW_TimeOutJudge_g *localDW);
void TimeOutJudge_ay(boolean_T *TimeOut, DW_TimeOutJudge_g *localDW);
void TimeOutJudge_ok(boolean_T Enable_h, boolean_T MsgRecieve, uint16_T
                     DelayTime, uint16_T Threshold, boolean_T *TimeOut,
                     DW_TimeOutJudge_g *localDW);
void Chart1_o1(DW_Chart1_o *localDW);
void Chart1_ep(DW_Chart1_o *localDW);
void Chart1_p(RT_MODEL * const M, DW_Chart1_o *localDW);
void Chart1_f2(RT_MODEL * const M, DW_Chart1_o *localDW);
void Chart1_f(RT_MODEL * const M, uint8_T Cnt, uint8_T Cnt_delay, boolean_T
              Slp_flg, real_T *flg_k4, DW_Chart1_o *localDW);
void Chart11_c(DW_Chart11 *localDW);
void Chart11_cl(DW_Chart11 *localDW);
void Chart11_h(RT_MODEL * const M, DW_Chart11 *localDW);
void Chart11_g(RT_MODEL * const M, DW_Chart11 *localDW);
void Chart11(RT_MODEL * const M, uint8_T Cnt, uint8_T Cnt_delay, boolean_T
             Slp_flg, real_T *flg_hh, DW_Chart11 *localDW);
void Chart_p(boolean_T *Out, DW_Chart_p *localDW);
void Chart_dv(boolean_T *Out, DW_Chart_p *localDW);
void Chart_mq(RT_MODEL * const M, DW_Chart_p *localDW);
void Chart_d0(RT_MODEL * const M, DW_Chart_p *localDW);
void Chart_ec(RT_MODEL * const M, boolean_T Cond, uint32_T Tm, uint32_T Tm1,
              boolean_T *Out, DW_Chart_p *localDW);
void Chart1_ds(DW_Chart1_a *localDW);
void Chart1_cu(DW_Chart1_a *localDW);
void Chart1_eb(uint16_T In, boolean_T MsgVld, uint16_T *x_m, DW_Chart1_a
               *localDW);
void Chart2_ex(DW_Chart2 *localDW);
void Chart2_k(DW_Chart2 *localDW);
void Chart2_m(RT_MODEL * const M, DW_Chart2 *localDW);
void Chart2_a4(RT_MODEL * const M, DW_Chart2 *localDW);
void Chart2(RT_MODEL * const M, uint8_T FltVal, uint8_T *Flt_flg, DW_Chart2
            *localDW);
void Chart3_g(DW_Chart3 *localDW);
void Chart3_p(DW_Chart3 *localDW);
void Chart3_e(RT_MODEL * const M, DW_Chart3 *localDW);
void Chart3_l(RT_MODEL * const M, DW_Chart3 *localDW);
void Chart3(RT_MODEL * const M, uint8_T FltVal, uint8_T *Flt_flg, DW_Chart3
            *localDW);
void Chart4_o(DW_Chart4 *localDW);
void Chart4_oo(DW_Chart4 *localDW);
void Chart4_kp(RT_MODEL * const M, DW_Chart4 *localDW);
void Chart4_n(RT_MODEL * const M, DW_Chart4 *localDW);
void Chart4(RT_MODEL * const M, uint8_T FltVal, uint8_T *Flt_flg, DW_Chart4
            *localDW);
void Chart_jm(boolean_T *Out, DW_Chart_m *localDW);
void Chart_mr(boolean_T *Out, DW_Chart_m *localDW);
void Chart_oc(RT_MODEL * const M, DW_Chart_m *localDW);
void Chart_hl(RT_MODEL * const M, DW_Chart_m *localDW);
void Chart_bk(RT_MODEL * const M, boolean_T Cond, uint16_T Tm, uint16_T Tm1,
              boolean_T *Out, DW_Chart_m *localDW);
void Subsystem10(boolean_T Enable_d, boolean_T In1_l, boolean_T In2, uint32_T
                 In3, uint8_T In4, const uint8_T In5[8]);
void RollgCntr_l(uint8_T *Cnt);
void RollgCntr_pn(uint8_T *Cnt);
void RollgCntr_p(uint8_T CntLim, uint8_T *Cnt);
void Subsystem1(boolean_T Enable_k, boolean_T In1_a, boolean_T In2, uint32_T In3,
                uint8_T In4, const uint8_T In5[8]);
void MATLABFunction_Checksum(uint8_T data0, uint8_T data1, uint8_T data2,
  uint8_T data3, uint8_T data4, uint8_T data5, uint8_T data6, uint8_T data7,
  uint8_T *checksum_hbw);
void L100ms_Counter_b(DW_L100ms_Counter *localDW);
void L100ms_Counter_f3(DW_L100ms_Counter *localDW);
void L100ms_Counter_an(RT_MODEL * const M, DW_L100ms_Counter *localDW);
void L100ms_Counter_c(RT_MODEL * const M, DW_L100ms_Counter *localDW);
void L100ms_Counter(RT_MODEL * const M, real_T *Out1, DW_L100ms_Counter *localDW);
void Subsystem1_dq(boolean_T Enable_o, boolean_T In1_a, boolean_T In2, uint32_T
                   In3, uint8_T In4, const uint8_T In5[8]);
void Subsystem1_p(boolean_T Enable_e, boolean_T In1_l, boolean_T In2, uint32_T
                  In3, uint8_T In4, const uint8_T In5[8]);
void Chart_kk(boolean_T *Out, DW_Chart_b *localDW);
void Chart_jn(boolean_T Cond, uint16_T Tm, uint16_T Tm1, boolean_T *Out,
              DW_Chart_b *localDW);
void Chart4_p(DW_Chart4_m *localDW);
void Chart4_fa(DW_Chart4_m *localDW);
void Chart4_l(boolean_T Tran_KEY30_SOC_down, boolean_T Tran_KEY30_SOC_up,
              real32_T Ti_KEY30_SOC, real32_T *Ti_KEY30_SOC_F, DW_Chart4_m
              *localDW);
void Chart7_i(DW_Chart7 *localDW);
void Chart7_k(DW_Chart7 *localDW);
void Chart7(boolean_T PowerStatus_TOVDC_off_up, boolean_T SInVC_KEYON_c,
            boolean_T Tran_KEY30_SOC_down, boolean_T flgWaitBusSleep_ok, real_T *
            SysStPower_off_up_g3, DW_Chart7 *localDW);
void MATLABFunction3_zf(uint8_T byte1, uint8_T byte2, uint8_T byte3, uint8_T
  byte4, uint8_T byte5, uint8_T byte6, uint8_T byte7, uint8_T counter, uint32_T
  MSG_ID, uint8_T *ret_checksum);
void Chart_C_b(DW_Chart_C *localDW);
void Chart_C_n(DW_Chart_C *localDW);
void Chart_C(real_T *Cnt, DW_Chart_C *localDW);
void Chart5_m(DW_Chart5 *localDW);
void Chart5(real_T Gear, real_T Gear_delay, real_T Cnt_delay, real_T *Cnt,
            DW_Chart5 *localDW);
void Chart6_j(DW_Chart6 *localDW);
void Chart6(real_T Gear, real_T Gear_delay, real_T GEAR_N, real_T CntN_delay,
            real_T *CntN, DW_Chart6 *localDW);
void Chart7_e(DW_Chart7_p *localDW);
void Chart7_kz(real_T Gear, real_T Gear_delay, real_T GEAR_D1, real_T
               CntD1_delay, real_T *CntD1, DW_Chart7_p *localDW);
void Chart8_h(DW_Chart8 *localDW);
void Chart8(real_T Gear, real_T Gear_delay, real_T GEAR_D2, real_T CntD2_delay,
            real_T *CntD2, DW_Chart8 *localDW);
void Chart9_a(DW_Chart9 *localDW);
void Chart9(real_T Gear, real_T Gear_delay, real_T GEAR_R, real_T CntR_delay,
            real_T *CntR, DW_Chart9 *localDW);
void UnitDelayExternalIC_i(DW_UnitDelayExternalIC *localDW);
void UnitDelayExternalIC_g(DW_UnitDelayExternalIC *localDW);
boolean_T UnitDelayExternalIC(boolean_T u, DW_UnitDelayExternalIC *localDW);
void DisableDelay_p(DW_DisableDelay *localDW);
void DisableDelay_hj(DW_DisableDelay *localDW);
boolean_T DisableDelay(boolean_T In, const ConstB_DisableDelay *localC,
  DW_DisableDelay *localDW);
void Chart_250MS_j(DW_Chart_250MS *localDW);
void Chart_250MS_p(DW_Chart_250MS *localDW);
void Chart_250MS_ok(RT_MODEL * const M, DW_Chart_250MS *localDW);
void Chart_250MS_p1(RT_MODEL * const M, DW_Chart_250MS *localDW);
void Chart_250MS(RT_MODEL * const M, real_T *enable_p, DW_Chart_250MS *localDW);
void Chart14_m(DW_Chart14 *localDW);
void Chart14_a(DW_Chart14 *localDW);
void Chart14_ar(RT_MODEL * const M, DW_Chart14 *localDW);
void Chart14_i(RT_MODEL * const M, DW_Chart14 *localDW);
void Chart14(RT_MODEL * const M, boolean_T wptc_maxt_dcdc, real_T
             *wptc_maxt_cmd_cov_b, DW_Chart14 *localDW);
void Threewvle_pwmout_flag1_n(DW_Threewvle_pwmout_flag1 *localDW);
void Threewvle_pwmout_flag1_f(DW_Threewvle_pwmout_flag1 *localDW);
void Threewvle_pwmout_flag1_i(RT_MODEL * const M, DW_Threewvle_pwmout_flag1
  *localDW);
void Threewvle_pwmout_flag1_m(RT_MODEL * const M, DW_Threewvle_pwmout_flag1
  *localDW);
void Threewvle_pwmout_flag1(RT_MODEL * const M, boolean_T
  Threewvle_pwm_norm_flag, boolean_T Threewvle_pwm_cool_flag, boolean_T
  Threewvle_pwm_heat_flag, real32_T Com_Spedout_left_Ctl, real32_T
  Com_Spedout_right_Ctl, real_T *Threewvle_pwmout_flag_b,
  DW_Threewvle_pwmout_flag1 *localDW);
void Chart15_i(DW_Chart15 *localDW);
void Chart15_cg(DW_Chart15 *localDW);
void Chart15(boolean_T Wptc_soc_ok, boolean_T Wptc_soc_No, real_T
             *Wptc_soc_Close_Ctl_p, DW_Chart15 *localDW);
void Subsystem_d(DW_Subsystem *localDW);
void Subsystem_o(uint16_T *Out1, DW_Subsystem *localDW);
void Subsystem(boolean_T Enable_p, uint16_T *Out1, DW_Subsystem *localDW);
void MovingAverage_d(DW_MovingAverage *localDW);
void MovingAverage_m(DW_MovingAverage *localDW);
void MovingAverage_c(DW_MovingAverage *localDW);
void MovingAverage(real32_T u_0, B_MovingAverage *localB, DW_MovingAverage
                   *localDW);
void signal_delay(boolean_T in, boolean_T *out_p);
void ComputeMileageRange_j(real32_T *VfREC_InsEnergyConsumed_kwh, real32_T
  *VfREC_EnergyConsumedSum_kwh, real32_T *VfREC_VehDrvEngConsSum_kwh,
  DW_ComputeMileageRange *localDW);
void ComputeMileageRange_f(real32_T *VfREC_InsEnergyConsumed_kwh, real32_T
  *VfREC_EnergyConsumedSum_kwh, real32_T *VfREC_VehDrvEngConsSum_kwh,
  DW_ComputeMileageRange *localDW);
void ComputeMileageRange(real_T VfREC_BattConsumePow_kwh, boolean_T
  VbREC_OneMileValid_flg, boolean_T VbREC_InstantMile_flg, real32_T
  *VfREC_InsEnergyConsumed_kwh, real32_T *VfREC_EnergyConsumedSum_kwh, real32_T *
  VfREC_VehDrvEngConsSum_kwh, DW_ComputeMileageRange *localDW);
void Time_Delay_Chart_i(DW_Time_Delay_Chart *localDW);
void Time_Delay_Chart_d(DW_Time_Delay_Chart *localDW);
void Time_Delay_Chart_f(RT_MODEL * const M, DW_Time_Delay_Chart *localDW);
void Time_Delay_Chart_g(RT_MODEL * const M, DW_Time_Delay_Chart *localDW);
void Time_Delay_Chart(RT_MODEL * const M, boolean_T CP_enable_flag, real_T
                      *Out_Enval_e, DW_Time_Delay_Chart *localDW);
void T3_Normal2_250514A(real32_T T1_Torque, real32_T M3_Torque, real32_T
  T2_Torque, boolean_T TCU2_TRQ_En_flag, real32_T *Out1, real32_T *Out1_k,
  real32_T *Out1_kv, real32_T *Out1_a);
void LowPass2(real_T LpInput, real_T *LpOutput, const ConstB_LowPass2 *localC,
              DW_LowPass2 *localDW);
void Chart_fx(DW_Chart_e *localDW);
void Chart_lc(DW_Chart_e *localDW);
void Chart_fw(uint8_T SInVC_KEYON_h, boolean_T ShfProcSts_In_flg, boolean_T
              ShfProcSts_Out_flg, real_T *ShfProcSts_Ti, DW_Chart_e *localDW);
void MCU_Slip_Limit_Val_o(DW_MCU_Slip_Limit_Val *localDW);
void MCU_Slip_Limit_Val_f(DW_MCU_Slip_Limit_Val *localDW);
void MCU_Slip_Limit_Val_k(RT_MODEL * const M, DW_MCU_Slip_Limit_Val *localDW);
void MCU_Slip_Limit_Val_d(RT_MODEL * const M, DW_MCU_Slip_Limit_Val *localDW);
void MCU_Slip_Limit_Val(RT_MODEL * const M, real_T Slip_limit_flag, uint8_T
  VehReady, real_T *Slip_limit_En_k, DW_MCU_Slip_Limit_Val *localDW);
void TCU_Rate_1_4s_NewShift2(boolean_T Enable_a, real_T Torque_IN, real32_T
  *TRQ_OUT, DW_TCU_Rate_1_4s_NewShift2 *localDW);
void TCU_Rate_1_4s_NewShift2_n(boolean_T Enable_b, real_T Torque_IN, real32_T
  *TRQ_OUT, DW_TCU_Rate_1_4s_NewShift2_b *localDW);
void time_debounce_f(boolean_T *output_a, DW_time_debounce *localDW);
void time_debounce_nf(boolean_T *output_a, DW_time_debounce *localDW);
void time_debounce(boolean_T Speedjudge, real_T KeVSMR_t_TimeDely_c, real_T
                   STEP_TIME_c, boolean_T *output_a, DW_time_debounce *localDW);
void Subsystem_d2(uint8_T Enable_j, uint16_T In1_m, uint16_T *Out1);
void Chart_nq(DW_Chart_k *localDW);
void Chart_pi(DW_Chart_k *localDW);
void Chart_c5(RT_MODEL * const M, DW_Chart_k *localDW);
void Chart_nv(RT_MODEL * const M, DW_Chart_k *localDW);
void Chart_oi(RT_MODEL * const M, boolean_T UDS_3102C1AA_r_ok, real_T
              *UDS_3102C1AA_r_cov_h, DW_Chart_k *localDW);
void fOsekNM_mf(void);
void fOsekNM_l(void);
void fOsekNM_o(void);
void fOsekNM_e(void);
void fOsekNM_b(void);
void fOsekNM(void);
void CtrlH5ms_j(void);
void CtrlH5ms_g(void);
void CtrlH5ms_n(void);
void CtrlH5ms_e(void);
void CtrlH5ms_l(void);
void CtrlH5ms(void);
void MtrTorqueLimit(void);
void WH11_12_15_VDC_V1_1_03L_GLB_BW_step0(void);
void WH11_12_15_VDC_V1_1_03L_GLB_BW_step1(void);
void WH11_12_15_VDC_V1_1_03L_GLB_BW_step2(void);
void WH11_12_15_VDC_V1_1_03L_GLB_BW_step3(void);
void WH11_12_15_VDC_V1_1_03L_GLB_BW_step4(void);
void WH11_12_15_VDC_V1_1_03L_GLB_BW_step5(void);
void WH11_12_15_VDC_V1_1_03L_GLB_BW_step6(void);
void WH11_12_15_VDC_V1_1_03L_GLB_BW_step7(void);
void WH11_12_15_VDC_V1_1_03L_GLB_BW_step8(void);

#endif

