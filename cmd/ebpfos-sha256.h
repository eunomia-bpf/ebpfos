/* SPDX-License-Identifier: MIT */
#ifndef EBPFOS_SHA256_H
#define EBPFOS_SHA256_H

#include <stddef.h>
#include <stdint.h>

#define EBPFOS_SHA256_SIZE 32U

struct ebpfos_sha256 {
	uint32_t state[8];
	uint64_t bytes;
	unsigned char block[64];
	size_t used;
};

void ebpfos_sha256_init(struct ebpfos_sha256 *ctx);
void ebpfos_sha256_update(struct ebpfos_sha256 *ctx, const void *data,
			  size_t size);
void ebpfos_sha256_final(struct ebpfos_sha256 *ctx,
			 unsigned char digest[EBPFOS_SHA256_SIZE]);

#endif
