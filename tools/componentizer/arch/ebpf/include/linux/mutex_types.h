/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _EBPF_ARCH_MUTEX_TYPES_H
#define _EBPF_ARCH_MUTEX_TYPES_H

/* Component state stores a lock handle; the mutex itself stays in L1. */
struct mutex {
	unsigned long handle;
};

#endif
