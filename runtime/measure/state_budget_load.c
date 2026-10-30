// SPDX-License-Identifier: GPL-2.0-only
// A finite loop keeps one unexplored exit for each iteration.
#include <bpf/bpf.h>
#include <errno.h>
#include <linux/bpf.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

int main(int argc, char **argv)
{
	int baseline = argc == 2 && (!strcmp(argv[1], "--baseline") ||
		!strcmp(argv[1], "--extended-baseline") ||
		!strcmp(argv[1], "--extended-overflow"));
	int overflow = argc == 2 && !strcmp(argv[1], "--extended-overflow");
	int extended = argc == 2 && !strncmp(argv[1], "--extended", 10);
	int invalid = argc == 2 && (!strcmp(argv[1], "--invalid") ||
		!strcmp(argv[1], "--extended-invalid"));
	struct bpf_insn insns[] = {
		{ .code = BPF_ALU64 | BPF_MOV | BPF_K, .dst_reg = BPF_REG_6 },
		{ .code = BPF_JMP | BPF_CALL, .imm = BPF_FUNC_get_prandom_u32 },
		{ .code = BPF_JMP | BPF_JEQ | BPF_K, .dst_reg = BPF_REG_0, .off = 2 },
		{ .code = BPF_ALU64 | BPF_ADD | BPF_K, .dst_reg = BPF_REG_6, .imm = 1 },
		{ .code = BPF_JMP | BPF_JLT | BPF_K, .dst_reg = BPF_REG_6, .imm = 20000, .off = -4 },
		{ .code = BPF_ALU64 | BPF_MOV | BPF_K, .dst_reg = BPF_REG_0, .imm = 7 },
		{ .code = BPF_JMP | BPF_EXIT },
	};
	char log[8192] = {};
	struct bpf_prog_load_opts options = {
		.sz = sizeof(options), .log_level = 4,
		.prog_flags = BPF_F_SLEEPABLE,
		.log_buf = log, .log_size = sizeof(log),
	};
	struct bpf_test_run_opts run = { .sz = sizeof(run) };
	int fd, error, run_error = -1;
	FILE *output;

	if (extended)
		insns[4].imm = overflow ? 70000 : 40000;

	/* The bad access is on the deepest deferred exit, after the former
	 * budget would have stopped exploration. Never execute this program.
	 */
	if (invalid)
		insns[5] = (struct bpf_insn){ .code = BPF_LDX | BPF_DW | BPF_MEM,
			.dst_reg = BPF_REG_0, .src_reg = BPF_REG_10, .off = 0 };
	fd = bpf_prog_load(BPF_PROG_TYPE_SYSCALL, "state_budget", "GPL", insns,
			   sizeof(insns) / sizeof(insns[0]), &options);
	error = fd < 0 ? errno : 0;
	if (fd >= 0 && !invalid && !baseline)
		run_error = bpf_prog_test_run_opts(fd, &run);
	if (fd >= 0)
		close(fd);
	output = fopen("/output/verifier.log", "w");
	if (!output)
		return 2;
	fputs(log, output);
	fclose(output);
	printf("loaded,error,run_error,return_value\n%d,%d,%d,%u\n",
		fd >= 0, error, run_error, run.retval);
	if (baseline)
		return fd < 0 && error == E2BIG && strstr(log, overflow ? "65537 jumps" :
			extended ? "32769 jumps" : "16385 jumps") ? 0 : 3;
	if (invalid)
		return fd < 0 && error == EACCES && strstr(log, "invalid read from stack") ? 0 : 3;
	return fd >= 0 && !run_error && run.retval == 7 ? 0 : 3;
}
