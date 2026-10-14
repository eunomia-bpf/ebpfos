/* SPDX-License-Identifier: GPL-2.0-only */
/* Diagnostic records, never component state or a source-call input limit. */
#ifndef RT_PELT_SAMPLES_H
#define RT_PELT_SAMPLES_H
#define RT_PELT_SAMPLES 512
struct rt_pelt_sample {
 unsigned long long periods;
 unsigned d1,d3,result,complete;
};
struct rt_pelt_samples {
 unsigned long long seen;
 struct rt_pelt_sample records[RT_PELT_SAMPLES];
};
#endif
