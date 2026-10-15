// SPDX-License-Identifier: GPL-2.0-only
typedef unsigned long long U64;
extern U64 randomize_page(U64,U64);
extern U64 get_random_u64(void) __attribute__((section(".ksyms")));
__attribute__((section("fentry/randomize_page"),used))
U64 bare(U64 *ctx){return randomize_page(ctx[0],ctx[1]);}
char entry_license[] __attribute__((section("license"),used))="GPL";
