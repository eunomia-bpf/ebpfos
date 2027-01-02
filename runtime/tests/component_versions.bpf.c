// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#define BODY __attribute__((__noinline__))
#include "component_functions.h"
#ifndef ROOT_A
#define ROOT_A load_a
#endif
#ifndef ROOT_B
#define ROOT_B load_b
#endif
#ifdef REVERSE_ROOTS
SEC("component/rt_component_b") int ROOT_B(unsigned long *context) {return rt_component_b(context[0]);}
#endif
SEC("component/rt_component_a") int ROOT_A(unsigned long *context) {return rt_component_a(context[0]);}
#ifndef MISSING_MEMBER
#ifndef REVERSE_ROOTS
SEC("component/rt_component_b") int ROOT_B(unsigned long *context) {return rt_component_b(context[0]);}
#endif
#endif
char LICENSE[] SEC("license") = "GPL";
