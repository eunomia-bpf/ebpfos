/* SPDX-License-Identifier: GPL-2.0 */
#define SEC(x) __attribute__((section(x), used))
static long (*bpf_copy_from_user)(void *, unsigned int, const void *) = (void *)148;
SEC("syscall") int e1_copy_from_user_stack(void *ctx)
{
    char buf[16];
    return bpf_copy_from_user(buf, sizeof(buf), (const void *)1);
}
char _license[] SEC("license") = "GPL";
