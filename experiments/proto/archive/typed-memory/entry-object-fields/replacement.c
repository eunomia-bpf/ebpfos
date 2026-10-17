/* SPDX-License-Identifier: GPL-2.0-only */
#include "abi.h"
struct answer counts;
static struct answer *body_answer(void) { return &counts; }
#include "step.h"
#ifdef HELPER_B
__attribute__((section("freplace/version_b"), used)) unsigned replacement(__u64 seed) { return step_effect(seed, 1, 1); }
#else
__attribute__((section("freplace/version_a"), used)) unsigned replacement(__u64 seed) { return step_effect(seed, 0, 1); }
#endif
__attribute__((section("license"), used)) char replacement_license[] = "GPL";
