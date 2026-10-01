// SPDX-License-Identifier: GPL-2.0
/* Exercise veth's native XDP/page-pool handle path without filtering traffic. */
#define SEC(name) __attribute__((section(name), used))
struct xdp_md;
SEC("xdp") int xdp_pass(struct xdp_md *ctx)
{
	(void)ctx;
	return 2; /* XDP_PASS */
}
char LICENSE[] SEC("license") = "GPL";
