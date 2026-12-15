// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>

struct sample {
	__u64 periods;
	__u32 first, last;
};

#ifdef __BPF__
#include <bpf/bpf_helpers.h>

extern __u32 __accumulate_pelt_segments(__u64 periods, __u32 first, __u32 last);

SEC("syscall")
int contribution(struct sample *arg)
{
	return __accumulate_pelt_segments(arg->periods, arg->first, arg->last);
}

char LICENSE[] SEC("license") = "GPL";
#else
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <err.h>
#include <stdio.h>

int main(void)
{
	struct bpf_object *obj = bpf_object__open_file("/samples.o", NULL);
	struct bpf_prog_info info = {};
	struct bpf_program *prog;
	__u32 size = sizeof(info);
	struct sample arg;
	int fd;

	if (!obj)
		err(1, "open");
	prog = bpf_object__next_program(obj, NULL);
	if (!prog || bpf_object__next_program(obj, prog) ||
	    bpf_program__set_flags(prog, bpf_program__flags(prog) | BPF_F_EBPFOS_COMPONENT) ||
	    bpf_program__set_safety_policy(prog, BPF_POLICY_SAFE) || bpf_object__load(obj))
		err(1, "load");
	fd = bpf_program__fd(prog);
	if (bpf_prog_get_info_by_fd(fd, &info, &size) || !info.verified_insns ||
	    !info.jited_prog_len || info.safety_policy != BPF_POLICY_SAFE ||
	    info.tier != BPF_PROG_TIER_VERIFIED)
		errx(1, "unexpected sample program profile");
	fprintf(stderr, "verified %u instructions, %u JIT bytes\n",
		info.verified_insns, info.jited_prog_len);
	while (fread(&arg, sizeof(arg), 1, stdin) == 1) {
		struct bpf_test_run_opts opts = {
			.sz = sizeof(opts), .ctx_in = &arg, .ctx_size_in = sizeof(arg),
		};

		if (bpf_prog_test_run_opts(fd, &opts))
			err(1, "run");
		printf("%llu,%u,%u,%u\n", arg.periods, arg.first, arg.last, opts.retval);
	}
	bpf_object__close(obj);
	return ferror(stdin) || fflush(stdout);
}
#endif
