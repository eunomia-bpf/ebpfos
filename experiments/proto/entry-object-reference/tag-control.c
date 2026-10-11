/* SPDX-License-Identifier: GPL-2.0-only */
/* The same declarations are compiled as C and C++ in the host diagnostic. */
#include <linux/bpf.h>
struct tag_object { __u64 value; struct bpf_refcount refs; };
struct tag_slot {
#ifdef TAG_AFTER_FIELD
 struct tag_object *object __attribute__((btf_type_tag("kptr")));
#else
 struct tag_object __attribute__((btf_type_tag("kptr"))) *object;
#endif
};
struct tag_slot tag_control;
