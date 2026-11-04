// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

int main(void)
{
	struct bpf_object *object = bpf_object__open_file("/probe.bpf.o", NULL);
	struct bpf_program *program;
	const unsigned lengths[] = {64, 70, 100, 127};
	unsigned char data[128] = {};
	unsigned i;

	if (!object || libbpf_get_error(object)) {
		puts("OPEN_FAIL");
		return 1;
	}
	program = bpf_object__find_program_by_name(object, "signed_div_probe");
	if (!program || bpf_object__load(object)) {
		puts("LOAD_FAIL");
		return 1;
	}
	puts("VERIFIER_ACCEPTED");
	for (i = 0; i < sizeof(lengths) / sizeof(lengths[0]); i++) {
		unsigned len = lengths[i];
		/* Socket-filter test runs strip the 14-byte Ethernet header. */
		int skb_len = (int)len - 14;
		int a = skb_len - 100;
		int b = (skb_len & 7) + 1;
		unsigned expected = (unsigned)((a / b + 1000) * 8 + a % b + 4);
		struct bpf_test_run_opts opts = {
			.sz = sizeof(opts), .data_in = data, .data_size_in = len,
			.repeat = 1,
		};
		int rc = bpf_prog_test_run_opts(bpf_program__fd(program), &opts);
		printf("LEN %u rc=%d result=%u expected=%u\n",
		       len, rc, opts.retval, expected);
		if (rc || opts.retval != expected)
			return 1;
	}
	puts("SIGNED_DIV_PASS");
	bpf_object__close(object);
	return 0;
}
