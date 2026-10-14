/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_WHEEL_SAMPLES_H
#define RT_WHEEL_SAMPLES_H
#define RT_WHEEL_SAMPLES 32
struct rt_wheel_sample {unsigned long long expires,clk,bucket;unsigned result,complete;};
struct rt_wheel_samples {unsigned long long seen;struct rt_wheel_sample records[RT_WHEEL_SAMPLES];};
#endif
