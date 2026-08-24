// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include "ebpfos-sha256.h"
#include "source-component.generated.h"
#include "target-runtime.generated.h"

#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <linux/ebpfos_runtime.h>
#include <linux/unistd.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <unistd.h>

#define SOURCE_OBJECT "/opt/target/runtime/source-component.bpf.o"
#define ROOT_DEVICE "/dev/ebpfos-root"

struct source_call_frame {
	uint32_t version;
	uint32_t flags;
	uint64_t method_id;
	uint64_t object_id;
	uint64_t epoch;
	uint32_t input_size;
	uint32_t output_capacity;
	uint8_t input[128];
	int32_t status;
	uint32_t output_size;
	uint8_t output[128];
};

_Static_assert(sizeof(struct source_call_frame) ==
	       EBPFOS_RUNTIME_ROOT_CONTEXT_SIZE, "runtime call frame drift");

static int bpf_syscall(enum bpf_cmd command, union bpf_attr *attr)
{
	return (int)syscall(__NR_bpf, command, attr, sizeof(*attr));
}

static int hash_file(const char *path, char output[72])
{
	static const char digits[] = "0123456789abcdef";
	struct ebpfos_sha256 hash;
	uint8_t buffer[4096], digest[32];
	FILE *file = fopen(path, "rb");
	size_t size;
	unsigned int index;
	int read_error, close_error;

	if (!file)
		return -1;
	ebpfos_sha256_init(&hash);
	while ((size = fread(buffer, 1, sizeof(buffer), file)) != 0)
		ebpfos_sha256_update(&hash, buffer, size);
	read_error = ferror(file);
	close_error = fclose(file);
	if (read_error || close_error)
		return -1;
	ebpfos_sha256_final(&hash, digest);
	memcpy(output, "sha256:", 7);
	for (index = 0; index < sizeof(digest); index++) {
		output[7 + index * 2] = digits[digest[index] >> 4];
		output[8 + index * 2] = digits[digest[index] & 15];
	}
	output[71] = '\0';
	return 0;
}

static int program_info(int fd, struct bpf_prog_info *info)
{
	union bpf_attr attr = {
		.info.bpf_fd = fd,
		.info.info_len = sizeof(*info),
		.info.info = (uint64_t)(uintptr_t)info,
	};

	memset(info, 0, sizeof(*info));
	return bpf_syscall(BPF_OBJ_GET_INFO_BY_FD, &attr) || !info->id ||
	       !info->jited_prog_len ? -1 : 0;
}

int main(void)
{
	struct ebpfos_program_load_opts load = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE,
		.map_fd = -1,
	};
	struct ebpfos_runtime_root_publish publish = {
		.version = EBPFOS_RUNTIME_ROOT_ABI_VERSION,
		.target_epoch = 1,
		.slot_count = 1,
	};
	struct ebpfos_runtime_root_snapshot snapshot;
	struct ebpfos_runtime_root_call call = {
		.version = EBPFOS_RUNTIME_ROOT_ABI_VERSION,
		.slot_id = EBPFOS_TARGET_RUNTIME_SLOT_ID,
		.expected_epoch = 1,
		.context_size = EBPFOS_RUNTIME_ROOT_CONTEXT_SIZE,
	};
	struct bpf_prog_info info;
	struct source_call_frame *frame = (void *)call.context;
	char object_sha[72];
	unsigned int index;
	int prog_fd, root_fd;

	if (hash_file(SOURCE_OBJECT, object_sha) ||
	    strcmp(object_sha, EBPFOS_TARGET_RUNTIME_IMAGE_SHA256)) {
		fprintf(stderr, "target runtime loader image identity mismatch\n");
		return 1;
	}
	prog_fd = ebpfos_load_program(SOURCE_OBJECT,
				      EBPFOS_TARGET_RUNTIME_CALL_SECTION, &load);
	if (prog_fd < 0 || program_info(prog_fd, &info)) {
		fprintf(stderr, "target runtime provider admission failed errno=%d\n", errno);
		return 1;
	}
	root_fd = open(ROOT_DEVICE, O_RDWR | O_CLOEXEC);
	if (root_fd < 0) {
		fprintf(stderr, "target runtime root open failed errno=%d\n", errno);
		close(prog_fd);
		return 1;
	}
	publish.slots[0].slot_id = EBPFOS_TARGET_RUNTIME_SLOT_ID;
	publish.slots[0].prog_fd = prog_fd;
	memcpy(publish.slots[0].program_tag, info.tag,
	       sizeof(publish.slots[0].program_tag));
	memcpy(publish.slots[0].image_digest,
	       ebpfos_target_runtime_image_digest,
	       sizeof(publish.slots[0].image_digest));
	if (ioctl(root_fd, EBPFOS_RUNTIME_ROOT_IOC_PUBLISH, &publish)) {
		fprintf(stderr, "target runtime root publication failed errno=%d\n", errno);
		goto fail;
	}
	memset(&snapshot, 0, sizeof(snapshot));
	if (ioctl(root_fd, EBPFOS_RUNTIME_ROOT_IOC_READ, &snapshot) ||
	    snapshot.version != EBPFOS_RUNTIME_ROOT_ABI_VERSION ||
	    snapshot.epoch != 1 || snapshot.slot_count != 1 ||
	    snapshot.slots[0].slot_id != EBPFOS_TARGET_RUNTIME_SLOT_ID ||
	    snapshot.slots[0].prog_id != info.id ||
	    memcmp(snapshot.slots[0].program_tag, info.tag, sizeof(info.tag)) ||
	    memcmp(snapshot.slots[0].image_digest,
		   ebpfos_target_runtime_image_digest, 32)) {
		fprintf(stderr, "target runtime root snapshot mismatch errno=%d\n", errno);
		goto fail;
	}
	for (index = 0; index < EBPFOS_SOURCE_COMPONENT_VECTORS; index++) {
		const struct ebpfos_source_test_vector *vector =
			&ebpfos_source_test_vectors[index];
		uint64_t result;

		memset(call.context, 0, sizeof(call.context));
		call.observed_epoch = 0;
		call.provider_prog_id = 0;
		call.provider_status = UINT32_MAX;
		frame->version = 1;
		frame->method_id = vector->method_id;
		frame->object_id = EBPFOS_TARGET_RUNTIME_SLOT_ID;
		frame->epoch = 1;
		frame->input_size = vector->input_size;
		frame->output_capacity = sizeof(frame->output);
		memcpy(frame->input, vector->args, vector->input_size);
		if (ioctl(root_fd, EBPFOS_RUNTIME_ROOT_IOC_CALL, &call) ||
		    call.observed_epoch != 1 || call.provider_prog_id != info.id ||
		    call.provider_status || frame->status || frame->output_size != 8) {
			fprintf(stderr, "target runtime dispatch failed vector=%u errno=%d\n",
				index, errno);
			goto fail;
		}
		memcpy(&result, frame->output, sizeof(result));
		if (result != vector->expected) {
			fprintf(stderr, "target runtime result mismatch vector=%u\n", index);
			goto fail;
		}
	}
	printf("EBPFOS_TARGET_RUNTIME_ROOT_PASS component=%s root_publication=PERFORMED "
	       "epoch=1 slots=1 business_calls=%u exact=%u provider_prog_id=%u "
	       "kernel_identity=bpf-tag loader_asserted_image_digest=%s "
	       "verifier=ADMITTED jit=EXECUTED jit_bytes=%u "
	       "native_nucleus_objects=%u native_nucleus_bytes=%u "
	       "native_nucleus_sha256=%s donor_handoff=NOT_PERFORMED roles_closed=0 "
	       "native_fallback=0\n",
	       EBPFOS_TARGET_RUNTIME_COMPONENT_ID, EBPFOS_SOURCE_COMPONENT_VECTORS,
	       EBPFOS_SOURCE_COMPONENT_VECTORS, info.id,
	       EBPFOS_TARGET_RUNTIME_IMAGE_SHA256, info.jited_prog_len,
	       EBPFOS_TARGET_RUNTIME_NUCLEUS_OBJECTS,
	       EBPFOS_TARGET_RUNTIME_NUCLEUS_BYTES,
	       EBPFOS_TARGET_RUNTIME_NUCLEUS_OBJECT_SHA256);
	close(root_fd);
	close(prog_fd);
	return 0;

fail:
	close(root_fd);
	close(prog_fd);
	return 1;
}
