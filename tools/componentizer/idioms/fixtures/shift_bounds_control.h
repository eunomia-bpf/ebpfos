// SPDX-License-Identifier: GPL-2.0-only OR MIT
struct shift_request { unsigned long mode, input, limit, result; };
static __attribute__((noinline)) unsigned long shift_control(unsigned long mode,
    unsigned char n, unsigned char limit)
{
    unsigned long sum = 0;
    if (mode == 0) {
        while (n > limit) { sum += (unsigned long)n + 1; n >>= 2; }
    } else if (mode == 1) {
        unsigned char old;
        do { old = n; sum += (unsigned long)n + 1; n >>= 2; } while (old > limit);
    } else {
        do { sum += (unsigned long)n + 1; n >>= 2; } while (n > limit);
    }
    return sum;
}
#ifdef __BPF__
#define SEC(x) __attribute__((section(x),used))
struct { int (*type)[1]; int (*max_entries)[1]; int *key;
    struct shift_request *value; } request SEC(".maps");
SEC("syscall") unsigned long run_shift_control(void *ctx)
{
    int key = 0;
    struct shift_request *p = ((void *(*)(void *, void *))1)(&request, &key);
    if (!p) return 14;
    p->result = shift_control(p->mode, p->input, p->limit);
    return 0;
}
char _license[] SEC("license") = "GPL";
#endif
