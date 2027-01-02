// SPDX-License-Identifier: GPL-2.0-only OR MIT
typedef unsigned long word;
static volatile word storage;
static volatile word fallback;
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
__attribute__((noinline)) static word choose_pointer(volatile const word *pointer)
{
    volatile const word *selected = pointer ? pointer : &fallback;
    volatile const word *volatile slot = selected;
    if (slot != selected)
        return 0;
    return read_counter(selected);
}
int SECTION("syscall") argument_reader(void *context)
{
    word *data = context;
    word input = data[0];
    storage = input;
    fallback = input ^ 0xd5b61fe2019a7c43UL;
    word observed = choose_pointer(first(input));
    word value = (input & 1) ? fallback : input;
    word expected = (value << 17) ^ (value >> 11) ^ (value * 33);
    data[1] = observed;
    return observed != expected;
}
