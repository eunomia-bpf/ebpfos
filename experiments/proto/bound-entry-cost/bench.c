// SPDX-License-Identifier: GPL-2.0-only
typedef unsigned long long U64;
struct measurement { U64 start,range,word,repetitions,elapsed,result,inner; };
struct call_frame {unsigned version,flags;U64 method,object,epoch;unsigned input_size,output_capacity;U64 input[16];int status;unsigned output_size;U64 output[16];};
static U64 (*now)(void)=(void*)5;
extern U64 randomize_page(U64,U64);
extern U64 arithmetic(U64,U64,U64);
extern U64 get_random_u64(void) __attribute__((section(".ksyms")));
extern U64 rt_random_link(U64*);
__attribute__((noinline)) static U64 empty(U64 a,U64 b){asm volatile("":::"memory");return a^b;}
__attribute__((section("syscall"),used)) int measure(void *ctx)
{
 struct call_frame *frame=ctx;
 U64 n=frame->input[0],word=frame->input[3],sum=0,args[2]={frame->input[1],frame->input[2]};
 if(n<1||n>32)return 1;
 U64 begin=now();
 for(unsigned i=0;i<n;i++){
#if MODE==0
  sum+=empty(args[0],args[1]);
#elif MODE==1
  sum+=arithmetic(args[0],args[1],word);
#elif MODE==2
  sum+=get_random_u64();
#elif MODE==3
  sum+=randomize_page(args[0],args[1]);
#elif MODE==4
  sum+=rt_random_link(args);
#elif MODE==5
  sum+=now();
#endif
 }
 frame->output[0]=now()-begin;frame->output[1]=sum;
 return 0;
}
char bench_license[] __attribute__((section("license"),used))="GPL";
