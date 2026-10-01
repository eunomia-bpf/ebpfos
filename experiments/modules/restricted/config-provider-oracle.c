// SPDX-License-Identifier: MIT
/* Exercise the source-derived config IRQ decision on the stock verifier. */
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <stdint.h>
#include <stdio.h>

int main(void)
{
	struct bpf_object *object;
	struct bpf_program *program;
	uint64_t feature;

	setvbuf(stdout, NULL, _IONBF, 0);
	object = bpf_object__open_file("/restricted.bpf.o", NULL);
	if (libbpf_get_error(object) || bpf_object__load(object))
		return 1;
	program = bpf_object__find_program_by_name(
		object, "ebpfos_device_work_provider");
	if (!program)
		return 1;
	for (int i = 0; i < 2; i++) {
		struct bpf_test_run_opts opts = {
			.sz = sizeof(opts), .ctx_in = &feature,
			.ctx_size_in = sizeof(feature),
		};
		int error;

		feature = i ? 2 : 0;
		error = bpf_prog_test_run_opts(bpf_program__fd(program), &opts);
		printf("M3_CONFIG_CASE features=%llu error=%d intent=%u\n",
		       (unsigned long long)feature, error, opts.retval);
		if (error || opts.retval != (i ? 0 : 1))
			return 1;
	}
	bpf_object__close(object);
	puts("M3_CONFIG_CASES_PASS");
	return 0;
}
