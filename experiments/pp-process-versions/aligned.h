/* SPDX-License-Identifier: GPL-2.0-only */
#pragma once
#define PP_ALIGNED_LENGTH (512UL*4096)
#define PP_ALIGNED_SPAN 65536UL
#define PP_ALIGNED_PHASES 5
static const unsigned pp_aligned_versions[2][PP_ALIGNED_PHASES]={{0,2,0,2,1},{2,0,2,1,2}};
static int pp_aligned_result(unsigned version,unsigned long address)
{return version==0||(version==2&&(address&65535))?-22:0;}
