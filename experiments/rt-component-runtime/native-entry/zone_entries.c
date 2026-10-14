/* SPDX-License-Identifier: GPL-2.0-only */
#include "zone_types.h"
extern _Bool __zone_watermark_ok(struct zone *,unsigned,unsigned long,int,unsigned,long);
__attribute__((section("fentry/__zone_watermark_ok"),used))
long rt_zone(unsigned long long *ctx)
{
 return __zone_watermark_ok((struct zone *)ctx[0],(unsigned)ctx[1],ctx[2],(int)ctx[3],(unsigned)ctx[4],(long)ctx[5]);
}
char zone_license[] __attribute__((section("license"),used))="GPL";
