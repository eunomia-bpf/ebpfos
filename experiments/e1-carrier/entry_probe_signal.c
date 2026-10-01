/* SPDX-License-Identifier: GPL-2.0 */
#define SEC(x) __attribute__((section(x), used))
static long (*bpf_send_signal)(unsigned int) = (void *)109;
SEC("socket") int e1_send_signal_socket(void *ctx)
{
    return bpf_send_signal(13);
}
char _license[] SEC("license") = "GPL";
