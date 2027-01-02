// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
/* Descriptor roots: their bytecode is never the native implementation. */
#ifdef BAD_DESCRIPTOR
SEC("component.native/rt_component_a")
#else
SEC("component.native/rt_component_a/component_native_fixture:rt_component_a")
#endif
int native_a(void *context) {return -777;}
#ifdef DUPLICATE_MEMBER
SEC("component/rt_component_a") int duplicate(void *context) {return 0;}
#endif
#ifndef MISSING_MEMBER
#ifndef MIXED
SEC("component.native/rt_component_b/component_native_fixture:rt_component_b")
int native_b(void *context) {return -888;}
#else
__attribute__((__noinline__)) long rt_component_b(long value) {return value+2;}
SEC("component/rt_component_b") int load_b(unsigned long *context) {return rt_component_b(context[0]);}
#endif
#endif
char LICENSE[] SEC("license") = "GPL";
