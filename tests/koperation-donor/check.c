// SPDX-License-Identifier: GPL-2.0
#include "ebpfos-sha256.h"
#include "kop_core.h"

#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

static int digest_file(const char *path, unsigned char digest[32])
{
	struct ebpfos_sha256 hash;
	unsigned char buffer[4096];
	ssize_t count;
	int fd = open(path, O_RDONLY | O_CLOEXEC);

	if (fd < 0)
		return -errno;
	ebpfos_sha256_init(&hash);
	while ((count = read(fd, buffer, sizeof(buffer))) > 0)
		ebpfos_sha256_update(&hash, buffer, count);
	close(fd);
	if (count < 0)
		return -errno;
	ebpfos_sha256_final(&hash, digest);
	return 0;
}

static int simulate(const struct bpf_insn *program, size_t count,
		    uint64_t input, uint64_t *result)
{
	uint64_t registers[11] = { 0 };
	uint64_t stack[8] = { 0 };
	size_t index;

	registers[BPF_REG_0] = input;
	for (index = 0; index < count; index++) {
		const struct bpf_insn *instruction = &program[index];
		uint8_t class = BPF_CLASS(instruction->code);
		uint8_t operation = BPF_OP(instruction->code);

		if (class == BPF_STX && BPF_MODE(instruction->code) == BPF_MEM) {
			if (instruction->dst_reg != BPF_REG_10 ||
			    instruction->off > -8 || instruction->off < -64 ||
			    instruction->off % 8)
				return -EINVAL;
			stack[(unsigned int)(-instruction->off) / 8U - 1U] =
				registers[instruction->src_reg];
		} else if (class == BPF_LDX &&
			   BPF_MODE(instruction->code) == BPF_MEM) {
			if (instruction->src_reg != BPF_REG_10 ||
			    instruction->off > -8 || instruction->off < -64 ||
			    instruction->off % 8)
				return -EINVAL;
			registers[instruction->dst_reg] =
				stack[(unsigned int)(-instruction->off) / 8U - 1U];
		} else if (class == BPF_ALU64 && operation == BPF_MOV &&
			   BPF_SRC(instruction->code) == BPF_X) {
			registers[instruction->dst_reg] =
				registers[instruction->src_reg];
		} else if (class == BPF_ALU64 && operation == BPF_LSH &&
			   BPF_SRC(instruction->code) == BPF_K) {
			registers[instruction->dst_reg] <<= instruction->imm;
		} else if (class == BPF_ALU64 && operation == BPF_RSH &&
			   BPF_SRC(instruction->code) == BPF_K) {
			registers[instruction->dst_reg] >>= instruction->imm;
		} else if (class == BPF_ALU64 && operation == BPF_OR &&
			   BPF_SRC(instruction->code) == BPF_X) {
			registers[instruction->dst_reg] |=
				registers[instruction->src_reg];
		} else {
			return -EOPNOTSUPP;
		}
	}
	*result = registers[BPF_REG_0];
	return 0;
}

static uint64_t execute_native(const unsigned char *operation, size_t count,
			       uint64_t input)
{
	static const unsigned char prefix[] = { 0x48, 0x89, 0xf8 };
	unsigned char *code = mmap(NULL, 4096, PROT_READ | PROT_WRITE,
				   MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
	uint64_t (*function)(uint64_t);
	uint64_t result;

	if (code == MAP_FAILED) {
		perror("mmap");
		exit(1);
	}
	memcpy(code, prefix, sizeof(prefix));
	memcpy(code + sizeof(prefix), operation, count);
	code[sizeof(prefix) + count] = 0xc3;
	if (mprotect(code, 4096, PROT_READ | PROT_EXEC)) {
		perror("mprotect");
		exit(1);
	}
	function = (uint64_t (*)(uint64_t))(void *)code;
	result = function(input);
	munmap(code, 4096);
	return result;
}

static uint64_t rotate_left(uint64_t value, unsigned int shift)
{
	return (value << shift) | (value >> (64U - shift));
}

static int run_positive(const unsigned char binding[32])
{
	static const uint64_t values[] = {
		0, 1, UINT64_MAX, UINT64_C(0x0123456789abcdef),
		UINT64_C(0x8000000000000001),
	};
	static const unsigned int shifts[] = { 1, 7, 13, 32, 63 };
	struct bpf_insn proof[16];
	unsigned char native[16];
	struct ebpfos_kop_compiled compiled = {
		.proof = proof, .proof_capacity = 16,
		.native = native, .native_capacity = sizeof(native),
	};
	size_t value_index;
	size_t shift_index;

	for (shift_index = 0; shift_index < sizeof(shifts) / sizeof(shifts[0]);
	     shift_index++) {
		uint64_t payload = ebpfos_kop_rotate_imm_payload(
			BPF_REG_0, BPF_REG_0, shifts[shift_index]);

		if (ebpfos_kop_compile(&ebpfos_kop_x86_rol64, payload,
				       binding, &compiled))
			return -1;
		for (value_index = 0;
		     value_index < sizeof(values) / sizeof(values[0]); value_index++) {
			uint64_t simulated;
			uint64_t expected = rotate_left(values[value_index],
							shifts[shift_index]);

			if (simulate(proof, compiled.proof_count,
				     values[value_index], &simulated) ||
			    simulated != expected ||
			    execute_native(native, compiled.native_count,
					   values[value_index]) != expected)
				return -1;
		}
	}
	return 0;
}

int main(int argc, char **argv)
{
	struct bpf_insn proof[16];
	unsigned char native[16];
	unsigned char binding[32];
	unsigned char stale[32];
	struct ebpfos_kop_compiled compiled = {
		.proof = proof, .proof_capacity = 16,
		.native = native, .native_capacity = sizeof(native),
	};
	uint64_t payload;
	uint64_t simulated;
	uint64_t input = UINT64_C(0x0123456789abcdef);

	if (argc != 3 || digest_file(argv[1], binding) ||
	    digest_file(argv[2], stale))
		return 2;
	if (run_positive(binding))
		return 3;
	payload = ebpfos_kop_rotate_imm_payload(BPF_REG_0, BPF_REG_0, 13);
	if (ebpfos_kop_compile(&ebpfos_kop_x86_rol64, payload, stale,
			       &compiled) != -EKEYREJECTED || compiled.proof_count ||
	    compiled.native_count)
		return 4;
	if (ebpfos_kop_compile(&ebpfos_kop_x86_rol64, payload | (UINT64_C(1) << 40),
			       binding, &compiled) != -EINVAL || compiled.proof_count ||
	    compiled.native_count)
		return 5;
	if (ebpfos_kop_compile(&ebpfos_kop_x86_rol64,
			       ebpfos_kop_rotate_imm_payload(BPF_REG_1, BPF_REG_0, 13),
			       binding, &compiled) != -EINVAL || compiled.proof_count ||
	    compiled.native_count)
		return 6;
	if (ebpfos_kop_compile(&ebpfos_kop_x86_rol64,
			       ebpfos_kop_rotate_imm_payload(BPF_REG_10,
							 BPF_REG_10, 13),
			       binding, &compiled) != -EINVAL || compiled.proof_count ||
	    compiled.native_count)
		return 7;
	if (ebpfos_kop_compile(&ebpfos_kop_x86_rol64, payload, binding,
			       &compiled))
		return 8;
	/* Same length and payload, but native ROL is coherently drifted to ROR. */
	native[2] ^= 0x08;
	if (simulate(proof, compiled.proof_count, input, &simulated) ||
	    simulated == execute_native(native, compiled.native_count, input))
		return 9;
	printf("KOP_DONOR_CORE_PASS family=%s vectors=25 stale_manifest=REJECT "
	       "malformed_payload=REJECT relabel=REJECT native_drift=DETECTED "
	       "verifier_admission=NOT_RUN mvp_component=NOT_CLAIMED\n",
	       ebpfos_kop_x86_rol64.family);
	return 0;
}
