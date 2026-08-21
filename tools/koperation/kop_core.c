// SPDX-License-Identifier: GPL-2.0
/*
 * Minimal x86 descriptor core adapted from:
 *   module/include/kop_common.h
 *   module/include/kop_x86_emit.h
 *   module/x86/bpf_x86_rotate.c
 * in eunomia-bpf/bpf-benchmark@5b130b6ec8c44006fd7768acb7b2c8b506ea038b.
 * It intentionally excludes the donor benchmark loader and native_lab escape
 * hatch.  This is an intermediate host compiler, not verifier admission.
 */
#include "kop_core.h"
#include "kop_manifest.generated.h"

#include <errno.h>
#include <string.h>

#define KOP_FORM_IMMEDIATE 2U
#define KOP_SCRATCH0 BPF_REG_6
#define KOP_SCRATCH1 BPF_REG_7
#define KOP_SCRATCH0_OFFSET (-40)
#define KOP_SCRATCH1_OFFSET (-32)

static struct bpf_insn insn(uint8_t code, uint8_t dst, uint8_t src,
			    int16_t offset, int32_t immediate)
{
	return (struct bpf_insn) {
		.code = code,
		.dst_reg = dst,
		.src_reg = src,
		.off = offset,
		.imm = immediate,
	};
}

static bool x86_reg_valid(unsigned int reg)
{
	return reg <= BPF_REG_10;
}

static unsigned int x86_reg_code(unsigned int reg)
{
	switch (reg) {
	case BPF_REG_0:
	case BPF_REG_5:
		return 0;
	case BPF_REG_4:
		return 1;
	case BPF_REG_3:
		return 2;
	case BPF_REG_6:
		return 3;
	case BPF_REG_7:
	case BPF_REG_10:
		return 5;
	case BPF_REG_2:
	case BPF_REG_8:
		return 6;
	case BPF_REG_1:
	case BPF_REG_9:
		return 7;
	default:
		return UINT32_MAX;
	}
}

static bool x86_reg_extended(unsigned int reg)
{
	return reg == BPF_REG_5 || reg == BPF_REG_7 || reg == BPF_REG_8 ||
	       reg == BPF_REG_9;
}

struct rotate_payload {
	unsigned int dst;
	unsigned int src;
	unsigned int shift;
};

static int decode_rotate(uint64_t payload, struct rotate_payload *decoded)
{
	if ((payload & 0xfU) != KOP_FORM_IMMEDIATE || payload >> 20)
		return -EINVAL;
	decoded->dst = (payload >> 4) & 0xfU;
	decoded->src = (payload >> 8) & 0xfU;
	decoded->shift = ((payload >> 12) & 0xffU) & 63U;
	if (!x86_reg_valid(decoded->dst) || !x86_reg_valid(decoded->src) ||
	    decoded->dst >= BPF_REG_10 || decoded->src >= BPF_REG_10 ||
	    !decoded->shift)
		return -EINVAL;
	return 0;
}

static int instantiate_rol64(uint64_t payload, struct bpf_insn *output)
{
	struct rotate_payload rotate;
	int count = 0;
	int error;

	error = decode_rotate(payload, &rotate);
	if (error)
		return error;
	output[count++] = insn(BPF_STX | BPF_DW | BPF_MEM, BPF_REG_10,
			       KOP_SCRATCH0, KOP_SCRATCH0_OFFSET, 0);
	output[count++] = insn(BPF_STX | BPF_DW | BPF_MEM, BPF_REG_10,
			       KOP_SCRATCH1, KOP_SCRATCH1_OFFSET, 0);
	output[count++] = insn(BPF_ALU64 | BPF_MOV | BPF_X, KOP_SCRATCH0,
			       rotate.src, 0, 0);
	output[count++] = insn(BPF_ALU64 | BPF_MOV | BPF_X, KOP_SCRATCH1,
			       KOP_SCRATCH0, 0, 0);
	output[count++] = insn(BPF_ALU64 | BPF_LSH | BPF_K, KOP_SCRATCH0,
			       0, 0, rotate.shift);
	output[count++] = insn(BPF_ALU64 | BPF_RSH | BPF_K, KOP_SCRATCH1,
			       0, 0, 64U - rotate.shift);
	output[count++] = insn(BPF_ALU64 | BPF_OR | BPF_X, KOP_SCRATCH0,
			       KOP_SCRATCH1, 0, 0);
	output[count++] = insn(BPF_ALU64 | BPF_MOV | BPF_X, rotate.dst,
			       KOP_SCRATCH0, 0, 0);
	output[count++] = insn(BPF_LDX | BPF_DW | BPF_MEM, KOP_SCRATCH1,
			       BPF_REG_10, KOP_SCRATCH1_OFFSET, 0);
	output[count++] = insn(BPF_LDX | BPF_DW | BPF_MEM, KOP_SCRATCH0,
			       BPF_REG_10, KOP_SCRATCH0_OFFSET, 0);
	return count;
}

static int emit_rol64(unsigned char *image, uint32_t *offset, bool emit,
		      uint64_t payload)
{
	struct rotate_payload rotate;
	unsigned char bytes[4];
	size_t count = 0;
	unsigned int code;
	int error;

	error = decode_rotate(payload, &rotate);
	if (error)
		return error;
	if (rotate.dst != rotate.src)
		return -EINVAL;
	code = x86_reg_code(rotate.dst);
	if (code == UINT32_MAX)
		return -EINVAL;
	bytes[count++] = 0x48U | (x86_reg_extended(rotate.dst) ? 1U : 0U);
	bytes[count++] = 0xc1U;
	bytes[count++] = 0xc0U | code;
	bytes[count++] = rotate.shift;
	if (emit) {
		if (!image)
			return -EINVAL;
		memcpy(image + *offset, bytes, count);
	}
	*offset += count;
	return (int)count;
}

const struct ebpfos_kop_descriptor ebpfos_kop_x86_rol64 = {
	.family = "x86.rotate-left.u64.immediate",
	.max_insn_count = 16,
	.max_emit_bytes = 4,
	.binding_sha256 = { EBPFOS_KOP_MANIFEST_SHA256_BYTES },
	.instantiate_insn = instantiate_rol64,
	.emit_x86 = emit_rol64,
};

int ebpfos_kop_compile(const struct ebpfos_kop_descriptor *descriptor,
		       uint64_t payload,
		       const unsigned char binding_sha256[EBPFOS_KOP_SHA256_SIZE],
		       struct ebpfos_kop_compiled *compiled)
{
	uint32_t native_count = 0;
	int proof_count;
	int error;

	if (!descriptor || !binding_sha256 || !compiled || !compiled->proof ||
	    !compiled->native || !descriptor->instantiate_insn ||
	    !descriptor->emit_x86)
		return -EINVAL;
	compiled->proof_count = 0;
	compiled->native_count = 0;
	if (memcmp(descriptor->binding_sha256, binding_sha256,
		   EBPFOS_KOP_SHA256_SIZE))
		return -EKEYREJECTED;
	if (compiled->proof_capacity < descriptor->max_insn_count ||
	    compiled->native_capacity < descriptor->max_emit_bytes)
		return -E2BIG;
	proof_count = descriptor->instantiate_insn(payload, compiled->proof);
	if (proof_count <= 0 || proof_count > descriptor->max_insn_count)
		return proof_count < 0 ? proof_count : -EFAULT;
	error = descriptor->emit_x86(compiled->native, &native_count, true,
				     payload);
	if (error <= 0 || error != (int)native_count ||
	    native_count > descriptor->max_emit_bytes)
		return error < 0 ? error : -EFAULT;
	compiled->proof_count = proof_count;
	compiled->native_count = native_count;
	return 0;
}

uint64_t ebpfos_kop_rotate_imm_payload(unsigned int dst, unsigned int src,
				       unsigned int shift)
{
	return KOP_FORM_IMMEDIATE | ((uint64_t)dst << 4) |
	       ((uint64_t)src << 8) | ((uint64_t)shift << 12);
}
