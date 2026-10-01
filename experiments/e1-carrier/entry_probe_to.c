/* SPDX-License-Identifier: GPL-2.0 */
#define SEC(x) __attribute__((section(x), used))
static long (*bpf_probe_write_user)(void *, const void *, unsigned int) = (void *)36;
SEC("syscall") int e1_probe_write_user_stack(void *ctx)
{
    char buf[16] = {0};
    return bpf_probe_write_user((void *)1, buf, sizeof(buf));
}
char _license[] SEC("license") = "GPL";
