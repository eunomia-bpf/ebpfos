/* SPDX-License-Identifier: GPL-2.0-only */
#include "fileref_layout_types.h"
struct rt_fileref_record rt_fileref_layout_old __attribute__((section(".data.fileref.old")))={.state={.marker=0x52454632}};
struct rt_fileref_record_v2 rt_fileref_layout_new __attribute__((section(".data.fileref.new")))={.state={.marker=0x52454632}};
volatile struct rt_fileref_hold rt_fileref_hold __attribute__((section(".data.fileref.hold")))={0};
int rt_runtime_migrate_object(unsigned destination)
{
 if(destination==1)return rt_migrate_forward(&rt_fileref_layout_old,&rt_fileref_layout_new);
 if(destination==0)return rt_migrate_reverse(&rt_fileref_layout_new,&rt_fileref_layout_old);
 return -22;
}

// Test observer: compare against actual map-relative objects, independently of
// pointer normalization in the userspace byte report. This adds no call-path
// lookup to the original Linux functions or the publication protocol.
__attribute__((section("syscall"),used)) int rt_fileref_inspect(struct rt_fileref_inspection *request)
{
 if(request->layout>1)return -22;
 struct rt_fileref_live *s=request->layout?&rt_fileref_layout_new.state:&rt_fileref_layout_old.state;
 request->flags=(s->target==&s->reference)|((s->const_target==&s->reference)<<1)|((s->opaque_target==&s->reference)<<2)|((s->anchor==&s->reference)<<3);
 return 0;
}
