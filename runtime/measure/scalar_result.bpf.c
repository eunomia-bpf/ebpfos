// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
typedef struct { unsigned char b[16]; } guid_t;
extern const guid_t guid_null __ksym;
#include "scalar_result_body.h"
#ifdef WORD_PROGRAM
const unsigned long words[2]={90,165};
BODY const unsigned long *read_word(unsigned index){return words+(index&1);}
SEC("syscall") int program(void *ctx){return read_word(0)[0]+read_word(1)[0];}
#elif defined(PROGRAM_ENTRY)
SEC("syscall") int program(void *ctx){return u_guid_forward(0)->b[15]+u_guid_byte(15)[0]+7;}
#else
SEC("component/scalar-result") int load_result(__u64 *ctx){u_guid_result(ctx[0]);return 0;}
#if CASE == 0
SEC("component/scalar-forward") int load_forward(__u64 *ctx){u_guid_forward(ctx[0]);return 0;}
SEC("component/scalar-byte") int load_byte(__u64 *ctx){u_guid_byte(ctx[0]);return 0;}
#endif
#endif
char LICENSE[] SEC("license")="GPL";
