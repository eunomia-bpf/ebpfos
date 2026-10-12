/* SPDX-License-Identifier: GPL-2.0-only */
#include <linux/mm_types.h>
/* Test objects are private. No native kernel mm object or address is imported. */
struct rt_vm_storage { struct mm_struct objects[3]; };
struct rt_vm_storage rt_vm_storage;
