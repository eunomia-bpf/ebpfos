// SPDX-License-Identifier: GPL-2.0-only
// Signatures for the checked per-CPU selection fragment.
typedef unsigned long long u64;
#define MAX7 __attribute__((btf_decl_tag("arg:max:7")))
__attribute__((noinline)) u64 cpu_before(unsigned cpu MAX7){return 0;}
__attribute__((noinline)) u64 cpu_after(unsigned cpu){return 0;}
__attribute__((noinline)) u64 cpu_before_twin(unsigned cpu MAX7){return 0;}
char LICENSE[] __attribute__((section("license"),used))="GPL";
