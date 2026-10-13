// SPDX-License-Identifier: GPL-2.0-only
#include "../../experiments/proto/acpi-argument-local-prefix-boundary/fixture.h"
extern struct Store storage;
static void event(U64 address,U64 flags,U64 value) {
  U64 n=storage.events++;
  if(n<1024){storage.trace[n][0]=address;storage.trace[n][1]=flags;storage.trace[n][2]=value;}
  else storage.errors++;
}
__attribute__((noinline)) U64 probe_read(U64 address,U64 width,U64 pointer) {
  U64 wide=address-ADDRESS_BASE,value=0;unsigned offset=(unsigned)wide;
  // The complete fixture is smaller than 2^32. Keep the checked offset as
  // the array index, with an exact rejection of truncating input addresses.
  if(wide==offset && offset<=INPUT_BYTES-8 && width<=8) {
    for(unsigned i=0;i<8;i++)if(i<width)value|=(U64)storage.input[offset+i]<<(i*8);
  } else storage.errors++;
  event(wide,(width<<1)|(pointer?512:0),value);return value;
}
__attribute__((noinline)) void probe_write(U64 address,U64 width,U64 value) {
  U64 wide=address-ADDRESS_BASE;unsigned offset=(unsigned)wide;
  if(wide==offset && offset<=INPUT_BYTES-8 && width<=8) {
    for(unsigned i=0;i<8;i++)if(i<width)storage.input[offset+i]=value>>(i*8);
  } else storage.errors++;
  event(wide,(width<<1)|256,value);
}
