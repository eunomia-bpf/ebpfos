// SPDX-License-Identifier: GPL-2.0-only
#include "constructor_fixture.h"
const struct constructor_ops original_operations={.marker=13};
int original_constructor(struct constructor_desc *description)
{
 if(!description->valid)return -8;
 if(!description->skip)constructor_effect(description);
 description->operations=&original_operations;
 return 0;
}
