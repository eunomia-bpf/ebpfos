// SPDX-License-Identifier: GPL-2.0-only
// A compact bounded loop exercises the processed-instruction budget.
#include <bpf/bpf.h>
#include <errno.h>
#include <linux/bpf.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

int main(int argc, char **argv)
{
	const unsigned additions = 2048, iterations = 4096, prefix = (1U << 20) + 1;
	int history = argc == 2 && (!strcmp(argv[1], "--history") ||
				   !strcmp(argv[1], "--history-invalid"));
	int invalid = history && !strcmp(argv[1], "--history-invalid");
	const unsigned count = history ? prefix + 11 : additions + 5;
	struct bpf_insn *insns = calloc(count, sizeof(*insns));
	char log[4096] = {};
	struct bpf_prog_load_opts opts = {
		.sz = sizeof(opts), .log_level = 4,
		.prog_flags = BPF_F_SLEEPABLE,
		.log_buf = log, .log_size = sizeof(log),
	};
	struct bpf_test_run_opts run = { .sz = sizeof(run) };
	int rejected = argc == 2 && !strcmp(argv[1], "--expect-rejection");
	int fd, error, run_error = -1;
	FILE *output;

	if (!insns)
		return 2;
	insns[0] = (struct bpf_insn){
		.code = BPF_ALU64 | BPF_MOV | BPF_K, .dst_reg = BPF_REG_0,
	};
	insns[1] = (struct bpf_insn){
		.code = BPF_ALU64 | BPF_MOV | BPF_K, .dst_reg = BPF_REG_6,
	};
	if (history) {
		/* Keep instruction indexes beyond the old 20-bit history field.
		 * The branch and stack access require scalar precision tracking.
		 */
		for (unsigned i = 1; i < prefix; ++i)
			insns[i] = (struct bpf_insn){
				.code = BPF_ALU64 | BPF_MOV | BPF_X,
				.dst_reg = BPF_REG_0, .src_reg = BPF_REG_0,
			};
		struct bpf_insn tail[] = {
			{ .code = BPF_ST | BPF_DW | BPF_MEM, .dst_reg = BPF_REG_10, .off = -8 },
			{ .code = BPF_JMP | BPF_CALL, .imm = BPF_FUNC_get_prandom_u32 },
			{ .code = BPF_ALU64 | BPF_MOV | BPF_X, .dst_reg = BPF_REG_6, .src_reg = BPF_REG_0 },
			{ .code = BPF_ALU64 | BPF_AND | BPF_K, .dst_reg = BPF_REG_6, .imm = 7 },
			{ .code = BPF_JMP | BPF_JGT | BPF_K, .dst_reg = BPF_REG_6, .imm = 3, .off = 4 },
			{ .code = BPF_ALU64 | BPF_MOV | BPF_X, .dst_reg = BPF_REG_1, .src_reg = BPF_REG_10 },
			{ .code = BPF_ALU64 | BPF_ADD | BPF_X, .dst_reg = BPF_REG_1, .src_reg = BPF_REG_6 },
			{ .code = BPF_LDX | BPF_B | BPF_MEM, .dst_reg = BPF_REG_0, .src_reg = BPF_REG_1, .off = invalid ? 0 : -8 },
			{ .code = BPF_JMP | BPF_EXIT },
			{ .code = BPF_ALU64 | BPF_MOV | BPF_K, .dst_reg = BPF_REG_0 },
			{ .code = BPF_JMP | BPF_EXIT },
		};
		memcpy(insns + prefix, tail, sizeof(tail));
	} else {
		for (unsigned i = 0; i < additions; ++i)
			insns[i + 2] = (struct bpf_insn){
				.code = BPF_ALU64 | BPF_ADD | BPF_K,
				.dst_reg = BPF_REG_0, .imm = 1,
			};
		insns[additions + 2] = (struct bpf_insn){
			.code = BPF_ALU64 | BPF_ADD | BPF_K,
			.dst_reg = BPF_REG_6, .imm = 1,
		};
		insns[additions + 3] = (struct bpf_insn){
			.code = BPF_JMP | BPF_JLT | BPF_K, .dst_reg = BPF_REG_6,
			.imm = iterations, .off = -(int)(additions + 2),
		};
		insns[count - 1].code = BPF_JMP | BPF_EXIT;
	}
	fd = bpf_prog_load(BPF_PROG_TYPE_SYSCALL, "budget", "GPL", insns, count, &opts);
	error = fd < 0 ? errno : 0;
	free(insns);
	if (fd >= 0 && !invalid)
		run_error = bpf_prog_test_run_opts(fd, &run);
	if (fd >= 0)
		close(fd);
	output = fopen("/output/verifier.log", "w");
	if (!output)
		return 2;
	fputs(log, output);
	fclose(output);
	printf("loaded,error,run_error,return_value,instructions\n%d,%d,%d,%u,%u\n",
	       fd >= 0, error, run_error, run.retval, count);
	if (rejected)
		return fd < 0 && error == E2BIG ? 0 : 3;
	if (invalid)
		return fd < 0 && (error == EACCES || error == EINVAL) &&
			strstr(log, "invalid variable-offset") ? 0 : 3;
	return fd >= 0 && !run_error &&
		run.retval == (history ? 0 : additions * iterations) ? 0 : 3;
}
