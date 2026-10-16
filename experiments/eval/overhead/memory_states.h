/* SPDX-License-Identifier: GPL-2.0-only */
#pragma once
#define EV_MEMORY_STATES 20
#define EV_MEMORY_STATE_SLOTS (2 * EV_MEMORY_STATES)
/* state: ((anon relation * 2 + merge_next) * 2 + returned_true).
 * relation: both NULL, target NULL, source NULL, shared non-NULL, unequal non-NULL.
 * Only the shared relations determine the original result without more fields.
 */
