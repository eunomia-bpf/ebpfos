/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef WK_SHA_BATCH_H
#define WK_SHA_BATCH_H
#include "fixture.h"
struct wk_sha_batch {
 unsigned algorithm, count, result, reserved;
 unsigned long long elapsed;
};
int wk_sha_batch_entry(struct wk_sha_batch *);
#endif
