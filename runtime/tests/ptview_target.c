// SPDX-License-Identifier: GPL-2.0-only
/* Separate TU and page: the caller really executes a direct call, and its
 * timing code cannot prefetch the changed entry page by sharing that page. */
#include <linux/compiler.h>
#define BODY __attribute__((__noinline__,optnone,aligned(4096))) __visible
long l8_original_step(long);
long l8_target_end(long);
BODY long l8_original_step(long x) { return x + 17; }
BODY long l8_target_end(long x) { return x; }
