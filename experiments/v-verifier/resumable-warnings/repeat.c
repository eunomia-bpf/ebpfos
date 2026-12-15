// SPDX-License-Identifier: GPL-2.0-only
/* Exercise the returning call only in a disposable guest. */
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <err.h>
#include <stdio.h>

int main(void)
{
	for (int load = 0; load < 2; load++) {
		struct bpf_object *obj = bpf_object__open_file("/valid.o", NULL);
		struct bpf_program *prog;
		struct bpf_prog_info info = {};
		__u32 size = sizeof(info);
		__u64 state = 0;
		int fd;

		if (!obj)
			err(1, "open");
		prog = bpf_object__next_program(obj, NULL);
		if (!prog || bpf_program__set_flags(prog, BPF_F_EBPFOS_COMPONENT) ||
		    bpf_program__set_safety_policy(prog, BPF_POLICY_SAFE) || bpf_object__load(obj))
			err(1, "load");
		fd = bpf_program__fd(prog);
		if (bpf_prog_get_info_by_fd(fd, &info, &size) || !info.verified_insns ||
		    !info.jited_prog_len || info.safety_policy != BPF_POLICY_SAFE ||
		    info.tier != BPF_PROG_TIER_VERIFIED)
			errx(1, "unexpected profile");
		for (int i = 0; i < 3; i++) {
			struct bpf_test_run_opts opts = {
				.sz = sizeof(opts), .ctx_in = &state, .ctx_size_in = sizeof(state),
			};

			if (bpf_prog_test_run_opts(fd, &opts) || opts.retval != 73)
				err(1, "warning continuation");
			printf("%u,%u,%u,%u\n", info.id, info.verified_insns,
			       info.jited_prog_len, opts.retval);
		}
		bpf_object__close(obj);
	}
	return 0;
}
