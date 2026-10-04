/* SPDX-License-Identifier: GPL-2.0 */
#pragma once
#include "live_arena.h"
int version_publication(struct gm_live_arena *candidate, const void *original,
			unsigned int used, unsigned int origin,
			unsigned int owner, unsigned int child,
			unsigned long long added, unsigned int copied);
