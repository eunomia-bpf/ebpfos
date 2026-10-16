// SPDX-License-Identifier: GPL-2.0-only
#include "constructor_fixture.h"
#include <assert.h>
extern int original_constructor(struct constructor_desc *);
extern int bound_constructor(struct constructor_desc *);
void constructor_effect(struct constructor_desc *d){d->observed++;d->value^=0xabcd;}
static int answer(int value){return value+7;}
int main(void)
{
 struct constructor_owner owner={.unrelated=0x5678,.operations={.marker=29,.decision=answer}};
 for(unsigned valid=0;valid<2;valid++)for(unsigned skip=0;skip<2;skip++)for(unsigned value=0;value<16;value++){
  struct constructor_desc before={.owner=valid?&owner:0,.operations=&original_operations,
                                 .valid=valid,.skip=skip,.observed=17,.value=value},after=before;
  assert(original_constructor(&before)==bound_constructor(&after));
  assert(before.observed==after.observed&&before.value==after.value&&before.owner==after.owner);
  assert(before.operations==&original_operations);
  assert(after.operations==(valid?&owner.operations:&original_operations));
  if(valid)assert(after.operations->decision(1)==8&&after.operations->marker==29);
  assert(owner.unrelated==0x5678);
 }
 return 0;
}
