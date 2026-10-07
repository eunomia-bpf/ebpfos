// SPDX-License-Identifier: MIT
/* Metadata fixture for the retained eBPF-to-eBPF runtime model tests.
 * This emits no code, native bindings, signatures or authority declarations.
 */
#include <endian.h>
#include <errno.h>
#include <linux/bpf.h>
#include <linux/ebpfos.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>

static int write_fixture(const char *directory, const char *name,
			 const char *suffix, const void *data, size_t size)
{
	char path[4096];
	int length = snprintf(path, sizeof(path), "%s/%s.%s.bin", directory,
			      name, suffix);
	if (length < 0 || (size_t)length >= sizeof(path))
		return 1;
	FILE *file = fopen(path, "wb");
	if (!file)
		return 1;
	int error = fwrite(data, 1, size, file) != size;
	return fclose(file) || error;
}

int main(int argc, char **argv)
{
	const char *defaults[] = { "provider", "provider-v2", "provider-noop" };
	if (argc < 2) {
		fprintf(stderr, "usage: %s output-directory [names...]\n", argv[0]);
		return 2;
	}
	if (mkdir(argv[1], 0777)) {
		perror(argv[1]);
		return 1;
	}
	struct ebpfos_component_desc_v1 descriptor = {
		.abi_id = htole64(UINT64_C(0x454243414c4c0001)),
		.abi_version = htole32(1),
		.context_size = htole32(304),
		.prog_type = htole32(BPF_PROG_TYPE_SYSCALL),
	};
	uint64_t state = htole64(7);
	int count = argc == 2 ? 3 : argc - 2;
	for (int i = 0; i < count; ++i) {
		const char *name = argc == 2 ? defaults[i] : argv[i + 2];
		if (write_fixture(argv[1], name, "descriptor", &descriptor,
				  sizeof(descriptor)) ||
		    (!strcmp(name, "provider") &&
		     write_fixture(argv[1], name, "state", &state, sizeof(state)))) {
			perror("write fixture");
			return 1;
		}
	}
	printf("COMPONENT_CALL_METADATA_FIXTURE_PASS descriptors=%d\n", count);
	return 0;
}
