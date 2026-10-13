// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
static void event(U64 address,U64 flags,U64 value){U64 n=storage.events++;if(n<1024){storage.trace[n][0]=address;storage.trace[n][1]=flags;storage.trace[n][2]=value;}else storage.errors++;}
__attribute__((noinline)) U64 probe_read(U64 address,U64 width,U64 pointer){U64 offset=address-ADDRESS_BASE,v=0;if(width<=8 && offset<=INPUT_BYTES-8){for(unsigned i=0;i<8;i++)if(i<width)v|=(U64)storage.input[offset+i]<<(i*8);}else storage.errors++;event(offset,(width<<1)|(pointer?512:0),v);return v;}
__attribute__((noinline)) void probe_write(U64 address,U64 width,U64 value){U64 offset=address-ADDRESS_BASE;if(width<=8 && offset<=INPUT_BYTES-8){for(unsigned i=0;i<8;i++)if(i<width)storage.input[offset+i]=value>>(i*8);}else storage.errors++;event(offset,(width<<1)|256,value);}
char acpi_argument_license[] __attribute__((section("license")))="GPL";
