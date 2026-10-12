// SPDX-License-Identifier: GPL-2.0-only
/* Emit the original statement macros as small native functions. These
 * diagnostic definitions are not linked or registered; caller imports and
 * execution/context contracts must be resolved separately.
 */
#include <asm/barrier.h>

#define RETAIN_FENCE(name) \
	static noinstr void ebpfos_native_##name(void) { name(); } \
	static __typeof__(&ebpfos_native_##name) const __used \
		ebpfos_body_##name = &ebpfos_native_##name
RETAIN_FENCE(__mb);
RETAIN_FENCE(__rmb);
RETAIN_FENCE(__wmb);
