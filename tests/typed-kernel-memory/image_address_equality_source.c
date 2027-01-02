// SPDX-License-Identifier: GPL-2.0-only OR MIT
typedef unsigned long word;
struct counters { word header; volatile word value; };
static struct counters storage, other;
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
    storage.header = data[0];
    storage.value = data[0];
    volatile word *member = (data[0] & 1) ? &other.value : &storage.value;
    if (member == &storage.value) {
        struct counters *base = (struct counters *)((char *)member -
            __builtin_offsetof(struct counters, value));
        data[1] = read_counter(&base->header);
    } else {
        data[1] = (data[0] << 17) ^ (data[0] >> 11) ^ (data[0] * 33);
    }
    return 0;
}
