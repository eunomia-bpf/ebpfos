/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_REFERENCE_STORAGE_HOLD_H
#define RT_REFERENCE_STORAGE_HOLD_H
struct rt_storage_hold { unsigned long long armed,entered,stop,timed_out; };
extern volatile struct rt_storage_hold rt_storage_hold;
#endif
