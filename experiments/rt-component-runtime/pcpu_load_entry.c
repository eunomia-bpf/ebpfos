/* SPDX-License-Identifier: GPL-2.0-only */
#include "pcpu_types.h"
struct rt_pcpu_call { struct pcpu_block_md block; unsigned int start,end; };
extern void RT_PCPU_SOURCE(struct pcpu_block_md *,int,int);
__attribute__((section("syscall"),used)) int rt_pcpu_loaded(struct rt_pcpu_call *request)
{ struct pcpu_block_md block=request->block;
  RT_PCPU_SOURCE(&block,request->start,request->end);request->block=block;return 0; }
char rt_pcpu_license[] __attribute__((section("license"),used))="GPL";
