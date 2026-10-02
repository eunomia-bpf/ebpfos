// SPDX-License-Identifier: MIT
/* Exercise the source-derived drain loop on the stock guest verifier. */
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
		object, "ebpfos_vq_drain_provider");
	if (!program)
		return 1;
	for (int count = 0; count <= 3; count++)
		for (int completion = 0; completion <= 1; completion++)
			for (int retry = 0; retry <= 1; retry++) {
				struct bpf_test_run_opts opts = {
					.sz = sizeof(opts), .ctx_in = context,
					.ctx_size_in = sizeof(context),
				};
				int error;

				context[0] = count;
				context[1] = completion;
				context[2] = retry;
				error = bpf_prog_test_run_opts(bpf_program__fd(program), &opts);
				printf("M3_DRAIN_CASE count=%d completion=%d retry=%d error=%d intent=%u\n",
				       count, completion, retry, error, opts.retval);
				if (error || opts.retval != (retry ? UINT32_MAX : 1))
					return 1;
			}
	bpf_object__close(object);
	puts("M3_DRAIN_PROVIDER_PASS");
	return 0;
}
