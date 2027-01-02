// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Null, alias and distinct-object predicates; no pointer is dereferenced.
typedef unsigned long word;
static word cells[2];
struct input { word argument[5], result; };

__attribute__((noinline)) void predicate_configure(word seed) {
  cells[0]=seed; cells[1]=seed*17;
}
__attribute__((noinline)) word predicate_pair(void *p,void *q,word flags) {
  _Bool any=(p!=0)|(q!=0),all=(p!=0)&(q!=0);
  _Bool neither=(p==0)&(q==0),either=(p==0)|(q==0);
  return (word)any*17+(word)all*31+(word)neither*47+(word)either*67+
      (word)(p==q)*127+(flags<<5);
}
__attribute__((noinline)) word predicate_step(word seed,word flags) {
  // Exercise every pointer relationship through ordinary exports on every
  // input; scalar arithmetic remains dynamic and observable.
  word value=predicate_pair(0,0,seed);
  value+=predicate_pair(&cells[0],0,flags)*17;
  value+=predicate_pair(0,&cells[1],seed^flags)*31;
  value+=predicate_pair(&cells[0],&cells[0],seed+flags)*47;
  value+=predicate_pair(&cells[0],&cells[1],seed-flags)*67;
  return value;
}
__attribute__((noinline,section("syscall"))) int __v_scalar_driver(struct input *input) {
  word seed=input->argument[1]*1009+input->argument[2],flags=input->argument[0];
  predicate_configure(seed);
  word value=predicate_step(seed,flags);
  input->argument[0]=value&31;
  input->argument[1]=cells[0];input->argument[2]=cells[1];
  input->argument[3]=seed;input->argument[4]=flags;
  input->result=value;
  return 0;
}
