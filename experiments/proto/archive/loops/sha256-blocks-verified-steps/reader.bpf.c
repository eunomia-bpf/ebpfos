// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
static __attribute__((noinline)) void event(U64 off,U64 flags,U64 value){U64 n=storage.control[1]++;if(n<TRACE_EVENTS){storage.trace[n][0]=off;storage.trace[n][1]=flags;storage.trace[n][2]=value;}else storage.control[0]++;}
__attribute__((noinline)) U64 byte_read(U64 off){if(off>=sizeof(storage.input)){storage.control[0]++;return 0;}return (storage.input[off/4]>>((off&3)*8))&255;}
__attribute__((noinline)) void byte_write(U64 off,U64 value){if(off>=sizeof(storage.input)){storage.control[0]++;return;}unsigned shift=(off&3)*8;storage.input[off/4]=(storage.input[off/4]&~(255u<<shift))|((value&255)<<shift);}
__attribute__((noinline)) U64 probe_read(U64 address,U64 width,U64 pointer){U64 off=address-ADDRESS_BASE,value=0;if(off<=sizeof(storage.input)-8 && (width==1 || width==2 || width==4 || width==8)){
#pragma unroll
 for(unsigned i=0;i<8;i++)if(i<width)value|=byte_read(off+i)<<(i*8);
}else storage.control[0]++;event(off,(width<<1)|(pointer<<9),value);return value;}
__attribute__((noinline)) void probe_write(U64 address,U64 width,U64 value,U64 pointer){U64 off=address-ADDRESS_BASE;if(off<=sizeof(storage.input)-8 && (width==1 || width==2 || width==4 || width==8)){
#pragma unroll
 for(unsigned i=0;i<8;i++)if(i<width)byte_write(off+i,value>>(i*8));
}else storage.control[0]++;event(off,(width<<1)|256|(pointer<<9),value);}
__attribute__((noinline)) void zero_words(U64 index){if(index>INPUT_WORDS-64){storage.control[0]++;return;}
#pragma unroll
 for(unsigned i=0;i<64;i++)storage.input[index+i]=0;
}
__attribute__((noinline)) void probe_zero(U64 address,U64 width){U64 off=address-ADDRESS_BASE;if(width==256 && off<=sizeof(storage.input)-256 && !(off&3)){
 zero_words(off/4);
}else storage.control[0]++;
#pragma unroll
 for(unsigned i=0;i<4;i++)event(off+i*64,128|256,0);
}
__attribute__((noinline)) void probe_edge(U64 phase){event(phase,0,0);}
char sha256_blocks_license[] __attribute__((section("license")))="GPL";
