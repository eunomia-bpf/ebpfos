// SPDX-License-Identifier: GPL-2.0-only
#include "measure.h"
#ifndef WK_MAX_COUNT
#define WK_MAX_COUNT 1024
#endif
#ifdef WK_NATIVE
extern "C" unsigned long long wk_native_clock();
static unsigned long long clock_ns(){return wk_native_clock();}
#else
static unsigned long long clock_ns(){return ((unsigned long long(*)())5)();}
#endif
extern "C" __attribute__((section("syscall"),used)) int wk_crc_price_entry(wk_crc_price_request *request){
 const unsigned count=request->count,length=request->length;
 if(count>WK_MAX_COUNT || length>8192)return -22;
 auto begin=clock_ns();unsigned long long sum=0;
 for(unsigned i=0;i<count;++i)sum+=rt_crc_apply(length);
 request->sum=sum;request->elapsed=clock_ns()-begin;return 0;
}
