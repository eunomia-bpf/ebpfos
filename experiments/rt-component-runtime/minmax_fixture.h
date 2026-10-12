/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_MINMAX_FIXTURE_H
#define RT_MINMAX_FIXTURE_H
struct minmax_sample { unsigned int t, v; };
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
