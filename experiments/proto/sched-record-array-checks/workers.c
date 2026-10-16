// SPDX-License-Identifier: GPL-2.0-only
// Read-only fixture for the 101-record selection shape, not a scheduler body.
typedef unsigned long long u64;
struct record { u64 unused, value; };
static const volatile struct record table[101] = { [0] = {0,1}, [50] = {0,51}, [100] = {0,101} };
#define MAX100 __attribute__((btf_decl_tag("arg:max:100")))
__attribute__((noinline)) u64 array_before(unsigned i MAX100){return table[i].value;}
__attribute__((noinline)) u64 array_after(unsigned i){return table[i].value;}
__attribute__((noinline)) u64 array_before_twin(unsigned i MAX100){return table[i].value;}
char LICENSE[] __attribute__((section("license"),used))="GPL";
