// SPDX-License-Identifier: GPL-2.0-only
#include "constructor_fixture.h"
const struct constructor_ops original_operations={.marker=13};
#ifdef PUBLICATION_TWO_TABLES
const struct constructor_ops second_operations={.marker=17};
#endif
int original_constructor(struct constructor_desc *description)
{
 if(!description->valid)return -8;
 if(!description->skip)constructor_effect(description);
#if defined(PUBLICATION_SCALAR)
 *(const struct constructor_ops **)&description->valid=&original_operations;
#elif defined(PUBLICATION_WRONG_RECORD)
 *(const struct constructor_ops **)&description->owner=&original_operations;
#elif defined(PUBLICATION_DYNAMIC)
 ((const struct constructor_ops **)description)[description->value]=&original_operations;
#elif defined(PUBLICATION_INTERIOR)
 *(const struct constructor_ops **)((char *)description+1)=&original_operations;
#elif defined(PUBLICATION_TWO_TABLES)
 description->operations=&original_operations;
 *(const struct constructor_ops **)&description->owner=&second_operations;
#else
 description->operations=&original_operations;
#endif
 return 0;
}
#ifdef PUBLICATION_TWO_FUNCTIONS
int other_constructor(struct constructor_desc *description){return description->value;}
#endif
