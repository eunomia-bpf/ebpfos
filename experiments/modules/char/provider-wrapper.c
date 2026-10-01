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

extern s64 read_iter_null(void *, void *);
extern s64 read_null(void *, char *, u64, s64 *);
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
    if (frame->method_id == 1 && frame->input_size == sizeof(count) &&
        frame->object_id == 0xe4000001ULL) {
        result = read_iter_null((void *)0, (void *)0);
        if (result < 0) {
            frame->status = result;
            return 0;
        }
        count = result;
        __builtin_memcpy(frame->output, &count, sizeof(count));
        frame->output_size = sizeof(count);
        frame->status = 0;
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
        frame->object_id == 0xe4000001ULL) {
        u64 position;
        __builtin_memcpy(&count, frame->input, sizeof(count));
        __builtin_memcpy(&position, frame->input + 2 * sizeof(count),
                         sizeof(position));
        result = read_null((void *)0, (char *)0, count, (s64 *)0);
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
