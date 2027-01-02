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
int SECTION("syscall") argument_reader(void *context)
{
    word *data = context;
    storage = data[0];
    data[1] = read_counter(&storage);
    return 0;
}
