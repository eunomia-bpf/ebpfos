// SPDX-License-Identifier: GPL-2.0-only
// Register-only instruction-cost fixture, not a scheduler source body.
typedef unsigned long long u64;
#define MAX __attribute__((btf_decl_tag("arg:max:128")))
#define BODY u64 x=1337; \
 _Pragma("clang loop unroll(disable)") \
 for(unsigned i=0;i<n;++i){x=(x^(x>>7))*0x9e3779b1ULL+i;asm volatile("":"+r"(x));} \
 return x;
__attribute__((noinline)) u64 loop_before(unsigned n MAX){BODY}
__attribute__((noinline)) u64 loop_checked(unsigned n){BODY}
__attribute__((noinline)) u64 loop_cold(unsigned n){BODY}
__attribute__((noinline)) u64 loop_cold_sunk(unsigned n){BODY}
__attribute__((noinline)) u64 loop_before_twin(unsigned n MAX){BODY}
char LICENSE[] __attribute__((section("license"),used))="GPL";
