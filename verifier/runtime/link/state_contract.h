/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_STATE_CONTRACT_H
#define RT_STATE_CONTRACT_H
#include <stddef.h>
#include <stdint.h>

/* Generated from source IR plus the BTF used by that source. Meanings,
 * accepted states and entry lock/lifetime obligations are declarations;
 * derivation checks all accesses and computes every possible stored value.
 * No field in this description is read on an ordinary call path. */
struct rt_state_field {
 const char *name, *meaning;
 uint32_t offset, bits;
 uint64_t accept_min, accept_max, write_min, write_max;
 int writes;
};
struct rt_state_contract {
 const char *object, *layout, *protocol;
 const struct rt_state_field *fields;
 size_t count;
};
struct rt_state_error {
 const char *object, *field, *reason;
};
/* Check future stores in both directions. This does not establish the
 * initial state; admission uses rt_state_admit_peer below. Zero succeeds;
 * EPROTO rejects shared state, never compilation or a program tier. Both
 * programs must already have reached their loader. */
int rt_state_compatible(const struct rt_state_contract *,
                        const struct rt_state_contract *, struct rt_state_error *);
/* In addition to mutual preservation, prove that current original states
 * satisfy the new peer's entry invariant. The original is the first argument. */
int rt_state_admit_peer(const struct rt_state_contract *original,
                       const struct rt_state_contract *peer, struct rt_state_error *);
#endif
