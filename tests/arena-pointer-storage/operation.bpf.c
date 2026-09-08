// SPDX-License-Identifier: MIT
/* Typed source for the upstream arena storage experiment, not Linux lowering. */
typedef unsigned long __attribute__((address_space(1))) arena_word;
struct pointer_slot { arena_word *target; };
int arena_operation(struct pointer_slot __attribute__((address_space(1))) *root)
{
	arena_word *target = root->target;
	*target += 1;
	return *target;
}
