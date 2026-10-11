// SPDX-License-Identifier: GPL-2.0-only
#include "abi.h"
#ifndef GENERATION
#define GENERATION 1
#endif
extern "C" { struct publication_answer counts; }
static publication_answer *body_answer(){return &counts;}
#include "step.h"
extern "C" {
#ifdef HELPER_B
__attribute__((section("freplace/version_b"),used))
unsigned replacement(__u64 seed){return step_effect(seed,1,GENERATION);}
#else
__attribute__((section("freplace/version_a"),used))
unsigned replacement(__u64 seed){return step_effect(seed,0,GENERATION);}
#endif
__attribute__((section("license"),used)) char replacement_license[]="GPL";
}
