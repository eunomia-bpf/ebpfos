/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_MINMAX_FIXTURE_H
#define RT_MINMAX_FIXTURE_H
/* Keep source typedefs as well as byte offsets in the fixture's BTF. */
typedef unsigned int __u32;
typedef __u32 u32;
struct minmax_sample { u32 t, v; };
struct minmax { struct minmax_sample s[3]; };
struct rt_request {
 unsigned int operation, reset, window, time, measurement;
};
struct rt_observation {
 struct minmax state;
 unsigned int returned, calls;
};
extern struct rt_observation rt_observation;
int rt_minmax_entry(const struct rt_request *);
#endif
