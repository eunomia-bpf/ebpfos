// SPDX-License-Identifier: GPL-2.0-only
#include "constructor_fixture.h"
#if defined(LENS_WRONG_RECORD)
const struct constructor_other_ops *owner_operations(struct constructor_desc *description)
{
 struct other_owner {unsigned long unrelated;struct constructor_other_ops operations;};
 return &((struct other_owner *)description->owner)->operations;
}
#elif defined(LENS_GLOBAL)
struct constructor_owner *global_owner;
const struct constructor_ops *owner_operations(struct constructor_desc *description)
{(void)description;return &global_owner->operations;}
#else
const struct constructor_ops *owner_operations(struct constructor_desc *description)
{
#ifdef LENS_WRITES
 description->value++;
#endif
 return &description->owner->operations;
}
#endif
