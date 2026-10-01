// SPDX-License-Identifier: GPL-2.0
/* Typed frame adapter for unchanged null_process_cmd from null_blk/main.c. */
#include "null_blk.h"
#define SEC(name) __attribute__((section(name), used))

struct frame {
    u32 version, flags;
    u64 method_id, object_id, epoch;
    u32 input_size, output_capacity;
    unsigned char input[128];
    s32 status;
    u32 output_size;
    unsigned char output[128];
};
struct mq_input {
    u64 sector;
    u32 bytes;
    u32 opf;
    u32 last;
};

SEC("syscall/ebpfos_component_call")
int null_source_provider(struct frame *frame)
{
    struct mq_input input;
    struct nullb_device device = {};
    struct nullb_queue queue = {};
    struct nullb_cmd command = {};
    blk_status_t result;

    if (frame->version != 1 || !frame->object_id ||
        frame->method_id != 1 || frame->input_size != sizeof(input))
        return 22;
    __builtin_memcpy(&input, frame->input, sizeof(input));
    if (input.bytes & 511)
        return 22;
    device.badblocks.shift = -1;
    device.memory_backed = false;
    queue.dev = &device;
    command.nq = &queue;
    result = null_process_cmd(&command, input.opf & REQ_OP_MASK,
                              input.sector, input.bytes >> 9);
    frame->status = result;
    frame->output_size = 0;
    return 0;
}

char LICENSE[] SEC("license") = "GPL";
