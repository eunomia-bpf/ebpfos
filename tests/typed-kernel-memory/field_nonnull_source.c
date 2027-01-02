// SPDX-License-Identifier: GPL-2.0-only OR MIT
typedef unsigned long word;
struct slot { volatile const word *next; };
static volatile word storage, other;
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
__attribute__((noinline)) static volatile const word *second(word choice)
{
    return (choice & 2) ? (void *)0 : &other;
}
__attribute__((noinline)) static void store_slot(struct slot *destination,
                                               volatile const word *value)
{
    destination->next = value;
}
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
    other = ~input;
    volatile const word *a = first(input), *b = second(input);
    if (a && b) {
        volatile const word *chosen = (input & 4) ? a : b;
        struct slot destination;
        store_slot(&destination, chosen);
        word observed = read_counter(chosen);
        word value = (input & 4) ? input : ~input;
        word expected = (value << 17) ^ (value >> 11) ^ (value * 33);
        if (destination.next != chosen || observed != expected) return 1;
    }
    return 0;
}
