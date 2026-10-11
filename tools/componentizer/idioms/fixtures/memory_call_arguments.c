// SPDX-License-Identifier: GPL-2.0-only
// Generic ABI control: five aliased memory inputs plus dynamic scalar inputs.
typedef unsigned long word;
#ifdef VARIADIC_MEMORY_CONTROL
#include <stdarg.h>
#endif
static volatile word cells[5];
struct input { word argument[5], result; };

__attribute__((noinline)) void memory_configure(word seed) {
  for (unsigned i=0;i<5;++i)cells[i]=seed*(13+i*17)+i;
}
__attribute__((noinline)) word memory_apply(volatile word *a,volatile word *b,
    volatile word *c,volatile word *d,volatile word *e,word seed,
#ifdef VARIADIC_MEMORY_CONTROL
    ...) {
  va_list args;
  va_start(args,seed);
  word flags=va_arg(args,word);
  va_end(args);
#else
    word flags) {
#endif
#ifdef LARGE_SHARED_MEMORY_CONTROL
#pragma clang loop unroll(full)
  for (unsigned iteration=0;iteration<8;++iteration) {
#endif
  *a += seed*31+flags;
  *b ^= *a*47;
  *c += *b*67;
  *d ^= *c*127;
  *e += *d*257;
  if (flags&1)*c ^= *a+*e;
#ifdef LARGE_SHARED_MEMORY_CONTROL
  }
#endif
  return *a*17+*b*31+*c*47+*d*67+*e*127;
}
#ifdef LARGE_SHARED_MEMORY_CONTROL
__attribute__((noinline)) word memory_second_step(word seed,word flags) {
  volatile word *last=&cells[flags&2 ? 2 : 4];
  return memory_apply(&cells[0],&cells[1],&cells[2],&cells[3],last,seed^257,flags^1);
}
#endif
__attribute__((noinline)) word memory_step(word seed,word flags) {
  volatile word *last=&cells[flags&2 ? 2 : 4];
#ifdef CONSTANT_FIVE_REGISTER_CONTROL
  if ((seed^flags)&1)
    return memory_apply(&cells[0],&cells[1],&cells[2],&cells[3],last,257,7);
  return memory_apply(&cells[0],&cells[1],&cells[2],&cells[3],last,513,3);
#else
  return memory_apply(&cells[0],&cells[1],&cells[2],&cells[3],last,seed,flags);
#endif
}
__attribute__((noinline)) void memory_observe(struct input *input) {
  for(unsigned i=0;i<5;++i)input->argument[i]=cells[i];
}
__attribute__((noinline,section("syscall"))) int __v_scalar_driver(struct input *input) {
  word seed=input->argument[1]*1009+input->argument[2],flags=input->argument[0];
  memory_configure(seed);
  word value;
#ifdef LARGE_SHARED_MEMORY_CONTROL
  if (flags&4)value=memory_second_step(seed,flags);
  else
#endif
    value=memory_step(seed,flags);
  memory_observe(input);
  input->result=value;
  return 0;
}
