// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
static __attribute__((noinline)) void event(U64 off,U64 flags,U64 value){U64 n=storage.control[1]++;if(n<TRACE_EVENTS){storage.trace[n][0]=off;storage.trace[n][1]=flags;storage.trace[n][2]=value;}else storage.control[0]++;}
__attribute__((noinline)) U64 byte_read(U64 off){if(off>=sizeof(storage.input)){storage.control[0]++;return 0;}return (storage.input[off/4]>>((off&3)*8))&255;}
__attribute__((noinline)) void byte_write(U64 off,U64 value){if(off>=sizeof(storage.input)){storage.control[0]++;return;}unsigned shift=(off&3)*8;storage.input[off/4]=(storage.input[off/4]&~(255u<<shift))|((value&255)<<shift);}
__attribute__((noinline)) U64 probe_read(U64 address,U64 width,U64 pointer,U64 volatility){U64 off=address-ADDRESS_BASE,value=0;if(off<=sizeof(storage.input)-8 && (width==1 || width==2 || width==4 || width==8)){
#pragma unroll
 for(unsigned i=0;i<8;i++)if(i<width)value|=byte_read(off+i)<<(i*8);
}else storage.control[0]++;event(off,volatility|(width<<1)|(pointer<<9),value);return value;}
__attribute__((noinline)) void probe_write(U64 address,U64 width,U64 value,U64 pointer){U64 off=address-ADDRESS_BASE;if(off<=sizeof(storage.input)-8 && (width==1 || width==2 || width==4 || width==8)){
#pragma unroll
 for(unsigned i=0;i<8;i++)if(i<width)byte_write(off+i,value>>(i*8));
}else storage.control[0]++;event(off,(width<<1)|256|(pointer<<9),value);}
__attribute__((noinline)) void probe_edge(U64 phase){event(phase,0,0);}
__attribute__((noinline)) U64 atomic_word(U64 index,U64 expected,U64 desired){if(index>=INPUT_WORDS){storage.control[0]++;return 0;}return __sync_val_compare_and_swap(storage.input+index,(U32)expected,(U32)desired);}
__attribute__((noinline)) void stage_word(U64 index,U64 value){if(index>=INPUT_WORDS){storage.control[0]++;return;}storage.input[index]=(U32)value;}
__attribute__((noinline)) U64 probe_cas(U64 address,U64 expected,U64 desired){
 U64 off=address-ADDRESS_BASE;if(off>sizeof(storage.input)-4 || (off&3)){storage.control[0]++;return 0;}
 U64 stage=storage.control[2]++,failures=storage.control[3]&255,style=(storage.control[3]>>8)&255;
 if(stage<failures){U32 value=style==0?((expected&~3u)|((stage+1)&3)):style==1?((stage&1?0xfffffffcU:0x7ffffffcU)|((stage+2)&3)):(expected^2u);if(value==(U32)expected)value^=4;stage_word(off/4,value);event(off,ACTOR_FLAG|8|256,value);}
 event(off,EXPECT_FLAG|8,expected);event(off,DESIRED_FLAG|8,desired);
 U64 old=atomic_word(off/4,expected,desired);event(off,OBSERVED_FLAG|8,old);if(old==expected)event(off,8|256,desired);return old;
}
char acpi_acquire_license[] __attribute__((section("license")))="GPL";
