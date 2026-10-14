/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_CHACHA_LAYOUT_TYPES_H
#define RT_CHACHA_LAYOUT_TYPES_H
#include "chacha_component.h"
struct rt_chacha_record {struct chacha_state state;};
struct rt_chacha_record_v2 {unsigned long long reserved;struct chacha_state state;};
extern struct rt_chacha_record rt_chacha_layout_old;
extern struct rt_chacha_record_v2 rt_chacha_layout_new;
int rt_migrate_forward(const struct rt_chacha_record *,struct rt_chacha_record_v2 *);
int rt_migrate_reverse(const struct rt_chacha_record_v2 *,struct rt_chacha_record *);
#define RT_CHACHA_INITIAL_WORDS {0x61707865,0x3320646e,0x79622d32,0x6b206574,0x03020100,0x07060504,0x0b0a0908,0x0f0e0d0c,0x13121110,0x17161514,0x1b1a1918,0x1f1e1d1c,0xfffffffc,0x09000000,0x4a000000,0}
#endif
