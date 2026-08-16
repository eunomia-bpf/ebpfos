// SPDX-License-Identifier: MIT
#include "ebpfos-sha256.h"

#include <stdio.h>
#include <string.h>

static int check(const char *input, size_t size, const char *expected)
{
	struct ebpfos_sha256 hash;
	unsigned char digest[EBPFOS_SHA256_SIZE];
	char actual[EBPFOS_SHA256_SIZE * 2U + 1U];
	size_t index;

	ebpfos_sha256_init(&hash);
	ebpfos_sha256_update(&hash, input, size);
	ebpfos_sha256_final(&hash, digest);
	for (index = 0; index < sizeof(digest); index++)
		sprintf(actual + index * 2U, "%02x", digest[index]);
	return strcmp(actual, expected);
}

int main(void)
{
	struct ebpfos_sha256 hash;
	unsigned char digest[EBPFOS_SHA256_SIZE];
	char actual[EBPFOS_SHA256_SIZE * 2U + 1U];
	char block[1000];
	unsigned int iteration;
	size_t index;

	if (check("", 0,
		  "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855") ||
	    check("abc", 3,
		  "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"))
		return 1;
	memset(block, 'a', sizeof(block));
	ebpfos_sha256_init(&hash);
	for (iteration = 0; iteration < 1000; iteration++)
		ebpfos_sha256_update(&hash, block, sizeof(block));
	ebpfos_sha256_final(&hash, digest);
	for (index = 0; index < sizeof(digest); index++)
		sprintf(actual + index * 2U, "%02x", digest[index]);
	return strcmp(actual,
		      "cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0");
}
