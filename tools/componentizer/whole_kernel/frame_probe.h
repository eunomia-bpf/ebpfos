// SPDX-License-Identifier: GPL-2.0-only OR MIT
#pragma once
struct frame_context { unsigned long seed,reserved[21],observations[5]; };
#ifdef __cplusplus
extern "C" {
#endif
int frame_probe(struct frame_context *);
#ifdef __cplusplus
}
#endif
