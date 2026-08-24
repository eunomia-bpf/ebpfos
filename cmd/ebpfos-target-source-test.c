// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include "ebpfos-sha256.h"
#include "source-component.generated.h"

#include <errno.h>
#include <linux/bpf.h>
#include <linux/unistd.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

#define SOURCE_OBJECT "/opt/target/source-component.bpf.o"
#define SOURCE_SECTION "xdp/ebpfos_source_component"
#define XDP_ABORTED 0U
#define XDP_PASS 2U

struct source_request {
	uint64_t dispatch_slot;
	uint64_t args[6];
	uint64_t result;
	uint64_t status;
};

_Static_assert(sizeof(struct source_request) == 72,
	       "source component request ABI drift");

static int bpf_syscall(enum bpf_cmd command, union bpf_attr *attr)
{
	return (int)syscall(__NR_bpf, command, attr, sizeof(*attr));
}

static void hex(const uint8_t value[32], char output[72])
{
	static const char digits[] = "0123456789abcdef";
	unsigned int index;

	memcpy(output, "sha256:", 7);
	for (index = 0; index < 32; index++) {
		output[7 + index * 2] = digits[value[index] >> 4];
		output[8 + index * 2] = digits[value[index] & 15];
	}
	output[71] = '\0';
}

static int hash_file(const char *path, char output[72])
{
	struct ebpfos_sha256 hash;
	uint8_t buffer[4096], digest[32];
	FILE *file = fopen(path, "rb");
	size_t size;
	int result = 0;

	if (!file)
		return -1;
	ebpfos_sha256_init(&hash);
	while ((size = fread(buffer, 1, sizeof(buffer), file)) != 0)
		ebpfos_sha256_update(&hash, buffer, size);
	if (ferror(file))
		result = -1;
	if (fclose(file))
		result = -1;
	if (result)
		return -1;
	ebpfos_sha256_final(&hash, digest);
	hex(digest, output);
	return 0;
}

static int program_info(int fd, uint32_t *id, uint32_t *jited_size)
{
	union bpf_attr attr = {
		.info.bpf_fd = fd,
		.info.info_len = sizeof(struct bpf_prog_info),
	};
	struct bpf_prog_info info = {};

	attr.info.info = (uint64_t)(uintptr_t)&info;
	if (bpf_syscall(BPF_OBJ_GET_INFO_BY_FD, &attr) || !info.id ||
	    !info.jited_prog_len)
		return -1;
	*id = info.id;
	*jited_size = info.jited_prog_len;
	return 0;
}

static int run(int fd, const struct source_request *input,
	       struct source_request *output, uint32_t action)
{
	union bpf_attr attr = {
		.test.prog_fd = fd,
		.test.data_size_in = sizeof(*input),
		.test.data_size_out = sizeof(*output),
		.test.data_in = (uint64_t)(uintptr_t)input,
		.test.data_out = (uint64_t)(uintptr_t)output,
		.test.repeat = 1,
	};

	memset(output, 0, sizeof(*output));
	if (bpf_syscall(BPF_PROG_TEST_RUN, &attr) || attr.test.retval != action ||
	    attr.test.data_size_out != sizeof(*output))
		return -1;
	return 0;
}

int main(void)
{
	struct ebpfos_program_load_opts load = {
		.prog_type = BPF_PROG_TYPE_XDP,
		.map_fd = -1,
	};
	struct source_request input = {}, output;
	char object_sha[72];
	uint32_t id, jited_size;
	unsigned int index;
	int fd;

	if (hash_file(SOURCE_OBJECT, object_sha) ||
	    strcmp(object_sha, EBPFOS_SOURCE_COMPONENT_OBJECT_SHA256)) {
		fprintf(stderr, "target source object identity mismatch\n");
		return 1;
	}
	fd = ebpfos_load_program(SOURCE_OBJECT, SOURCE_SECTION, &load);
	if (fd < 0 || program_info(fd, &id, &jited_size)) {
		fprintf(stderr, "target source verifier admission failed errno=%d\n", errno);
		return 1;
	}
	for (index = 0; index < EBPFOS_SOURCE_COMPONENT_VECTORS; index++) {
		const struct ebpfos_source_test_vector *vector =
			&ebpfos_source_test_vectors[index];

		memset(&input, 0, sizeof(input));
		input.dispatch_slot = vector->method_id;
		memcpy(input.args, vector->args, sizeof(input.args));
		input.status = UINT64_MAX;
		if (run(fd, &input, &output, XDP_PASS) ||
		    output.dispatch_slot != input.dispatch_slot ||
		    memcmp(output.args, input.args, sizeof(input.args)) ||
		    output.result != vector->expected || output.status) {
			fprintf(stderr, "target source vector failed index=%u errno=%d\n",
				index, errno);
			close(fd);
			return 1;
		}
	}
	memset(&input, 0, sizeof(input));
	input.dispatch_slot = UINT64_MAX;
	input.result = UINT64_C(0x1122334455667788);
	input.status = UINT64_C(0x8877665544332211);
	if (run(fd, &input, &output, XDP_ABORTED) ||
	    memcmp(&input, &output, sizeof(input))) {
		fprintf(stderr, "target source unknown slot was not fail closed\n");
		close(fd);
		return 1;
	}
	close(fd);
	printf("EBPFOS_TARGET_SOURCE_RUNTIME_PASS component=%s bpf_id=%u "
	       "vectors=%u exact=%u source=%s object=%s vmlinux=%s "
	       "verifier=ADMITTED jit=EXECUTED jit_bytes=%u unknown=0 native_fallback=0 "
	       "publication=NOT_PERFORMED whole_target_claim=NOT_MADE\n",
	       EBPFOS_SOURCE_COMPONENT_ID, id, EBPFOS_SOURCE_COMPONENT_VECTORS,
	       EBPFOS_SOURCE_COMPONENT_VECTORS,
	       EBPFOS_SOURCE_COMPONENT_SOURCE_SHA256,
	       EBPFOS_SOURCE_COMPONENT_OBJECT_SHA256,
	       EBPFOS_SOURCE_COMPONENT_VMLINUX_SHA256, jited_size);
	return 0;
}
