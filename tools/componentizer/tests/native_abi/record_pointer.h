/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef P_RECORD_POINTER_H
#define P_RECORD_POINTER_H
#include "stack_types.h"
struct pointer_pair { const word *data; word tag; };
struct pointer_wide { word tag; const word *data; word extra; };
struct pointer_entry_pair { const word __attribute__((btf_type_tag("nonnull"))) *data; word tag; };
struct record_entry_request { word input, result; };
#define RECORD_ENTRY_REQUEST 0x50524543U
typedef word (*record_pair_fn)(struct pointer_pair,word);
typedef word (*record_wide_fn)(struct pointer_wide,word);
typedef word (*record_rollback_fn)(word,word,word,word,word,struct pointer_pair,word);
struct record_pointer_ops { record_pair_fn pair; record_wide_fn wide; record_rollback_fn rollback; };
#define RECORD_POINTER_BIAS 0x9372ab05fc4d186eUL
static inline word record_pair_value(struct pointer_pair v,word x) { return *v.data*3+v.tag*5+x*7; }
static inline word record_wide_value(struct pointer_wide v,word x) { return v.tag*3+*v.data*5+v.extra*7+x*11; }
static inline word record_rollback_value(word a,word b,word c,word d,word e,struct pointer_pair v,word z)
{ return a*3+b*5+c*7+d*11+e*13+*v.data*17+v.tag*19+z*23; }
#endif
