// SPDX-License-Identifier: GPL-2.0-only
#include "abi.h"
extern "C" {
void rebind_pause() __attribute__((section(".ksyms")));
struct rebind_answer counts;
}
static rebind_answer *body_answer(){return &counts;}
#define BODY_UNROLL _Pragma("clang loop unroll(full)")
#include "helper.h"
extern "C" {
__attribute__((section("freplace/version_step"),used))
unsigned replacement(__u64 seed){return replacement_body(seed);}
__attribute__((section("license"),used)) char replacement_license[]="GPL";
}
