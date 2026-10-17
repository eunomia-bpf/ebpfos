/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef ACTIVE_HELPER_CLOSE_ABI
#define ACTIVE_HELPER_CLOSE_ABI
#include <linux/types.h>
#include <linux/ioctl.h>
struct rebind_answer { __u64 first,second,local_errors,calls,helper_result,helper_calls,helper_errors; };
struct rebind_request { __u64 seed; __u32 compiled,pause; __u64 timeouts; struct rebind_answer answer; };
#define REBIND_RUN _IOWR('r',0x75,struct rebind_request)
#define REBIND_POLL _IOR('r',0x76,__u32)
#define REBIND_RELEASE _IO('r',0x77)
#define REBIND_NATIVE_SET _IO('r',0x78)
static inline __u64 step_value(__u64 seed,unsigned generation){return ((__u64)(generation+1)<<32)|(seed&0xffffffffULL);}
#endif
