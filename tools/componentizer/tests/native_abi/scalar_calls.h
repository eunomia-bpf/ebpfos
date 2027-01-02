/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef P_SCALAR_CALLS_H
#define P_SCALAR_CALLS_H
#include "types.h"
typedef word (*scalar7_fn)(word,word,word,word,word,word,word);
typedef word (*scalar10_fn)(word,word,word,word,word,word,word,word,word,word);
struct p_scalar_ops { scalar7_fn seven; scalar10_fn ten; };
static inline word scalar7_value(word a,word b,word c,word d,word e,word f,word g)
{ return a*3+b*5+c*7+d*11+e*13+f*17+g*19; }
static inline word scalar10_value(word a,word b,word c,word d,word e,word f,word g,word h,word i,word j)
{ return scalar7_value(a,b,c,d,e,f,g)+h*23+i*29+j*31; }
#define SCALAR7_BIAS 0x591ac347e20bd8f3UL
#define SCALAR10_BIAS 0xe2173b9f0546c8adUL
#endif
