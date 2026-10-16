// SPDX-License-Identifier: GPL-2.0-only
#pragma once
using Word=unsigned long long;
struct Values {Word x,y,out[8];};
__attribute__((always_inline)) inline void calculate(Values *v){
 Word x=v->x,y=v->y;
 v->out[0]=static_cast<unsigned>(x);
 v->out[1]=static_cast<unsigned>(x+y);
 v->out[2]=x*static_cast<unsigned>(y);
 v->out[3]=(x>>32)+static_cast<unsigned>(y);
 v->out[4]=static_cast<unsigned>(x)>0x80000000U?static_cast<unsigned>(y):static_cast<unsigned>(x);
 v->out[5]=Word(static_cast<unsigned>(x))*static_cast<unsigned>(y);
 v->out[6]=x&0xfffffffeULL;
 v->out[7]=static_cast<long long>(x)>>32;
}
