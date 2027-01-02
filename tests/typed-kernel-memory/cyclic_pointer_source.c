// SPDX-License-Identifier: GPL-2.0-only OR MIT
typedef unsigned long word;
static volatile word storage;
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
__attribute__((noinline)) static word follow_pointer(word input)
{
    volatile const word *pointer = &storage;
    word observed = 0;
    unsigned count = 1 + (input & 7);
    for (unsigned i = 0; i < count; ++i) {
        if (!pointer)
            break;
        observed = read_counter(pointer);
        pointer = (input & (1UL << i)) ? pointer : (void *)0;
    }
    return observed;
}
int SECTION("syscall") argument_reader(void *context)
{
    word *data = context;
    word input = data[0];
    storage = input;
    word observed = follow_pointer(input);
    word expected = (input << 17) ^ (input >> 11) ^ (input * 33);
    data[1] = observed;
    return observed != expected;
}
