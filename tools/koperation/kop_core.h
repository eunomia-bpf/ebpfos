/* SPDX-License-Identifier: GPL-2.0 */
#ifndef EBPFOS_KOP_CORE_H
#define EBPFOS_KOP_CORE_H

#include <linux/bpf.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define EBPFOS_KOP_SHA256_SIZE 32U

/*
 * Adapted from bpf-benchmark struct bpf_kop at donor commit
 * 5b130b6ec8c44006fd7768acb7b2c8b506ea038b.  The kernel integration is not
 * present in this host gate: this type preserves the donor's one-descriptor,
 * proof-plus-native-lowering ownership boundary without importing its runner.
 */
struct ebpfos_kop_descriptor {
	const char *family;
	uint16_t max_insn_count;
	uint16_t max_emit_bytes;
	unsigned char binding_sha256[EBPFOS_KOP_SHA256_SIZE];
	int (*instantiate_insn)(uint64_t payload, struct bpf_insn *insns);
	int (*emit_x86)(unsigned char *image, uint32_t *offset, bool emit,
			uint64_t payload);
};

struct ebpfos_kop_compiled {
	struct bpf_insn *proof;
	size_t proof_capacity;
	size_t proof_count;
	unsigned char *native;
	size_t native_capacity;
	size_t native_count;
};

int ebpfos_kop_compile(const struct ebpfos_kop_descriptor *descriptor,
		       uint64_t payload,
		       const unsigned char binding_sha256[EBPFOS_KOP_SHA256_SIZE],
		       struct ebpfos_kop_compiled *compiled);

uint64_t ebpfos_kop_rotate_imm_payload(unsigned int dst, unsigned int src,
				       unsigned int shift);

extern const struct ebpfos_kop_descriptor ebpfos_kop_x86_rol64;

#endif
