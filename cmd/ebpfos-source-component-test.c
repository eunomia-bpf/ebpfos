// SPDX-License-Identifier: MIT
#include "ebpfos-sha256.h"

#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

#include <bpf/bpf.h>
#include <bpf/libbpf.h>

#include "ebpfos-elf.h"
#include "source-component.generated.h"

#define SOURCE_OBJECT "/opt/source-components/linux-lib-bcd/source-component.bpf.o"
#define XDP_ABORTED 0U
#define XDP_PASS 2U
#define LOG_SIZE (256U * 1024U)
#define RETIRE_ATTEMPTS 5000U

struct source_request {
	uint64_t dispatch_slot;
	uint64_t args[6];
	uint64_t result;
	uint64_t status;
};

_Static_assert(sizeof(struct source_request) == 72,
	       "source component request ABI drift");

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
	uint8_t digest[32];
	uint8_t buffer[4096];
	FILE *file;
	size_t size;

	file = fopen(path, "rb");
	if (!file)
		return -1;
	ebpfos_sha256_init(&hash);
	while ((size = fread(buffer, 1, sizeof(buffer), file)) != 0)
		ebpfos_sha256_update(&hash, buffer, size);
	if (ferror(file) || fclose(file))
		return -1;
	ebpfos_sha256_final(&hash, digest);
	hex(digest, output);
	return 0;
}

static void hash_memory(const void *data, size_t size, char output[72])
{
	struct ebpfos_sha256 hash;
	uint8_t digest[32];

	ebpfos_sha256_init(&hash);
	ebpfos_sha256_update(&hash, data, size);
	ebpfos_sha256_final(&hash, digest);
	hex(digest, output);
}

static int program_id(int fd, uint32_t *id)
{
	struct bpf_prog_info info = {};
	uint32_t size = sizeof(info);

	if (bpf_obj_get_info_by_fd(fd, &info, &size) || !info.id)
		return -1;
	*id = info.id;
	return 0;
}

static int emit_atomic_marker(const char *marker)
{
	const size_t size = strlen(marker);
	int fd;
	int result;

	fd = open("/dev/kmsg", O_WRONLY | O_CLOEXEC);
	if (fd < 0)
		return -1;
	result = write(fd, marker, size) == (ssize_t)size ? 0 : -1;
	if (close(fd))
		result = -1;
	return result;
}

static int wait_retired(uint32_t id)
{
	unsigned int attempt;

	for (attempt = 0; attempt < RETIRE_ATTEMPTS; attempt++) {
		int fd = bpf_prog_get_fd_by_id(id);

		if (fd < 0)
			return errno == ENOENT ? 0 : -1;
		close(fd);
		usleep(1000);
	}
	errno = ETIMEDOUT;
	return -1;
}

static int run_request(int fd, const struct source_request *input,
		       struct source_request *output, uint32_t expected_action)
{
	LIBBPF_OPTS(bpf_test_run_opts, options,
		.data_in = input,
		.data_out = output,
		.data_size_in = sizeof(*input),
		.data_size_out = sizeof(*output),
		.repeat = 1,
	);

	memset(output, 0, sizeof(*output));
	if (bpf_prog_test_run_opts(fd, &options) ||
	    options.retval != expected_action ||
	    options.data_size_out != sizeof(*output)) {
		fprintf(stderr, "source component test_run failed errno=%d action=%u size=%u\n",
			errno, options.retval, options.data_size_out);
		return -1;
	}
	return 0;
}

int main(void)
{
	static char verifier_log[LOG_SIZE];
	LIBBPF_OPTS(bpf_object_open_opts, open_options,
		.kernel_log_buf = verifier_log,
		.kernel_log_size = sizeof(verifier_log),
		.kernel_log_level = 1,
	);
	struct bpf_object *object = NULL;
	struct bpf_program *program, *provider_program;
	struct ebpfos_program_load_opts provider_load = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
		.map_fd = -1,
	};
	struct source_request input = {}, output;
	char object_sha[72], log_sha[72];
	uint32_t id = 0, provider_id = 0;
	unsigned int index;
	int fd = -1, provider_fd = -1;
	int result = 1;

	if (hash_file(SOURCE_OBJECT, object_sha) ||
	    strcmp(object_sha, EBPFOS_SOURCE_COMPONENT_OBJECT_SHA256)) {
		fprintf(stderr, "source component object identity mismatch\n");
		goto out;
	}
	object = bpf_object__open_file(SOURCE_OBJECT, &open_options);
	if (libbpf_get_error(object)) {
		object = NULL;
		fprintf(stderr, "source component open failed errno=%d\n", errno);
		goto out;
	}
	program = bpf_object__find_program_by_name(object, "ebpfos_source_dispatch");
	provider_program = bpf_object__find_program_by_name(
		object, EBPFOS_SOURCE_COMPONENT_CALL_SYMBOL);
	if (!program || !provider_program ||
	    bpf_program__set_autoload(provider_program, false) ||
	    bpf_program__set_type(program, BPF_PROG_TYPE_XDP) ||
	    bpf_object__load(object)) {
		fprintf(stderr, "source component verifier rejected errno=%d log=%s\n",
			errno, verifier_log);
		goto out;
	}
	fd = bpf_program__fd(program);
	if (fd < 0 || program_id(fd, &id))
		goto out;
	hash_memory(verifier_log, strnlen(verifier_log, sizeof(verifier_log)), log_sha);
	printf("EBPFOS_SOURCE_COMPONENT_VERIFIER_RECORD component=%s bpf_id=%u "
	       "verifier=ADMITTED verifier_log_sha256=%s\n",
	       EBPFOS_SOURCE_COMPONENT_ID, id, log_sha);
	if (emit_atomic_marker("<6>EBPFOS_SOURCE_COMPONENT_VERIFIER_PASS "
			       "verifier=ADMITTED\n")) {
		fprintf(stderr, "source component verifier marker emit failed errno=%d\n",
			errno);
		goto out;
	}
	provider_fd = ebpfos_load_program(SOURCE_OBJECT,
		EBPFOS_SOURCE_COMPONENT_CALL_SECTION, &provider_load);
	if (provider_fd < 0 || program_id(provider_fd, &provider_id))
		goto out;
	{
		LIBBPF_OPTS(bpf_test_run_opts, options);

		errno = 0;
		if (!bpf_prog_test_run_opts(provider_fd, &options) || errno != EPERM) {
			fprintf(stderr, "unpublished source provider test_run was not denied errno=%d\n",
				errno);
			goto out;
		}
	}
	printf("EBPFOS_SOURCE_COMPONENT_PROVIDER_PASS verifier=ADMITTED bpf_id=%u "
	       "section=%s interface=%s direct_test_run=EPERM publication=NOT_PUBLISHED "
	       "xdp=VERIFIER_ADAPTER native_fallback=0\n",
	       provider_id, EBPFOS_SOURCE_COMPONENT_CALL_SECTION,
	       EBPFOS_SOURCE_COMPONENT_CALL_INTERFACE_SHA256);

	for (index = 0; index < EBPFOS_SOURCE_COMPONENT_VECTORS; index++) {
		const struct ebpfos_source_test_vector *vector =
			&ebpfos_source_test_vectors[index];

		memset(&input, 0, sizeof(input));
		input.dispatch_slot = vector->dispatch_slot;
		memcpy(input.args, vector->args, sizeof(input.args));
		input.result = UINT64_C(0x5a5a5a5a5a5a5a5a);
		input.status = UINT64_MAX;
		if (run_request(fd, &input, &output, XDP_PASS) ||
		    output.dispatch_slot != input.dispatch_slot ||
		    memcmp(output.args, input.args, sizeof(input.args)) ||
		    output.result != vector->expected || output.status != 0) {
			fprintf(stderr, "source component vector mismatch index=%u\n", index);
			goto out;
		}
	}
	memset(&input, 0, sizeof(input));
	input.dispatch_slot = UINT64_MAX;
	input.result = UINT64_C(0x1122334455667788);
	input.status = UINT64_C(0x8877665544332211);
	if (run_request(fd, &input, &output, XDP_ABORTED) ||
	    memcmp(&input, &output, sizeof(input))) {
		fprintf(stderr, "source component unknown-slot fail-closed mismatch\n");
		goto out;
	}
	printf("EBPFOS_SOURCE_COMPONENT_RUNTIME_PASS vectors=%u exact=%u "
	       "unknown_slot=XDP_ABORTED source=%s ir=%s object=%s contract=%s "
	       "vmlinux=%s inventory=%s "
	       "imports=%u xdp=VERIFIER_ADAPTER hot_replacement_claim=NOT_MADE "
	       "roles_closed=0 whole_kernel_claim=NOT_MADE native_fallback=0\n",
	       EBPFOS_SOURCE_COMPONENT_VECTORS, EBPFOS_SOURCE_COMPONENT_VECTORS,
	       EBPFOS_SOURCE_COMPONENT_SOURCE_SHA256,
	       EBPFOS_SOURCE_COMPONENT_IR_SHA256,
	       EBPFOS_SOURCE_COMPONENT_OBJECT_SHA256,
	       EBPFOS_SOURCE_COMPONENT_CONTRACT_SHA256,
	       EBPFOS_SOURCE_COMPONENT_VMLINUX_SHA256,
	       EBPFOS_SOURCE_COMPONENT_INVENTORY_SHA256,
	       EBPFOS_SOURCE_COMPONENT_IMPORTS);
	result = 0;

out:
	if (provider_fd >= 0)
		close(provider_fd);
	bpf_object__close(object);
	if (!result && (wait_retired(id) || wait_retired(provider_id))) {
		fprintf(stderr, "source component BPF ids did not retire: xdp=%u provider=%u errno=%d\n",
			id, provider_id, errno);
		result = 1;
	} else if (!result) {
		printf("EBPFOS_SOURCE_COMPONENT_RETIRE_PASS xdp_bpf_id=%u provider_bpf_id=%u "
		       "state=ENOENT\n", id, provider_id);
	}
	return result;
}
