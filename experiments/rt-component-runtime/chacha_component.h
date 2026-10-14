/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_CHACHA_COMPONENT_H
#define RT_CHACHA_COMPONENT_H
#include <linux/types.h>
typedef __u32 u32;
struct chacha_state { u32 x[16]; };
struct rt_chacha_request {
 unsigned rounds,hold,before,after;
 unsigned char first[64],second[64];
 struct chacha_state result;
};
struct rt_chacha_hold {unsigned long long entered,stop,timed_out;};
extern struct chacha_state rt_chacha_owned;
extern volatile struct rt_chacha_hold rt_chacha_hold;
int rt_chacha_entry(struct rt_chacha_request *);
#endif
