/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_STATE_ADMISSION_H
#define RT_STATE_ADMISSION_H
#include "../../../runtime/link/kernel_rule.h"
#include "state_contract.h"
/* A family fragment: original first, then every co-running version.
 * Fragments naming the same object share the first fragment's original.
 * Each writer preserves that envelope, and that envelope
 * establishes every peer's entry invariant. No adjacent-version leap is used.
 * Existing Native owners must provide the complete family and source/lock/
 * lifetime contracts, as for the other L6 admission obligations. */
struct rt_state_family {
 const struct rt_state_contract *const *versions;
 size_t count;
};
int rt_state_families(const struct rt_state_family *, size_t, struct rt_state_error *);
/* Shared by L6 object rules, L7 handle rules and L8 view choices. All FDs in
 * versions have already been loaded (verified/trusted/native as recorded).
 * Incompatibility leaves the old rule and every object untouched. */
int rt_kernel_rule_link_state(int program, const struct bpf_kernel_rule_version *,
 uint32_t count, const struct rt_state_family *, size_t families, struct rt_state_error *);
#endif
