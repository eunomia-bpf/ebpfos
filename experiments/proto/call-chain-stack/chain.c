static __attribute__((noinline)) int consume(volatile char *p) {return *p;}
#if TAIL
struct {int (*type)[3];int (*max_entries)[1];int (*key_size)[4];int (*value_size)[4];}
  jump_table __attribute__((section(".maps")));
static long (*tail_call)(void *,void *,unsigned)=(void *)12;
#endif
__attribute__((noinline)) unsigned callee(unsigned seed) {
  volatile char bytes[FRAME];bytes[0]=seed;return consume(bytes);
}
__attribute__((noinline)) unsigned parent(unsigned seed) {
  volatile char bytes[FRAME];bytes[0]=seed;
  unsigned value=callee(seed+1);return value+consume(bytes);
}
__attribute__((section("raw_tp/sys_enter"))) int entry(void *ctx) {
#if TAIL
  if(((unsigned long *)ctx)[1]==~0ul)tail_call(ctx,&jump_table,0);
#endif
#if CHAIN
  return parent(((unsigned long *)ctx)[1]);
#else
  return callee(((unsigned long *)ctx)[1]);
#endif
}
char _license[] __attribute__((section("license")))="GPL";
