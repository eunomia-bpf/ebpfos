struct saved_state { unsigned long value, sum, progress; };
struct saved_state state;
__attribute__((section("raw_tp/sys_enter"))) int entry(void *ctx) {
  if(((unsigned long *)ctx)[1]!=39)return 0;
  unsigned long x=state.value, sum=state.sum;
#pragma clang loop unroll(disable)
  for(unsigned i=0;i<CHUNK;++i) {x=(unsigned)(x*1664525u+1013904223u);sum+=x;}
  state.value=x;state.sum=sum;state.progress+=CHUNK;
  return 0;
}
char _license[] __attribute__((section("license")))="GPL";
