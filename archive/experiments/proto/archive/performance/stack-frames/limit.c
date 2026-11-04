static __attribute__((noinline)) int consume(volatile char *p) {return *p;}
__attribute__((section("raw_tp/sys_enter"))) int entry(void *ctx) {
  volatile char bytes[FRAME];
  bytes[0]=((unsigned long *)ctx)[1];
  return consume(bytes);
}
char _license[] __attribute__((section("license")))="GPL";
