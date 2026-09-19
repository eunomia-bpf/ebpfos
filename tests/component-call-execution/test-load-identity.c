// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include "ebpfos-sha256.h"

#include <errno.h>
#include <linux/bpf.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

int main(void)
{
	struct bpf_insn image[] = {
		{ .code = BPF_LD | BPF_DW | BPF_IMM, .dst_reg = BPF_REG_1,
		  .src_reg = BPF_PSEUDO_MAP_FD, .imm = 1234 },
		{ .imm = 5678 },
		{ .code = BPF_ALU64 | BPF_MOV | BPF_K, .dst_reg = BPF_REG_0,
		  .imm = 42 },
		{ .code = BPF_JMP | BPF_EXIT },
	};
	struct bpf_insn canonical[sizeof(image) / sizeof(image[0])];
	struct ebpfos_sha256 hash;
	uint8_t actual[32], expected[32], changed[32];

	memcpy(canonical, image, sizeof(image));
	canonical[0].imm = 0;
	canonical[1].imm = 0;
	ebpfos_sha256_init(&hash);
	ebpfos_sha256_update(&hash, canonical, sizeof(canonical));
	ebpfos_sha256_final(&hash, expected);
	if (ebpfos_measure_load_image(image, sizeof(image) / sizeof(image[0]),
				      actual) || memcmp(actual, expected, sizeof(actual)))
		return 1;
	image[0].imm = 999;
	image[1].imm = -99;
	if (ebpfos_measure_load_image(image, sizeof(image) / sizeof(image[0]),
				      changed) || memcmp(actual, changed, sizeof(actual)))
		return 1;
	image[2].imm++;
	if (ebpfos_measure_load_image(image, sizeof(image) / sizeof(image[0]),
				      changed) || !memcmp(actual, changed, sizeof(actual)))
		return 1;
	errno = 0;
	if (!ebpfos_measure_load_image(NULL, 1, changed) || errno != EINVAL)
		return 1;
	puts("COMPONENT_CALL_LOAD_IDENTITY_PASS map_fd=CANONICALIZED code=EXACT");
	return 0;
}
