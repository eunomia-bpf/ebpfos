#include "shared.h"
extern unsigned long touch(unsigned long);

#define L0(M)
#define L2(M) M(0) M(1)
#define L4(M) L2(M) M(2) M(3)
#define L8(M) L4(M) M(4) M(5) M(6) M(7)
#define L16(M) L8(M) M(8) M(9) M(10) M(11) M(12) M(13) M(14) M(15)
#define JOIN_(A, B) A##B
#define JOIN(A, B) JOIN_(A, B)
#define LIST JOIN(L, LIVE)
#if CALLED
#define NAME JOIN(call_, LIVE)
#else
#define NAME JOIN(inline_, LIVE)
#endif

__attribute__((section("raw_tp/sys_enter"))) int NAME(void *ctx) {
  if (((unsigned long *)ctx)[1] != 39) return 0;
  unsigned long sum = 0;
  for (unsigned i = 0; i < 1024; ++i) {
#define READ(N) unsigned long v##N = data.values[N];
    LIST(READ)
    unsigned long r;
#if CALLED
    r = touch(i);
#else
    data.touched = i;
    r = i ^ 1;
#endif
#define MIX(N) r = (r ^ v##N) * 33;
    LIST(MIX)
    sum += r;
  }
  data.result = sum;
  return 0;
}
