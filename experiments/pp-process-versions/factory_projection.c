// SPDX-License-Identifier: GPL-2.0-only
/* The owner supplies layout and lifetime; the LLVM pass retargets the store
 * in the original Linux constructor and inlines this read-only projection. */
#include <linux/mm.h>
#include <linux/file.h>
#include "factory_owner.h"
const struct vm_operations_struct *pp_factory_operations(struct vm_area_desc *description)
{
 struct policy_file *owner=description->file->private_data;
 return &owner->mapping_operations;
}
