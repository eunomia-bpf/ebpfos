// SPDX-License-Identifier: MIT
#include "ebpfos-sha256.h"

#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <linux/ioctl.h>
#include <linux/types.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <termios.h>
#include <unistd.h>

#ifndef __NR_bpf
#error "bpf syscall number is unavailable"
#endif

#define EBPFOS_IOC_MAGIC 0xe7
#define EBPFOS_KOPERATION_ABI_VERSION 1U
#define EBPFOS_KOPERATION_PAGE_TABLE_READ_CR3_ROOT 1U
#define EBPFOS_KOPERATION_STATUS_COMPLETE 2U
#define EBPFOS_KOPERATION_STATUS_BURNED 3U
#define LOG_SIZE (128U * 1024U)

struct ebpfos_koperation_prepare {
	__u32 version;
	__u32 operation_id;
	__u32 flags;
	__u32 reserved0;
	__u64 transaction_id;
	__u64 staged_shadow;
	__u8 semantic_sha256[32];
	__u8 proof_template_sha256[32];
	__u8 native_sha256[32];
	__u8 equivalence_sha256[32];
	__u64 attempts;
	__u64 commits;
	__u64 rejects;
};

struct ebpfos_koperation_execute {
	__u32 version;
	__u32 operation_id;
	__s32 proof_prog_fd;
	__u32 flags;
	__u64 transaction_id;
	__u64 expected_shadow;
};

struct ebpfos_koperation_result {
	__u32 version;
	__u32 operation_id;
	__u32 status;
	__s32 error;
	__u64 transaction_id;
	__u64 staged_shadow;
	__u64 native_result;
	__u8 semantic_sha256[32];
	__u8 proof_program_sha256[32];
	__u8 native_sha256[32];
	__u8 equivalence_sha256[32];
	__u64 attempts;
	__u64 commits;
	__u64 rejects;
};

_Static_assert(sizeof(struct ebpfos_koperation_prepare) == 184,
	       "KOperation prepare ABI drift");
_Static_assert(sizeof(struct ebpfos_koperation_execute) == 32,
	       "KOperation execute ABI drift");
_Static_assert(sizeof(struct ebpfos_koperation_result) == 192,
	       "KOperation result ABI drift");

#define EBPFOS_IOC_KOPERATION_PREPARE_EXPERIMENTAL \
	_IOWR(EBPFOS_IOC_MAGIC, 0x40, struct ebpfos_koperation_prepare)
#define EBPFOS_IOC_KOPERATION_EXECUTE_EXPERIMENTAL \
	_IOW(EBPFOS_IOC_MAGIC, 0x41, struct ebpfos_koperation_execute)
#define EBPFOS_IOC_KOPERATION_RESULT_EXPERIMENTAL \
	_IOR(EBPFOS_IOC_MAGIC, 0x42, struct ebpfos_koperation_result)

#define INSN(_code, _dst, _src, _off, _imm) \
	((struct bpf_insn){ .code = (_code), .dst_reg = (_dst), \
		.src_reg = (_src), .off = (_off), .imm = (_imm) })

static int bpf_syscall(enum bpf_cmd command, union bpf_attr *attr)
{
	return (int)syscall(__NR_bpf, command, attr, sizeof(*attr));
}

static size_t make_proof(__u64 shadow, int forged,
			 struct bpf_insn insns[4])
{
	size_t count = 0;

	insns[count++] = INSN(BPF_LD | BPF_DW | BPF_IMM, BPF_REG_0, 0, 0,
			       (__s32)shadow);
	insns[count++] = INSN(0, 0, 0, 0, (__s32)(shadow >> 32));
	if (forged)
		insns[count++] = INSN(BPF_ALU64 | BPF_MOV | BPF_X,
				       BPF_REG_0, BPF_REG_0, 0, 0);
	insns[count++] = INSN(BPF_JMP | BPF_EXIT, 0, 0, 0, 0);
	return count;
}

static int load_proof(const struct bpf_insn *insns, size_t count)
{
	static const char license[] = "GPL";
	static char log[LOG_SIZE];
	union bpf_attr attr = {
		.prog_type = BPF_PROG_TYPE_SOCKET_FILTER,
		.insn_cnt = (__u32)count,
		.insns = (__u64)(uintptr_t)insns,
		.license = (__u64)(uintptr_t)license,
		.log_buf = (__u64)(uintptr_t)log,
		.log_size = sizeof(log),
		.log_level = 1,
	};
	int fd;

	memset(log, 0, sizeof(log));
	fd = bpf_syscall(BPF_PROG_LOAD, &attr);
	if (fd < 0)
		fprintf(stderr, "KOperation proof verifier rejected errno=%d log=%s\n",
			errno, log);
	return fd;
}

static int run_proof(int fd, __u32 expected)
{
	unsigned char input[64] = { 0 };
	unsigned char output[64] = { 0 };
	union bpf_attr attr = { 0 };

	attr.test.prog_fd = (__u32)fd;
	attr.test.data_in = (__u64)(uintptr_t)input;
	attr.test.data_out = (__u64)(uintptr_t)output;
	attr.test.data_size_in = sizeof(input);
	attr.test.data_size_out = sizeof(output);
	attr.test.repeat = 1;
	if (bpf_syscall(BPF_PROG_TEST_RUN, &attr))
		return -1;
	if (attr.test.retval != expected) {
		errno = EPROTO;
		return -1;
	}
	return 0;
}

static int prepare(int control, struct ebpfos_koperation_prepare *request)
{
	memset(request, 0, sizeof(*request));
	request->version = EBPFOS_KOPERATION_ABI_VERSION;
	request->operation_id = EBPFOS_KOPERATION_PAGE_TABLE_READ_CR3_ROOT;
	return ioctl(control, EBPFOS_IOC_KOPERATION_PREPARE_EXPERIMENTAL,
		     request);
}

static int execute(int control, const struct ebpfos_koperation_prepare *prepare,
		   int proof_fd, __u64 shadow)
{
	struct ebpfos_koperation_execute request = {
		.version = EBPFOS_KOPERATION_ABI_VERSION,
		.operation_id = prepare->operation_id,
		.proof_prog_fd = proof_fd,
		.transaction_id = prepare->transaction_id,
		.expected_shadow = shadow,
	};

	return ioctl(control, EBPFOS_IOC_KOPERATION_EXECUTE_EXPERIMENTAL,
		     &request);
}

static int result(int control, struct ebpfos_koperation_result *result)
{
	memset(result, 0, sizeof(*result));
	return ioctl(control, EBPFOS_IOC_KOPERATION_RESULT_EXPERIMENTAL, result);
}

static int same_hash(const __u8 left[32], const __u8 right[32])
{
	return memcmp(left, right, 32) == 0;
}

static void proof_sha256(const struct bpf_insn *insns, size_t count,
			 __u8 output[32])
{
	struct ebpfos_sha256 hash;

	ebpfos_sha256_init(&hash);
	ebpfos_sha256_update(&hash, insns, count * sizeof(*insns));
	ebpfos_sha256_final(&hash, output);
}

static void print_hash(const __u8 hash[32])
{
	unsigned int index;

	for (index = 0; index < 32; index++)
		printf("%02x", hash[index]);
}

static int fail(const char *phase)
{
	fprintf(stderr, "EBPFOS_KOPERATION_FAIL phase=%s errno=%d\n", phase,
		errno);
	return 1;
}

int main(void)
{
	struct ebpfos_koperation_prepare forged_shadow;
	struct ebpfos_koperation_prepare forged_program;
	struct ebpfos_koperation_prepare success;
	struct ebpfos_koperation_result observed;
	struct bpf_insn proof[4];
	__u8 expected_proof_sha256[32];
	__u64 base_attempts, base_commits, base_rejects;
	size_t proof_count;
	int control, proof_fd;

	control = open("/dev/ebpfos", O_RDONLY | O_CLOEXEC);
	if (control < 0)
		return fail("open");
	if (prepare(control, &forged_shadow))
		return fail("prepare-forged-shadow");
	base_attempts = forged_shadow.attempts;
	base_commits = forged_shadow.commits;
	base_rejects = forged_shadow.rejects;
	proof_count = make_proof(forged_shadow.staged_shadow, 0, proof);
	proof_fd = load_proof(proof, proof_count);
	if (proof_fd < 0)
		return fail("load-forged-shadow-proof");
	errno = 0;
	if (execute(control, &forged_shadow, proof_fd,
		    forged_shadow.staged_shadow ^ 0x1000ULL) == 0 ||
	    errno != ESTALE)
		return fail("forged-shadow-admission");
	close(proof_fd);
	if (result(control, &observed) ||
	    observed.status != EBPFOS_KOPERATION_STATUS_BURNED ||
	    observed.attempts != base_attempts ||
	    observed.commits != base_commits ||
	    observed.rejects != base_rejects + 1)
		return fail("forged-shadow-rollback");
	puts("EBPFOS_KOPERATION_FORGED_SHADOW_PASS verifier=ADMITTED native_attempts=0 transaction=BURNED");

	if (prepare(control, &forged_program))
		return fail("prepare-forged-program");
	proof_count = make_proof(forged_program.staged_shadow ^ 0x1000ULL, 0,
			 proof);
	proof_fd = load_proof(proof, proof_count);
	if (proof_fd < 0)
		return fail("load-forged-program");
	errno = 0;
	if (execute(control, &forged_program, proof_fd,
		    forged_program.staged_shadow) == 0 || errno != EPROTO)
		return fail("forged-program-admission");
	close(proof_fd);
	if (result(control, &observed) ||
	    observed.status != EBPFOS_KOPERATION_STATUS_BURNED ||
	    observed.attempts != base_attempts ||
	    observed.commits != base_commits ||
	    observed.rejects != base_rejects + 2)
		return fail("forged-program-rollback");
	puts("EBPFOS_KOPERATION_FORGED_PROOF_PASS verifier=ADMITTED same_shape=1 wrong_state=1 exact_expansion=REJECT native_attempts=0 transaction=BURNED");

	if (prepare(control, &success))
		return fail("prepare-success");
	proof_count = make_proof(success.staged_shadow, 0, proof);
	proof_sha256(proof, proof_count, expected_proof_sha256);
	proof_fd = load_proof(proof, proof_count);
	if (proof_fd < 0)
		return fail("load-success-proof");
	if (run_proof(proof_fd, (__u32)success.staged_shadow))
		return fail("run-success-proof");
	if (execute(control, &success, proof_fd, success.staged_shadow))
		return fail("execute-success");
	close(proof_fd);
	if (result(control, &observed))
		return fail("result-success");
	if (observed.status != EBPFOS_KOPERATION_STATUS_COMPLETE ||
	    observed.error || observed.native_result != success.staged_shadow ||
	    observed.staged_shadow != success.staged_shadow ||
	    observed.attempts != base_attempts + 1 ||
	    observed.commits != base_commits + 1 ||
	    observed.rejects != base_rejects + 2 ||
	    !same_hash(observed.semantic_sha256, success.semantic_sha256) ||
	    !same_hash(observed.native_sha256, success.native_sha256) ||
	    !same_hash(observed.equivalence_sha256,
		       success.equivalence_sha256) ||
	    !same_hash(observed.proof_program_sha256, expected_proof_sha256)) {
		errno = EPROTO;
		return fail("success-equivalence");
	}
	printf("EBPFOS_KOPERATION_EXECUTION_PASS transaction=%llu attempts=%llu commits=%llu rejects=%llu verifier=ADMITTED simulator_low32=EXACT proof_exact64=BOUND native_shadow64=EXACT return_abi=kernel-rethunk\n",
	       (unsigned long long)observed.transaction_id,
	       (unsigned long long)observed.attempts,
	       (unsigned long long)observed.commits,
	       (unsigned long long)observed.rejects);
	fflush(stdout);
	(void)tcdrain(STDOUT_FILENO);
	printf("EBPFOS_KOPERATION_PASS operation=page-table.read-cr3-root transaction=%llu shadow=%016llx proof_sha256=",
	       (unsigned long long)observed.transaction_id,
	       (unsigned long long)observed.staged_shadow);
	print_hash(observed.proof_program_sha256);
	printf(" native_sha256=");
	print_hash(observed.native_sha256);
	printf(" semantic_sha256=");
	print_hash(observed.semantic_sha256);
	printf(" equivalence_sha256=");
	print_hash(observed.equivalence_sha256);
	printf(" verifier=ADMITTED simulator=EXECUTED simulator_low32=EXACT proof_exact64=BOUND native=EXECUTED native_shadow64=EXACT attempts=%llu commits=%llu rejects=%llu return_abi=kernel-rethunk\n",
	       (unsigned long long)observed.attempts,
	       (unsigned long long)observed.commits,
	       (unsigned long long)observed.rejects);
	fflush(stdout);
	(void)tcdrain(STDOUT_FILENO);
	close(control);
	return 0;
}
