/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_WHEEL_COMPONENT_H
#define RT_WHEEL_COMPONENT_H
struct rt_wheel_record {unsigned long bucket_expiry;long index;};
struct rt_wheel_request {unsigned long expires,clock;struct rt_wheel_record result;unsigned hold,before,after;};
struct rt_wheel_hold {unsigned long long entered,stop,timed_out;};
extern struct rt_wheel_record rt_wheel_owned;
extern volatile struct rt_wheel_hold rt_wheel_hold;
int rt_wheel_entry(struct rt_wheel_request *);
#endif
