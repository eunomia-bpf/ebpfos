// SPDX-License-Identifier: GPL-2.0-only
#include "oracle.h"
#define SEC(name) __attribute__((section(name),used))
typedef unsigned long long u64;
extern u64 loop_before(unsigned),loop_checked(unsigned),loop_cold(unsigned),loop_cold_sunk(unsigned),loop_before_twin(unsigned);
static u64 (*const now)(void)=(void *)5;
#define ROOT(name,fn,n) SEC("syscall") int name(void *ctx){ \
 u64 expected=fn(n),sum=0,start=now(); \
 _Pragma("clang loop unroll(disable)") \
 for(unsigned i=0;i<256;++i)sum+=fn(n); \
 u64 elapsed=now()-start; \
 return expected==EXPECTED_##n && sum==256*EXPECTED_##n && elapsed<0x80000000ULL ? (unsigned)elapsed : -1;}
#define VALUE(name,fn,n) SEC("syscall") int name(void *ctx){return fn(n)==EXPECTED_##n;}
#define LENGTH(n) ROOT(proof_##n,loop_before,n) ROOT(checked_##n,loop_checked,n) ROOT(cold_##n,loop_cold,n) ROOT(twin_##n,loop_before_twin,n) ROOT(sunk_##n,loop_cold_sunk,n) \
 VALUE(proof_value_##n,loop_before,n) VALUE(checked_value_##n,loop_checked,n) VALUE(cold_value_##n,loop_cold,n) VALUE(twin_value_##n,loop_before_twin,n) VALUE(sunk_value_##n,loop_cold_sunk,n)
LENGTH(0)
LENGTH(1)
LENGTH(2)
LENGTH(8)
LENGTH(64)
SEC("syscall") int bad_bound(void *ctx){return loop_before(129);}
SEC("syscall") int stress_checked(void *ctx){return loop_checked(~0U);}
SEC("syscall") int stress_cold(void *ctx){return loop_cold(~0U);}
SEC("syscall") int stress_sunk(void *ctx){return loop_cold_sunk(~0U);}
