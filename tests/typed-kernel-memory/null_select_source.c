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
__attribute__((noinline)) static volatile const word *first(word choice)
{
    return (choice & 1) ? (void *)0 : &storage;
}
__attribute__((noinline)) word read_counter(volatile const word *pointer PROBE)
{
    word value = *pointer;
    return (value << 17) ^ (value >> 11) ^ (value * 33);
}
__attribute__((noinline)) static word conditional_read(volatile const word *pointer,
                                                     unsigned take)
{
    if (take ? pointer != (void *)0 : 0)
        return read_counter(pointer);
    return 0;
}
int SECTION("syscall") argument_reader(void *context)
{
    word *data = context;
    word input = data[0];
    storage = input;
    word observed = conditional_read(first(input), !(input & 2));
    word expected = (input & 3) ? 0 :
        (input << 17) ^ (input >> 11) ^ (input * 33);
    return observed != expected;
}
