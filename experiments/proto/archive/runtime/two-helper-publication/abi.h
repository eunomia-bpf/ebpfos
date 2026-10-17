/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef TWO_HELPER_PUBLICATION_ABI
#define TWO_HELPER_PUBLICATION_ABI
#include <linux/types.h>
#include <linux/ioctl.h>
struct publication_answer { __u64 first,second,new_a,new_b,calls,helper_calls,local_errors; };
struct publication_request { __u64 seed; __u32 compiled,reserved; struct publication_answer answer; };
#define PUBLICATION_RUN _IOWR('p',0x75,struct publication_request)
#define PUBLICATION_RESET _IO('p',0x76)
#define PUBLICATION_NATIVE_SET _IO('p',0x77)
static inline __u64 step_value(__u64 seed,unsigned generation){return ((__u64)(generation+1)<<32)|(seed&0xffffffffULL);}
#endif
