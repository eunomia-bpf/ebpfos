/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef OWNED_EPOCH_TYPES_H
#define OWNED_EPOCH_TYPES_H
struct v_epoch_old { unsigned int a, b; unsigned long long spare; };
struct v_epoch_new { unsigned long long a, b; };
#endif
