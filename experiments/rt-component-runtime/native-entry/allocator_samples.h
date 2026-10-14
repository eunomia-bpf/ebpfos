/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_ALLOCATOR_SAMPLES_H
#define RT_ALLOCATOR_SAMPLES_H
#define RT_ALLOCATOR_SAMPLES 32
struct rt_allocator_sample {
 int before[8],after[8];int start,end;
 unsigned long long tid;
 unsigned entered,complete;
};
struct rt_allocator_samples {unsigned long long seen;struct rt_allocator_sample records[RT_ALLOCATOR_SAMPLES];};
#endif
