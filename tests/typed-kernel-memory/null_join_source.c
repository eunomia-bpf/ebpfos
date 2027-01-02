// SPDX-License-Identifier: GPL-2.0-only OR MIT
typedef unsigned long word;
static volatile word storage;
struct pointer_slot { volatile const word *pointer; };
#ifdef BPF
#define SECTION(name) __attribute__((section(name), used))
#define PROBE __attribute__((btf_decl_tag("arg:untrusted")))
char _license[] SECTION("license") = "GPL";
#else
#define SECTION(name)
#define PROBE
#endif
__attribute__((noinline)) word read_counter(volatile const word *pointer PROBE)
{
    word value = *pointer;
    return (value << 17) ^ (value >> 11) ^ (value * 33);
}
int SECTION("syscall") argument_reader(void *context)
{
    word *data = context;
    word input = data[0];
    storage = input;
    volatile const word *pointer = (input & 1) ? (void *)0 : &storage;
    volatile struct pointer_slot slot;
    slot.pointer = (void *)0;
    word observed = 0;
    if (pointer) {
        slot.pointer = pointer;
        if (slot.pointer != pointer)
            return 1;
        observed = read_counter(pointer);
    } else if (slot.pointer != (void *)0) {
        return 1;
    }
    word expected = (input & 1) ? 0 :
        (input << 17) ^ (input >> 11) ^ (input * 33);
    return observed != expected;
}
