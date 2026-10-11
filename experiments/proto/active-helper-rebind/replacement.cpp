// SPDX-License-Identifier: GPL-2.0-only
#include "abi.h"
extern "C" {
struct rebind_answer counts;
__attribute__((section("freplace/version_step"),used))
unsigned replacement(__u64 seed){counts.helper_result=step_value(seed,1);return 0;}
__attribute__((section("license"),used)) char replacement_license[]="GPL";
}
