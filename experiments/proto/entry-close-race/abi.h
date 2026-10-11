/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef ENTRY_CLOSE_RACE_ABI
#define ENTRY_CLOSE_RACE_ABI
#include <linux/types.h>
#include <linux/ioctl.h>
#define ED_CLOSED (1ULL<<63)
enum gate_operation { ED_CALL, ED_CLOSE, ED_OPEN };
struct publication_answer {
 __u64 first,second,new_a,new_b,calls,helper_calls,local_errors;
 __u64 gate,attempts,denied_closed,denied_contended,admitted,close_calls,open_calls,open_errors;
 __u64 seen_gate,cas_observed,cas_attempts;
};
struct gate_request { __u64 seed; __u32 compiled,operation,pause,reserved; };
struct gate_observation { struct publication_answer answer; __u64 timeouts; };
#define GATE_RUN _IOW('g',0x75,struct gate_request)
#define GATE_RESET _IO('g',0x76)
#define GATE_NATIVE_SET _IO('g',0x77)
#define GATE_ARM _IO('g',0x78)
#define GATE_POLL _IOR('g',0x79,__u32)
#define GATE_RELEASE _IO('g',0x7a)
#define GATE_OBSERVE _IOR('g',0x7b,struct gate_observation)
static inline __u64 step_value(__u64 seed,unsigned generation){return ((__u64)(generation+1)<<32)|(seed&0xffffffffULL);}
#endif
