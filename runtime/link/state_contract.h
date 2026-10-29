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
/* Zero succeeds. EPROTO rejects co-running state, never compilation or a
 * program tier. Both programs must already have reached their loader. */
int rt_state_compatible(const struct rt_state_contract *,
                        const struct rt_state_contract *, struct rt_state_error *);
#endif
