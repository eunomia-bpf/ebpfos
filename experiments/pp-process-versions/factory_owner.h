/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef PP_FACTORY_OWNER_H
#define PP_FACTORY_OWNER_H
/* Native diagnostic owner contract, shared with its compiled projection. */
struct policy_file {
 struct file *view;
 struct vm_operations_struct mapping_operations;
};
#endif
