/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef PP_FACTORY_EFFECT_LAYOUT_H
#define PP_FACTORY_EFFECT_LAYOUT_H
/* Owned diagnostic recovery records, not a relayout of Linux's VMA/file.
 * Only the cold serialized owner accesses these fields. Existing mappings
 * supply real aliasing/storage; consumer observations remain external. */
struct rt_effect_old { unsigned long long accepted, delivered; };
struct rt_effect_new { unsigned long long reserved, delivered, accepted; };
#endif
