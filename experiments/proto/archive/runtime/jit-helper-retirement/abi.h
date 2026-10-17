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
struct retirement_watch {
 __u64 code,free_enter_ns,free_return_ns,caller_return_ns,block_bytes;
 __u32 entered,returned,entered_before_release,entered_before_caller_return,missed;
};
#define RETIRE_ARM _IOW('r',0x79,__u64)
#define RETIRE_POLL _IOR('r',0x7a,struct retirement_watch)
static inline __u64 step_value(__u64 seed,unsigned generation){return ((__u64)(generation+1)<<32)|(seed&0xffffffffULL);}
#endif
