/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_TEXT_PAGE_CONTROL_H
#define RT_TEXT_PAGE_CONTROL_H
#include <linux/types.h>
enum { TV_GLOBAL=0x7401, TV_PREPARE, TV_SELECT, TV_RUN, TV_CONTEXT,
       TV_SIBLING, TV_STATUS };
struct text_page_request {
 __u64 mode,kind,group,iterations;
 __u64 result,sum,elapsed_ns,cycles,cpu_begin,cpu_end;
 __u64 code_pfn,data_pfn,cr3,errors;
 __u64 irq_result,irq_hard,work_result,work_has_mm,work_init_mm;
 __u64 work_attached_result,work_detached_result;
 __u64 original_flags,private_flags,live_views,released_views;
 __u64 counts[3];
};
#endif
