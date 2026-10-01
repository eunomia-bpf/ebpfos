// SPDX-License-Identifier: MIT
/* Check both NAPI and native-fallback branches on the stock verifier. */
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <stdint.h>
#include <stdio.h>

int main(void)
{
	struct bpf_object *object;
	struct bpf_program *program;
	uint64_t context[3];

	setvbuf(stdout, NULL, _IONBF, 0);
	object = bpf_object__open_file("/restricted.bpf.o", NULL);
	if (libbpf_get_error(object) || bpf_object__load(object))
		return 1;
	program = bpf_object__find_program_by_name(
		object, "ebpfos_vq_napi_provider");
	if (!program)
		return 1;
	for (int i = 0; i < 4; i++) {
		struct bpf_test_run_opts opts = {
			.sz = sizeof(opts), .ctx_in = context,
			.ctx_size_in = sizeof(context),
		};
		uint32_t expected;
		int error;

		context[0] = i & 1;
		context[1] = i < 2;
		context[2] = i & 1;
		expected = context[1] ? 1 : UINT32_MAX;
		error = bpf_prog_test_run_opts(bpf_program__fd(program), &opts);
		printf("M3_TX_CASE eligible=%llu weight=%llu stopped=%llu error=%d intent=%u\n",
		       (unsigned long long)context[0],
		       (unsigned long long)context[1],
		       (unsigned long long)context[2], error, opts.retval);
		if (error || opts.retval != expected)
			return 1;
	}
	bpf_object__close(object);
	puts("M3_TX_PROVIDER_PASS");
	return 0;
}
