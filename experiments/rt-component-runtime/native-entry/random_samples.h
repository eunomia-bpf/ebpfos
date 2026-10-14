/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_RANDOM_SAMPLES_H
#define RT_RANDOM_SAMPLES_H
#define RT_RANDOM_SAMPLES 64
#define RT_RANDOM_WORDS 8192
struct rt_random_request {unsigned long long start,range,result;};
struct rt_random_sample {unsigned long long task,start,range,result,begin,end,complete;};
struct rt_random_samples {unsigned long long seen;struct rt_random_sample records[RT_RANDOM_SAMPLES];};
struct rt_random_word {unsigned long long task,time,value;};
struct rt_random_words {unsigned long long seen;struct rt_random_word records[RT_RANDOM_WORDS];};
#endif
