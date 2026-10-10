#include "../call-live-values/shared.h"
#if KEEP_CALL
__attribute__((noinline))
#endif
unsigned long touch(unsigned long x) {
  data.touched = x;
  return x ^ 1;
}
#include "../call-live-values/work.bpf.c"
