#include "shared.h"
__attribute__((noinline)) unsigned long touch(unsigned long x) {
  data.touched = x;
  return x ^ 1;
}
