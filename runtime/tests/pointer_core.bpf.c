// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#define PC_ENTRY __attribute__((noinline))
#define PC_ARGUMENT __attribute__((btf_decl_tag("arg:untrusted")))
#include "pointer_core_functions.h"
SEC("component/rt_pointer_core") int load_pointer(unsigned long *ctx)
{PC_PAYLOAD object={};return rt_pointer_core(&object,ctx[1]);}
char LICENSE[] SEC("license")="GPL";
