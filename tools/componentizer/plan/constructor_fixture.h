/* SPDX-License-Identifier: GPL-2.0-only */
struct constructor_ops {unsigned long marker;int (*decision)(int);};
struct constructor_other_ops {unsigned long marker;int (*decision)(int);};
struct constructor_owner {unsigned long unrelated;struct constructor_ops operations;};
struct constructor_desc {
 struct constructor_owner *owner;
 const struct constructor_ops *operations;
 unsigned valid,skip,observed,value;
};
extern const struct constructor_ops original_operations;
void constructor_effect(struct constructor_desc *);
