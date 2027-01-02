// SPDX-License-Identifier: GPL-2.0-only OR MIT
// One family: fixed-count read-only comparisons through the actual image body.
typedef unsigned char u8;
typedef unsigned int u32;
extern int bcmp(const void *,const void *,unsigned long);
#define CASE(N) case N: result=bcmp(a,b,N);break
__attribute__((section("syscall"),used)) int compare(void *ctx) {
  // Syscall test-run copies this bounded context back to its caller. Source
  // accesses to the context keep fixed offsets; the reader uses initialized
  // ordinary stack buffers, including deliberately unaligned byte ranges.
  u8 data[96];
  __builtin_memcpy(data,ctx,sizeof(data));
  u8 *a=data+9,*b=data+43;
  int result;
  switch(data[0]) {
    CASE(0);CASE(1);CASE(2);CASE(3);CASE(4);CASE(7);CASE(8);CASE(13);CASE(16);CASE(24);
    default:return 0;
  }
  for(int i=0;i<4;i++)data[80+i]=(u32)result>>(i*8);
  data[84]=result==0;
  __builtin_memcpy((u8 *)ctx+80,data+80,5);
  return 2;
}
char _license[] __attribute__((section("license"),used))="GPL";
