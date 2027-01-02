/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#ifndef OWNED_EPOCH_TYPES_H
#define OWNED_EPOCH_TYPES_H
#ifdef RT_DYNAMIC_GROW
struct v_epoch_old { unsigned int a, b; };
#else
struct v_epoch_old { unsigned int a, b; unsigned long long spare; };
#endif
struct v_epoch_new { unsigned long long a, b; };
#endif
