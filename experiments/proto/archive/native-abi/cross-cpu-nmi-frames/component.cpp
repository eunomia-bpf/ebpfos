// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include "abi.h"
extern "C" void cross_frame_sync(unsigned phase) __attribute__((section(".ksyms")));
static unsigned (*cpu_id)()=reinterpret_cast<unsigned (*)()>(BPF_FUNC_get_smp_processor_id);
extern "C" {struct frame_counts counts;}
static frame_cell *body_cell() {return &counts.cpu[cpu_id()&3];}
#define BODY_NOINLINE __attribute__((noinline))
#define BODY_UNROLL _Pragma("clang loop unroll(full)")
#include "body.h"
extern "C" {
__attribute__((section("raw_tp/cross_frame_task_tp"),used))
unsigned component(struct bpf_raw_tracepoint_args *ctx) {
 frame_body(ctx->args[0],ctx->args[1]&1);return 0;
}
__attribute__((section("license"),used)) char component_license[]="GPL";
}
