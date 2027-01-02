// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <stdint.h>
#include <stdbool.h>
#include "zone_layout.h"
struct zone;
extern bool __zone_watermark_ok(struct zone *,unsigned,unsigned long,int,unsigned,long);
struct input {
 int64_t mark,free_pages,reserved,reserve;
 uint64_t free_orders;
 uint32_t order,class_index,flags,result;
 uint64_t prefix,left,right;
};
struct input zone_loop_input;
// Private test storage has the exact source layout. Null list heads represent
// nonempty lists for this read-only predicate; it never dereferences them.
static unsigned char zone_storage[ZONE_BYTES] __attribute__((aligned(64)));
__attribute__((noinline)) void compare_complete(struct input *p) {
 unsigned order=p->order%11,zone_index=p->class_index%3;
 *(uint64_t *)(zone_storage+ZONE_HIGHATOMIC)=p->reserved;
 for(unsigned i=0;i<3;++i)
  *(uint64_t *)(zone_storage+ZONE_RESERVE+8*i)=p->reserve;
 for(unsigned i=0;i<11;++i)
  *(uint64_t *)(zone_storage+ZONE_AREAS+AREA_BYTES*i+AREA_COUNT)=(p->free_orders>>i)&1;
 ++p->prefix;
 p->result=__zone_watermark_ok((struct zone *)zone_storage,order,p->mark,
                              zone_index,p->flags,p->free_pages);
}
int __attribute__((section("syscall"))) zone_loop_entry(void *context) {
 compare_complete(&zone_loop_input);return 0;
}
char zone_loop_license[] __attribute__((section("license")))="GPL";
