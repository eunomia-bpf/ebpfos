/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef P_POINTER_CALLS_H
#define P_POINTER_CALLS_H
#include "stack_types.h"
typedef word (*pointer7_fn)(word,word,word,word,word,word,const word *);
typedef word (*pointer6_fn)(word,word,word,word,word,const word *);
struct p_pointer_ops { pointer7_fn run; pointer6_fn six; };
#define POINTER_BIAS 0x5981acd74b3e620fUL
static inline word pointer_value(word a,word b,word c,word d,word e,word f,const word *p)
{ return p?a*3+b*5+c*7+d*11+e*13+f*17+*p*19:0; }
static inline word pointer_value6(word a,word b,word c,word d,word e,const word *p)
{ return p?a*3+b*5+c*7+d*11+e*13+*p*17:0; }
#endif
