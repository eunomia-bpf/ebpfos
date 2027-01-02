/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef P_AGGREGATE_CALLS_H
#define P_AGGREGATE_CALLS_H
#include "stack_types.h"
typedef word (*value_pair_fn)(struct abi_pair, word);
typedef word (*value_wide_fn)(struct abi_wide, word);
typedef word (*value_rollback_fn)(word,word,word,word,word,struct abi_pair,word);
typedef struct abi_wide (*value_sret_fn)(word);
struct p_value_ops { value_pair_fn pair; value_wide_fn wide; value_rollback_fn rollback; value_sret_fn sret; };
#define VALUE_BIAS 0x89bacd234f561078UL
static inline word value_pair(struct abi_pair v,word x) { return v.lo*3+v.hi*5+x*7; }
static inline word value_wide(struct abi_wide v,word x) { return v.a*3+v.b*5+v.c*7+x*11; }
static inline word value_rollback(word a,word b,word c,word d,word e,struct abi_pair v,word z)
{ return a*3+b*5+c*7+d*11+e*13+v.lo*17+v.hi*19+z*23; }
static inline struct abi_wide value_sret(word x)
{ struct abi_wide v={x*3+7,x*5+11,x*13+17};return v; }
#endif
