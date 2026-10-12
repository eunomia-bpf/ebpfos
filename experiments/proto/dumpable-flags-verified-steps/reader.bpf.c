// SPDX-License-Identifier: GPL-2.0-only
#include "fixture.h"
struct Store storage;
__attribute__((noinline)) U64 probe_read(U64 address) {
 U64 offset=address-ADDRESS_BASE;
 if(offset<sizeof(storage.input) && !(offset&7) && offset==storage.control[2])return storage.input[offset/8];
 storage.control[0]++;return 0;
}
__attribute__((noinline)) U64 probe_cas(U64 address,U64 expected,U64 desired) {
 U64 offset=address-ADDRESS_BASE;
 if(offset<sizeof(storage.input) && !(offset&7) && offset==storage.control[2])return __sync_val_compare_and_swap(&storage.input[offset/8],expected,desired);
 storage.control[0]++;return 0;
}
char dumpable_license[] __attribute__((section("license")))="GPL";
