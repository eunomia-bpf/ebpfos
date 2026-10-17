unsigned links[16];
__attribute__((noinline)) unsigned long loop_shape(unsigned long n) {
  unsigned long sum=0;
#if MODE == 0
#pragma clang loop unroll(disable)
  for (unsigned i=0;i<32;++i) sum=(sum*1664525u+1013904223u)^n;
#elif MODE == 1
  if(n>32)n=32;
#pragma clang loop unroll(disable)
  for(unsigned long i=0;i<n;++i) sum=(sum*1664525u+1013904223u)^n;
#elif MODE == 2
#pragma clang loop unroll(disable)
  for(unsigned long i=0;i<n;++i) sum=(sum*1664525u+1013904223u)^n;
#elif MODE == 3
#pragma clang loop unroll(disable)
  while(n) {n>>=1;++sum;}
#elif MODE == 4
#pragma clang loop unroll(disable)
  while(n) {n=(unsigned)(n*1664525u+1013904223u);++sum;}
#elif MODE == 5
#pragma clang loop unroll(disable)
  for(unsigned i=0;i<32 && n;++i) {n=(unsigned)(n*1664525u+1013904223u);++sum;}
#elif MODE == 6
  unsigned index=n&15;
#pragma clang loop unroll(disable)
  while(index!=15) {index=links[index&15];++sum;}
#elif MODE == 7
  unsigned index=n&15;
#pragma clang loop unroll(disable)
  for(unsigned i=0;i<32 && index!=15;++i) {index=links[index&15];++sum;}
#else
#error MODE
#endif
  return sum;
}
__attribute__((section("raw_tp/sys_enter"))) int entry(void *ctx) {
  return loop_shape(((unsigned long *)ctx)[1]);
}
char _license[] __attribute__((section("license")))="GPL";
