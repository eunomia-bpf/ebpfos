// SPDX-License-Identifier: GPL-2.0-only
struct __sk_buff { unsigned int len; };
#define SEC(name) __attribute__((section(name), used))
SEC("socket") int signed_div_probe(struct __sk_buff *skb)
{
	int dividend = (int)skb->len - 100;
	int divisor = ((int)skb->len & 7) + 1;
	int quotient = dividend / divisor;
	int remainder = dividend % divisor;

	return (quotient + 1000) * 8 + remainder + 4;
}
char _license[] SEC("license") = "GPL";
