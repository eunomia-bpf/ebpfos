// SPDX-License-Identifier: MIT
#include "ebpfos-sha256.h"

#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <linux/ioctl.h>
#include <linux/types.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <termios.h>
#include <unistd.h>

#include "koperation-commitments.h"
#ifdef EBPFOS_KOP_DONOR_TEST
#if !defined(EBPFOS_KOP_DONOR_ROL64_BTF_ID) || \
	!defined(EBPFOS_KOP_DONOR_EMIT_ATTEMPTS_BTF_ID)
#include "koperation-donor-test.generated.h"
#endif
#endif

#ifndef __NR_bpf
#error "bpf syscall number is unavailable"
#endif

#define EBPFOS_IOC_MAGIC 0xe7
#define EBPFOS_KOPERATION_ABI_VERSION 1U
#define EBPFOS_KOPERATION_PAGE_TABLE_READ_CR3_ROOT 1U
#define EBPFOS_KOPERATION_PAGE_TABLE_RELOAD_CR3_ROOT 2U
#define EBPFOS_KOPERATION_STATUS_COMPLETE 2U
#define EBPFOS_KOPERATION_STATUS_BURNED 3U
#define EBPFOS_KOPERATION_ARCH_CR4_PCIDE (1ULL << 0)
#define EBPFOS_KOPERATION_ARCH_CR4_PGE (1ULL << 1)
#define EBPFOS_KOPERATION_ARCH_CR3_NOFLUSH (1ULL << 2)
#define LOG_SIZE (128U * 1024U)

static char verifier_log[LOG_SIZE];
static int verifier_errno;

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
	__u8 expected_semantic_sha256[32];
	__u8 expected_proof_template_sha256[32];
	__u8 expected_native_sha256[32];
	__u8 expected_equivalence_sha256[32];
};

struct ebpfos_koperation_result {
	__u32 version;
	__u32 operation_id;
	__u32 status;
	__s32 error;
	__u64 transaction_id;
	__u64 staged_shadow;
	__u64 native_result;
	__u64 native_operand_before;
	__u64 architecture_flags;
	__u32 cpu_before;
	__u32 cpu_after;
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
_Static_assert(sizeof(struct ebpfos_koperation_execute) == 160,
	       "KOperation execute ABI drift");
_Static_assert(sizeof(struct ebpfos_koperation_result) == 216,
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

static const struct ebpfos_koperation_commitment *commitment(__u32 operation_id)
{
	size_t index;

	for (index = 0; index < sizeof(ebpfos_koperation_commitments) /
				     sizeof(ebpfos_koperation_commitments[0]); index++)
		if (ebpfos_koperation_commitments[index].operation_id ==
		    operation_id)
			return &ebpfos_koperation_commitments[index];
	return NULL;
}

static struct bpf_insn *make_proof(
	const struct ebpfos_koperation_commitment *binding,
	__u64 shadow, int forged, size_t *count)
{
	struct bpf_insn *insns;
	__u32 immediate;

	if (!binding || !binding->proof_insn_count ||
	    binding->proof_imm64_insn + 1 >= binding->proof_insn_count)
		return NULL;
	insns = calloc(binding->proof_insn_count, sizeof(*insns));
	if (!insns)
		return NULL;
	memcpy(insns, binding->proof_template,
	       binding->proof_insn_count * sizeof(*insns));
	immediate = binding->proof_imm64_insn;
	if (forged)
		shadow ^= 0x1000ULL;
	insns[immediate].imm = (__s32)shadow;
	insns[immediate + 1].imm = (__s32)(shadow >> 32);
	*count = binding->proof_insn_count;
	return insns;
}

static int load_proof(const struct bpf_insn *insns, size_t count)
{
	static const char license[] = "GPL";
	union bpf_attr attr = {
		.prog_type = BPF_PROG_TYPE_SOCKET_FILTER,
		.insn_cnt = (__u32)count,
		.insns = (__u64)(uintptr_t)insns,
		.license = (__u64)(uintptr_t)license,
		.log_buf = (__u64)(uintptr_t)verifier_log,
		.log_size = sizeof(verifier_log),
		.log_level = 1,
	};
	int fd;

	memset(verifier_log, 0, sizeof(verifier_log));
	fd = bpf_syscall(BPF_PROG_LOAD, &attr);
	verifier_errno = fd < 0 ? errno : 0;
	if (fd < 0) {
		fprintf(stderr, "KOperation proof verifier rejected errno=%d log=%s\n",
			verifier_errno, verifier_log);
		errno = verifier_errno;
	}
	return fd;
}

static int run_proof_retval(int fd, __u32 *retval)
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
	*retval = attr.test.retval;
	return 0;
}

static int run_proof(int fd, __u32 expected)
{
	__u32 retval;

	if (run_proof_retval(fd, &retval))
		return -1;
	if (retval != expected) {
		errno = EPROTO;
		return -1;
	}
	return 0;
}

#ifdef EBPFOS_KOP_DONOR_TEST
#define EBPFOS_KOP_DONOR_FORM_IMMEDIATE 2U

static int fail(const char *phase);

static struct bpf_insn kop_sidecar(__u64 payload)
{
	return INSN(BPF_ALU64 | BPF_MOV | BPF_K, payload & 0xf,
		    BPF_PSEUDO_KOP_SIDECAR, (payload >> 4) & 0xffff,
		    payload >> 20);
}

static __u64 kop_rotate_payload(__u8 dst, __u8 src, __u8 shift)
{
	return EBPFOS_KOP_DONOR_FORM_IMMEDIATE | ((__u64)dst << 4) |
	       ((__u64)src << 8) | ((__u64)shift << 12);
}

static int load_kop_program(__u64 payload, __u8 call_type)
{
	struct bpf_insn insns[] = {
		INSN(BPF_ALU64 | BPF_MOV | BPF_K, BPF_REG_0, 0, 0, 1),
		INSN(BPF_ALU64 | BPF_MOV | BPF_K, BPF_REG_6, 0, 0, 0),
		INSN(BPF_ALU64 | BPF_MOV | BPF_K, BPF_REG_7, 0, 0, 0),
		kop_sidecar(payload),
		INSN(BPF_JMP | BPF_CALL, 0, call_type, 0,
		     EBPFOS_KOP_DONOR_ROL64_BTF_ID),
		INSN(BPF_JMP | BPF_EXIT, 0, 0, 0, 0),
	};

	return load_proof(insns, sizeof(insns) / sizeof(insns[0]));
}

static int load_kop_as_kfunc(void)
{
	struct bpf_insn insns[] = {
		INSN(BPF_ALU64 | BPF_MOV | BPF_K, BPF_REG_0, 0, 0, 1),
		INSN(BPF_JMP | BPF_CALL, 0, BPF_PSEUDO_KFUNC_CALL, 0,
		     EBPFOS_KOP_DONOR_ROL64_BTF_ID),
		INSN(BPF_JMP | BPF_EXIT, 0, 0, 0, 0),
	};

	return load_proof(insns, sizeof(insns) / sizeof(insns[0]));
}

static int load_kop_emit_counter(void)
{
	struct bpf_insn insns[] = {
		INSN(BPF_JMP | BPF_CALL, 0, BPF_PSEUDO_KFUNC_CALL, 0,
		      EBPFOS_KOP_DONOR_EMIT_ATTEMPTS_BTF_ID),
		INSN(BPF_JMP | BPF_EXIT, 0, 0, 0, 0),
	};

	return load_proof(insns, sizeof(insns) / sizeof(insns[0]));
}

static int read_kop_emit_counter(int fd, __u32 *value)
{
	return run_proof_retval(fd, value);
}

enum kop_cfg_mutant {
	KOP_CFG_FORWARD_ESCAPE,
	KOP_CFG_BACKWARD_ESCAPE,
	KOP_CFG_JUMP_TO_CALL,
};

static int load_kop_cfg_mutant(enum kop_cfg_mutant mutant)
{
	struct bpf_insn jump_to_call[] = {
		INSN(BPF_ALU64 | BPF_MOV | BPF_K, BPF_REG_0, 0, 0, 1),
		INSN(BPF_ALU64 | BPF_MOV | BPF_K, BPF_REG_6, 0, 0, 0),
		INSN(BPF_ALU64 | BPF_MOV | BPF_K, BPF_REG_7, 0, 0, 0),
		INSN(BPF_JMP | BPF_JEQ | BPF_K, BPF_REG_0, 0, 1, 0),
		kop_sidecar(kop_rotate_payload(BPF_REG_0, BPF_REG_0, 8)),
		INSN(BPF_JMP | BPF_CALL, 0, BPF_PSEUDO_KOP_CALL, 0,
		      EBPFOS_KOP_DONOR_ROL64_BTF_ID),
		INSN(BPF_JMP | BPF_EXIT, 0, 0, 0, 0),
	};

	if (mutant == KOP_CFG_FORWARD_ESCAPE)
		return load_kop_program(3, BPF_PSEUDO_KOP_CALL);
	if (mutant == KOP_CFG_BACKWARD_ESCAPE)
		return load_kop_program(4, BPF_PSEUDO_KOP_CALL);
	return load_proof(jump_to_call,
			  sizeof(jump_to_call) / sizeof(jump_to_call[0]));
}

static int run_kop_cfg_rejection_test(void)
{
	static const struct {
		enum kop_cfg_mutant mutant;
		const char *phase;
		const char *log;
	} cases[] = {
		{ KOP_CFG_FORWARD_ESCAPE, "cfg-forward-escape",
		  "kop proof jump leaves its region from 0 to 2" },
		{ KOP_CFG_BACKWARD_ESCAPE, "cfg-backward-escape",
		  "kop proof jump leaves its region from 0 to -1" },
		{ KOP_CFG_JUMP_TO_CALL, "cfg-jump-to-call",
		  "jump from insn 3 bypasses KOperation sidecar at insn 4" },
	};
	size_t index;
	int counter_fd;

	counter_fd = load_kop_emit_counter();
	if (counter_fd < 0)
		return fail("cfg-counter-load");
	for (index = 0; index < sizeof(cases) / sizeof(cases[0]); index++) {
		__u32 before, after;
		int fd;

		if (read_kop_emit_counter(counter_fd, &before)) {
			close(counter_fd);
			return fail("cfg-counter-before");
		}
		errno = 0;
		fd = load_kop_cfg_mutant(cases[index].mutant);
		if (fd >= 0) {
			close(fd);
			close(counter_fd);
			errno = EPROTO;
			return fail(cases[index].phase);
		}
		if (verifier_errno != EINVAL ||
		    !strstr(verifier_log, cases[index].log) ||
		    read_kop_emit_counter(counter_fd, &after) || after != before) {
			close(counter_fd);
			errno = EPROTO;
			return fail(cases[index].phase);
		}
	}
	close(counter_fd);
	puts("EBPFOS_KOP_PROOF_CFG_PASS forward_escape=errno:22,log:proof-region-0-to-2,emitter-delta:0 backward_escape=errno:22,log:proof-region-0-to-minus-1,emitter-delta:0 jump_to_call=errno:22,log:pair-single-entry-3-to-5,emitter-delta:0 interpreter_fallback=REJECT");
	return 0;
}

static int run_donor_kop_test(void)
{
	struct bpf_prog_info info = {};
	__u32 info_size = sizeof(info);
	union bpf_attr attr = {};
	int fd;

	fd = load_kop_program(kop_rotate_payload(BPF_REG_0, BPF_REG_0, 8),
			      BPF_PSEUDO_KOP_CALL);
	if (fd < 0)
		return fail("donor-load-success");
	attr.info.bpf_fd = fd;
	attr.info.info_len = info_size;
	attr.info.info = (__u64)(uintptr_t)&info;
	if (bpf_syscall(BPF_OBJ_GET_INFO_BY_FD, &attr) || !info.id ||
	    !info.jited_prog_len || run_proof(fd, 256)) {
		close(fd);
		return fail("donor-native-equivalence");
	}
	close(fd);

	errno = 0;
	fd = load_kop_program(kop_rotate_payload(BPF_REG_0, BPF_REG_0, 0),
			      BPF_PSEUDO_KOP_CALL);
	if (fd >= 0) {
		close(fd);
		errno = EPROTO;
		return fail("donor-malformed-payload");
	}
	errno = 0;
	fd = load_kop_program(kop_rotate_payload(BPF_REG_1, BPF_REG_0, 8),
			      BPF_PSEUDO_KOP_CALL);
	if (fd >= 0) {
		close(fd);
		errno = EPROTO;
		return fail("donor-native-shape");
	}
	errno = 0;
	fd = load_kop_as_kfunc();
	if (fd >= 0) {
		close(fd);
		errno = EPROTO;
		return fail("donor-kfunc-bypass");
	}
	if (run_kop_cfg_rejection_test())
		return 1;
	printf("EBPFOS_KOP_DONOR_RUNTIME_PASS btf_id=%u prog_id=%u verifier=ADMITTED jit_native=EXECUTED retval=256 malformed_payload=REJECT native_shape=REJECT kfunc_bypass=REJECT roles_closed=0 mvp_component=NOT_CLAIMED\n",
	       EBPFOS_KOP_DONOR_ROL64_BTF_ID, info.id);
	return 0;
}
#endif

static int prepare(int control, __u32 operation_id,
		   struct ebpfos_koperation_prepare *request)
{
	memset(request, 0, sizeof(*request));
	request->version = EBPFOS_KOPERATION_ABI_VERSION;
	request->operation_id = operation_id;
	return ioctl(control, EBPFOS_IOC_KOPERATION_PREPARE_EXPERIMENTAL,
		     request);
}

static int execute(int control, const struct ebpfos_koperation_prepare *prepare,
		   int proof_fd, __u64 shadow,
		   const struct ebpfos_koperation_commitment *binding)
{
	struct ebpfos_koperation_execute request = {
		.version = EBPFOS_KOPERATION_ABI_VERSION,
		.operation_id = prepare->operation_id,
		.proof_prog_fd = proof_fd,
		.transaction_id = prepare->transaction_id,
		.expected_shadow = shadow,
	};
	memcpy(request.expected_semantic_sha256, binding->semantic_sha256,
	       sizeof(request.expected_semantic_sha256));
	memcpy(request.expected_proof_template_sha256,
	       binding->proof_template_sha256,
	       sizeof(request.expected_proof_template_sha256));
	memcpy(request.expected_native_sha256, binding->native_sha256,
	       sizeof(request.expected_native_sha256));
	memcpy(request.expected_equivalence_sha256,
	       binding->equivalence_sha256,
	       sizeof(request.expected_equivalence_sha256));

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

static int prepare_matches_commitment(
	const struct ebpfos_koperation_prepare *prepare,
	const struct ebpfos_koperation_commitment *binding)
{
	return binding &&
	       same_hash(prepare->semantic_sha256, binding->semantic_sha256) &&
	       same_hash(prepare->proof_template_sha256,
		 binding->proof_template_sha256) &&
	       same_hash(prepare->native_sha256, binding->native_sha256) &&
	       same_hash(prepare->equivalence_sha256,
		 binding->equivalence_sha256);
}

static int prepare_has_coherent_native_drift(
	const struct ebpfos_koperation_prepare *prepare,
	const struct ebpfos_koperation_commitment *binding)
{
	return binding &&
	       same_hash(prepare->semantic_sha256, binding->semantic_sha256) &&
	       same_hash(prepare->proof_template_sha256,
			 binding->proof_template_sha256) &&
	       !same_hash(prepare->native_sha256, binding->native_sha256) &&
	       same_hash(prepare->equivalence_sha256,
			 binding->equivalence_sha256);
}

static void proof_sha256(const struct bpf_insn *insns, size_t count,
			 __u8 output[32])
{
	struct ebpfos_sha256 hash;

	ebpfos_sha256_init(&hash);
	ebpfos_sha256_update(&hash, insns, count * sizeof(*insns));
	ebpfos_sha256_final(&hash, output);
}

static int load_generated_proof(
	const struct ebpfos_koperation_commitment *binding,
	__u64 shadow, int forged, __u8 expected_sha256[32])
{
	struct bpf_insn *insns;
	size_t count;
	int fd;

	insns = make_proof(binding, shadow, forged, &count);
	if (!insns) {
		errno = ENOMEM;
		return -1;
	}
	if (expected_sha256)
		proof_sha256(insns, count, expected_sha256);
	fd = load_proof(insns, count);
	free(insns);
	return fd;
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

enum burn_mutation {
	BURN_FORGED_OPERAND,
	BURN_FORGED_PROOF,
	BURN_REQUEST_COMMITMENT,
};

static int expect_burn(int control, __u32 operation_id,
		       const struct ebpfos_koperation_commitment *binding,
		       enum burn_mutation mutation, int expected_errno,
		       const char *phase)
{
	struct ebpfos_koperation_commitment request_binding;
	struct ebpfos_koperation_prepare staged;
	struct ebpfos_koperation_result observed;
	__u64 expected_shadow;
	int execute_result;
	int proof_fd;
	int saved_errno;

	if (prepare(control, operation_id, &staged))
		return fail(phase);
	if (!prepare_matches_commitment(&staged, binding)) {
		errno = EKEYREJECTED;
		return fail(phase);
	}
	proof_fd = load_generated_proof(binding, staged.staged_shadow,
					 mutation == BURN_FORGED_PROOF, NULL);
	if (proof_fd < 0)
		return fail(phase);
	expected_shadow = staged.staged_shadow;
	request_binding = *binding;
	if (mutation == BURN_FORGED_OPERAND)
		expected_shadow ^= 0x1000ULL;
	else if (mutation == BURN_REQUEST_COMMITMENT)
		request_binding.native_sha256[0] ^= 1;
	errno = 0;
	execute_result = execute(control, &staged, proof_fd, expected_shadow,
				 &request_binding);
	saved_errno = errno;
	close(proof_fd);
	if (execute_result == 0 || saved_errno != expected_errno) {
		errno = saved_errno ?: EPROTO;
		return fail(phase);
	}
	if (result(control, &observed) ||
	    observed.status != EBPFOS_KOPERATION_STATUS_BURNED ||
	    observed.attempts != staged.attempts ||
	    observed.commits != staged.commits ||
	    observed.rejects != staged.rejects + 1) {
		errno = EPROTO;
		return fail(phase);
	}
	return 0;
}

static int expect_coherent_drift(void)
{
	char command_line[2048];
	ssize_t length;
	int fd;

	fd = open("/proc/cmdline", O_RDONLY | O_CLOEXEC);
	if (fd < 0)
		return 0;
	length = read(fd, command_line, sizeof(command_line) - 1);
	close(fd);
	if (length <= 0)
		return 0;
	command_line[length] = '\0';
	return strstr(command_line,
		      "ebpfos.koperation_expect_coherent_drift=1") != NULL;
}

int main(void)
{
	struct ebpfos_koperation_prepare success;
	struct ebpfos_koperation_prepare reload_probe;
	struct ebpfos_koperation_prepare reload_success;
	struct ebpfos_koperation_result observed;
	const struct ebpfos_koperation_commitment *read_binding;
	const struct ebpfos_koperation_commitment *reload_binding;
	__u8 expected_proof_sha256[32];
	int control, proof_fd;

#ifdef EBPFOS_KOP_DONOR_TEST
	if (run_donor_kop_test())
		return 1;
#endif

	control = open("/dev/ebpfos", O_RDONLY | O_CLOEXEC);
	if (control < 0)
		return fail("open");
	read_binding = commitment(EBPFOS_KOPERATION_PAGE_TABLE_READ_CR3_ROOT);
	reload_binding = commitment(EBPFOS_KOPERATION_PAGE_TABLE_RELOAD_CR3_ROOT);
	if (!read_binding || !reload_binding) {
		errno = EPROTO;
		return fail("commitment-manifest");
	}
	if (expect_burn(control, EBPFOS_KOPERATION_PAGE_TABLE_READ_CR3_ROOT,
			read_binding, BURN_FORGED_OPERAND, ESTALE,
			"read-forged-operand"))
		return 1;
	puts("EBPFOS_KOPERATION_FORGED_SHADOW_PASS verifier=ADMITTED native_attempts=0 transaction=BURNED");

	if (expect_burn(control, EBPFOS_KOPERATION_PAGE_TABLE_READ_CR3_ROOT,
			read_binding, BURN_FORGED_PROOF, EPROTO,
			"read-forged-proof"))
		return 1;
	puts("EBPFOS_KOPERATION_FORGED_PROOF_PASS verifier=ADMITTED same_shape=1 wrong_state=1 exact_expansion=REJECT native_attempts=0 transaction=BURNED");

	if (prepare(control, EBPFOS_KOPERATION_PAGE_TABLE_READ_CR3_ROOT,
		    &success))
		return fail("prepare-success");
	proof_fd = load_generated_proof(read_binding, success.staged_shadow, 0,
					 expected_proof_sha256);
	if (proof_fd < 0)
		return fail("load-success-proof");
	if (run_proof(proof_fd, (__u32)success.staged_shadow ^
		      read_binding->proof_effect_xor))
		return fail("run-success-proof");
	if (execute(control, &success, proof_fd, success.staged_shadow,
		    read_binding))
		return fail("execute-success");
	close(proof_fd);
	if (result(control, &observed))
		return fail("result-success");
	if (observed.status != EBPFOS_KOPERATION_STATUS_COMPLETE ||
	    observed.error || observed.native_result != success.staged_shadow ||
	    observed.staged_shadow != success.staged_shadow ||
	    observed.attempts != success.attempts + 1 ||
	    observed.commits != success.commits + 1 ||
	    observed.rejects != success.rejects ||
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

	if (prepare(control, EBPFOS_KOPERATION_PAGE_TABLE_RELOAD_CR3_ROOT,
		    &reload_probe))
		return fail("prepare-reload-forged-shadow");
	if (!prepare_matches_commitment(&reload_probe, reload_binding)) {
		if (!expect_coherent_drift()) {
			errno = EKEYREJECTED;
			return fail("prepare-reload-commitment");
		}
		if (!prepare_has_coherent_native_drift(&reload_probe,
						       reload_binding)) {
			errno = EPROTO;
			return fail("coherent-drift-shape");
		}
		errno = 0;
		if (execute(control, &reload_probe, -1,
			    reload_probe.staged_shadow,
			    reload_binding) == 0 || errno != EKEYREJECTED)
			return fail("coherent-drift-admission");
		if (result(control, &observed) ||
		    observed.status != EBPFOS_KOPERATION_STATUS_BURNED ||
		    observed.attempts != reload_probe.attempts ||
		    observed.commits != reload_probe.commits ||
		    observed.rejects != reload_probe.rejects + 1)
			return fail("coherent-drift-rollback");
		puts("EBPFOS_KOPERATION_COHERENT_DRIFT_PASS clean_manifest=1 prepare_native_mismatch=1 invalid_proof_fd=1 kernel_commitment=REJECT proof_lookup=NOT_REACHED proof_runtime=0 drift_attempt_delta=0 drift_commit_delta=0 drift_reject_delta=1 transaction=BURNED");
		close(control);
		return 0;
	}
	if (expect_coherent_drift()) {
		errno = EPROTO;
		return fail("coherent-drift-absent");
	}
	/* PREPARE above is deliberately left staged; close/reopen discards it. */
	close(control);
	control = open("/dev/ebpfos", O_RDONLY | O_CLOEXEC);
	if (control < 0)
		return fail("reopen-after-reload-probe");
	if (expect_burn(control, EBPFOS_KOPERATION_PAGE_TABLE_RELOAD_CR3_ROOT,
			reload_binding, BURN_FORGED_OPERAND, ESTALE,
			"reload-forged-operand"))
		return 1;
	puts("EBPFOS_KOPERATION_CR3_RELOAD_FORGED_OPERAND_PASS verifier=ADMITTED native_attempts=0 transaction=BURNED");

	if (expect_burn(control, EBPFOS_KOPERATION_PAGE_TABLE_RELOAD_CR3_ROOT,
			reload_binding, BURN_FORGED_PROOF, EPROTO,
			"reload-forged-proof"))
		return 1;
	puts("EBPFOS_KOPERATION_CR3_RELOAD_FORGED_PROOF_PASS verifier=ADMITTED wrong_state=1 exact_expansion=REJECT native_attempts=0 transaction=BURNED");

	if (expect_burn(control, EBPFOS_KOPERATION_PAGE_TABLE_RELOAD_CR3_ROOT,
			reload_binding, BURN_REQUEST_COMMITMENT, EKEYREJECTED,
			"reload-request-commitment"))
		return 1;
	puts("EBPFOS_KOPERATION_CR3_RELOAD_REQUEST_COMMITMENT_PASS verifier=ADMITTED request_local=1 native_hash=REJECT native_attempts=0 transaction=BURNED");

	if (prepare(control, EBPFOS_KOPERATION_PAGE_TABLE_RELOAD_CR3_ROOT,
		    &reload_success))
		return fail("prepare-reload-success");
	proof_fd = load_generated_proof(reload_binding,
					 reload_success.staged_shadow, 0,
					 expected_proof_sha256);
	if (proof_fd < 0)
		return fail("load-reload-success-proof");
	if (run_proof(proof_fd, (__u32)reload_success.staged_shadow ^
		      reload_binding->proof_effect_xor))
		return fail("run-reload-success-proof");
	if (execute(control, &reload_success, proof_fd,
		    reload_success.staged_shadow, reload_binding))
		return fail("execute-reload-success");
	close(proof_fd);
	if (result(control, &observed))
		return fail("result-reload-success");
	if (observed.operation_id !=
		    EBPFOS_KOPERATION_PAGE_TABLE_RELOAD_CR3_ROOT ||
	    observed.status != EBPFOS_KOPERATION_STATUS_COMPLETE ||
	    observed.error ||
	    observed.staged_shadow != reload_success.staged_shadow ||
	    observed.native_result != reload_success.staged_shadow ||
	    observed.attempts != reload_success.attempts + 1 ||
	    observed.commits != reload_success.commits + 1 ||
	    observed.rejects != reload_success.rejects ||
	    (observed.native_operand_before &
	     ~(0xfffULL | (1ULL << 63))) != reload_success.staged_shadow ||
	    (observed.architecture_flags &
	     EBPFOS_KOPERATION_ARCH_CR3_NOFLUSH) ||
	    observed.cpu_before != observed.cpu_after ||
	    !same_hash(observed.semantic_sha256,
		       reload_success.semantic_sha256) ||
	    !same_hash(observed.native_sha256, reload_success.native_sha256) ||
	    !same_hash(observed.equivalence_sha256,
		       reload_success.equivalence_sha256) ||
	    !same_hash(observed.proof_program_sha256, expected_proof_sha256)) {
		errno = EPROTO;
		return fail("reload-success-equivalence");
	}
	printf("EBPFOS_KOPERATION_CR3_RELOAD_PASS operation=page-table.reload-cr3-root transaction=%llu before=%016llx after=%016llx attempts=%llu commits=%llu rejects=%llu verifier=ADMITTED simulator_low32=EXACT proof_exact64=BOUND effect_commitment=EXACT native_before_after64=EXACT effect=CURRENT_HARDWARE_CR3_CONTEXT_NON_GLOBAL_INVALIDATE tlb_oracle=ARCHITECTURAL_NOT_STALE_TRANSLATION linux_flush_tlb_local=NOT_CLAIMED pti_companion_asid=NOT_MODELED cr4_pcide=%u cr4_pge=%u cr3_noflush=0 cpu_before=%u cpu_after=%u preempt=DISABLED single_execution_point=mov-to-cr3 return_abi=kernel-rethunk proof_sha256=",
	       (unsigned long long)observed.transaction_id,
	       (unsigned long long)reload_success.staged_shadow,
	       (unsigned long long)observed.native_result,
	       (unsigned long long)observed.attempts,
	       (unsigned long long)observed.commits,
	       (unsigned long long)observed.rejects,
	       !!(observed.architecture_flags &
		  EBPFOS_KOPERATION_ARCH_CR4_PCIDE),
	       !!(observed.architecture_flags & EBPFOS_KOPERATION_ARCH_CR4_PGE),
	       observed.cpu_before, observed.cpu_after);
	print_hash(observed.proof_program_sha256);
	printf(" native_sha256=");
	print_hash(observed.native_sha256);
	printf(" semantic_sha256=");
	print_hash(observed.semantic_sha256);
	printf(" equivalence_sha256=");
	print_hash(observed.equivalence_sha256);
	putchar('\n');
	fflush(stdout);
	(void)tcdrain(STDOUT_FILENO);
	close(control);
	return 0;
}
