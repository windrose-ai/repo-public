#ifndef RTW_HEADER_WH11_12_15_VDC_V1_1_03L_GLB_BW_types_h_
#define RTW_HEADER_WH11_12_15_VDC_V1_1_03L_GLB_BW_types_h_
#include "rtwtypes.h"
#include "multiword_types.h"
#include "zero_crossing_types.h"

#ifndef struct_tag_H0fs4mgJTYItl3d48WRhE
#define struct_tag_H0fs4mgJTYItl3d48WRhE

struct tag_H0fs4mgJTYItl3d48WRhE
{
  int32_T isInitialized;
  boolean_T isSetupComplete;
  real32_T pCumSum;
  real32_T pCumSumRev[9];
  real32_T pCumRevIndex;
};

#endif

#ifndef typedef_g_dsp_private_SlidingWindowAver
#define typedef_g_dsp_private_SlidingWindowAver

typedef struct tag_H0fs4mgJTYItl3d48WRhE g_dsp_private_SlidingWindowAver;

#endif

#ifndef struct_tag_PMfBDzoakfdM9QAdfx2o6D
#define struct_tag_PMfBDzoakfdM9QAdfx2o6D

struct tag_PMfBDzoakfdM9QAdfx2o6D
{
  uint32_T f1[8];
};

#endif

#ifndef typedef_cell_wrap
#define typedef_cell_wrap

typedef struct tag_PMfBDzoakfdM9QAdfx2o6D cell_wrap;

#endif

#ifndef struct_tag_EUrOnOOWze30mzaouvpcRG
#define struct_tag_EUrOnOOWze30mzaouvpcRG

struct tag_EUrOnOOWze30mzaouvpcRG
{
  boolean_T matlabCodegenIsDeleted;
  int32_T isInitialized;
  boolean_T isSetupComplete;
  boolean_T TunablePropsChanged;
  cell_wrap inputVarSize;
  g_dsp_private_SlidingWindowAver *pStatistic;
  int32_T NumChannels;
};

#endif

#ifndef typedef_dsp_simulink_MovingAverage
#define typedef_dsp_simulink_MovingAverage

typedef struct tag_EUrOnOOWze30mzaouvpcRG dsp_simulink_MovingAverage;

#endif

typedef struct tag_RTM RT_MODEL;

#endif

