// SPDX-License-Identifier: GPL-2.0
/* Frame adapter; both called functions are from unchanged drivers/char/mem.c. */
#define SEC(name) __attribute__((section(name), used))
typedef unsigned int u32;
typedef unsigned long long u64;
typedef long long s64;
typedef int s32;
struct frame {
    u32 version, flags;
    u64 method_id, object_id, epoch;
    u32 input_size, output_capacity;
    unsigned char input[128];
    s32 status;
    u32 output_size;
    unsigned char output[128];
};
struct iter_state { u64 remaining, steps; };

extern s64 read_iter_null(void *, void *);
extern s64 read_iter_zero(void *, void *);
extern s64 write_iter_null(void *, void *);
extern s64 read_null(void *, char *, u64, s64 *);
extern s64 read_zero(void *, char *, u64, s64 *);
extern s64 write_null(void *, const char *, u64, s64 *);
extern s64 write_full(void *, const char *, u64, s64 *);
extern s64 null_lseek(void *, s64, int);

SEC("syscall/ebpfos_component_call")
int char_source_provider(struct frame *frame)
{
    s64 result;
    u64 count = 0;

    if (frame->version != 1 || !frame->object_id)
        return 22;
    if (frame->method_id == 1 && frame->input_size == sizeof(count)) {
        unsigned char iocb_storage[64] = {};
        struct iter_state iter = {.steps = 16};
        u32 iocb_flags = frame->flags ? 8 : 0; /* IOCB_NOWAIT */
        __builtin_memcpy(&iter.remaining, frame->input,
                         sizeof(iter.remaining));
        if (iter.remaining > 65536) iter.remaining = 65536;
        __builtin_memcpy(iocb_storage + 32, &iocb_flags, sizeof(iocb_flags));
        result = frame->object_id == 0xe4000001ULL ?
            read_iter_null((void *)0, (void *)0) :
            read_iter_zero(iocb_storage, &iter);
        if (result < 0) {
            frame->status = result;
            __builtin_memcpy(frame->output, &count, sizeof(count));
            frame->output_size = sizeof(count);
            return 0;
        }
        count = result;
        __builtin_memcpy(frame->output, &count, sizeof(count));
        frame->output_size = sizeof(count);
        frame->status = 0;
        return 0;
    }
    if (frame->method_id == 2 && frame->input_size == sizeof(count) &&
        frame->object_id != 0xe4000003ULL) {
        struct iter_state iter = {.steps = 1};
        __builtin_memcpy(&iter.remaining, frame->input,
                         sizeof(iter.remaining));
        result = write_iter_null((void *)0, &iter);
        if (result < 0) {
            frame->status = result;
            count = 0;
        } else {
            frame->status = 0;
            count = result;
        }
        __builtin_memcpy(frame->output, &count, sizeof(count));
        frame->output_size = sizeof(count);
        return 0;
    }
    if (frame->method_id == 3 && frame->input_size == 3 * sizeof(count)) {
        __builtin_memcpy(&count, frame->input, sizeof(count));
        result = frame->object_id == 0xe4000003ULL ?
            write_full((void *)0, (const char *)0, count, (s64 *)0) :
            write_null((void *)0, (const char *)0, count, (s64 *)0);
        if (result < 0) {
            frame->status = result;
            frame->output_size = 0;
        } else {
            u64 position;
            __builtin_memcpy(&position, frame->input + 2 * sizeof(count),
                             sizeof(position));
            __builtin_memcpy(frame->output, &result, sizeof(result));
            __builtin_memcpy(frame->output + sizeof(result), &position,
                             sizeof(position));
            frame->output_size = 2 * sizeof(result);
            frame->status = 0;
        }
        return 0;
    }
    if (frame->method_id == 6 && frame->input_size == 3 * sizeof(count) &&
        frame->object_id != 0xe4000003ULL) {
        u64 position, address;
        __builtin_memcpy(&count, frame->input, sizeof(count));
        if (count > 65536) count = 65536;
        __builtin_memcpy(&address, frame->input + sizeof(count),
                         sizeof(address));
        __builtin_memcpy(&position, frame->input + 2 * sizeof(count),
                         sizeof(position));
        result = frame->object_id == 0xe4000001ULL ?
            read_null((void *)0, (char *)0, count, (s64 *)0) :
            read_zero((void *)0, (char *)(unsigned long)address,
                      count, (s64 *)0);
        if (result < 0) {
            frame->status = result;
            frame->output_size = 0;
            return 0;
        }
        __builtin_memcpy(frame->output, &result, sizeof(result));
        __builtin_memcpy(frame->output + sizeof(result), &position,
                         sizeof(position));
        frame->output_size = 2 * sizeof(result);
        frame->status = 0;
        return 0;
    }
    if (frame->method_id == 7 && frame->input_size == sizeof(s64) + sizeof(s32)) {
        unsigned char file_storage[256] = {};
        s64 offset;
        s32 whence;
        __builtin_memcpy(&offset, frame->input, sizeof(offset));
        __builtin_memcpy(&whence, frame->input + sizeof(offset),
                         sizeof(whence));
        result = null_lseek(file_storage, offset, whence);
        __builtin_memcpy(frame->output, &result, sizeof(result));
        frame->output_size = sizeof(result);
        frame->status = 0;
        return 0;
    }
    return 22;
}

char LICENSE[] SEC("license") = "GPL";
