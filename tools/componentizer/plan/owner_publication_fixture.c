// SPDX-License-Identifier: GPL-2.0-only
#include "constructor_fixture.h"
#ifndef OWNER_NO_ATTRIBUTES
#define OWNER_ALLOC __attribute__((malloc,alloc_size(1)))
#else
#define OWNER_ALLOC
#endif
extern void *owner_allocate(unsigned long) OWNER_ALLOC;
extern void observe_operations(const struct constructor_ops *);
struct owner_dual {unsigned long unrelated;struct constructor_ops first,second;};
struct publication_other {void *owner;};
void owner_factory(
#ifdef OWNER_OTHER_CONTAINER
 struct publication_other *description,
#else
 struct constructor_desc *description,
#endif
 unsigned long bytes)
{
#ifdef OWNER_TWO_TABLES
 struct owner_dual *owner=owner_allocate(sizeof(*owner));
 if(!owner)return;
 owner->first=original_operations;owner->second=original_operations;
 observe_operations(&owner->first);observe_operations(&owner->second);
#else
#ifdef OWNER_GLOBAL
 static struct constructor_owner global;
 struct constructor_owner *owner=&global;
#else
 struct constructor_owner *owner=owner_allocate(
#ifdef OWNER_WRONG_SIZE
  8
#elif defined(OWNER_UNKNOWN_SIZE)
  bytes
#else
  sizeof(*owner)
#endif
 );
 if(!owner)return;
#endif
 owner->operations=original_operations;observe_operations(&owner->operations);
#endif
#ifdef OWNER_OFFSET
 description->owner=(char *)owner+1;
#elif defined(OWNER_VOLATILE)
 *(void *volatile *)&description->owner=owner;
#else
 description->owner=owner;
#endif
}
