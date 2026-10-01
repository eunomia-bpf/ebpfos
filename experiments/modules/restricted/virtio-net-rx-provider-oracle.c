// SPDX-License-Identifier: MIT
/* Load the source-derived RX intent on the stock verifier in a KVM guest. */
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <stdint.h>
#include <stdio.h>

int main(void)
{
	struct bpf_object *object;
	struct bpf_program *program;
	uint64_t eligible;

	setvbuf(stdout, NULL, _IONBF, 0);
	object = bpf_object__open_file("/restricted.bpf.o", NULL);
	if (libbpf_get_error(object) || bpf_object__load(object))
		return 1;
	program = bpf_object__find_program_by_name(
		object, "ebpfos_vq_napi_provider");
	if (!program)
		return 1;
	for (int i = 0; i < 2; i++) {
		struct bpf_test_run_opts opts = {
			.sz = sizeof(opts), .ctx_in = &eligible,
			.ctx_size_in = sizeof(eligible),
		};
		int error;

		eligible = i;
		error = bpf_prog_test_run_opts(bpf_program__fd(program), &opts);
		printf("M3_RX_CASE eligible=%llu error=%d intent=%u\n",
		       (unsigned long long)eligible, error, opts.retval);
		if (error || opts.retval != 1)
			return 1;
	}
	bpf_object__close(object);
	puts("M3_RX_PROVIDER_PASS");
	return 0;
}
