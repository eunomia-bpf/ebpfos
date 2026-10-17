// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <stdint.h>
// A retry-removal proposal has no observed call-count opportunity when the
// completed native job already uses one call per unit. This is a heuristic
// proposal decision, never verification or a prediction of future timing.
static inline bool agent_observed_retry_work(uint64_t units,uint64_t completed,
                                            uint64_t retries,uint64_t calls){
 return units && completed==units && retries && calls>units;
}
