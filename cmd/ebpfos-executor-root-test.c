// SPDX-License-Identifier: MIT
#define _GNU_SOURCE
#include <endian.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <linux/ebpfos.h>
#include <linux/unistd.h>
#include <pthread.h>
#include <sched.h>
#include <stdarg.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <unistd.h>

#include <bpf/bpf.h>

#include "ebpfos-elf.h"
#include "ebpfos-marker.h"
#include "ebpfos-package.h"
#include "ebpfos-sha256.h"
#include "executor-root.generated.h"
#ifdef EBPFOS_EXECUTOR_ROOT_HAS_SOURCE_COMPONENT
#include "source-component.generated.h"
#endif
#ifdef EBPFOS_EXECUTOR_ROOT_HAS_SOURCE_GRAPH
#include "source-graph.generated.h"
#endif
#ifdef EBPFOS_EXECUTOR_ROOT_HAS_SOURCE_STATE
#include "source-state.generated.h"
#endif

#define CONTROL_PATH "/dev/ebpfos"
#define PACKAGE_PATH "/opt/admission"
#define ROOT_PATH "/opt/executor-root"
#define RETIRE_ATTEMPTS 5000U
#define READER_THREADS 4U
#define PORTAL_READER_THREADS 3U
#define READER_MIN 128U
#define PORTAL_PROVIDER_STATUS_FAULT_EIO ((2U << 28) | 5U)
#define EBPFOS_HARDWARE_ROOT_KOP_VERSION 1U

struct ebpfos_hardware_root_kop_prepare {
	uint32_t version;
	uint32_t operation_id;
	uint32_t flags;
	uint32_t reserved0;
	uint64_t transaction_id;
	uint64_t staged_shadow;
	uint8_t semantic_sha256[32];
	uint8_t proof_template_sha256[32];
	uint8_t native_sha256[32];
	uint8_t equivalence_sha256[32];
	uint64_t attempts;
	uint64_t commits;
	uint64_t rejects;
};

struct ebpfos_hardware_root_kop_execute {
	uint32_t version;
	uint32_t operation_id;
	int32_t proof_prog_fd;
	uint32_t flags;
	uint64_t transaction_id;
	uint64_t expected_shadow;
	uint8_t expected_semantic_sha256[32];
	uint8_t expected_proof_template_sha256[32];
	uint8_t expected_native_sha256[32];
	uint8_t expected_equivalence_sha256[32];
};

#define EBPFOS_IOC_HARDWARE_ROOT_KOP_PREPARE \
	_IOWR(EBPFOS_IOC_MAGIC, 0x40, struct ebpfos_hardware_root_kop_prepare)
#define EBPFOS_IOC_HARDWARE_ROOT_KOP_EXECUTE \
	_IOW(EBPFOS_IOC_MAGIC, 0x41, struct ebpfos_hardware_root_kop_execute)

struct meta_image {
	int admission_fd;
	int prog_fd;
	int map_fd;
	uint32_t prog_id;
	uint32_t map_id;
	unsigned char content_digest[32];
};

struct reader_state {
	const struct meta_image *meta;
	const struct ebpfos_executor_root_snapshot *source;
	const struct ebpfos_executor_root_snapshot *target;
	atomic_uint pre;
	atomic_uint post;
	atomic_uint mixed;
	atomic_uint errors;
	atomic_uint stop;
};

struct portal_reader_state {
	const struct meta_image *caller;
	uint32_t old_prog_id;
	uint32_t new_prog_id;
	atomic_uint pre;
	atomic_uint post;
	atomic_uint old_after_publish;
	atomic_uint mixed;
	atomic_uint errors;
	atomic_uint started;
	atomic_uint affinity_ready;
	atomic_int affinity_error;
	atomic_uint published;
	atomic_uint stop;
};

struct portal_reader_arg {
	struct portal_reader_state *state;
	unsigned int cpu;
};

#ifdef EBPFOS_EXECUTOR_ROOT_HAS_SOURCE_GRAPH
struct source_graph_reader_state {
	const struct meta_image *caller;
	const struct ebpfos_source_graph_vector *vector;
	uint32_t old_prog_id;
	uint32_t new_prog_id;
	atomic_uint pre;
	atomic_uint post;
	atomic_uint mixed;
	atomic_uint errors;
	atomic_uint affinity_ready;
	atomic_int affinity_error;
	atomic_uint stop;
};

struct source_graph_reader_arg {
	struct source_graph_reader_state *state;
	unsigned int cpu;
};
#endif

struct ebpfos_mmu_root_state {
	uint32_t version;
	uint32_t flags;
	uint64_t root_state_id;
	uint64_t generation;
	uint64_t mapping_count;
	uint64_t page_shift;
	uint8_t mapping_set_sha256[32];
	uint8_t alpha_sha256[32];
};

struct mmu_workload_state {
	uint8_t *arena;
	size_t arena_size;
	atomic_ullong operations;
	atomic_uint pre;
	atomic_uint post;
	atomic_uint errors;
	atomic_uint published;
	atomic_uint stop;
};

_Static_assert(sizeof(struct ebpfos_mmu_root_state) ==
	       EBPFOS_MMU_ROOT_STATE_VALUE_SIZE, "MMU root-state ABI drift");

_Static_assert(sizeof(struct ebpfos_executor_root_manifest) == 6200,
	       "executor-root manifest ABI drift");
_Static_assert(sizeof(struct ebpfos_executor_root_request) ==
	       EBPFOS_EXECUTOR_ROOT_REQUEST_SIZE, "root request ABI drift");
_Static_assert(sizeof(struct ebpfos_executor_root_snapshot) ==
	       EBPFOS_EXECUTOR_ROOT_SNAPSHOT_SIZE, "root snapshot ABI drift");
_Static_assert(sizeof(struct ebpfos_executor_root_call) ==
	       EBPFOS_EXECUTOR_ROOT_CONTEXT_SIZE, "root call ABI drift");
_Static_assert(sizeof(struct ebpfos_executor_import_manifest) ==
	       EBPFOS_EXECUTOR_IMPORT_MANIFEST_SIZE, "import manifest ABI drift");
_Static_assert(sizeof(struct ebpfos_executor_portal_call) ==
	       56 + EBPFOS_FILE_BPF_CTX_SIZE, "portal call ABI drift");
_Static_assert(sizeof(struct ebpfos_executor_import_test_ctx) ==
	       8 + sizeof(struct ebpfos_executor_portal_call),
	       "import test context ABI drift");
_Static_assert(sizeof(struct ebpfos_ioc_admission_runtime_info) == 96,
	       "admission runtime info ABI drift");
_Static_assert(EBPFOS_HARDWARE_ROOT_ROLE_COUNT <=
	       EBPFOS_EXECUTOR_ROOT_ROLE_CAPACITY,
	       "hardware role set exceeds generated root request");

static int bpf_syscall(enum bpf_cmd command, union bpf_attr *attr)
{
	return (int)syscall(__NR_bpf, command, attr, sizeof(*attr));
}

static int hardware_root_expected_value(
	int control, const struct ebpfos_hardware_root_runtime_role *role,
	uint64_t *expected)
{
	struct ebpfos_hardware_root_kop_prepare prepare = {
		.version = EBPFOS_HARDWARE_ROOT_KOP_VERSION,
		.operation_id = role->operation_id,
	};
	struct ebpfos_hardware_root_kop_execute burn = {
		.version = EBPFOS_HARDWARE_ROOT_KOP_VERSION,
		.operation_id = role->operation_id,
		.proof_prog_fd = -1,
	};

	if (ioctl(control, EBPFOS_IOC_HARDWARE_ROOT_KOP_PREPARE, &prepare))
		return -1;
	burn.transaction_id = prepare.transaction_id;
	burn.expected_shadow = prepare.staged_shadow;
	memcpy(burn.expected_semantic_sha256, prepare.semantic_sha256, 32);
	memcpy(burn.expected_proof_template_sha256,
	       prepare.proof_template_sha256, 32);
	memcpy(burn.expected_native_sha256, prepare.native_sha256, 32);
	memcpy(burn.expected_equivalence_sha256,
	       prepare.equivalence_sha256, 32);
	errno = 0;
	if (!ioctl(control, EBPFOS_IOC_HARDWARE_ROOT_KOP_EXECUTE, &burn) ||
	    errno != EBADF)
		return -1;
	*expected = prepare.staged_shadow;
	return 0;
}

static void *read_file(const char *path, size_t expected, size_t maximum,
		       size_t *size_out)
{
	unsigned char *data = NULL;
	size_t size = 0;
	ssize_t count;
	int fd = open(path, O_RDONLY | O_CLOEXEC);

	if (fd < 0)
		return NULL;
	data = malloc(maximum);
	if (!data)
		goto error;
	while (size < maximum && (count = read(fd, data + size, maximum - size)) > 0)
		size += (size_t)count;
	if (count < 0 || (expected && size != expected) || (!expected && !size))
		goto error;
	if (read(fd, &count, 1) != 0) {
		errno = EFBIG;
		goto error;
	}
	close(fd);
	*size_out = size;
	return data;
error:
	{
		int saved = errno ? errno : EIO;
		free(data);
		close(fd);
		errno = saved;
	}
	return NULL;
}

static int fd_id(int fd, int program, uint32_t *id)
{
	struct bpf_prog_info prog = {};
	struct bpf_map_info map = {};
	uint32_t size = program ? sizeof(prog) : sizeof(map);
	void *info = program ? (void *)&prog : (void *)&map;

	if (bpf_obj_get_info_by_fd(fd, info, &size))
		return -1;
	*id = program ? prog.id : map.id;
	return *id ? 0 : -1;
}

static int hardware_root_jit_audit(
	int fd, const struct ebpfos_hardware_root_runtime_role *role,
				   uint32_t *jited_size)
{
	unsigned char write_control[] = {
		0x41, 0x0f, 0x22,
		(unsigned char)(0xc0 | (role->control_register << 3) | 3),
	};
	unsigned char read_control[] = {
		0x0f, 0x20,
		(unsigned char)(0xc0 | (role->control_register << 3)),
	};
	struct bpf_prog_info info = {};
	unsigned char *image = NULL;
	uint32_t size = sizeof(info);
	uint32_t writes = 0, reads = 0;
	int error = -1;
	int result;

	result = bpf_obj_get_info_by_fd(fd, &info, &size);
	if (result || !info.jited_prog_len ||
	    info.jited_prog_len > 1024 * 1024) {
		fprintf(stderr,
			"hardware-root JIT audit: stage=size ioctl=%d errno=%d size=%u jited=%u\n",
			result, errno, size, info.jited_prog_len);
		errno = EPROTO;
		return -1;
	}
	image = calloc(1, info.jited_prog_len);
	if (!image)
		return -1;
	*jited_size = info.jited_prog_len;
	info = (struct bpf_prog_info) {
		.jited_prog_len = *jited_size,
		.jited_prog_insns = (uint64_t)(uintptr_t)image,
	};
	size = sizeof(info);
	result = bpf_obj_get_info_by_fd(fd, &info, &size);
	if (result) {
		fprintf(stderr,
			"hardware-root JIT audit: stage=image ioctl=%d errno=%d size=%u jited=%u buffer=%p\n",
			result, errno, size, info.jited_prog_len, image);
		goto out;
	}
	for (uint32_t offset = 0; offset + sizeof(read_control) <= *jited_size;
	     offset++)
		if (!memcmp(image + offset, read_control, sizeof(read_control)))
			reads++;
	for (uint32_t offset = 0; offset + sizeof(write_control) <= *jited_size;
	     offset++)
		if (!memcmp(image + offset, write_control, sizeof(write_control)))
			writes++;
	if (reads != role->expected_machine_reads ||
	    writes != role->expected_machine_writes) {
		errno = EPROTO;
		goto out;
	}
	error = 0;
out:
	free(image);
	return error;
}

static int wait_retired(uint32_t id, int program)
{
	unsigned int attempt;

	for (attempt = 0; attempt < RETIRE_ATTEMPTS; attempt++) {
		int fd = program ? bpf_prog_get_fd_by_id(id) : bpf_map_get_fd_by_id(id);

		if (fd < 0)
			return errno == ENOENT ? 0 : -1;
		close(fd);
		usleep(1000);
	}
	errno = ETIMEDOUT;
	return -1;
}

static int id_alive(uint32_t id, int program)
{
	int fd = program ? bpf_prog_get_fd_by_id(id) : bpf_map_get_fd_by_id(id);

	if (fd < 0)
		return 0;
	close(fd);
	return 1;
}

static int digest_matches(const unsigned char digest[32], const char *text)
{
	static const char digits[] = "0123456789abcdef";
	unsigned int index;

	if (!text || strncmp(text, "sha256:", 7) || strlen(text) != 71)
		return 0;
	for (index = 0; index < 32; index++)
		if (text[7 + index * 2] != digits[digest[index] >> 4] ||
		    text[8 + index * 2] != digits[digest[index] & 15])
			return 0;
	return 1;
}

static int emit_atomic_marker(const char *format, ...)
	__attribute__((format(printf, 1, 2)));

static int emit_atomic_marker(const char *format, ...)
{
	char record[1024];
	va_list arguments;
	int fd, length, error = -1;

	va_start(arguments, format);
	length = vsnprintf(record, sizeof(record), format, arguments);
	va_end(arguments);
	if (length < 0 || (size_t)length >= sizeof(record)) {
		errno = EOVERFLOW;
		return -1;
	}
	fd = open("/dev/kmsg", O_WRONLY | O_CLOEXEC);
	if (fd < 0)
		return -1;
	if (!ebpfos_write_atomic_record(fd, record, (size_t)length))
		error = 0;
	{
		int saved = errno;

		if (close(fd) && !error)
			return -1;
		errno = saved;
	}
	return error;
}

static int emit_rotation_marker(uint32_t provider_prog_id)
{
	return emit_atomic_marker(
		"EBPFOS_EXECUTOR_PORTAL_POLICY_ROTATION_PASS generation=2->3 stale_previous=ESTALE old_caller=EPERM_PRE_RUN old_caller_engagement=0 new_caller_old_provider=ESTALE epoch=3->4 provider_prog_id=%u typed_payload_sha256=%s alpha_read=EXACT old_ids=RETIRED\n",
		provider_prog_id, EBPFOS_EXECUTOR_PORTAL_READ_DATA_SHA256);
}

static int rotation_failure(const char *stage)
{
	int error = errno ? errno : EIO;

	fprintf(stderr,
		"EBPFOS_EXECUTOR_PORTAL_ROTATION_DIAG_FAIL stage=%s errno=%d (%s)\n",
		stage, error, strerror(error));
	return 1;
}

static int activate_rotation_policy(int control, const char *id, int expected)
{
	static const char domain[] = "eBPFOS-policy-v1";
	struct ebpfos_ioc_policy_activate request = {};
	struct ebpfos_ioc_policy_status status = {};
	struct ebpfos_sha256 hash;
	unsigned char digest[32];
	char path[256];
	void *record = NULL, *signature = NULL;
	size_t record_size = 0, signature_size = 0;
	int error = -1;

	if (snprintf(path, sizeof(path), ROOT_PATH "/policies/%s.record.bin",
		     id) >= (int)sizeof(path))
		return -1;
	record = read_file(path, sizeof(request.record), sizeof(request.record),
			   &record_size);
	if (!record || snprintf(path, sizeof(path),
			       ROOT_PATH "/signatures/policy-%s.p7s", id) >=
			       (int)sizeof(path))
		goto out;
	signature = read_file(path, 0, EBPFOS_ADMISSION_MAX_SIGNATURE,
			      &signature_size);
	if (!signature)
		goto out;
	memcpy(&request.record, record, sizeof(request.record));
	request.signature = (uintptr_t)signature;
	request.signature_size = (uint32_t)signature_size;
	errno = 0;
	if (ioctl(control, EBPFOS_IOC_POLICY_ACTIVATE, &request)) {
		if (expected && errno == expected)
			error = 0;
		goto out;
	}
	if (expected) {
		errno = EPROTO;
		goto out;
	}
	ebpfos_sha256_init(&hash);
	ebpfos_sha256_update(&hash, domain, sizeof(domain));
	ebpfos_sha256_update(&hash, record, record_size);
	ebpfos_sha256_final(&hash, digest);
	if (ioctl(control, EBPFOS_IOC_POLICY_STATUS, &status) ||
	    status.state != EBPFOS_POLICY_ACTIVE ||
	    status.generation != EBPFOS_EXECUTOR_ROTATION_POLICY_GENERATION ||
	    memcmp(status.policy_record_digest, digest, sizeof(digest)) ||
	    !digest_matches(digest, EBPFOS_EXECUTOR_ROTATION_POLICY_DIGEST)) {
		errno = EPROTO;
		goto out;
	}
	error = 0;
out:
	free(signature);
	free(record);
	return error;
}

static int provider_map_digest(int map_fd, unsigned char digest[32])
{
	struct ebpfos_sha256 hash;
	unsigned char *value;
	uint32_t key;
	int error = -1;

	value = malloc(EBPFOS_EXECUTOR_PORTAL_PROVIDER_VALUE_SIZE);
	if (!value)
		return -1;
	ebpfos_sha256_init(&hash);
	for (key = 0; key < EBPFOS_EXECUTOR_PORTAL_PROVIDER_MAX_ENTRIES; key++) {
		if (ebpfos_map_lookup(map_fd, &key, value))
			goto out;
		ebpfos_sha256_update(&hash, value,
				     EBPFOS_EXECUTOR_PORTAL_PROVIDER_VALUE_SIZE);
	}
	ebpfos_sha256_final(&hash, digest);
	error = 0;
out:
	free(value);
	return error;
}

static int run_meta(const struct meta_image *meta,
		    const struct ebpfos_executor_root_call *input,
		    struct ebpfos_executor_root_call *output, int expected)
{
	union bpf_attr attr = {};

	*output = *input;
	attr.test.prog_fd = (uint32_t)meta->prog_fd;
	attr.test.ctx_in = (uint64_t)(uintptr_t)output;
	attr.test.ctx_size_in = sizeof(*output);
	if (bpf_syscall(BPF_PROG_TEST_RUN, &attr))
		return -1;
	if ((int32_t)attr.test.retval != expected) {
		fprintf(stderr,
			"EBPFOS_EXECUTOR_ROOT_CALL_MISMATCH expected=%d actual=%d\n",
			expected, (int32_t)attr.test.retval);
		errno = EPROTO;
		return -1;
	}
	return 0;
}

static int unsealed_rejected(const struct meta_image *meta)
{
	struct ebpfos_executor_root_call call = {
		.action = EBPFOS_EXECUTOR_ROOT_ACTION_READ,
	};
	union bpf_attr attr = {};

	attr.test.prog_fd = (uint32_t)meta->prog_fd;
	attr.test.ctx_in = (uint64_t)(uintptr_t)&call;
	attr.test.ctx_size_in = sizeof(call);
	errno = 0;
	return bpf_syscall(BPF_PROG_TEST_RUN, &attr) < 0 && errno == EPERM ? 0 : -1;
}

static int run_import(const struct meta_image *meta,
		      const struct ebpfos_executor_import_test_ctx *input,
		      struct ebpfos_executor_import_test_ctx *output, int expected)
{
	union bpf_attr attr = {};

	*output = *input;
	attr.test.prog_fd = (uint32_t)meta->prog_fd;
	attr.test.ctx_in = (uint64_t)(uintptr_t)output;
	attr.test.ctx_size_in = sizeof(*output);
	if (bpf_syscall(BPF_PROG_TEST_RUN, &attr))
		return -1;
	if ((int32_t)attr.test.retval != expected) {
		errno = EPROTO;
		return -1;
	}
	return 0;
}

static int run_import_denied_before_run(
	const struct meta_image *meta,
	const struct ebpfos_executor_import_test_ctx *input, int expected_errno)
{
	struct ebpfos_executor_import_test_ctx output = *input;
	union bpf_attr attr = {};

	attr.test.prog_fd = (uint32_t)meta->prog_fd;
	attr.test.ctx_in = (uint64_t)(uintptr_t)&output;
	attr.test.ctx_size_in = sizeof(output);
	errno = 0;
	return bpf_syscall(BPF_PROG_TEST_RUN, &attr) < 0 &&
	       errno == expected_errno ? 0 : -1;
}

static void import_call(struct ebpfos_executor_import_test_ctx *call,
			uint32_t action, uint64_t role_type, uint64_t epoch)
{
	memset(call, 0, sizeof(*call));
	call->action = action;
	call->portal.version = EBPFOS_EXECUTOR_IMPORT_MANIFEST_VERSION;
	call->portal.flags = EBPFOS_EXECUTOR_CALL_F_EXPECT_EPOCH;
	call->portal.object_id = EBPFOS_EXECUTOR_ROOT_OBJECT_ID;
	call->portal.role_type = role_type;
	call->portal.expected_epoch = epoch;
	call->portal.context_size = sizeof(call->portal.context);
	call->portal.method_id = EBPFOS_EXECUTOR_PORTAL_METHOD_READ;
	call->portal.context.op = EBPFOS_FILE_OP_READ;
	call->portal.context.count = EBPFOS_FILE_BPF_DATA_SIZE;
}

static void import_read(struct ebpfos_executor_import_test_ctx *call,
			uint64_t epoch)
{
	import_call(call, EBPFOS_EXECUTOR_IMPORT_ACTION_CALL,
		    EBPFOS_EXECUTOR_ROOT_ROLE_0, epoch);
	call->portal.context.op = EBPFOS_FILE_OP_READ;
	call->portal.context.count = EBPFOS_FILE_BPF_DATA_SIZE;
	if (!epoch) {
		call->portal.flags = 0;
		call->portal.expected_epoch = 0;
	}
}

static int exact_portal_read(
	const struct ebpfos_executor_import_test_ctx *output)
{
	unsigned int index;

	if (output->portal.provider_status ||
	    output->portal.context.result != EBPFOS_FILE_BPF_DATA_SIZE ||
	    output->portal.context.result_offset != EBPFOS_FILE_BPF_DATA_SIZE ||
	    output->portal.context.result_visible_size !=
		EBPFOS_FILE_BPF_DATA_SIZE ||
	    output->portal.context.data_size != EBPFOS_FILE_BPF_DATA_SIZE)
		return -1;
	for (index = 0; index < EBPFOS_FILE_BPF_DATA_SIZE; index++)
		if (output->portal.context.data[index] != (unsigned char)index)
			return -1;
	return 0;
}

static int pin_current_cpu(unsigned int cpu)
{
	cpu_set_t affinity;
	int error;

	CPU_ZERO(&affinity);
	CPU_SET(cpu, &affinity);
	error = pthread_setaffinity_np(pthread_self(), sizeof(affinity), &affinity);
	if (error || sched_getcpu() != (int)cpu) {
		errno = error ? error : EPROTO;
		return -1;
	}
	return 0;
}

static void *portal_reader_worker(void *opaque)
{
	struct portal_reader_arg *arg = opaque;
	struct portal_reader_state *state = arg->state;

	if (pin_current_cpu(arg->cpu)) {
		atomic_store(&state->affinity_error, errno);
		return NULL;
	}
	atomic_fetch_add(&state->affinity_ready, 1);

	while (!atomic_load_explicit(&state->stop, memory_order_relaxed)) {
		struct ebpfos_executor_import_test_ctx input, output;
		unsigned int published;

		import_read(&input, 0);
		atomic_fetch_add(&state->started, 1);
		if (run_import(state->caller, &input, &output, 0) ||
		    exact_portal_read(&output)) {
			atomic_fetch_add(&state->errors, 1);
			continue;
		}
		published = atomic_load_explicit(&state->published,
						memory_order_acquire);
		if (output.portal.observed_epoch == 2 &&
		    output.portal.provider_prog_id == state->old_prog_id) {
			atomic_fetch_add(&state->pre, 1);
			if (published)
				atomic_fetch_add(&state->old_after_publish, 1);
		} else if (output.portal.observed_epoch == 3 &&
			   output.portal.provider_prog_id == state->new_prog_id) {
			atomic_fetch_add(&state->post, 1);
		} else {
			atomic_fetch_add(&state->mixed, 1);
		}
	}
	return NULL;
}

static int portal_pin_publisher(void)
{
	long online = sysconf(_SC_NPROCESSORS_ONLN);

	if (online != 4) {
		errno = EPROTO;
		return -1;
	}
	return pin_current_cpu(0);
}

static int wait_portal_affinity(struct portal_reader_state *state)
{
	unsigned int attempt;

	for (attempt = 0; attempt < RETIRE_ATTEMPTS; attempt++) {
		int error = atomic_load(&state->affinity_error);

		if (error) {
			errno = error;
			return -1;
		}
		if (atomic_load(&state->affinity_ready) == PORTAL_READER_THREADS)
			return 0;
		usleep(1000);
	}
	errno = ETIMEDOUT;
	return -1;
}

static int meta_load(const char *phase, int mutate_map, struct meta_image *meta,
		     struct ebpfos_component_desc_v1 *descriptor,
		     void **signature, size_t *signature_size)
{
	static const struct ebpfos_kfunc_relocation publisher_kfuncs[] = {
		{ "bpf_ebpfos_executor_root_publish",
		  EBPFOS_EXECUTOR_ROOT_PUBLISH_KFUNC_BTF_ID,
		  EBPFOS_BPF_RELOC_KFUNC },
		{ "bpf_ebpfos_executor_root_read",
		  EBPFOS_EXECUTOR_ROOT_READ_KFUNC_BTF_ID,
		  EBPFOS_BPF_RELOC_KFUNC },
	};
	static const struct ebpfos_kfunc_relocation caller_kfuncs[] = {
		{ "bpf_ebpfos_executor_root_publish",
		  EBPFOS_EXECUTOR_ROOT_PUBLISH_KFUNC_BTF_ID,
		  EBPFOS_BPF_RELOC_KFUNC },
		{ "bpf_ebpfos_executor_root_read",
		  EBPFOS_EXECUTOR_ROOT_READ_KFUNC_BTF_ID,
		  EBPFOS_BPF_RELOC_KFUNC },
		{ "bpf_ebpfos_executor_root_call",
		  EBPFOS_EXECUTOR_ROOT_CALL_KFUNC_BTF_ID,
		  EBPFOS_BPF_RELOC_KFUNC },
	};
	static const struct ebpfos_kfunc_relocation component_caller_kfuncs[] = {
		{ "bpf_ebpfos_executor_root_call",
		  EBPFOS_EXECUTOR_ROOT_CALL_KFUNC_BTF_ID,
		  EBPFOS_BPF_RELOC_KFUNC },
	};
	int source_graph_caller = !strcmp(phase, "source-graph-caller");
	int source_state_caller = !strcmp(phase, "source-state-caller");
	int component_caller = !strcmp(phase, "component-caller") ||
		!strcmp(phase, "hardware-root-caller") ||
		!strcmp(phase, "source-component-caller") ||
		source_graph_caller || source_state_caller;
	int caller = !strncmp(phase, "caller", 6) || component_caller;
	const char *map_symbol = caller ? "ebpfos_executor_import_manifest" :
				       "ebpfos_executor_root_manifest";
	const char *section = component_caller ?
		"syscall/ebpfos_component_import_call" :
		(caller ? "syscall/ebpfos_executor_import_call" :
			  "syscall/ebpfos_executor_root_publish");
	const char *object = ROOT_PATH "/executor-root.bpf.o";
	uint32_t value_size = caller ? sizeof(struct ebpfos_executor_import_manifest) :
				       sizeof(struct ebpfos_executor_root_manifest);
	const struct ebpfos_kfunc_relocation *kfuncs = component_caller ?
		component_caller_kfuncs : (caller ? caller_kfuncs :
		publisher_kfuncs);
	size_t kfunc_count = component_caller ?
		sizeof(component_caller_kfuncs) /
		sizeof(component_caller_kfuncs[0]) :
		(caller ? sizeof(caller_kfuncs) / sizeof(caller_kfuncs[0]) :
		 sizeof(publisher_kfuncs) / sizeof(publisher_kfuncs[0]));
	struct ebpfos_program_load_opts load = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_META,
		.map_symbol = map_symbol,
		.kfuncs = kfuncs,
		.kfunc_count = kfunc_count,
	};
	char path[256];
	void *image = NULL;
	size_t size;
	uint32_t key = 0;

#ifdef EBPFOS_EXECUTOR_ROOT_HAS_SOURCE_GRAPH
	if (source_graph_caller) {
		section = EBPFOS_SOURCE_GRAPH_CALLER_SECTION;
		object = ROOT_PATH "/" EBPFOS_EXECUTOR_SOURCE_GRAPH_CALLER_OBJECT;
	}
#else
	(void)source_graph_caller;
#endif
#ifdef EBPFOS_EXECUTOR_ROOT_HAS_SOURCE_STATE
	if (source_state_caller) {
		section = EBPFOS_EXECUTOR_SOURCE_STATE_CALLER_SECTION;
		object = ROOT_PATH "/" EBPFOS_EXECUTOR_SOURCE_STATE_CALLER_OBJECT;
	}
#else
	(void)source_state_caller;
#endif

	memset(meta, 0, sizeof(*meta));
	meta->admission_fd = meta->prog_fd = meta->map_fd = -1;
	if (snprintf(path, sizeof(path), ROOT_PATH "/descriptors/%s.descriptor.bin",
		     phase) >= (int)sizeof(path))
		return -1;
	image = read_file(path, sizeof(*descriptor), sizeof(*descriptor), &size);
	if (!image)
		return -1;
	memcpy(descriptor, image, sizeof(*descriptor));
	free(image);
	if (snprintf(path, sizeof(path), ROOT_PATH "/signatures/%s.p7s", phase) >=
		    (int)sizeof(path))
		return -1;
	*signature = read_file(path, 0, EBPFOS_ADMISSION_MAX_SIGNATURE,
			       signature_size);
	if (!*signature)
		return -1;
	if (snprintf(path, sizeof(path), ROOT_PATH "/maps/%s.manifest.bin", phase) >=
		    (int)sizeof(path))
		return -1;
	image = read_file(path, value_size, value_size, &size);
	if (!image)
		return -1;
	if (mutate_map)
		((unsigned char *)image)[value_size - 1] ^= 1;
	meta->map_fd = ebpfos_create_array_map(sizeof(key),
					       value_size, 1, 0);
	if (meta->map_fd < 0 || ebpfos_map_update(meta->map_fd, &key, image, BPF_ANY) ||
	    ebpfos_map_freeze(meta->map_fd)) {
		free(image);
		return -1;
	}
	free(image);
	load.map_fd = meta->map_fd;
	meta->prog_fd = ebpfos_load_program(object, section, &load);
	return meta->prog_fd < 0 || fd_id(meta->prog_fd, 1, &meta->prog_id) ||
	       fd_id(meta->map_fd, 0, &meta->map_id) ? -1 : 0;
}

static int meta_seal(int control, struct meta_image *meta,
		     const struct ebpfos_component_desc_v1 *descriptor,
		     const void *signature, size_t signature_size)
{
	struct ebpfos_ioc_admission_seal request = {
		.prog_fd = meta->prog_fd,
		.map_fd = meta->map_fd,
		.signature_size = (uint32_t)signature_size,
		.signature = (uintptr_t)signature,
		.descriptor = *descriptor,
		.admission_fd = -1,
	};

	if (ioctl(control, EBPFOS_IOC_ADMISSION_SEAL, &request))
		return -1;
	if (request.admission_fd < 0 || request.admission_state != EBPFOS_ADMISSION_FRESH ||
	    request.prog_id != meta->prog_id || request.map_id != meta->map_id) {
		errno = EPROTO;
		if (request.admission_fd >= 0)
			close(request.admission_fd);
		return -1;
	}
	meta->admission_fd = request.admission_fd;
	memcpy(meta->content_digest, request.content_digest,
	       sizeof(meta->content_digest));
	return 0;
}

static void meta_close(struct meta_image *meta)
{
	if (meta->admission_fd >= 0)
		close(meta->admission_fd);
	if (meta->prog_fd >= 0)
		close(meta->prog_fd);
	if (meta->map_fd >= 0)
		close(meta->map_fd);
	meta->admission_fd = meta->prog_fd = meta->map_fd = -1;
}

static int portal_provider_load(int control, const char *phase,
				const char *role_id,
				struct ebpfos_admitted_component *component)
{
	struct ebpfos_program_load_opts load = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_PROVIDER,
		.map_symbol = EBPFOS_EXECUTOR_PORTAL_PROVIDER_MAP,
		.map_fd = -1,
	};
	struct ebpfos_component_desc_v1 descriptor;
	struct ebpfos_ioc_admission_seal request = { .admission_fd = -1 };
	char descriptor_path[256], object_path[256], signature_path[256];
	const char *provider_object;
	unsigned char *map_values = NULL;
	void *signature = NULL, *wire = NULL;
	size_t signature_size = 0, size = 0;
	uint32_t key;
	int error = -1;

	memset(component, 0, sizeof(*component));
	component->admission_fd = component->prog_fd = component->map_fd = -1;
	if (!strcmp(phase, "portal-v1"))
		provider_object = EBPFOS_EXECUTOR_PORTAL_PROVIDER_V1_OBJECT;
	else if (!strcmp(phase, "portal-v2"))
		provider_object = EBPFOS_EXECUTOR_PORTAL_PROVIDER_V2_OBJECT;
	else if (!strcmp(phase, "rotation"))
		provider_object = EBPFOS_EXECUTOR_ROTATION_PROVIDER_OBJECT;
	else {
		errno = EINVAL;
		return -1;
	}
	if (snprintf(descriptor_path, sizeof(descriptor_path),
		     ROOT_PATH "/descriptors/%s-%s.descriptor.bin",
		     phase, role_id) >= (int)sizeof(descriptor_path) ||
	    snprintf(signature_path, sizeof(signature_path),
		     ROOT_PATH "/signatures/%s-%s.p7s", phase, role_id) >=
		     (int)sizeof(signature_path) ||
	    snprintf(object_path, sizeof(object_path), ROOT_PATH "/%s",
		     provider_object) >=
		     (int)sizeof(object_path)) {
		errno = ENAMETOOLONG;
		return -1;
	}
	wire = read_file(descriptor_path, sizeof(descriptor), sizeof(descriptor),
			 &size);
	if (!wire)
		goto out;
	memcpy(&descriptor, wire, sizeof(descriptor));
	free(wire);
	wire = NULL;
	signature = read_file(signature_path, 0, EBPFOS_ADMISSION_MAX_SIGNATURE,
			      &signature_size);
	if (!signature)
		goto out;
	if (snprintf(descriptor_path, sizeof(descriptor_path),
		     ROOT_PATH "/maps/%s-provider.prefix.bin", phase) >=
		     (int)sizeof(descriptor_path)) {
		errno = ENAMETOOLONG;
		goto out;
	}
	map_values = read_file(descriptor_path,
			       2U * EBPFOS_EXECUTOR_PORTAL_PROVIDER_VALUE_SIZE,
			       2U * EBPFOS_EXECUTOR_PORTAL_PROVIDER_VALUE_SIZE,
			       &size);
	if (!map_values)
		goto out;
	component->map_fd = ebpfos_create_array_map(
		sizeof(key), EBPFOS_EXECUTOR_PORTAL_PROVIDER_VALUE_SIZE,
		EBPFOS_EXECUTOR_PORTAL_PROVIDER_MAX_ENTRIES, 0);
	if (component->map_fd < 0)
		goto out;
	for (key = 0; key < 2; key++)
		if (ebpfos_map_update(
			    component->map_fd, &key,
			    map_values + key *
				    EBPFOS_EXECUTOR_PORTAL_PROVIDER_VALUE_SIZE,
			    BPF_ANY))
			goto out;
	if (ebpfos_map_freeze(component->map_fd))
		goto out;
	load.map_fd = component->map_fd;
	component->prog_fd = ebpfos_load_program(
		object_path, EBPFOS_EXECUTOR_PORTAL_PROVIDER_SECTION, &load);
	if (component->prog_fd < 0 ||
	    fd_id(component->prog_fd, 1, &component->prog_id) ||
	    fd_id(component->map_fd, 0, &component->map_id))
		goto out;
	request.prog_fd = component->prog_fd;
	request.map_fd = component->map_fd;
	request.signature_size = (uint32_t)signature_size;
	request.signature = (uintptr_t)signature;
	request.descriptor = descriptor;
	if (ioctl(control, EBPFOS_IOC_ADMISSION_SEAL, &request) ||
	    request.admission_fd < 0 ||
	    request.admission_state != EBPFOS_ADMISSION_FRESH ||
	    request.prog_id != component->prog_id ||
	    request.map_id != component->map_id || !request.grant_id)
		goto out;
	component->admission_fd = request.admission_fd;
	component->grant_id = request.grant_id;
	memcpy(component->content_digest, request.content_digest, 32);
	memcpy(component->program_digest, request.program_digest, 32);
	memcpy(component->map_digest, request.map_digest, 32);
	error = 0;
out:
	if (error) {
		if (request.admission_fd >= 0)
			close(request.admission_fd);
		ebpfos_admitted_component_close(component);
	}
	free(map_values);
	free(signature);
	free(wire);
	return error;
}

static int portal_provider_pair(int control, const char *phase,
				struct ebpfos_admitted_component roles[2])
{
	if (portal_provider_load(control, phase,
				 EBPFOS_EXECUTOR_PORTAL_ROLE_0_ID, &roles[0]))
		return -1;
	if (portal_provider_load(control, phase,
				 EBPFOS_EXECUTOR_PORTAL_ROLE_1_ID, &roles[1])) {
		ebpfos_admitted_component_close(&roles[0]);
		return -1;
	}
	return 0;
}

static int clone_import_manifest_map(const struct meta_image *caller)
{
	struct ebpfos_executor_import_manifest manifest;
	uint32_t key = 0;
	int map_fd;

	if (ebpfos_map_lookup(caller->map_fd, &key, &manifest))
		return -1;
	map_fd = ebpfos_create_array_map(sizeof(key), sizeof(manifest), 1, 0);
	if (map_fd < 0)
		return -1;
	if (ebpfos_map_update(map_fd, &key, &manifest, BPF_ANY) ||
	    ebpfos_map_freeze(map_fd)) {
		close(map_fd);
		return -1;
	}
	return map_fd;
}

static int forbidden_programs_rejected(const struct meta_image *caller)
{
	static const struct ebpfos_kfunc_relocation call_kfunc[] = {
		{ "bpf_ebpfos_executor_root_call",
		  EBPFOS_EXECUTOR_ROOT_CALL_KFUNC_BTF_ID,
		  EBPFOS_BPF_RELOC_KFUNC },
	};
	struct ebpfos_program_load_opts meta_opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_META,
		.map_symbol = "ebpfos_executor_import_manifest",
		.map_fd = -1,
	};
	struct ebpfos_program_load_opts provider_opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_PROVIDER,
		.map_fd = -1,
		.kfuncs = call_kfunc,
		.kfunc_count = 1,
	};
	int fd = -1, manifest_fd = -1;

	manifest_fd = clone_import_manifest_map(caller);
	if (manifest_fd < 0)
		return -1;
	meta_opts.map_fd = manifest_fd;
	errno = 0;
	fd = ebpfos_load_program(ROOT_PATH "/executor-root.bpf.o",
		"syscall/ebpfos_executor_import_mutating_helper", &meta_opts);
	if (fd >= 0 || errno != EACCES) {
		errno = EPROTO;
		goto out;
	}
	close(manifest_fd);
	manifest_fd = clone_import_manifest_map(caller);
	if (manifest_fd < 0)
		return -1;
	meta_opts.map_fd = manifest_fd;
	errno = 0;
	fd = ebpfos_load_program(ROOT_PATH "/executor-root.bpf.o",
		"syscall/ebpfos_executor_import_direct_store", &meta_opts);
	if (fd >= 0 || errno != EACCES) {
		errno = EPROTO;
		goto out;
	}
	close(manifest_fd);
	manifest_fd = clone_import_manifest_map(caller);
	if (manifest_fd < 0)
		return -1;
	meta_opts.map_fd = manifest_fd;
	errno = 0;
	fd = ebpfos_load_program(ROOT_PATH "/executor-root.bpf.o",
		"syscall/ebpfos_executor_import_atomic_store", &meta_opts);
	if (fd >= 0 || errno != EACCES) {
		errno = EPROTO;
		goto out;
	}
	close(manifest_fd);
	manifest_fd = clone_import_manifest_map(caller);
	if (manifest_fd < 0)
		return -1;
	meta_opts.map_fd = manifest_fd;
	errno = 0;
	fd = ebpfos_load_program(ROOT_PATH "/executor-root.bpf.o",
		"syscall/ebpfos_executor_import_unknown_map", &meta_opts);
	if (fd >= 0 || errno != ENOEXEC) {
		errno = EPROTO;
		goto out;
	}
	close(manifest_fd);
	manifest_fd = -1;
	errno = 0;
	fd = ebpfos_load_program(ROOT_PATH "/executor-root.bpf.o",
		"syscall/ebpfos_executor_provider_forbidden", &provider_opts);
	if (fd >= 0 || errno != EACCES) {
		errno = EPROTO;
		goto out;
	}
	return 0;
out:
	if (fd >= 0)
		close(fd);
	if (manifest_fd >= 0)
		close(manifest_fd);
	return -1;
}

static int admission_state(int control,
			   const struct ebpfos_admitted_component *component,
			   uint32_t expected)
{
	struct ebpfos_ioc_admission_info info = {
		.admission_fd = component->admission_fd,
	};

	if (ioctl(control, EBPFOS_IOC_ADMISSION_INFO, &info))
		return -1;
	if (info.admission_state != expected || info.grant_id != component->grant_id ||
	    info.prog_id != component->prog_id || info.map_id != component->map_id ||
	    memcmp(info.content_digest, component->content_digest, 32)) {
		errno = EPROTO;
		return -1;
	}
	return 0;
}

static int admission_runtime(int control,
			     const struct ebpfos_admitted_component *component,
			     uint32_t *active, uint64_t *entries,
			     uint64_t *retired_epoch,
			     uint64_t *entries_at_publication,
			     uint32_t *active_at_publication,
			     uint64_t *map_rehashes)
{
	struct ebpfos_ioc_admission_runtime_info info = {
		.admission_fd = component->admission_fd,
		.version = EBPFOS_ADMISSION_RUNTIME_INFO_VERSION,
	};

	if (!active || !entries || !retired_epoch || !entries_at_publication ||
	    !active_at_publication ||
	    ioctl(control, EBPFOS_IOC_ADMISSION_RUNTIME_INFO, &info))
		return -1;
	if (info.version != EBPFOS_ADMISSION_RUNTIME_INFO_VERSION || info.flags ||
	    info.prog_id != component->prog_id || info.map_id != component->map_id ||
	    memcmp(info.content_digest, component->content_digest, 32)) {
		errno = EPROTO;
		return -1;
	}
	*active = info.active_invocations;
	*entries = info.invocation_entries;
	*retired_epoch = info.retired_epoch;
	*entries_at_publication = info.entries_at_publication;
	*active_at_publication = info.active_at_publication;
	if (map_rehashes)
		*map_rehashes = info.map_rehashes;
	return 0;
}

static int admission_map_rehashes(
	int control, const struct ebpfos_admitted_component *component,
	uint64_t *map_rehashes)
{
	uint64_t entries, retired_epoch, entries_at_publication;
	uint32_t active, active_at_publication;

	return admission_runtime(control, component, &active, &entries,
				 &retired_epoch, &entries_at_publication,
				 &active_at_publication, map_rehashes);
}

static int wait_active_nonzero(int control,
			       const struct ebpfos_admitted_component *component,
			       uint32_t *observed, uint64_t *entries)
{
	unsigned int attempt;
	uint64_t retired_epoch;
	uint64_t entries_at_publication;
	uint32_t active_at_publication;

	for (attempt = 0; attempt < RETIRE_ATTEMPTS; attempt++) {
		if (admission_runtime(control, component, observed, entries,
				      &retired_epoch, &entries_at_publication,
				      &active_at_publication, NULL))
			return -1;
		if (*observed)
			return 0;
	}
	errno = ETIMEDOUT;
	return -1;
}

static int wait_old_drained(int control,
			    const struct ebpfos_admitted_component *old,
			    uint64_t *drained_entries)
{
	unsigned int attempt;
	uint32_t active;
	uint64_t retired_epoch;
	uint64_t entries_at_publication;
	uint32_t active_at_publication;

	for (attempt = 0; attempt < RETIRE_ATTEMPTS; attempt++) {
		if (admission_runtime(control, old, &active, drained_entries,
				      &retired_epoch, &entries_at_publication,
				      &active_at_publication, NULL))
			return -1;
		if (!active)
			return 0;
		usleep(1000);
	}
	errno = ETIMEDOUT;
	return -1;
}

static int portal_failure(const char *stage, int error,
			  const struct portal_reader_state *state,
			  uint32_t active, uint64_t entries)
{
	fprintf(stderr,
		"EBPFOS_EXECUTOR_PORTAL_DIAG_FAIL stage=%s error=%d pre=%u post=%u mixed=%u errors=%u active=%u entries=%llu\n",
		stage, error, state ? atomic_load(&state->pre) : 0,
		state ? atomic_load(&state->post) : 0,
		state ? atomic_load(&state->mixed) : 0,
		state ? atomic_load(&state->errors) : 0, active,
		(unsigned long long)entries);
	return 1;
}

static int portal_counter_failure(
	const struct portal_reader_state *state, uint32_t active,
	uint64_t entries, uint64_t retired_epoch,
	uint32_t active_at_publication, uint64_t entries_at_publication)
{
	fprintf(stderr,
		"EBPFOS_EXECUTOR_PORTAL_DIAG_FAIL stage=old-active-after-publication error=%d pre=%u post=%u mixed=%u errors=%u active=%u entries=%llu retired_epoch=%llu active_at_publication=%u entries_at_publication=%llu\n",
		EPROTO, atomic_load(&state->pre), atomic_load(&state->post),
		atomic_load(&state->mixed), atomic_load(&state->errors), active,
		(unsigned long long)entries,
		(unsigned long long)retired_epoch, active_at_publication,
		(unsigned long long)entries_at_publication);
	return 1;
}

static int wait_count_delta(atomic_uint *count, unsigned int baseline)
{
	unsigned int attempt;

	for (attempt = 0; attempt < RETIRE_ATTEMPTS; attempt++) {
		if (atomic_load(count) >= baseline + READER_MIN)
			return 0;
		usleep(1000);
	}
	errno = ETIMEDOUT;
	return -1;
}

static int role_snapshot(int control, uint64_t role_type,
			 const struct ebpfos_admitted_component *component,
			 struct ebpfos_executor_root_role_snapshot *role)
{
	struct ebpfos_ioc_admission_info info = {
		.admission_fd = component->admission_fd,
	};

	if (ioctl(control, EBPFOS_IOC_ADMISSION_INFO, &info))
		return -1;
	memset(role, 0, sizeof(*role));
	role->role_type = role_type;
	role->authority = le64toh(info.descriptor.capability_mask);
	role->provider_type_id = le64toh(info.descriptor.provider_type_id);
	role->schema = le64toh(info.descriptor.runtime_schema_u64);
	role->prog_id = info.prog_id;
	role->map_id = info.map_id;
	memcpy(role->content_digest, info.content_digest, 32);
	memcpy(role->contract_digest, info.descriptor.contract_sha256, 32);
	return 0;
}

static int expected_snapshot(int control, uint64_t epoch,
			     const struct meta_image *publisher,
			     const struct ebpfos_admitted_component roles[2],
			     struct ebpfos_executor_root_snapshot *snapshot)
{
	memset(snapshot, 0, sizeof(*snapshot));
	snapshot->version = EBPFOS_EXECUTOR_ROOT_ABI_VERSION;
	snapshot->object_id = EBPFOS_EXECUTOR_ROOT_OBJECT_ID;
	snapshot->epoch = epoch;
	snapshot->publisher_prog_id = publisher->prog_id;
	snapshot->role_count = 2;
	memcpy(snapshot->publisher_digest, publisher->content_digest, 32);
	if (role_snapshot(control, EBPFOS_EXECUTOR_ROOT_ROLE_0, &roles[0],
			  &snapshot->roles[0]) ||
	    role_snapshot(control, EBPFOS_EXECUTOR_ROOT_ROLE_1, &roles[1],
			  &snapshot->roles[1]))
		return -1;
	snapshot->authority = snapshot->roles[0].authority |
			      snapshot->roles[1].authority;
	return 0;
}

static void publish_call(struct ebpfos_executor_root_call *call,
			 uint64_t expected, uint64_t target,
			 const struct ebpfos_admitted_component roles[2],
			 uint32_t flags)
{
	memset(call, 0, sizeof(*call));
	call->action = EBPFOS_EXECUTOR_ROOT_ACTION_PUBLISH;
	call->request.version = EBPFOS_EXECUTOR_ROOT_ABI_VERSION;
	call->request.flags = flags;
	call->request.object_id = EBPFOS_EXECUTOR_ROOT_OBJECT_ID;
	call->request.expected_epoch = expected;
	call->request.target_epoch = target;
	call->request.role_count = 2;
	call->request.roles[0].admission_fd = roles[0].admission_fd;
	call->request.roles[0].role_type = EBPFOS_EXECUTOR_ROOT_ROLE_0;
	call->request.roles[1].admission_fd = roles[1].admission_fd;
	call->request.roles[1].role_type = EBPFOS_EXECUTOR_ROOT_ROLE_1;
}

static int read_snapshot(const struct meta_image *meta,
			 struct ebpfos_executor_root_snapshot *snapshot)
{
	struct ebpfos_executor_root_call input = {
		.action = EBPFOS_EXECUTOR_ROOT_ACTION_READ,
	};
	struct ebpfos_executor_root_call output;

	if (run_meta(meta, &input, &output, 0))
		return -1;
	*snapshot = output.snapshot;
	return 0;
}

static void *reader_worker(void *opaque)
{
	struct reader_state *state = opaque;

	while (!atomic_load_explicit(&state->stop, memory_order_relaxed)) {
		struct ebpfos_executor_root_snapshot snapshot;

		if (read_snapshot(state->meta, &snapshot)) {
			atomic_fetch_add(&state->errors, 1);
			continue;
		}
		if (!memcmp(&snapshot, state->source, sizeof(snapshot)))
			atomic_fetch_add(&state->pre, 1);
		else if (!memcmp(&snapshot, state->target, sizeof(snapshot)))
			atomic_fetch_add(&state->post, 1);
		else
			atomic_fetch_add(&state->mixed, 1);
	}
	return NULL;
}

static int wait_count(atomic_uint *count)
{
	unsigned int attempt;

	for (attempt = 0; attempt < 5000; attempt++) {
		if (atomic_load(count) >= READER_MIN)
			return 0;
		usleep(1000);
	}
	errno = ETIMEDOUT;
	return -1;
}

static int close_component_keep_ids(struct ebpfos_admitted_component *component)
{
	int error = 0;

	if (component->admission_fd >= 0 && close(component->admission_fd))
		error = -1;
	if (component->prog_fd >= 0 && close(component->prog_fd))
		error = -1;
	if (component->map_fd >= 0 && close(component->map_fd))
		error = -1;
	component->admission_fd = component->prog_fd = component->map_fd = -1;
	return error;
}

static int seal_pair(struct ebpfos_package *package, int control,
		     const char *first, const char *second,
		     struct ebpfos_admitted_component roles[2])
{
	memset(roles, 0, 2 * sizeof(*roles));
	roles[0].admission_fd = roles[0].prog_fd = roles[0].map_fd = -1;
	roles[1].admission_fd = roles[1].prog_fd = roles[1].map_fd = -1;
	return ebpfos_package_seal_component(package, control, first, &roles[0]) ||
	       ebpfos_package_seal_component(package, control, second, &roles[1]) ? -1 : 0;
}

static int mapless_component_load(
	int control, const char *descriptor_name, const char *object,
	const char *section, struct ebpfos_admitted_component *component)
{
	union bpf_attr test_attr = {};
	struct ebpfos_program_load_opts load = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
		.map_fd = -1,
	};
	struct ebpfos_component_desc_v1 descriptor;
	struct ebpfos_ioc_admission_seal request = {
		.map_fd = -1,
		.admission_fd = -1,
	};
	char path[256];
	void *wire = NULL, *signature = NULL;
	size_t size = 0, signature_size = 0;
	int error = -1;

	memset(component, 0, sizeof(*component));
	component->admission_fd = component->prog_fd = component->map_fd = -1;
	if (!descriptor_name || !object || !section ||
	    snprintf(path, sizeof(path), ROOT_PATH "/descriptors/%s.descriptor.bin",
		     descriptor_name) >=
		    (int)sizeof(path))
		goto out;
	wire = read_file(path, sizeof(descriptor), sizeof(descriptor), &size);
	if (!wire)
		goto out;
	memcpy(&descriptor, wire, sizeof(descriptor));
	free(wire);
	wire = NULL;
	if (snprintf(path, sizeof(path), ROOT_PATH "/signatures/%s.p7s",
		     descriptor_name) >=
		    (int)sizeof(path))
		goto out;
	signature = read_file(path, 0, EBPFOS_ADMISSION_MAX_SIGNATURE,
			      &signature_size);
	if (!signature || snprintf(path, sizeof(path), ROOT_PATH "/%s", object) >=
			 (int)sizeof(path))
		goto out;
	component->prog_fd = ebpfos_load_program(
		path, section, &load);
	if (component->prog_fd < 0 ||
	    fd_id(component->prog_fd, 1, &component->prog_id))
		goto out;
	request.prog_fd = component->prog_fd;
	request.signature_size = (uint32_t)signature_size;
	request.signature = (uintptr_t)signature;
	request.descriptor = descriptor;
	test_attr.test.prog_fd = (uint32_t)component->prog_fd;
	errno = 0;
	if (!bpf_syscall(BPF_PROG_TEST_RUN, &test_attr) || errno != EPERM)
		goto out;
	request.map_fd = 0;
	errno = 0;
	if (!ioctl(control, EBPFOS_IOC_ADMISSION_SEAL, &request) ||
	    errno != EINVAL)
		goto out;
	request.map_fd = -1;
	if (ioctl(control, EBPFOS_IOC_ADMISSION_SEAL, &request) ||
	    request.admission_fd < 0 ||
	    request.admission_state != EBPFOS_ADMISSION_FRESH ||
	    request.prog_id != component->prog_id || request.map_id ||
	    !request.grant_id)
		goto out;
	component->admission_fd = request.admission_fd;
	component->grant_id = request.grant_id;
	memcpy(component->content_digest, request.content_digest, 32);
	memcpy(component->program_digest, request.program_digest, 32);
	memcpy(component->map_digest, request.map_digest, 32);
	error = 0;
out:
	if (error) {
		if (request.admission_fd >= 0)
			close(request.admission_fd);
		ebpfos_admitted_component_close(component);
	}
	free(signature);
	free(wire);
	return error;
}

static int component_provider_load(
	int control, unsigned int variant, int successor,
	struct ebpfos_admitted_component *component)
{
	char descriptor[64];
	const char *object;

	if (variant == 1)
		object = EBPFOS_COMPONENT_CALL_PROVIDER_V1_OBJECT;
	else if (variant == 2)
		object = EBPFOS_COMPONENT_CALL_PROVIDER_V2_OBJECT;
	else {
		errno = EINVAL;
		return -1;
	}
	if (snprintf(descriptor, sizeof(descriptor), "component-%s-v%u",
		     successor ? "successor" : "provider", variant) >=
	    (int)sizeof(descriptor)) {
		errno = EOVERFLOW;
		return -1;
	}
	return mapless_component_load(
		control, descriptor, object,
		EBPFOS_COMPONENT_CALL_PROVIDER_SECTION, component);
}

#ifdef EBPFOS_EXECUTOR_ROOT_HAS_SOURCE_COMPONENT
static int source_component_provider_load(
	int control, int successor, struct ebpfos_admitted_component *component)
{
	return mapless_component_load(
		control,
		successor ? "source-component-successor" :
			    "source-component-provider",
		EBPFOS_SOURCE_COMPONENT_PROVIDER_OBJECT,
		EBPFOS_SOURCE_COMPONENT_CALL_SECTION, component);
}
#endif

#ifdef EBPFOS_EXECUTOR_ROOT_HAS_SOURCE_GRAPH
static int source_graph_provider_load(
	int control, int successor, struct ebpfos_admitted_component *component)
{
	return mapless_component_load(
		control,
		successor ? "source-graph-successor" : "source-graph-provider",
		EBPFOS_EXECUTOR_SOURCE_GRAPH_PROVIDER_OBJECT,
		EBPFOS_SOURCE_GRAPH_PROVIDER_SECTION, component);
}
#endif

#ifdef EBPFOS_EXECUTOR_ROOT_HAS_SOURCE_STATE
static int source_state_provider_load(
	int control, int successor, struct ebpfos_admitted_component *component)
{
	union bpf_attr test_attr = {};
	struct ebpfos_program_load_opts load = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
		.map_symbol = EBPFOS_EXECUTOR_SOURCE_STATE_MAP_SYMBOL,
		.map_fd = -1,
	};
	struct ebpfos_component_desc_v1 descriptor;
	struct ebpfos_ioc_admission_seal request = {
		.map_fd = -1, .admission_fd = -1,
	};
	char path[256];
	void *wire = NULL, *signature = NULL;
	size_t size = 0, signature_size = 0;
	uint32_t key = 0;
	int error = -1;

	memset(component, 0, sizeof(*component));
	component->admission_fd = component->prog_fd = component->map_fd = -1;
	if (snprintf(path, sizeof(path),
		     ROOT_PATH "/descriptors/source-state-%s.descriptor.bin",
		     successor ? "successor" : "provider") >= (int)sizeof(path))
		goto out;
	wire = read_file(path, sizeof(descriptor), sizeof(descriptor), &size);
	if (!wire)
		goto out;
	memcpy(&descriptor, wire, sizeof(descriptor));
	free(wire);
	wire = NULL;
	if (snprintf(path, sizeof(path),
		     ROOT_PATH "/signatures/source-state-%s.p7s",
		     successor ? "successor" : "provider") >= (int)sizeof(path))
		goto out;
	signature = read_file(path, 0, EBPFOS_ADMISSION_MAX_SIGNATURE,
			      &signature_size);
	if (!signature)
		goto out;
	wire = read_file(ROOT_PATH "/maps/source-state-arena.bin",
			 EBPFOS_SOURCE_STATE_BYTES, EBPFOS_SOURCE_STATE_BYTES, &size);
	if (!wire)
		goto out;
	component->map_fd = ebpfos_create_array_map(
		sizeof(key), EBPFOS_SOURCE_STATE_BYTES, 1, BPF_F_RDONLY_PROG);
	if (component->map_fd < 0 ||
	    ebpfos_map_update(component->map_fd, &key, wire, BPF_ANY) ||
	    ebpfos_map_freeze(component->map_fd))
		goto out;
	if (snprintf(path, sizeof(path), ROOT_PATH "/%s",
		     EBPFOS_EXECUTOR_SOURCE_STATE_PROVIDER_OBJECT) >= (int)sizeof(path))
		goto out;
	load.map_fd = component->map_fd;
	component->prog_fd = ebpfos_load_program(
		path, EBPFOS_EXECUTOR_SOURCE_STATE_PROVIDER_SECTION, &load);
	if (component->prog_fd < 0 || fd_id(component->prog_fd, 1, &component->prog_id) ||
	    fd_id(component->map_fd, 0, &component->map_id))
		goto out;
	test_attr.test.prog_fd = (uint32_t)component->prog_fd;
	errno = 0;
	if (!bpf_syscall(BPF_PROG_TEST_RUN, &test_attr) || errno != EPERM)
		goto out;
	request.prog_fd = component->prog_fd;
	request.map_fd = component->map_fd;
	request.signature_size = (uint32_t)signature_size;
	request.signature = (uintptr_t)signature;
	request.descriptor = descriptor;
	if (ioctl(control, EBPFOS_IOC_ADMISSION_SEAL, &request) ||
	    request.admission_fd < 0 ||
	    request.admission_state != EBPFOS_ADMISSION_FRESH ||
	    request.prog_id != component->prog_id ||
	    request.map_id != component->map_id || !request.grant_id)
		goto out;
	component->admission_fd = request.admission_fd;
	component->grant_id = request.grant_id;
	memcpy(component->content_digest, request.content_digest, 32);
	memcpy(component->program_digest, request.program_digest, 32);
	memcpy(component->map_digest, request.map_digest, 32);
	error = 0;
out:
	if (error) {
		if (request.admission_fd >= 0)
			close(request.admission_fd);
		ebpfos_admitted_component_close(component);
	}
	free(signature);
	free(wire);
	return error;
}
#endif

static int mmu_root_state_provider_load(
	int control, int successor, struct ebpfos_admitted_component *component)
{
	union bpf_attr test_attr = {};
	struct ebpfos_program_load_opts load = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
		.map_symbol = EBPFOS_MMU_ROOT_STATE_MAP_SYMBOL,
		.map_fd = -1,
	};
	struct ebpfos_component_desc_v1 descriptor;
	struct ebpfos_ioc_admission_seal request = {
		.map_fd = -1,
		.admission_fd = -1,
	};
	struct ebpfos_mmu_root_state state;
	char path[256];
	void *wire = NULL, *signature = NULL;
	size_t size = 0, signature_size = 0;
	uint32_t key = 0;
	int error = -1;

	memset(component, 0, sizeof(*component));
	component->admission_fd = component->prog_fd = component->map_fd = -1;
	if (snprintf(path, sizeof(path),
		     ROOT_PATH "/descriptors/mmu-root-state-%s.descriptor.bin",
		     successor ? "target" : "source") >= (int)sizeof(path))
		goto out;
	wire = read_file(path, sizeof(descriptor), sizeof(descriptor), &size);
	if (!wire)
		goto out;
	memcpy(&descriptor, wire, sizeof(descriptor));
	free(wire);
	wire = NULL;
	if (snprintf(path, sizeof(path),
		     ROOT_PATH "/signatures/mmu-root-state-%s.p7s",
		     successor ? "target" : "source") >= (int)sizeof(path))
		goto out;
	signature = read_file(path, 0, EBPFOS_ADMISSION_MAX_SIGNATURE,
			      &signature_size);
	if (!signature || snprintf(path, sizeof(path),
		     ROOT_PATH "/maps/mmu-root-state-%s.bin",
		     successor ? "target" : "source") >= (int)sizeof(path))
		goto out;
	wire = read_file(path, sizeof(state), sizeof(state), &size);
	if (!wire)
		goto out;
	memcpy(&state, wire, sizeof(state));
	free(wire);
	wire = NULL;
	component->map_fd = ebpfos_create_array_map(
		sizeof(key), sizeof(state), 1, BPF_F_RDONLY_PROG);
	if (component->map_fd < 0 ||
	    ebpfos_map_update(component->map_fd, &key, &state, BPF_ANY) ||
	    ebpfos_map_freeze(component->map_fd))
		goto out;
	load.map_fd = component->map_fd;
	if (snprintf(path, sizeof(path), ROOT_PATH "/%s",
		     EBPFOS_MMU_ROOT_STATE_PROVIDER_OBJECT) >= (int)sizeof(path))
		goto out;
	component->prog_fd = ebpfos_load_program(
		path, EBPFOS_MMU_ROOT_STATE_PROVIDER_SECTION, &load);
	if (component->prog_fd < 0 ||
	    fd_id(component->prog_fd, 1, &component->prog_id) ||
	    fd_id(component->map_fd, 0, &component->map_id))
		goto out;
	test_attr.test.prog_fd = (uint32_t)component->prog_fd;
	errno = 0;
	if (!bpf_syscall(BPF_PROG_TEST_RUN, &test_attr) || errno != EPERM)
		goto out;
	request.prog_fd = component->prog_fd;
	request.map_fd = component->map_fd;
	request.signature_size = (uint32_t)signature_size;
	request.signature = (uintptr_t)signature;
	request.descriptor = descriptor;
	if (ioctl(control, EBPFOS_IOC_ADMISSION_SEAL, &request) ||
	    request.admission_fd < 0 ||
	    request.admission_state != EBPFOS_ADMISSION_FRESH ||
	    request.prog_id != component->prog_id ||
	    request.map_id != component->map_id || !request.grant_id)
		goto out;
	component->admission_fd = request.admission_fd;
	component->grant_id = request.grant_id;
	memcpy(component->content_digest, request.content_digest, 32);
	memcpy(component->program_digest, request.program_digest, 32);
	memcpy(component->map_digest, request.map_digest, 32);
	error = 0;
out:
	if (error) {
		if (request.admission_fd >= 0)
			close(request.admission_fd);
		ebpfos_admitted_component_close(component);
	}
	free(signature);
	free(wire);
	return error;
}

static int component_provider_pair(
	int control, int successor, struct ebpfos_admitted_component roles[3])
{
	if (component_provider_load(control, 1, successor, &roles[0]))
		return -1;
	if (component_provider_load(control, 2, successor, &roles[1])) {
		ebpfos_admitted_component_close(&roles[0]);
		return -1;
	}
	if (mmu_root_state_provider_load(control, successor, &roles[2])) {
		ebpfos_admitted_component_close(&roles[0]);
		ebpfos_admitted_component_close(&roles[1]);
		return -1;
	}
	return 0;
}

static int hardware_root_provider_load(
	int control, unsigned int role_index, int successor,
	struct ebpfos_admitted_component *component)
{
	static const struct ebpfos_kfunc_relocation kprog[] = {
		{ "bpf_ebpfos_kprog_control_register",
		  EBPFOS_HARDWARE_ROOT_KOP_BTF_ID, EBPFOS_BPF_RELOC_KOP },
	};
	struct ebpfos_program_load_opts load = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
		.map_fd = -1,
		.kfuncs = kprog,
		.kfunc_count = 1,
	};
	struct ebpfos_component_desc_v1 descriptor;
	struct ebpfos_ioc_admission_seal request = {
		.map_fd = -1,
		.admission_fd = -1,
	};
	char path[256];
	void *wire = NULL, *signature = NULL;
	size_t size = 0, signature_size = 0;
	const char *load_stage = "descriptor-read";
	int seal_error;
	int seal_result;
	int error = -1;

	if (role_index >= EBPFOS_HARDWARE_ROOT_ROLE_COUNT) {
		errno = EINVAL;
		return -1;
	}

	memset(component, 0, sizeof(*component));
	component->admission_fd = component->prog_fd = component->map_fd = -1;
	if (snprintf(path, sizeof(path),
		     ROOT_PATH "/descriptors/hardware-root-%sprovider-%u.descriptor.bin",
		     successor ? "successor-" : "", role_index) >=
	    (int)sizeof(path))
		goto out;
	wire = read_file(path, sizeof(descriptor), sizeof(descriptor), &size);
	if (!wire)
		goto out;
	memcpy(&descriptor, wire, sizeof(descriptor));
	free(wire);
	wire = NULL;
	load_stage = "signature-read";
	if (snprintf(path, sizeof(path),
		     ROOT_PATH "/signatures/hardware-root-%sprovider-%u.p7s",
		     successor ? "successor-" : "", role_index) >=
	    (int)sizeof(path))
		goto out;
	signature = read_file(path, 0, EBPFOS_ADMISSION_MAX_SIGNATURE,
			      &signature_size);
	if (!signature)
		goto out;
	load_stage = "program-load";
	component->prog_fd = ebpfos_load_program(
		ROOT_PATH "/" EBPFOS_HARDWARE_ROOT_PROVIDER_OBJECT,
		ebpfos_hardware_root_runtime_roles[role_index].section, &load);
	if (component->prog_fd < 0)
		goto out;
	load_stage = "program-id";
	if (fd_id(component->prog_fd, 1, &component->prog_id))
		goto out;
	load_stage = "admission-seal";
	request.prog_fd = component->prog_fd;
	request.signature_size = (uint32_t)signature_size;
	request.signature = (uintptr_t)signature;
	request.descriptor = descriptor;
	seal_result = ioctl(control, EBPFOS_IOC_ADMISSION_SEAL, &request);
	seal_error = errno;
	if (seal_result ||
	    request.admission_fd < 0 ||
	    request.admission_state != EBPFOS_ADMISSION_FRESH ||
	    request.prog_id != component->prog_id || request.map_id ||
	    !request.grant_id) {
		fprintf(stderr,
			"hardware-root provider seal: ioctl=%d errno=%d admission_fd=%d state=%u prog=%u/%u map=%u grant=%llu\n",
			seal_result, seal_error, request.admission_fd,
			request.admission_state, request.prog_id,
			component->prog_id, request.map_id,
			(unsigned long long)request.grant_id);
		errno = seal_result ? seal_error : EPROTO;
		goto out;
	}
	component->admission_fd = request.admission_fd;
	component->grant_id = request.grant_id;
	memcpy(component->content_digest, request.content_digest, 32);
	memcpy(component->program_digest, request.program_digest, 32);
	memcpy(component->map_digest, request.map_digest, 32);
	error = 0;
out:
	if (error) {
		fprintf(stderr, "hardware-root provider load: stage=%s errno=%d\n",
			load_stage, errno);
		if (request.admission_fd >= 0)
			close(request.admission_fd);
		ebpfos_admitted_component_close(component);
	}
	free(signature);
	free(wire);
	return error;
}

static int hardware_root_domain_rejections(const struct meta_image *caller)
{
	static const struct ebpfos_kfunc_relocation kprog[] = {
		{ "bpf_ebpfos_kprog_control_register",
		  EBPFOS_HARDWARE_ROOT_KOP_BTF_ID, EBPFOS_BPF_RELOC_KOP },
	};
	static const struct ebpfos_kfunc_relocation root_call[] = {
		{ "bpf_ebpfos_executor_root_call",
		  EBPFOS_EXECUTOR_ROOT_CALL_KFUNC_BTF_ID,
		  EBPFOS_BPF_RELOC_KFUNC },
	};
	static const uint32_t forbidden_flags[] = {
		BPF_F_SLEEPABLE,
		BPF_F_SLEEPABLE | EBPFOS_BPF_F_PROVIDER,
		BPF_F_SLEEPABLE | EBPFOS_BPF_F_META,
	};
	struct ebpfos_program_load_opts load = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.map_fd = -1,
		.kfuncs = kprog,
		.kfunc_count = 1,
	};
	int map_fd = -1;
	int fd;
	size_t index;

	for (index = 0; index < sizeof(forbidden_flags) /
					   sizeof(forbidden_flags[0]); index++) {
		load.prog_flags = forbidden_flags[index];
		errno = 0;
		fd = ebpfos_load_program(
			ROOT_PATH "/" EBPFOS_HARDWARE_ROOT_PROVIDER_OBJECT,
			ebpfos_hardware_root_runtime_roles[0].section, &load);
		if (fd >= 0) {
			close(fd);
			errno = EPROTO;
			return -1;
		}
		if (errno != ENOENT)
			return -1;
	}

	map_fd = clone_import_manifest_map(caller);
	if (map_fd < 0)
		return -1;
	load.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT;
	load.map_symbol = "ebpfos_executor_import_manifest";
	load.map_fd = map_fd;
	load.kfuncs = root_call;
	load.kfunc_count = 1;
	errno = 0;
	fd = ebpfos_load_program(ROOT_PATH "/executor-root.bpf.o",
		"syscall/ebpfos_component_import_call", &load);
	close(map_fd);
	if (fd >= 0) {
		close(fd);
		errno = EPROTO;
		return -1;
	}
	return errno == EACCES ? 0 : -1;
}

static void hardware_root_publish_call(
	struct ebpfos_executor_root_call *call, uint64_t expected, uint64_t target,
	const struct ebpfos_admitted_component *roles, uint32_t flags)
{
	unsigned int index;

	memset(call, 0, sizeof(*call));
	call->action = EBPFOS_EXECUTOR_ROOT_ACTION_PUBLISH;
	call->request.version = EBPFOS_EXECUTOR_ROOT_ABI_VERSION;
	call->request.flags = flags;
	call->request.object_id = EBPFOS_EXECUTOR_ROOT_OBJECT_ID;
	call->request.expected_epoch = expected;
	call->request.target_epoch = target;
	call->request.role_count = EBPFOS_HARDWARE_ROOT_ROLE_COUNT;
	for (index = 0; index < EBPFOS_HARDWARE_ROOT_ROLE_COUNT; index++) {
		call->request.roles[index].admission_fd = roles[index].admission_fd;
		call->request.roles[index].role_type =
			ebpfos_hardware_root_runtime_roles[index].role_type;
	}
}

static void component_publish_call(
	struct ebpfos_executor_root_call *call, uint64_t expected, uint64_t target,
	const struct ebpfos_admitted_component roles[3], uint32_t flags)
{
	memset(call, 0, sizeof(*call));
	call->action = EBPFOS_EXECUTOR_ROOT_ACTION_PUBLISH;
	call->request.version = EBPFOS_EXECUTOR_ROOT_ABI_VERSION;
	call->request.flags = flags;
	call->request.object_id = EBPFOS_EXECUTOR_ROOT_OBJECT_ID;
	call->request.expected_epoch = expected;
	call->request.target_epoch = target;
	call->request.role_count = 3;
	call->request.roles[0].admission_fd = roles[0].admission_fd;
	call->request.roles[0].role_type = EBPFOS_COMPONENT_CALL_ROLE_0;
	call->request.roles[1].admission_fd = roles[1].admission_fd;
	call->request.roles[1].role_type = EBPFOS_COMPONENT_CALL_ROLE_1;
	call->request.roles[2].admission_fd = roles[2].admission_fd;
	call->request.roles[2].role_type = EBPFOS_COMPONENT_CALL_ROLE_2;
}

#ifdef EBPFOS_EXECUTOR_ROOT_HAS_SOURCE_COMPONENT
static void source_component_publish_call(
	struct ebpfos_executor_root_call *call, uint64_t expected, uint64_t target,
	const struct ebpfos_admitted_component *provider, uint32_t flags)
{
	memset(call, 0, sizeof(*call));
	call->action = EBPFOS_EXECUTOR_ROOT_ACTION_PUBLISH;
	call->request.version = EBPFOS_EXECUTOR_ROOT_ABI_VERSION;
	call->request.flags = flags;
	call->request.object_id = EBPFOS_EXECUTOR_ROOT_OBJECT_ID;
	call->request.expected_epoch = expected;
	call->request.target_epoch = target;
	call->request.role_count = 1;
	call->request.roles[0].admission_fd = provider->admission_fd;
	call->request.roles[0].role_type = EBPFOS_SOURCE_COMPONENT_ROLE_TYPE;
}
#endif

#ifdef EBPFOS_EXECUTOR_ROOT_HAS_SOURCE_GRAPH
static void source_graph_publish_call(
	struct ebpfos_executor_root_call *call, uint64_t expected, uint64_t target,
	const struct ebpfos_admitted_component *provider, uint32_t flags)
{
	memset(call, 0, sizeof(*call));
	call->action = EBPFOS_EXECUTOR_ROOT_ACTION_PUBLISH;
	call->request.version = EBPFOS_EXECUTOR_ROOT_ABI_VERSION;
	call->request.flags = flags;
	call->request.object_id = EBPFOS_EXECUTOR_ROOT_OBJECT_ID;
	call->request.expected_epoch = expected;
	call->request.target_epoch = target;
	call->request.role_count = 1;
	call->request.roles[0].admission_fd = provider->admission_fd;
	call->request.roles[0].role_type = EBPFOS_SOURCE_GRAPH_ROLE_TYPE;
}
#endif

#ifdef EBPFOS_EXECUTOR_ROOT_HAS_SOURCE_STATE
static void source_state_publish_call(
	struct ebpfos_executor_root_call *call, uint64_t expected, uint64_t target,
	const struct ebpfos_admitted_component *provider, uint32_t flags)
{
	memset(call, 0, sizeof(*call));
	call->action = EBPFOS_EXECUTOR_ROOT_ACTION_PUBLISH;
	call->request.version = EBPFOS_EXECUTOR_ROOT_ABI_VERSION;
	call->request.flags = flags;
	call->request.object_id = EBPFOS_EXECUTOR_ROOT_OBJECT_ID;
	call->request.expected_epoch = expected;
	call->request.target_epoch = target;
	call->request.role_count = 1;
	call->request.roles[0].admission_fd = provider->admission_fd;
	call->request.roles[0].role_type = EBPFOS_EXECUTOR_SOURCE_STATE_ROLE_TYPE;
}
#endif

static int run_component_import(
	const struct meta_image *caller,
	const struct ebpfos_component_import_test_ctx *input,
	struct ebpfos_component_import_test_ctx *output, int expected)
{
	union bpf_attr attr = {};

	*output = *input;
	attr.test.prog_fd = (uint32_t)caller->prog_fd;
	attr.test.ctx_in = (uint64_t)(uintptr_t)output;
	attr.test.ctx_size_in = sizeof(*output);
	if (bpf_syscall(BPF_PROG_TEST_RUN, &attr))
		return -1;
	if ((int32_t)attr.test.retval != expected) {
		errno = EPROTO;
		return -1;
	}
	return 0;
}

static void component_import_call(
	struct ebpfos_component_import_test_ctx *call, uint64_t epoch,
	uint64_t first, uint64_t second)
{
	memset(call, 0, sizeof(*call));
	call->action = EBPFOS_EXECUTOR_IMPORT_ACTION_CALL;
	call->portal.version = EBPFOS_EXECUTOR_IMPORT_MANIFEST_VERSION;
	call->portal.flags = EBPFOS_EXECUTOR_CALL_F_EXPECT_EPOCH;
	call->portal.object_id = EBPFOS_EXECUTOR_ROOT_OBJECT_ID;
	call->portal.role_type = EBPFOS_COMPONENT_CALL_ROLE_0;
	call->portal.expected_epoch = epoch;
	call->portal.context_size = sizeof(call->portal.context);
	call->portal.method_id = EBPFOS_COMPONENT_CALL_TEST_METHOD;
	call->portal.context.version = EBPFOS_COMPONENT_CALL_ABI_VERSION;
	call->portal.context.method_id = EBPFOS_COMPONENT_CALL_TEST_METHOD;
	call->portal.context.object_id = EBPFOS_EXECUTOR_ROOT_OBJECT_ID;
	call->portal.context.epoch = epoch;
	call->portal.context.input_size = 16;
	call->portal.context.output_capacity = 8;
	memcpy(call->portal.context.input, &first, sizeof(first));
	memcpy(call->portal.context.input + sizeof(first), &second,
	       sizeof(second));
}

#ifdef EBPFOS_EXECUTOR_ROOT_HAS_SOURCE_COMPONENT
static void source_component_import_call(
	struct ebpfos_component_import_test_ctx *call, uint64_t epoch,
	const struct ebpfos_source_test_vector *vector)
{
	memset(call, 0, sizeof(*call));
	call->action = EBPFOS_EXECUTOR_IMPORT_ACTION_CALL;
	call->portal.version = EBPFOS_EXECUTOR_IMPORT_MANIFEST_VERSION;
	call->portal.flags = EBPFOS_EXECUTOR_CALL_F_EXPECT_EPOCH;
	call->portal.object_id = EBPFOS_EXECUTOR_ROOT_OBJECT_ID;
	call->portal.role_type = EBPFOS_SOURCE_COMPONENT_ROLE_TYPE;
	call->portal.expected_epoch = epoch;
	call->portal.context_size = sizeof(call->portal.context);
	call->portal.method_id = vector->method_id;
	call->portal.context.version = EBPFOS_COMPONENT_CALL_ABI_VERSION;
	call->portal.context.method_id = vector->method_id;
	call->portal.context.object_id = EBPFOS_EXECUTOR_ROOT_OBJECT_ID;
	call->portal.context.epoch = epoch;
	call->portal.context.input_size = vector->input_size;
	call->portal.context.output_capacity = sizeof(vector->expected);
	memcpy(call->portal.context.input, vector->args, vector->input_size);
}
#endif

#ifdef EBPFOS_EXECUTOR_ROOT_HAS_SOURCE_STATE
static int run_source_state_caller(
	const struct meta_image *caller,
	const struct ebpfos_source_state_vector *vector,
	uint64_t expected_epoch, uint32_t expected_prog_id)
{
	struct ebpfos_component_call_frame frame = {};
	union bpf_attr attr = {};
	uint64_t actual = 0, observed_epoch = 0;
	uint32_t observed_prog_id = 0;

	frame.version = EBPFOS_COMPONENT_CALL_ABI_VERSION;
	frame.method_id = EBPFOS_SOURCE_STATE_CALLER_METHOD;
	frame.object_id = EBPFOS_EXECUTOR_ROOT_OBJECT_ID;
	frame.input_size = sizeof(vector->index);
	frame.output_capacity = sizeof(vector->expected);
	memcpy(frame.input, &vector->index, sizeof(vector->index));
	attr.test.prog_fd = (uint32_t)caller->prog_fd;
	attr.test.ctx_in = (uint64_t)(uintptr_t)&frame;
	attr.test.ctx_size_in = sizeof(frame);
	if (bpf_syscall(BPF_PROG_TEST_RUN, &attr) || attr.test.retval)
		return -1;
	memcpy(&actual, frame.output, sizeof(actual));
	memcpy(&observed_epoch, frame.output + 8, sizeof(observed_epoch));
	memcpy(&observed_prog_id, frame.output + 16, sizeof(observed_prog_id));
	if (frame.status || frame.output_size != sizeof(actual) ||
	    actual != vector->expected || observed_epoch != expected_epoch ||
	    observed_prog_id != expected_prog_id) {
		errno = EPROTO;
		return -1;
	}
	return 0;
}

static int source_state_wrong_method(const struct meta_image *caller)
{
	struct ebpfos_component_call_frame frame = {};
	union bpf_attr attr = {};

	frame.version = EBPFOS_COMPONENT_CALL_ABI_VERSION;
	frame.method_id = EBPFOS_SOURCE_STATE_CALLER_METHOD ^ 1U;
	frame.object_id = EBPFOS_EXECUTOR_ROOT_OBJECT_ID;
	frame.input_size = sizeof(uint64_t);
	frame.output_capacity = sizeof(uint64_t);
	attr.test.prog_fd = (uint32_t)caller->prog_fd;
	attr.test.ctx_in = (uint64_t)(uintptr_t)&frame;
	attr.test.ctx_size_in = sizeof(frame);
	return !bpf_syscall(BPF_PROG_TEST_RUN, &attr) &&
	       (int32_t)attr.test.retval == -EINVAL ? 0 : -1;
}
#endif

static void mmu_root_state_import_call(
	struct ebpfos_component_import_test_ctx *call, uint64_t epoch)
{
	memset(call, 0, sizeof(*call));
	call->action = EBPFOS_EXECUTOR_IMPORT_ACTION_CALL;
	call->portal.version = EBPFOS_EXECUTOR_IMPORT_MANIFEST_VERSION;
	call->portal.flags = EBPFOS_EXECUTOR_CALL_F_EXPECT_EPOCH;
	call->portal.object_id = EBPFOS_EXECUTOR_ROOT_OBJECT_ID;
	call->portal.role_type = EBPFOS_COMPONENT_CALL_ROLE_2;
	call->portal.expected_epoch = epoch;
	call->portal.context_size = sizeof(call->portal.context);
	call->portal.method_id = EBPFOS_MMU_ROOT_STATE_METHOD;
	call->portal.context.version = EBPFOS_COMPONENT_CALL_ABI_VERSION;
	call->portal.context.method_id = EBPFOS_MMU_ROOT_STATE_METHOD;
	call->portal.context.object_id = EBPFOS_EXECUTOR_ROOT_OBJECT_ID;
	call->portal.context.epoch = epoch;
	call->portal.context.output_capacity = EBPFOS_MMU_ROOT_STATE_VALUE_SIZE;
}

static int mmu_root_state_expected(int successor,
				   struct ebpfos_mmu_root_state *state)
{
	char path[256];
	void *wire;
	size_t size = 0;

	if (!state || snprintf(path, sizeof(path),
		ROOT_PATH "/maps/mmu-root-state-%s.bin",
		successor ? "target" : "source") >= (int)sizeof(path)) {
		errno = EINVAL;
		return -1;
	}
	wire = read_file(path, sizeof(*state), sizeof(*state), &size);
	if (!wire)
		return -1;
	memcpy(state, wire, sizeof(*state));
	free(wire);
	return 0;
}

static int mmu_root_state_output_exact(
	const struct ebpfos_component_import_test_ctx *output,
	const struct ebpfos_mmu_root_state *expected, uint64_t epoch,
	uint32_t prog_id)
{
	return output->portal.observed_epoch != epoch ||
	       output->portal.provider_prog_id != prog_id ||
	       output->portal.provider_status || output->portal.context.status ||
	       output->portal.context.output_size != sizeof(*expected) ||
	       memcmp(output->portal.context.output, expected, sizeof(*expected));
}

static void hardware_root_import_call(
	struct ebpfos_component_import_test_ctx *call, uint64_t epoch,
	uint64_t expected_value, unsigned int role_index)
{
	const struct ebpfos_hardware_root_runtime_role *role;

	memset(call, 0, sizeof(*call));
	role = &ebpfos_hardware_root_runtime_roles[role_index];
	call->action = EBPFOS_EXECUTOR_IMPORT_ACTION_CALL;
	call->portal.version = EBPFOS_EXECUTOR_IMPORT_MANIFEST_VERSION;
	call->portal.flags = EBPFOS_EXECUTOR_CALL_F_EXPECT_EPOCH;
	call->portal.object_id = EBPFOS_EXECUTOR_ROOT_OBJECT_ID;
	call->portal.role_type = role->role_type;
	call->portal.expected_epoch = epoch;
	call->portal.context_size = sizeof(call->portal.context);
	call->portal.method_id = role->method_id;
	call->portal.context.version = EBPFOS_COMPONENT_CALL_ABI_VERSION;
	call->portal.context.method_id = role->method_id;
	call->portal.context.object_id = EBPFOS_EXECUTOR_ROOT_OBJECT_ID;
	call->portal.context.epoch = epoch;
	call->portal.context.input_size = sizeof(expected_value);
	call->portal.context.output_capacity = sizeof(expected_value);
	memcpy(call->portal.context.input, &expected_value, sizeof(expected_value));
}

static int hardware_root_output_exact(
	const struct ebpfos_component_import_test_ctx *output,
	uint64_t expected_value, uint64_t epoch, uint32_t prog_id)
{
	uint64_t actual = 0;

	memcpy(&actual, output->portal.context.output, sizeof(actual));
	return output->portal.observed_epoch != epoch ||
	       output->portal.provider_prog_id != prog_id ||
	       output->portal.provider_status || output->portal.context.status ||
	       output->portal.context.output_size != sizeof(actual) ||
	       actual != expected_value;
}

static int component_output_exact(
	const struct ebpfos_component_import_test_ctx *output, uint64_t expected,
	uint64_t epoch, uint32_t prog_id)
{
	uint64_t actual = 0;

	memcpy(&actual, output->portal.context.output, sizeof(actual));
	return output->portal.observed_epoch != epoch ||
	       output->portal.provider_prog_id != prog_id ||
	       output->portal.provider_status || output->portal.context.status ||
	       output->portal.context.output_size != sizeof(actual) ||
	       actual != expected ? -1 : 0;
}

#ifdef EBPFOS_EXECUTOR_ROOT_HAS_SOURCE_COMPONENT
static int source_component_output_exact(
	const struct ebpfos_component_import_test_ctx *output,
	const struct ebpfos_source_test_vector *vector, uint64_t epoch,
	uint32_t prog_id)
{
	uint64_t actual = 0;

	memcpy(&actual, output->portal.context.output, sizeof(actual));
	return output->portal.observed_epoch != epoch ||
	       output->portal.provider_prog_id != prog_id ||
	       output->portal.provider_status || output->portal.context.status ||
	       output->portal.context.output_size != sizeof(actual) ||
	       actual != vector->expected ? -1 : 0;
}
#endif

#ifdef EBPFOS_EXECUTOR_ROOT_HAS_SOURCE_GRAPH
static void source_graph_call_frame(
	struct ebpfos_component_call_frame *frame,
	const struct ebpfos_source_graph_vector *vector)
{
	memset(frame, 0, sizeof(*frame));
	frame->version = EBPFOS_COMPONENT_CALL_ABI_VERSION;
	frame->method_id = EBPFOS_SOURCE_GRAPH_CALLER_METHOD;
	frame->object_id = EBPFOS_EXECUTOR_ROOT_OBJECT_ID;
	frame->input_size = EBPFOS_SOURCE_GRAPH_INPUT_SIZE;
	frame->output_capacity = sizeof(vector->expected);
	memcpy(frame->input, vector->args, frame->input_size);
}

static int source_graph_caller_observe(
	const struct meta_image *caller,
	const struct ebpfos_source_graph_vector *vector,
	uint64_t *observed_epoch, uint32_t *observed_prog_id)
{
	struct ebpfos_component_call_frame frame;
	union bpf_attr attr = {};
	uint64_t actual = 0;

	if (!observed_epoch || !observed_prog_id) {
		errno = EINVAL;
		return -1;
	}
	source_graph_call_frame(&frame, vector);
	attr.test.prog_fd = (uint32_t)caller->prog_fd;
	attr.test.ctx_in = (uint64_t)(uintptr_t)&frame;
	attr.test.ctx_size_in = sizeof(frame);
	if (bpf_syscall(BPF_PROG_TEST_RUN, &attr) || attr.test.retval)
		return -1;
	memcpy(&actual, frame.output, sizeof(actual));
	memcpy(observed_epoch, frame.output + 8, sizeof(*observed_epoch));
	memcpy(observed_prog_id, frame.output + 16, sizeof(*observed_prog_id));
	if (frame.status || frame.output_size != sizeof(actual) ||
	    actual != vector->expected) {
		errno = EPROTO;
		return -1;
	}
	return 0;
}

static int run_source_graph_caller(
	const struct meta_image *caller,
	const struct ebpfos_source_graph_vector *vector,
	uint64_t expected_epoch, uint32_t expected_prog_id)
{
	uint64_t observed_epoch = 0;
	uint32_t observed_prog_id = 0;

	if (source_graph_caller_observe(caller, vector, &observed_epoch,
					&observed_prog_id))
		return -1;
	if (observed_epoch != expected_epoch ||
	    observed_prog_id != expected_prog_id) {
		errno = EPROTO;
		return -1;
	}
	return 0;
}

static void *source_graph_reader_worker(void *opaque)
{
	struct source_graph_reader_arg *arg = opaque;
	struct source_graph_reader_state *state = arg->state;

	if (pin_current_cpu(arg->cpu)) {
		atomic_store(&state->affinity_error, errno);
		return NULL;
	}
	atomic_fetch_add(&state->affinity_ready, 1);
	while (!atomic_load_explicit(&state->stop, memory_order_relaxed)) {
		uint64_t epoch = 0;
		uint32_t prog_id = 0;

		if (source_graph_caller_observe(state->caller, state->vector,
						&epoch, &prog_id)) {
			atomic_fetch_add(&state->errors, 1);
			continue;
		}
		if (epoch == 1 && prog_id == state->old_prog_id)
			atomic_fetch_add(&state->pre, 1);
		else if (epoch == 2 && prog_id == state->new_prog_id)
			atomic_fetch_add(&state->post, 1);
		else
			atomic_fetch_add(&state->mixed, 1);
	}
	return NULL;
}

static int wait_source_graph_affinity(struct source_graph_reader_state *state)
{
	unsigned int attempt;

	for (attempt = 0; attempt < RETIRE_ATTEMPTS; attempt++) {
		int error = atomic_load(&state->affinity_error);

		if (error) {
			errno = error;
			return -1;
		}
		if (atomic_load(&state->affinity_ready) == PORTAL_READER_THREADS)
			return 0;
		usleep(1000);
	}
	errno = ETIMEDOUT;
	return -1;
}

static int source_graph_wrong_method(const struct meta_image *caller)
{
	struct ebpfos_component_call_frame frame;
	union bpf_attr attr = {};

	source_graph_call_frame(&frame, &ebpfos_source_graph_vectors[0]);
	frame.method_id ^= 1;
	attr.test.prog_fd = (uint32_t)caller->prog_fd;
	attr.test.ctx_in = (uint64_t)(uintptr_t)&frame;
	attr.test.ctx_size_in = sizeof(frame);
	return !bpf_syscall(BPF_PROG_TEST_RUN, &attr) &&
	       (int32_t)attr.test.retval == -EINVAL ? 0 : -1;
}
#endif

static uint8_t mmu_workload_byte(uint64_t sequence)
{
	return (uint8_t)((sequence * 1315423911ULL) ^
			 (sequence >> 11) ^ 0xa5U);
}

static void *mmu_workload_worker(void *opaque)
{
	struct mmu_workload_state *state = opaque;
	uint64_t sequence = 0;

	while (!atomic_load_explicit(&state->stop, memory_order_acquire)) {
		size_t offset = (size_t)(sequence % state->arena_size);
		uint8_t value = mmu_workload_byte(sequence);

		state->arena[offset] = value;
		if (state->arena[offset] != value)
			atomic_fetch_add(&state->errors, 1);
		atomic_store_explicit(&state->operations, sequence + 1,
				      memory_order_release);
		if (atomic_load_explicit(&state->published,
					memory_order_acquire))
			atomic_fetch_add(&state->post, 1);
		else
			atomic_fetch_add(&state->pre, 1);
		sequence++;
	}
	return NULL;
}

static int mmu_workload_wait(atomic_uint *counter)
{
	unsigned int attempt;

	for (attempt = 0; attempt < RETIRE_ATTEMPTS; attempt++) {
		if (atomic_load(counter) >= READER_MIN)
			return 0;
		usleep(1000);
	}
	errno = ETIMEDOUT;
	return -1;
}

static int mmu_workload_exact(const struct mmu_workload_state *state)
{
	uint64_t operations = atomic_load_explicit(&state->operations,
						 memory_order_acquire);
	size_t offset;

	if (!operations || atomic_load(&state->errors))
		return -1;
	for (offset = 0; offset < state->arena_size; offset++) {
		uint8_t expected = 0;

		if (operations > offset) {
			uint64_t last = offset +
				((operations - 1 - offset) / state->arena_size) *
				state->arena_size;

			expected = mmu_workload_byte(last);
		}
		if (state->arena[offset] != expected)
			return -1;
	}
	return 0;
}

static int component_call_load_negatives(void)
{
	struct ebpfos_program_load_opts input_write = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
		.map_fd = -1,
	};
	struct ebpfos_program_load_opts map_use = input_write;
	struct ebpfos_program_load_opts state_use = input_write;
	struct ebpfos_mmu_root_state state = {};
	char path[256];
	uint32_t key = 0;
	uint64_t value = 0;
	int fd = -1, map_fd = -1;

	if (snprintf(path, sizeof(path), ROOT_PATH "/%s",
		     EBPFOS_COMPONENT_CALL_PROVIDER_V1_OBJECT) >= (int)sizeof(path))
		return -1;
	errno = 0;
	fd = ebpfos_load_program(path,
		"syscall/ebpfos_component_call_input_write", &input_write);
	if (fd >= 0 || errno != EACCES)
		goto error;
	map_fd = ebpfos_create_array_map(sizeof(key), sizeof(value), 1, 0);
	if (map_fd < 0 || ebpfos_map_update(map_fd, &key, &value, BPF_ANY) ||
	    ebpfos_map_freeze(map_fd))
		goto error;
	map_use.map_symbol = "ebpfos_component_forbidden_map";
	map_use.map_fd = map_fd;
	errno = 0;
	fd = ebpfos_load_program(path, "syscall/ebpfos_component_call_map",
				 &map_use);
	if (fd >= 0 || errno != EINVAL)
		goto error;
	close(map_fd);
	map_fd = -1;
	if (snprintf(path, sizeof(path), ROOT_PATH "/%s",
		     EBPFOS_MMU_ROOT_STATE_PROVIDER_OBJECT) >= (int)sizeof(path))
		goto error;
	state_use.map_symbol = EBPFOS_MMU_ROOT_STATE_MAP_SYMBOL;
	map_fd = ebpfos_create_array_map(sizeof(key), sizeof(state), 1,
					 BPF_F_RDONLY_PROG);
	if (map_fd < 0 || ebpfos_map_update(map_fd, &key, &state, BPF_ANY))
		goto error;
	state_use.map_fd = map_fd;
	errno = 0;
	fd = ebpfos_load_program(path, EBPFOS_MMU_ROOT_STATE_PROVIDER_SECTION,
				 &state_use);
	if (fd >= 0 || errno != EPERM)
		goto error;
	close(map_fd);
	map_fd = ebpfos_create_array_map(sizeof(key), sizeof(state), 1, 0);
	if (map_fd < 0 || ebpfos_map_update(map_fd, &key, &state, BPF_ANY) ||
	    ebpfos_map_freeze(map_fd))
		goto error;
	state_use.map_fd = map_fd;
	errno = 0;
	fd = ebpfos_load_program(path, EBPFOS_MMU_ROOT_STATE_PROVIDER_SECTION,
				 &state_use);
	if (fd >= 0 || errno != EINVAL)
		goto error;
	close(map_fd);
	map_fd = ebpfos_create_array_map(sizeof(key), sizeof(state), 1,
					 BPF_F_RDONLY_PROG);
	if (map_fd < 0 || ebpfos_map_update(map_fd, &key, &state, BPF_ANY) ||
	    ebpfos_map_freeze(map_fd))
		goto error;
	state_use.map_fd = map_fd;
	errno = 0;
	fd = ebpfos_load_program(path, "syscall/ebpfos_mmu_root_state_write",
				 &state_use);
	if (fd >= 0 || errno != EACCES)
		goto error;
	close(map_fd);
	return 0;
error:
	if (fd >= 0)
		close(fd);
	if (map_fd >= 0)
		close(map_fd);
	errno = EPROTO;
	return -1;
}

static int component_call_focused(void)
{
	static const struct ebpfos_package_expectation expectation = {
		.profile = "fault-test",
		.realm_id = "44306f2b7acc4442b4ea2e690c9e18d5",
		.root_bundle_id = "file-provider-fault-test-root-v1",
		.kernel_abi_sha256 =
			"sha256:30fc0136de419c62cf4a21257c2188d382af4b02a1506865889a8089803df83b",
	};
	struct ebpfos_admitted_component source[3], target[3], failed[3];
	struct ebpfos_executor_root_call publish_in, publish_out;
	struct ebpfos_component_import_test_ctx call_in, call_out;
	struct ebpfos_mmu_root_state source_state, target_state;
	struct mmu_workload_state workload = {};
	struct ebpfos_component_desc_v1 publisher_desc, successor_publisher_desc;
	struct ebpfos_component_desc_v1 caller_desc;
	struct meta_image publisher, successor_publisher, caller;
	struct ebpfos_package *package = NULL;
	void *publisher_sig = NULL, *successor_publisher_sig = NULL;
	void *caller_sig = NULL;
	size_t publisher_sig_size = 0, successor_publisher_sig_size = 0;
	size_t caller_sig_size = 0;
	uint32_t old_ids[3], failed_ids[3];
	uint64_t cr3_before = 0, cr3_after = 0;
	pthread_t workload_thread;
	const char *stage = "initialize";
	int control = -1, result = 1, workload_started = 0;

	memset(source, 0, sizeof(source));
	memset(target, 0, sizeof(target));
	memset(failed, 0, sizeof(failed));
	for (unsigned int index = 0; index < 3; index++) {
		source[index].admission_fd = source[index].prog_fd =
			source[index].map_fd = -1;
		target[index].admission_fd = target[index].prog_fd =
			target[index].map_fd = -1;
		failed[index].admission_fd = failed[index].prog_fd =
			failed[index].map_fd = -1;
	}
	memset(&publisher, 0, sizeof(publisher));
	memset(&successor_publisher, 0, sizeof(successor_publisher));
	memset(&caller, 0, sizeof(caller));
	publisher.admission_fd = publisher.prog_fd = publisher.map_fd = -1;
	successor_publisher.admission_fd = successor_publisher.prog_fd =
		successor_publisher.map_fd = -1;
	caller.admission_fd = caller.prog_fd = caller.map_fd = -1;
	workload.arena_size = 4U * 4096U;
	workload.arena = calloc(1, workload.arena_size);
	if (!workload.arena)
		goto out;
	stage = "open-control";
	control = open(CONTROL_PATH, O_RDWR | O_CLOEXEC);
	if (control < 0)
		goto out;
	stage = "package-open";
	if (ebpfos_package_open(PACKAGE_PATH, &expectation, &package))
		goto out;
	stage = "package-verify";
	if (ebpfos_package_verify(package, 1))
		goto out;
	stage = "policy-generation-1";
	if (ebpfos_package_activate_policy(package, control, 1))
		goto out;
	stage = "policy-generation-2";
	if (ebpfos_package_activate_policy(package, control, 2))
		goto out;
	stage = "publisher-load";
	if (meta_load("component-publisher", 0, &publisher, &publisher_desc,
		      &publisher_sig, &publisher_sig_size))
		goto out;
	stage = "publisher-seal";
	if (meta_seal(control, &publisher, &publisher_desc, publisher_sig,
		      publisher_sig_size))
		goto out;
	stage = "successor-publisher-load";
	if (meta_load("component-successor-publisher", 0,
		      &successor_publisher, &successor_publisher_desc,
		      &successor_publisher_sig, &successor_publisher_sig_size))
		goto out;
	stage = "successor-publisher-seal";
	if (meta_seal(control, &successor_publisher,
		      &successor_publisher_desc, successor_publisher_sig,
		      successor_publisher_sig_size))
		goto out;
	stage = "caller-load";
	if (meta_load("component-caller", 0, &caller, &caller_desc,
		      &caller_sig, &caller_sig_size))
		goto out;
	stage = "caller-seal";
	if (meta_seal(control, &caller, &caller_desc, caller_sig,
		      caller_sig_size))
		goto out;
	stage = "verifier-negatives";
	if (component_call_load_negatives())
		goto out;
	stage = "source-pair";
	if (component_provider_pair(control, 0, source))
		goto out;
	stage = "publish-epoch-1";
	component_publish_call(&publish_in, 0, 1, source, 0);
	if (run_meta(&publisher, &publish_in, &publish_out, 0))
		goto out;
	stage = "typed-call-epoch-1";
	component_import_call(&call_in, 1, 0x100000000ULL, 0x2345ULL);
	if (run_component_import(&caller, &call_in, &call_out, 0) ||
	    component_output_exact(&call_out, 0x100002345ULL, 1,
			   source[0].prog_id))
		goto out;
	stage = "root-state-source";
	if (mmu_root_state_expected(0, &source_state))
		goto out;
	mmu_root_state_import_call(&call_in, 1);
	if (run_component_import(&caller, &call_in, &call_out, 0) ||
	    mmu_root_state_output_exact(&call_out, &source_state, 1,
					source[2].prog_id) ||
	    source_state.root_state_id != EBPFOS_MMU_ROOT_STATE_SOURCE_ID ||
	    hardware_root_expected_value(
		control, &ebpfos_hardware_root_runtime_roles[1], &cr3_before) ||
	    !cr3_before)
		goto out;
	stage = "memory-workload-start";
	if (pthread_create(&workload_thread, NULL, mmu_workload_worker,
			   &workload))
		goto out;
	workload_started = 1;
	if (mmu_workload_wait(&workload.pre))
		goto out;
	stage = "method-mismatch";
	call_in.portal.method_id ^= 1;
	if (run_component_import(&caller, &call_in, &call_out, -ENOENT))
		goto out;
	stage = "discriminator-mismatch";
	call_in.portal.method_id ^= 1;
	call_in.portal.context.method_id ^= 1;
	if (run_component_import(&caller, &call_in, &call_out, -EACCES))
		goto out;
	stage = "rollback-pair";
	if (component_provider_pair(control, 1, failed))
		goto out;
	for (unsigned int index = 0; index < 3; index++)
		failed_ids[index] = failed[index].prog_id;
	component_publish_call(&publish_in, 1, 2, failed,
		EBPFOS_EXECUTOR_ROOT_F_TEST_FAIL_AFTER_STAGE);
	stage = "rollback-publish";
	if (run_meta(&successor_publisher, &publish_in, &publish_out,
		     -ECANCELED))
		goto out;
	for (unsigned int index = 0; index < 3; index++) {
		if (admission_state(control, &failed[index],
				    EBPFOS_ADMISSION_BURNED))
			goto out;
		ebpfos_admitted_component_close(&failed[index]);
		if (wait_retired(failed_ids[index], 1))
			goto out;
	}
	stage = "rollback-old-call";
	component_import_call(&call_in, 1, 7, 9);
	if (run_component_import(&caller, &call_in, &call_out, 0) ||
	    component_output_exact(&call_out, 16, 1, source[0].prog_id))
		goto out;
	mmu_root_state_import_call(&call_in, 1);
	if (run_component_import(&caller, &call_in, &call_out, 0) ||
	    mmu_root_state_output_exact(&call_out, &source_state, 1,
					source[2].prog_id) ||
	    component_provider_pair(control, 1, target))
		goto out;
	stage = "publish-epoch-2";
	for (unsigned int index = 0; index < 3; index++)
		old_ids[index] = source[index].prog_id;
	component_publish_call(&publish_in, 1, 2, target, 0);
	if (run_meta(&successor_publisher, &publish_in, &publish_out, 0))
		goto out;
	atomic_store_explicit(&workload.published, 1, memory_order_release);
	if (mmu_workload_wait(&workload.post))
		goto out;
	stage = "typed-call-epoch-2";
	component_import_call(&call_in, 2, 11, 31);
	if (run_component_import(&caller, &call_in, &call_out, 0) ||
	    component_output_exact(&call_out, 42, 2, target[0].prog_id))
		goto out;
	stage = "root-state-target";
	if (mmu_root_state_expected(1, &target_state))
		goto out;
	mmu_root_state_import_call(&call_in, 2);
	if (run_component_import(&caller, &call_in, &call_out, 0) ||
	    mmu_root_state_output_exact(&call_out, &target_state, 2,
					target[2].prog_id) ||
	    target_state.root_state_id != EBPFOS_MMU_ROOT_STATE_TARGET_ID ||
	    target_state.root_state_id == source_state.root_state_id ||
	    memcmp(target_state.mapping_set_sha256,
		   source_state.mapping_set_sha256, 32) ||
	    memcmp(target_state.alpha_sha256, source_state.alpha_sha256, 32) ||
	    hardware_root_expected_value(
		control, &ebpfos_hardware_root_runtime_roles[1], &cr3_after) ||
	    cr3_after != cr3_before)
		goto out;
	stage = "memory-workload-stop";
	atomic_store_explicit(&workload.stop, 1, memory_order_release);
	if (pthread_join(workload_thread, NULL))
		goto out;
	workload_started = 0;
	if (mmu_workload_exact(&workload))
		goto out;
	for (unsigned int index = 0; index < 3; index++) {
		ebpfos_admitted_component_close(&source[index]);
		if (wait_retired(old_ids[index], 1))
			goto out;
	}
	stage = "emit-pass-marker";
	if (emit_atomic_marker(
		"EBPFOS_COMPONENT_CALL_PROFILE_PASS verifier=ADMITTED portal=SYNCHRONOUS frame=304 resources=STATELESS_OR_ONE_FROZEN_READONLY_ARRAY state_map=SEALED_HASH_BOUND direct_test_run=EPERM bad_map_flags=EINVAL unfrozen_map=EPERM state_write=VERIFIER_EACCES epoch=1->2 roles=3 old_prog_id=%u new_prog_id=%u root_state_old=0x%llx root_state_new=0x%llx alpha=%s alpha_equivalent=EXACT application_memory=EXACT application_pre=%u application_post=%u application_operations=%llu cr3_before=0x%llx cr3_after=0x%llx activation=NOT_READY retirement=NOT_CLAIMED method_mismatch=ENOENT discriminator_mismatch=EACCES input_write=VERIFIER_EACCES rollback=BURNED:3 candidate_ids=RETIRED:3 old_ids=RETIRED:3 instance_replacement=SAME_IMAGES native_fallback=0 roles_closed=0 hardware_root_claim=NOT_MADE context=SLEEPABLE_ONLY atomic_irq_coverage=NOT_MADE\n",
		old_ids[0], target[0].prog_id,
		(unsigned long long)source_state.root_state_id,
		(unsigned long long)target_state.root_state_id,
		EBPFOS_MMU_ROOT_STATE_ALPHA_SHA256,
		atomic_load(&workload.pre), atomic_load(&workload.post),
		(unsigned long long)atomic_load(&workload.operations),
		(unsigned long long)cr3_before,
		(unsigned long long)cr3_after))
		goto out;
	result = 0;
out:
	if (workload_started) {
		atomic_store_explicit(&workload.stop, 1, memory_order_release);
		pthread_join(workload_thread, NULL);
	}
	free(publisher_sig);
	free(successor_publisher_sig);
	free(caller_sig);
	meta_close(&caller);
	meta_close(&successor_publisher);
	meta_close(&publisher);
	for (unsigned int index = 0; index < 3; index++) {
		ebpfos_admitted_component_close(&source[index]);
		ebpfos_admitted_component_close(&target[index]);
		ebpfos_admitted_component_close(&failed[index]);
	}
	free(workload.arena);
	ebpfos_package_close(package);
	if (control >= 0)
		close(control);
	if (result)
		fprintf(stderr, "EBPFOS_COMPONENT_CALL_FAIL stage=%s errno=%d\n",
			stage, errno);
	if (result)
		perror("component-call focused gate");
	return result;
}

#ifdef EBPFOS_EXECUTOR_ROOT_HAS_SOURCE_COMPONENT
static int source_component_portal_focused(void)
{
	static const struct ebpfos_package_expectation expectation = {
		.profile = "fault-test",
		.realm_id = "44306f2b7acc4442b4ea2e690c9e18d5",
		.root_bundle_id = "file-provider-fault-test-root-v1",
		.kernel_abi_sha256 =
			"sha256:30fc0136de419c62cf4a21257c2188d382af4b02a1506865889a8089803df83b",
	};
	struct ebpfos_admitted_component source = {}, target = {}, failed = {};
	struct ebpfos_executor_root_call publish_in, publish_out;
	struct ebpfos_component_import_test_ctx call_in, call_out;
	struct ebpfos_component_desc_v1 publisher_desc, successor_publisher_desc;
	struct ebpfos_component_desc_v1 caller_desc;
	struct meta_image publisher = {}, successor_publisher = {}, caller = {};
	struct ebpfos_package *package = NULL;
	void *publisher_sig = NULL, *successor_publisher_sig = NULL;
	void *caller_sig = NULL;
	size_t publisher_sig_size = 0, successor_publisher_sig_size = 0;
	size_t caller_sig_size = 0;
	uint32_t old_id = 0, failed_id = 0;
	unsigned int index;
	const char *stage = "initialize";
	int control = -1, result = 1;

	source.admission_fd = source.prog_fd = source.map_fd = -1;
	target.admission_fd = target.prog_fd = target.map_fd = -1;
	failed.admission_fd = failed.prog_fd = failed.map_fd = -1;
	publisher.admission_fd = publisher.prog_fd = publisher.map_fd = -1;
	successor_publisher.admission_fd = successor_publisher.prog_fd =
		successor_publisher.map_fd = -1;
	caller.admission_fd = caller.prog_fd = caller.map_fd = -1;
	stage = "open-control";
	control = open(CONTROL_PATH, O_RDWR | O_CLOEXEC);
	if (control < 0)
		goto out;
	stage = "package-open";
	if (ebpfos_package_open(PACKAGE_PATH, &expectation, &package) ||
	    ebpfos_package_verify(package, 1) ||
	    ebpfos_package_activate_policy(package, control, 1) ||
	    ebpfos_package_activate_policy(package, control, 2))
		goto out;
	stage = "meta-load";
	if (meta_load("source-component-publisher", 0, &publisher,
		      &publisher_desc, &publisher_sig, &publisher_sig_size) ||
	    meta_seal(control, &publisher, &publisher_desc, publisher_sig,
		      publisher_sig_size) ||
	    meta_load("source-component-successor-publisher", 0,
		      &successor_publisher, &successor_publisher_desc,
		      &successor_publisher_sig, &successor_publisher_sig_size) ||
	    meta_seal(control, &successor_publisher, &successor_publisher_desc,
		      successor_publisher_sig, successor_publisher_sig_size) ||
	    meta_load("source-component-caller", 0, &caller, &caller_desc,
		      &caller_sig, &caller_sig_size) ||
	    meta_seal(control, &caller, &caller_desc, caller_sig, caller_sig_size))
		goto out;
	stage = "source-load";
	if (source_component_provider_load(control, 0, &source))
		goto out;
	old_id = source.prog_id;
	stage = "publish-epoch-1";
	source_component_publish_call(&publish_in, 0, 1, &source, 0);
	if (run_meta(&publisher, &publish_in, &publish_out, 0))
		goto out;
	stage = "epoch-1-vectors";
	for (index = 0; index < EBPFOS_SOURCE_COMPONENT_VECTORS; index++) {
		source_component_import_call(
			&call_in, 1, &ebpfos_source_test_vectors[index]);
		if (run_component_import(&caller, &call_in, &call_out, 0) ||
		    source_component_output_exact(
			    &call_out, &ebpfos_source_test_vectors[index], 1,
			    source.prog_id))
			goto out;
	}
	stage = "method-mismatch";
	source_component_import_call(&call_in, 1, &ebpfos_source_test_vectors[0]);
	call_in.portal.method_id ^= 1;
	call_in.portal.context.method_id = call_in.portal.method_id;
	if (run_component_import(&caller, &call_in, &call_out, -ENOENT))
		goto out;
	stage = "rollback-load";
	if (source_component_provider_load(control, 1, &failed))
		goto out;
	failed_id = failed.prog_id;
	source_component_publish_call(
		&publish_in, 1, 2, &failed,
		EBPFOS_EXECUTOR_ROOT_F_TEST_FAIL_AFTER_STAGE);
	stage = "rollback-publish";
	if (run_meta(&successor_publisher, &publish_in, &publish_out,
		     -ECANCELED) ||
	    admission_state(control, &failed, EBPFOS_ADMISSION_BURNED))
		goto out;
	ebpfos_admitted_component_close(&failed);
	if (wait_retired(failed_id, 1))
		goto out;
	stage = "rollback-call";
	source_component_import_call(&call_in, 1, &ebpfos_source_test_vectors[0]);
	if (run_component_import(&caller, &call_in, &call_out, 0) ||
	    source_component_output_exact(&call_out,
		&ebpfos_source_test_vectors[0], 1, source.prog_id))
		goto out;
	stage = "successor-load";
	if (source_component_provider_load(control, 1, &target))
		goto out;
	stage = "publish-epoch-2";
	source_component_publish_call(&publish_in, 1, 2, &target, 0);
	if (run_meta(&successor_publisher, &publish_in, &publish_out, 0))
		goto out;
	stage = "epoch-2-vectors";
	for (index = 0; index < EBPFOS_SOURCE_COMPONENT_VECTORS; index++) {
		source_component_import_call(
			&call_in, 2, &ebpfos_source_test_vectors[index]);
		if (run_component_import(&caller, &call_in, &call_out, 0) ||
		    source_component_output_exact(
			    &call_out, &ebpfos_source_test_vectors[index], 2,
			    target.prog_id))
			goto out;
	}
	ebpfos_admitted_component_close(&source);
	stage = "old-retirement";
	if (wait_retired(old_id, 1))
		goto out;
	stage = "emit-marker";
	if (emit_atomic_marker(
		"EBPFOS_SOURCE_COMPONENT_PORTAL_PASS provider=canonical-bpf component=%s methods=%u vectors_pre=%u vectors_post=%u epoch=1->2 old_prog_id=%u new_prog_id=%u interface=%s object=%s load_image=%s alpha=EXACT rollback=BURNED:1 failed_id=RETIRED:1 old_id=RETIRED:1 method_mismatch=ENOENT direct_test_run=EPERM instance_replacement=SAME_IMAGE code_hot_swap_claim=NOT_MADE concurrent_calls=NOT_TESTED xdp=VERIFIER_ADAPTER_ONLY native_fallback=0 roles_closed=0 hardware_root_claim=NOT_MADE\n",
		EBPFOS_SOURCE_COMPONENT_ID, EBPFOS_SOURCE_COMPONENT_EXPORTS,
		EBPFOS_SOURCE_COMPONENT_VECTORS, EBPFOS_SOURCE_COMPONENT_VECTORS,
		old_id, target.prog_id,
		EBPFOS_SOURCE_COMPONENT_CALL_INTERFACE_SHA256,
		EBPFOS_SOURCE_COMPONENT_OBJECT_SHA256,
		EBPFOS_SOURCE_COMPONENT_LOAD_IMAGE_SHA256))
		goto out;
	result = 0;
out:
	free(publisher_sig);
	free(successor_publisher_sig);
	free(caller_sig);
	meta_close(&caller);
	meta_close(&successor_publisher);
	meta_close(&publisher);
	ebpfos_admitted_component_close(&source);
	ebpfos_admitted_component_close(&target);
	ebpfos_admitted_component_close(&failed);
	ebpfos_package_close(package);
	if (control >= 0)
		close(control);
	if (result)
		fprintf(stderr,
			"EBPFOS_SOURCE_COMPONENT_PORTAL_FAIL stage=%s errno=%d\n",
			stage, errno);
	return result;
}
#endif

#ifdef EBPFOS_EXECUTOR_ROOT_HAS_SOURCE_STATE
static int source_state_portal_focused(void)
{
	static const struct ebpfos_package_expectation expectation = {
		.profile = "fault-test",
		.realm_id = "44306f2b7acc4442b4ea2e690c9e18d5",
		.root_bundle_id = "file-provider-fault-test-root-v1",
		.kernel_abi_sha256 =
			"sha256:30fc0136de419c62cf4a21257c2188d382af4b02a1506865889a8089803df83b",
	};
	struct ebpfos_admitted_component source = {}, target = {}, failed = {};
	struct ebpfos_executor_root_call publish_in, publish_out;
	struct ebpfos_component_desc_v1 publisher_desc, successor_publisher_desc;
	struct ebpfos_component_desc_v1 caller_desc;
	struct meta_image publisher = {}, successor_publisher = {}, caller = {};
	struct ebpfos_package *package = NULL;
	void *publisher_sig = NULL, *successor_publisher_sig = NULL;
	void *caller_sig = NULL;
	size_t publisher_sig_size = 0, successor_publisher_sig_size = 0;
	size_t caller_sig_size = 0;
	uint32_t old_prog_id = 0, old_map_id = 0;
	uint32_t failed_prog_id = 0, failed_map_id = 0;
	unsigned int index;
	const char *stage = "initialize";
	int control = -1, result = 1;

	source.admission_fd = source.prog_fd = source.map_fd = -1;
	target.admission_fd = target.prog_fd = target.map_fd = -1;
	failed.admission_fd = failed.prog_fd = failed.map_fd = -1;
	publisher.admission_fd = publisher.prog_fd = publisher.map_fd = -1;
	successor_publisher.admission_fd = successor_publisher.prog_fd =
		-1;
	caller.admission_fd = caller.prog_fd = caller.map_fd = -1;
	stage = "open-control";
	control = open(CONTROL_PATH, O_RDWR | O_CLOEXEC);
	if (control < 0)
		goto out;
	stage = "package-open";
	if (ebpfos_package_open(PACKAGE_PATH, &expectation, &package) ||
	    ebpfos_package_verify(package, 1) ||
	    ebpfos_package_activate_policy(package, control, 1) ||
	    ebpfos_package_activate_policy(package, control, 2))
		goto out;
	stage = "meta-load";
	if (meta_load("source-state-publisher", 0, &publisher,
		      &publisher_desc, &publisher_sig, &publisher_sig_size) ||
	    meta_seal(control, &publisher, &publisher_desc, publisher_sig,
		      publisher_sig_size) ||
	    meta_load("source-state-successor-publisher", 0,
		      &successor_publisher, &successor_publisher_desc,
		      &successor_publisher_sig, &successor_publisher_sig_size) ||
	    meta_seal(control, &successor_publisher, &successor_publisher_desc,
		      successor_publisher_sig, successor_publisher_sig_size) ||
	    meta_load("source-state-caller", 0, &caller, &caller_desc,
		      &caller_sig, &caller_sig_size) ||
	    meta_seal(control, &caller, &caller_desc, caller_sig, caller_sig_size))
		goto out;
	stage = "source-load";
	if (source_state_provider_load(control, 0, &source) ||
	    !digest_matches(source.map_digest, EBPFOS_SOURCE_STATE_INITIAL_SHA256))
		goto out;
	old_prog_id = source.prog_id;
	old_map_id = source.map_id;
	stage = "publish-epoch-1";
	source_state_publish_call(&publish_in, 0, 1, &source, 0);
	if (run_meta(&publisher, &publish_in, &publish_out, 0))
		goto out;
	stage = "epoch-1-vectors";
	for (index = 0; index < EBPFOS_SOURCE_STATE_VECTOR_COUNT; index++)
		if (run_source_state_caller(
			    &caller, &ebpfos_source_state_vectors[index], 1,
			    source.prog_id))
			goto out;
	stage = "method-mismatch";
	if (source_state_wrong_method(&caller))
		goto out;
	stage = "rollback-load";
	if (source_state_provider_load(control, 1, &failed))
		goto out;
	failed_prog_id = failed.prog_id;
	failed_map_id = failed.map_id;
	source_state_publish_call(&publish_in, 1, 2, &failed,
		EBPFOS_EXECUTOR_ROOT_F_TEST_FAIL_AFTER_STAGE);
	stage = "rollback-publish";
	if (run_meta(&successor_publisher, &publish_in, &publish_out,
		     -ECANCELED) ||
	    admission_state(control, &failed, EBPFOS_ADMISSION_BURNED))
		goto out;
	ebpfos_admitted_component_close(&failed);
	if (wait_retired(failed_prog_id, 1) || wait_retired(failed_map_id, 0))
		goto out;
	stage = "rollback-call";
	if (run_source_state_caller(
		    &caller, &ebpfos_source_state_vectors[0], 1, source.prog_id))
		goto out;
	stage = "successor-load";
	if (source_state_provider_load(control, 1, &target) ||
	    !digest_matches(target.map_digest, EBPFOS_SOURCE_STATE_INITIAL_SHA256) ||
	    memcmp(source.map_digest, target.map_digest, sizeof(source.map_digest)) ||
	    source.map_id == target.map_id)
		goto out;
	stage = "publish-epoch-2";
	source_state_publish_call(&publish_in, 1, 2, &target, 0);
	if (run_meta(&successor_publisher, &publish_in, &publish_out, 0))
		goto out;
	stage = "epoch-2-vectors";
	for (index = 0; index < EBPFOS_SOURCE_STATE_VECTOR_COUNT; index++)
		if (run_source_state_caller(
			    &caller, &ebpfos_source_state_vectors[index], 2,
			    target.prog_id))
			goto out;
	ebpfos_admitted_component_close(&source);
	stage = "old-retirement";
	if (wait_retired(old_prog_id, 1) || wait_retired(old_map_id, 0))
		goto out;
	stage = "emit-marker";
	if (emit_atomic_marker(
		"EBPFOS_SOURCE_STATE_PORTAL_PASS component=%s global=byte_rev_table source=LLVM_BOUND provider=canonical-bpf caller=canonical-bpf arena_bytes=%u vectors_pre=%u vectors_post=%u epoch=1->2 old_prog_id=%u old_map_id=%u new_prog_id=%u new_map_id=%u provider_image=%s caller_image=%s alpha=%s rollback=BURNED:1 failed_prog_id=RETIRED:1 failed_map_id=RETIRED:1 old_prog_id_retired=1 old_map_id_retired=1 method_mismatch=EINVAL instance_replacement=SAME_IMAGE_AND_STATE concurrent_calls=NOT_TESTED context=SLEEPABLE_ONLY native_fallback=0 roles_closed=0 hardware_root_claim=NOT_MADE\n",
		EBPFOS_SOURCE_STATE_COMPONENT_ID, EBPFOS_SOURCE_STATE_BYTES,
		EBPFOS_SOURCE_STATE_VECTOR_COUNT, EBPFOS_SOURCE_STATE_VECTOR_COUNT,
		old_prog_id, old_map_id, target.prog_id, target.map_id,
		EBPFOS_EXECUTOR_SOURCE_STATE_PROVIDER_LOAD_IMAGE_SHA256,
		EBPFOS_EXECUTOR_SOURCE_STATE_CALLER_LOAD_IMAGE_SHA256,
		EBPFOS_SOURCE_STATE_INITIAL_SHA256))
		goto out;
	result = 0;
out:
	free(publisher_sig);
	free(successor_publisher_sig);
	free(caller_sig);
	meta_close(&caller);
	meta_close(&successor_publisher);
	meta_close(&publisher);
	ebpfos_admitted_component_close(&source);
	ebpfos_admitted_component_close(&target);
	ebpfos_admitted_component_close(&failed);
	ebpfos_package_close(package);
	if (control >= 0)
		close(control);
	if (result)
		fprintf(stderr, "EBPFOS_SOURCE_STATE_PORTAL_FAIL stage=%s errno=%d\n",
			stage, errno);
	return result;
}
#endif

static int hardware_root_focused(void)
{
	static const struct ebpfos_package_expectation expectation = {
		.profile = "fault-test",
		.realm_id = "44306f2b7acc4442b4ea2e690c9e18d5",
		.root_bundle_id = "file-provider-fault-test-root-v1",
		.kernel_abi_sha256 =
			"sha256:30fc0136de419c62cf4a21257c2188d382af4b02a1506865889a8089803df83b",
	};
	struct ebpfos_admitted_component
		source[EBPFOS_HARDWARE_ROOT_ROLE_COUNT];
	struct ebpfos_admitted_component
		target[EBPFOS_HARDWARE_ROOT_ROLE_COUNT];
	struct ebpfos_admitted_component
		failed[EBPFOS_HARDWARE_ROOT_ROLE_COUNT];
	struct ebpfos_executor_root_call publish_in, publish_out;
	struct ebpfos_component_import_test_ctx call_in, call_out;
	struct ebpfos_component_desc_v1 publisher_desc;
	struct ebpfos_component_desc_v1 successor_publisher_desc, caller_desc;
	struct meta_image publisher, successor_publisher, caller;
	struct ebpfos_package *package = NULL;
	void *publisher_sig = NULL, *successor_publisher_sig = NULL;
	void *caller_sig = NULL;
	size_t publisher_sig_size = 0, successor_publisher_sig_size = 0;
	size_t caller_sig_size = 0;
	uint64_t expected_values[EBPFOS_HARDWARE_ROOT_ROLE_COUNT] = {};
	uint32_t source_ids[EBPFOS_HARDWARE_ROOT_ROLE_COUNT] = {};
	uint32_t target_ids[EBPFOS_HARDWARE_ROOT_ROLE_COUNT] = {};
	uint32_t failed_ids[EBPFOS_HARDWARE_ROOT_ROLE_COUNT] = {};
	uint32_t jited_sizes[EBPFOS_HARDWARE_ROOT_ROLE_COUNT] = {};
	uint32_t total_reads = 0, total_writes = 0, total_jited = 0;
	const char *stage = "initialize";
	unsigned int index;
	int control = -1, result = 1;

	memset(source, 0, sizeof(source));
	memset(target, 0, sizeof(target));
	memset(failed, 0, sizeof(failed));
	for (index = 0; index < EBPFOS_HARDWARE_ROOT_ROLE_COUNT; index++) {
		source[index].admission_fd = source[index].prog_fd =
			source[index].map_fd = -1;
		target[index].admission_fd = target[index].prog_fd =
			target[index].map_fd = -1;
		failed[index].admission_fd = failed[index].prog_fd =
			failed[index].map_fd = -1;
	}
	memset(&publisher, 0, sizeof(publisher));
	memset(&successor_publisher, 0, sizeof(successor_publisher));
	memset(&caller, 0, sizeof(caller));
	publisher.admission_fd = publisher.prog_fd = publisher.map_fd = -1;
	successor_publisher.admission_fd = successor_publisher.prog_fd =
		successor_publisher.map_fd = -1;
	caller.admission_fd = caller.prog_fd = caller.map_fd = -1;

	stage = "open-control";
	control = open(CONTROL_PATH, O_RDWR | O_CLOEXEC);
	if (control < 0)
		goto out;
	stage = "package-open";
	if (ebpfos_package_open(PACKAGE_PATH, &expectation, &package) ||
	    ebpfos_package_verify(package, 1) ||
	    ebpfos_package_activate_policy(package, control, 1) ||
	    ebpfos_package_activate_policy(package, control, 2))
		goto out;
	stage = "publisher-load-seal";
	if (meta_load("hardware-root-publisher", 0, &publisher,
		      &publisher_desc, &publisher_sig, &publisher_sig_size) ||
	    meta_seal(control, &publisher, &publisher_desc, publisher_sig,
		      publisher_sig_size))
		goto out;
	stage = "successor-publisher-load-seal";
	if (meta_load("hardware-root-successor-publisher", 0,
		      &successor_publisher, &successor_publisher_desc,
		      &successor_publisher_sig,
		      &successor_publisher_sig_size) ||
	    meta_seal(control, &successor_publisher,
		      &successor_publisher_desc, successor_publisher_sig,
		      successor_publisher_sig_size))
		goto out;
	stage = "caller-load-seal";
	if (meta_load("hardware-root-caller", 0, &caller, &caller_desc,
		      &caller_sig, &caller_sig_size) ||
	    meta_seal(control, &caller, &caller_desc, caller_sig,
		      caller_sig_size))
		goto out;
	stage = "kprog-domain-negatives";
	if (hardware_root_domain_rejections(&caller))
		goto out;
	puts("EBPFOS_HARDWARE_ROOT_DOMAIN_PASS executor_root_meta_kfuncs=ALLOWED koperation_unflagged=ENOENT koperation_provider=ENOENT koperation_meta=ENOENT component_non_koperation=EACCES");
	stage = "source-load-seal";
	for (index = 0; index < EBPFOS_HARDWARE_ROOT_ROLE_COUNT; index++) {
		const struct ebpfos_hardware_root_runtime_role *role =
			&ebpfos_hardware_root_runtime_roles[index];

		if (hardware_root_provider_load(control, index, 0, &source[index]) ||
		    hardware_root_jit_audit(source[index].prog_fd, role,
					&jited_sizes[index]))
			goto out;
		source_ids[index] = source[index].prog_id;
		total_reads += role->expected_machine_reads;
		total_writes += role->expected_machine_writes;
		total_jited += jited_sizes[index];
	}
	stage = "publish-epoch-1";
	hardware_root_publish_call(&publish_in, 0, 1, source, 0);
	if (run_meta(&publisher, &publish_in, &publish_out, 0))
		goto out;
	stage = "trusted-machine-state-oracle";
	for (index = 0; index < EBPFOS_HARDWARE_ROOT_ROLE_COUNT; index++)
		if (hardware_root_expected_value(
				control, &ebpfos_hardware_root_runtime_roles[index],
				&expected_values[index]) || !expected_values[index])
			goto out;
	stage = "privileged-call-epoch-1";
	for (index = 0; index < EBPFOS_HARDWARE_ROOT_ROLE_COUNT; index++) {
		hardware_root_import_call(&call_in, 1, expected_values[index], index);
		if (run_component_import(&caller, &call_in, &call_out, 0) ||
		    hardware_root_output_exact(&call_out, expected_values[index], 1,
					       source[index].prog_id))
			goto out;
	}
	stage = "wrong-machine-state-pre-effect";
	for (index = 0; index < EBPFOS_HARDWARE_ROOT_ROLE_COUNT; index++) {
		hardware_root_import_call(&call_in, 1, expected_values[index] ^ 1,
					  index);
		if (run_component_import(&caller, &call_in, &call_out, 0) ||
		    call_out.portal.observed_epoch != 1 ||
		    call_out.portal.provider_prog_id != source[index].prog_id ||
		    call_out.portal.provider_status ||
		    call_out.portal.context.status != -ESTALE ||
		    call_out.portal.context.output_size)
			goto out;
	}
	stage = "rollback-candidate-load";
	for (index = 0; index < EBPFOS_HARDWARE_ROOT_ROLE_COUNT; index++) {
		if (hardware_root_provider_load(control, index, 1, &failed[index]))
			goto out;
		failed_ids[index] = failed[index].prog_id;
	}
	hardware_root_publish_call(
		&publish_in, 1, 2, failed,
		EBPFOS_EXECUTOR_ROOT_F_TEST_FAIL_AFTER_STAGE);
	stage = "rollback-publish";
	if (run_meta(&successor_publisher, &publish_in, &publish_out,
		     -ECANCELED))
		goto out;
	for (index = 0; index < EBPFOS_HARDWARE_ROOT_ROLE_COUNT; index++) {
		if (admission_state(control, &failed[index],
				    EBPFOS_ADMISSION_BURNED))
			goto out;
		ebpfos_admitted_component_close(&failed[index]);
		if (wait_retired(failed_ids[index], 1))
			goto out;
	}
	stage = "rollback-old-call";
	for (index = 0; index < EBPFOS_HARDWARE_ROOT_ROLE_COUNT; index++) {
		hardware_root_import_call(&call_in, 1, expected_values[index], index);
		if (run_component_import(&caller, &call_in, &call_out, 0) ||
		    hardware_root_output_exact(&call_out, expected_values[index], 1,
					       source[index].prog_id))
			goto out;
	}
	stage = "target-load-seal";
	for (index = 0; index < EBPFOS_HARDWARE_ROOT_ROLE_COUNT; index++) {
		if (hardware_root_provider_load(control, index, 1, &target[index]))
			goto out;
		target_ids[index] = target[index].prog_id;
	}
	stage = "publish-epoch-2";
	hardware_root_publish_call(&publish_in, 1, 2, target, 0);
	if (run_meta(&successor_publisher, &publish_in, &publish_out, 0))
		goto out;
	stage = "privileged-call-epoch-2";
	for (index = 0; index < EBPFOS_HARDWARE_ROOT_ROLE_COUNT; index++) {
		hardware_root_import_call(&call_in, 2, expected_values[index], index);
		if (run_component_import(&caller, &call_in, &call_out, 0) ||
		    hardware_root_output_exact(&call_out, expected_values[index], 2,
					       target[index].prog_id))
			goto out;
	}
	for (index = 0; index < EBPFOS_HARDWARE_ROOT_ROLE_COUNT; index++) {
		ebpfos_admitted_component_close(&source[index]);
		if (wait_retired(source_ids[index], 1))
			goto out;
	}
	stage = "emit-pass-marker";
	for (index = 0; index < EBPFOS_HARDWARE_ROOT_ROLE_COUNT; index++) {
		const struct ebpfos_hardware_root_runtime_role *role =
			&ebpfos_hardware_root_runtime_roles[index];

		if (emit_atomic_marker(
			"EBPFOS_HARDWARE_ROOT_ROLE_PASS index=%u control_register=cr%u semantic_sha256=%s semantic_set_sha256=%s load_image_sha256=%s capability=0x%llx effect=0x%llx old_prog_id=%u new_prog_id=%u machine_reads=%u machine_writes=%u jited_bytes=%u output=EXACT\n",
			index, role->control_register, role->semantic_sha256,
			role->semantic_set_sha256,
			role->load_image_sha256,
			(unsigned long long)role->capability_mask,
			(unsigned long long)role->effect_mask, source_ids[index],
			target_ids[index], role->expected_machine_reads,
			role->expected_machine_writes, jited_sizes[index]))
			goto out;
	}
	if (emit_atomic_marker(
		"EBPFOS_HARDWARE_ROOT_TRANSACTION_PASS table=DECLARATIVE transaction=EXECUTOR_ROOT_RCU_BUNDLE verifier=ADMITTED roles=%u atomic_role_set=%u epoch=1->2 privileged_effects=CR3_SAME_ROOT_WRITE,CR3_ROOT_OBSERVE,CR4_CONTROL_OBSERVE machine_reads=%u machine_writes=%u jited_bytes=%u machine_state_before_after=EXACT wrong_state=3xESTALE_PRE_EFFECT rollback=BURNED:%u candidate_retired=%u old_retired=%u publication=ONE_EPOCH instance_replacement=SAME_IMAGES native_fallback=0 execution_proof_complete=false roles_closed=0 hardware_root_claim=NOT_MADE context=SLEEPABLE_ONLY irq=REQUIRED_UNIMPLEMENTED dma=REQUIRED_UNIMPLEMENTED device=REQUIRED_UNIMPLEMENTED\n",
		EBPFOS_HARDWARE_ROOT_ROLE_COUNT,
		EBPFOS_HARDWARE_ROOT_ROLE_COUNT, total_reads, total_writes,
		total_jited, EBPFOS_HARDWARE_ROOT_ROLE_COUNT,
		EBPFOS_HARDWARE_ROOT_ROLE_COUNT,
		EBPFOS_HARDWARE_ROOT_ROLE_COUNT))
		goto out;
	result = 0;
out:
	free(publisher_sig);
	free(successor_publisher_sig);
	free(caller_sig);
	meta_close(&caller);
	meta_close(&successor_publisher);
	meta_close(&publisher);
	for (index = 0; index < EBPFOS_HARDWARE_ROOT_ROLE_COUNT; index++) {
		ebpfos_admitted_component_close(&source[index]);
		ebpfos_admitted_component_close(&target[index]);
		ebpfos_admitted_component_close(&failed[index]);
	}
	ebpfos_package_close(package);
	if (control >= 0)
		close(control);
	if (result) {
		fprintf(stderr, "EBPFOS_HARDWARE_ROOT_FAIL stage=%s errno=%d\n",
			stage, errno);
		perror("hardware-root focused gate");
	}
	return result;
}

#ifdef EBPFOS_EXECUTOR_ROOT_HAS_SOURCE_GRAPH
static int source_graph_portal_focused(void)
{
	static const struct ebpfos_package_expectation expectation = {
		.profile = "fault-test",
		.realm_id = "44306f2b7acc4442b4ea2e690c9e18d5",
		.root_bundle_id = "file-provider-fault-test-root-v1",
		.kernel_abi_sha256 =
			"sha256:30fc0136de419c62cf4a21257c2188d382af4b02a1506865889a8089803df83b",
	};
	struct ebpfos_admitted_component source = {}, target = {}, failed = {};
	struct ebpfos_executor_root_call publish_in, publish_out;
	struct ebpfos_component_desc_v1 publisher_desc, successor_publisher_desc;
	struct ebpfos_component_desc_v1 caller_desc;
	struct meta_image publisher = {}, successor_publisher = {}, caller = {};
	struct source_graph_reader_state readers = {};
	struct source_graph_reader_arg reader_args[PORTAL_READER_THREADS];
	pthread_t reader_threads[PORTAL_READER_THREADS];
	struct ebpfos_package *package = NULL;
	void *publisher_sig = NULL, *successor_publisher_sig = NULL;
	void *caller_sig = NULL;
	size_t publisher_sig_size = 0, successor_publisher_sig_size = 0;
	size_t caller_sig_size = 0;
	uint32_t old_id = 0, failed_id = 0;
	uint32_t old_active_before = 0, old_active_current_after = 0;
	uint32_t old_active_at_publication = 0, old_active_final = 0;
	uint32_t final_active_at_publication = 0;
	uint64_t old_entries_before = 0, old_entries_after = 0;
	uint64_t old_entries_at_publication = 0, old_entries_drained = 0;
	uint64_t old_entries_final = 0, old_retired_epoch = 0;
	uint64_t final_retired_epoch = 0, final_entries_at_publication = 0;
	uint64_t old_map_rehashes = 0, target_map_rehashes_before = 0;
	uint64_t target_map_rehashes_after = 0, final_old_map_rehashes = 0;
	unsigned int index, threads_started = 0, post_drain_baseline = 0;
	const char *stage = "initialize";
	int control = -1, result = 1, thread_error;

	source.admission_fd = source.prog_fd = source.map_fd = -1;
	target.admission_fd = target.prog_fd = target.map_fd = -1;
	failed.admission_fd = failed.prog_fd = failed.map_fd = -1;
	publisher.admission_fd = publisher.prog_fd = publisher.map_fd = -1;
	successor_publisher.admission_fd = successor_publisher.prog_fd =
		successor_publisher.map_fd = -1;
	caller.admission_fd = caller.prog_fd = caller.map_fd = -1;
	stage = "open-control";
	control = open(CONTROL_PATH, O_RDWR | O_CLOEXEC);
	if (control < 0)
		goto out;
	stage = "package-open";
	if (ebpfos_package_open(PACKAGE_PATH, &expectation, &package) ||
	    ebpfos_package_verify(package, 1) ||
	    ebpfos_package_activate_policy(package, control, 1) ||
	    ebpfos_package_activate_policy(package, control, 2))
		goto out;
	stage = "meta-load";
	if (meta_load("source-graph-publisher", 0, &publisher,
		      &publisher_desc, &publisher_sig, &publisher_sig_size) ||
	    meta_seal(control, &publisher, &publisher_desc, publisher_sig,
		      publisher_sig_size) ||
	    meta_load("source-graph-successor-publisher", 0,
		      &successor_publisher, &successor_publisher_desc,
		      &successor_publisher_sig, &successor_publisher_sig_size) ||
	    meta_seal(control, &successor_publisher, &successor_publisher_desc,
		      successor_publisher_sig, successor_publisher_sig_size) ||
	    meta_load("source-graph-caller", 0, &caller, &caller_desc,
		      &caller_sig, &caller_sig_size) ||
	    meta_seal(control, &caller, &caller_desc, caller_sig,
		      caller_sig_size))
		goto out;
	stage = "provider-load";
	if (source_graph_provider_load(control, 0, &source))
		goto out;
	old_id = source.prog_id;
	stage = "publish-epoch-1";
	source_graph_publish_call(&publish_in, 0, 1, &source, 0);
	if (run_meta(&publisher, &publish_in, &publish_out, 0))
		goto out;
	stage = "epoch-1-vectors";
	for (index = 0; index < EBPFOS_SOURCE_GRAPH_VECTOR_COUNT; index++)
		if (run_source_graph_caller(
			    &caller, &ebpfos_source_graph_vectors[index], 1,
			    source.prog_id))
			goto out;
	stage = "method-mismatch";
	if (source_graph_wrong_method(&caller))
		goto out;
	stage = "rollback-load";
	if (source_graph_provider_load(control, 1, &failed))
		goto out;
	failed_id = failed.prog_id;
	source_graph_publish_call(&publish_in, 1, 2, &failed,
		EBPFOS_EXECUTOR_ROOT_F_TEST_FAIL_AFTER_STAGE);
	stage = "rollback-publish";
	if (run_meta(&successor_publisher, &publish_in, &publish_out,
		     -ECANCELED) ||
	    admission_state(control, &failed, EBPFOS_ADMISSION_BURNED))
		goto out;
	ebpfos_admitted_component_close(&failed);
	if (wait_retired(failed_id, 1))
		goto out;
	stage = "rollback-call";
	if (run_source_graph_caller(
		    &caller, &ebpfos_source_graph_vectors[0], 1, source.prog_id))
		goto out;
	stage = "successor-load";
	if (source_graph_provider_load(control, 1, &target))
		goto out;
	readers.caller = &caller;
	readers.vector = &ebpfos_source_graph_vectors[0];
	readers.old_prog_id = source.prog_id;
	readers.new_prog_id = target.prog_id;
	stage = "publisher-affinity";
	if (portal_pin_publisher())
		goto out;
	stage = "reader-create";
	for (index = 0; index < PORTAL_READER_THREADS; index++) {
		reader_args[index].state = &readers;
		reader_args[index].cpu = index + 1;
		thread_error = pthread_create(&reader_threads[index], NULL,
					      source_graph_reader_worker,
					      &reader_args[index]);
		if (thread_error) {
			errno = thread_error;
			goto out;
		}
		threads_started++;
	}
	stage = "reader-affinity";
	if (wait_source_graph_affinity(&readers))
		goto out;
	stage = "pre-call-count";
	if (wait_count(&readers.pre))
		goto out;
	stage = "old-active";
	if (wait_active_nonzero(control, &source, &old_active_before,
				&old_entries_before))
		goto out;
	stage = "target-rehash-before";
	if (admission_map_rehashes(control, &target,
				   &target_map_rehashes_before) ||
	    target_map_rehashes_before) {
		errno = EPROTO;
		goto out;
	}
	stage = "publish-epoch-2";
	source_graph_publish_call(&publish_in, 1, 2, &target, 0);
	if (run_meta(&successor_publisher, &publish_in, &publish_out, 0))
		goto out;
	stage = "publication-fence";
	if (admission_runtime(control, &source, &old_active_current_after,
			      &old_entries_after, &old_retired_epoch,
			      &old_entries_at_publication,
			      &old_active_at_publication, &old_map_rehashes) ||
	    old_retired_epoch != 2 || !old_active_at_publication ||
	    old_entries_after != old_entries_at_publication ||
	    old_map_rehashes ||
	    admission_map_rehashes(control, &target, &target_map_rehashes_after) ||
	    target_map_rehashes_after) {
		errno = EPROTO;
		goto out;
	}
	stage = "post-call-count";
	if (wait_count(&readers.post))
		goto out;
	stage = "old-drain";
	if (wait_old_drained(control, &source, &old_entries_drained))
		goto out;
	post_drain_baseline = atomic_load(&readers.post);
	stage = "post-drain-new-calls";
	if (wait_count_delta(&readers.post, post_drain_baseline))
		goto out;
	atomic_store(&readers.stop, 1);
	stage = "reader-join";
	for (index = 0; index < threads_started; index++) {
		thread_error = pthread_join(reader_threads[index], NULL);
		if (thread_error) {
			errno = thread_error;
			goto out;
		}
	}
	threads_started = 0;
	stage = "final-counters";
	if (admission_runtime(control, &source, &old_active_final,
			      &old_entries_final, &final_retired_epoch,
			      &final_entries_at_publication,
			      &final_active_at_publication,
			      &final_old_map_rehashes) ||
	    atomic_load(&readers.mixed) || atomic_load(&readers.errors) ||
	    !atomic_load(&readers.pre) || !atomic_load(&readers.post) ||
	    old_active_final || old_entries_final != old_entries_drained ||
	    old_entries_final != old_entries_at_publication ||
	    final_retired_epoch != old_retired_epoch ||
	    final_entries_at_publication != old_entries_at_publication ||
	    final_active_at_publication != old_active_at_publication ||
	    final_old_map_rehashes != old_map_rehashes) {
		errno = EPROTO;
		goto out;
	}
	stage = "epoch-2-vectors";
	for (index = 0; index < EBPFOS_SOURCE_GRAPH_VECTOR_COUNT; index++)
		if (run_source_graph_caller(
			    &caller, &ebpfos_source_graph_vectors[index], 2,
			    target.prog_id))
			goto out;
	ebpfos_admitted_component_close(&source);
	stage = "old-retirement";
	if (wait_retired(old_id, 1))
		goto out;
	stage = "emit-marker";
	if (emit_atomic_marker(
		"EBPFOS_SOURCE_GRAPH_PORTAL_PASS graph=%s tus=2 import=LLVM_DISCOVERED provider=canonical-bpf caller=canonical-bpf vectors_pre=%u vectors_post=%u epoch=1->2 old_prog_id=%u new_prog_id=%u provider_image=%s caller_image=%s alpha=EXACT rollback=BURNED:1 failed_id=RETIRED:1 old_id=RETIRED:1 method_mismatch=EINVAL instance_replacement=SAME_IMAGE concurrent_pre=%u concurrent_post=%u active_before=%u active_at_publication=%u entries_at_publication=%llu entries_final=%llu old_reentry=0 mixed=0 errors=0 hold_iterations=%u topology=publisher-cpu0,workers-cpu1-3 context=SLEEPABLE_ONLY native_fallback=0 roles_closed=0 hardware_root_claim=NOT_MADE\n",
		EBPFOS_SOURCE_GRAPH_ID, EBPFOS_SOURCE_GRAPH_VECTOR_COUNT,
		EBPFOS_SOURCE_GRAPH_VECTOR_COUNT, old_id, target.prog_id,
		EBPFOS_SOURCE_GRAPH_PROVIDER_LOAD_IMAGE_SHA256,
		EBPFOS_SOURCE_GRAPH_CALLER_LOAD_IMAGE_SHA256,
		atomic_load(&readers.pre), atomic_load(&readers.post),
		old_active_before, old_active_at_publication,
		(unsigned long long)old_entries_at_publication,
		(unsigned long long)old_entries_final,
		EBPFOS_SOURCE_GRAPH_TEST_HOLD_ITERATIONS))
		goto out;
	result = 0;
out:
	if (threads_started) {
		atomic_store(&readers.stop, 1);
		for (index = 0; index < threads_started; index++)
			pthread_join(reader_threads[index], NULL);
	}
	free(publisher_sig);
	free(successor_publisher_sig);
	free(caller_sig);
	meta_close(&caller);
	meta_close(&successor_publisher);
	meta_close(&publisher);
	ebpfos_admitted_component_close(&source);
	ebpfos_admitted_component_close(&target);
	ebpfos_admitted_component_close(&failed);
	ebpfos_package_close(package);
	if (control >= 0)
		close(control);
	if (result)
		fprintf(stderr, "EBPFOS_SOURCE_GRAPH_PORTAL_FAIL stage=%s errno=%d\n",
			stage, errno);
	return result;
}
#endif

int main(int argc, char **argv)
{
	static const struct ebpfos_package_expectation expectation = {
		.profile = "fault-test",
		.realm_id = "44306f2b7acc4442b4ea2e690c9e18d5",
		.root_bundle_id = "file-provider-fault-test-root-v1",
		.kernel_abi_sha256 =
			"sha256:30fc0136de419c62cf4a21257c2188d382af4b02a1506865889a8089803df83b",
	};
	struct ebpfos_admitted_component source[2], target[2], failed[2], mutant[2];
	struct ebpfos_admitted_component portal_failed[2], portal_target[2];
	struct ebpfos_admitted_component rotation_target[2];
	struct ebpfos_executor_root_snapshot source_expected, target_expected, observed;
	struct ebpfos_executor_root_snapshot portal_target_expected;
	struct ebpfos_executor_root_snapshot rotation_expected;
	struct ebpfos_component_desc_v1 source_desc, target_desc, amplification_desc;
	struct ebpfos_component_desc_v1 caller_desc, wrong_abi_desc;
	struct ebpfos_component_desc_v1 wrong_context_desc, wrong_schema_desc;
	struct ebpfos_component_desc_v1 wrong_contract_desc, rotation_desc;
	struct ebpfos_component_desc_v1 rotation_caller_desc;
	struct meta_image source_meta, target_meta, amplification_meta, wrong_map;
	struct meta_image portal_v1_meta, portal_v2_meta;
	struct meta_image rotation_meta, rotation_caller_meta;
	struct meta_image caller_meta, wrong_abi_meta, wrong_context_meta;
	struct meta_image wrong_schema_meta, wrong_contract_meta;
	struct ebpfos_executor_root_call input, output;
	struct ebpfos_executor_import_test_ctx import_input, import_output;
	struct ebpfos_package *package = NULL;
	struct reader_state readers = {};
	struct portal_reader_state portal_readers = {};
	pthread_t threads[READER_THREADS];
	struct portal_reader_arg portal_args[PORTAL_READER_THREADS];
	void *source_sig = NULL, *target_sig = NULL, *amplification_sig = NULL;
	void *wrong_sig = NULL, *caller_sig = NULL, *wrong_abi_sig = NULL;
	void *wrong_context_sig = NULL, *wrong_schema_sig = NULL;
	void *wrong_contract_sig = NULL;
	void *portal_v1_sig = NULL, *portal_v2_sig = NULL;
	void *rotation_sig = NULL, *rotation_caller_sig = NULL;
	size_t source_sig_size = 0, target_sig_size = 0, amplification_sig_size = 0;
	size_t wrong_sig_size = 0;
	size_t caller_sig_size = 0, wrong_abi_sig_size = 0;
	size_t wrong_context_sig_size = 0, wrong_schema_sig_size = 0;
	size_t wrong_contract_sig_size = 0;
	size_t portal_v1_sig_size = 0, portal_v2_sig_size = 0;
	size_t rotation_sig_size = 0, rotation_caller_sig_size = 0;
	unsigned int index;
	uint32_t old_active_before = 0, old_active_current_after = 0;
	uint32_t old_active_after = 0;
	uint32_t old_active_final = 0;
	uint64_t old_entries_before = 0, old_entries_after = 0;
	uint64_t old_entries_at_publication = 0;
	uint64_t old_entries_drained = 0, old_entries_final = 0;
	uint64_t rotation_old_entries_before = 0, rotation_old_entries_after = 0;
	uint64_t rotation_ignored_epoch, rotation_ignored_entries_at_publication;
	uint32_t rotation_old_active_before = 0, rotation_old_active_after = 0;
	uint32_t rotation_ignored_active_at_publication;
	uint64_t old_retired_epoch = 0, final_retired_epoch = 0;
	uint64_t final_entries_at_publication = 0;
	uint64_t old_map_rehashes = 0, final_old_map_rehashes = 0;
	uint64_t target_map_rehashes_before = 0, target_map_rehashes_after = 0;
	uint32_t final_active_at_publication = 0;
	unsigned int post_drain_baseline;
	int atomic_failures = 0;
	int control = -1;
	int failures = 0;
	int thread_error;

	if (argc == 2 && !strcmp(argv[1], "--component-call-focused"))
		return component_call_focused();
#ifdef EBPFOS_EXECUTOR_ROOT_HAS_SOURCE_COMPONENT
	if (argc == 2 && !strcmp(argv[1], "--source-component-focused"))
		return source_component_portal_focused();
#endif
#ifdef EBPFOS_EXECUTOR_ROOT_HAS_SOURCE_GRAPH
	if (argc == 2 && !strcmp(argv[1], "--source-graph-focused"))
		return source_graph_portal_focused();
#endif
#ifdef EBPFOS_EXECUTOR_ROOT_HAS_SOURCE_STATE
	if (argc == 2 && !strcmp(argv[1], "--source-state-focused"))
		return source_state_portal_focused();
#endif
	if (argc == 2 && !strcmp(argv[1], "--hardware-root-focused"))
		return hardware_root_focused();
	if (argc != 1) {
		errno = EINVAL;
		return 1;
	}

	memset(source, 0, sizeof(source));
	memset(target, 0, sizeof(target));
	memset(failed, 0, sizeof(failed));
	memset(mutant, 0, sizeof(mutant));
	memset(portal_failed, 0, sizeof(portal_failed));
	memset(portal_target, 0, sizeof(portal_target));
	memset(rotation_target, 0, sizeof(rotation_target));
	control = open(CONTROL_PATH, O_RDWR | O_CLOEXEC);
	if (control < 0 || ebpfos_package_open(PACKAGE_PATH, &expectation, &package) ||
	    ebpfos_package_verify(package, 1)) {
		perror("executor-root package setup");
		return 1;
	}
	if (seal_pair(package, control, "split-reader", "split-writer", source) ||
	    meta_load("source", 0, &source_meta, &source_desc, &source_sig,
		      &source_sig_size)) {
		perror("executor-root source preparation");
		return 1;
	}
	if (unsealed_rejected(&source_meta)) {
		perror("unsealed root publisher was not rejected");
		failures++;
	} else {
		puts("EBPFOS_EXECUTOR_ROOT_REJECT_PASS case=unsealed-program");
	}
	if (meta_load("source", 1, &wrong_map, &source_desc, &wrong_sig,
		      &wrong_sig_size) ||
	    meta_seal(control, &wrong_map, &source_desc, wrong_sig,
		      wrong_sig_size) == 0) {
		fprintf(stderr, "mutated signed root map was accepted\n");
		failures++;
	} else {
		puts("EBPFOS_EXECUTOR_ROOT_REJECT_PASS case=wrong-map-identity");
	}
	meta_close(&wrong_map);
	free(wrong_sig);
	if (meta_seal(control, &source_meta, &source_desc, source_sig,
		      source_sig_size)) {
		perror("seal source root publisher");
		return 1;
	}
	free(source_sig);
	source_sig = NULL;
	publish_call(&input, 0, 1, source, 0);
	if (run_meta(&source_meta, &input, &output, 0) ||
	    expected_snapshot(control, 1, &source_meta, source, &source_expected) ||
	    memcmp(&output.snapshot, &source_expected, sizeof(source_expected)) ||
	    admission_state(control, &source[0], EBPFOS_ADMISSION_CONSUMED) ||
	    admission_state(control, &source[1], EBPFOS_ADMISSION_CONSUMED)) {
		perror("initial executor-root publication");
		return 1;
	}
	puts("EBPFOS_EXECUTOR_ROOT_SOURCE_PASS epoch=1 roles=2 admission=SIGNED");

	if (meta_load("caller", 0, &caller_meta, &caller_desc, &caller_sig,
		      &caller_sig_size) ||
	    meta_seal(control, &caller_meta, &caller_desc, caller_sig,
		      caller_sig_size)) {
		perror("executor-root import caller admission");
		return 1;
	}
	free(caller_sig);
	caller_sig = NULL;
	errno = 0;
	if (ebpfos_map_update(caller_meta.map_fd, &(uint32_t){0},
			      &(struct ebpfos_executor_import_manifest){}, BPF_ANY) == 0 ||
	    errno != EPERM) {
		fprintf(stderr, "external frozen import-map update was not denied\n");
		return 1;
	}
	import_call(&import_input, EBPFOS_EXECUTOR_IMPORT_ACTION_CALL,
		    EBPFOS_EXECUTOR_ROOT_ROLE_0, 1);
	if (run_import(&caller_meta, &import_input, &import_output, 0) ||
	    import_output.portal.observed_epoch != 1 ||
	    import_output.portal.provider_prog_id != source[0].prog_id ||
	    import_output.portal.provider_status != PORTAL_PROVIDER_STATUS_FAULT_EIO) {
		perror("executor-root synchronous import call");
		return 1;
	}
	import_call(&import_input, EBPFOS_EXECUTOR_IMPORT_ACTION_READ,
		    EBPFOS_EXECUTOR_ROOT_ROLE_0, 1);
	if (run_import(&caller_meta, &import_input, &import_output, -EACCES))
		return 1;
	import_call(&import_input, EBPFOS_EXECUTOR_IMPORT_ACTION_PUBLISH,
		    EBPFOS_EXECUTOR_ROOT_ROLE_0, 1);
	if (run_import(&caller_meta, &import_input, &import_output, -EACCES))
		return 1;
	import_call(&import_input, EBPFOS_EXECUTOR_IMPORT_ACTION_CALL,
		    EBPFOS_EXECUTOR_ROOT_ROLE_0 ^ 0x100, 1);
	if (run_import(&caller_meta, &import_input, &import_output, -ENOENT))
		return 1;
	import_call(&import_input, EBPFOS_EXECUTOR_IMPORT_ACTION_CALL,
		    EBPFOS_EXECUTOR_ROOT_ROLE_0, 2);
	if (run_import(&caller_meta, &import_input, &import_output, -ESTALE))
		return 1;
	if (forbidden_programs_rejected(&caller_meta))
		return 1;
	puts("EBPFOS_EXECUTOR_PORTAL_LOAD_REJECT_PASS helper_mutation_errno=EACCES repeated_map_relocations=ACCEPTED direct_store_errno=EACCES atomic_store_errno=EACCES unknown_map_errno=ENOEXEC provider_recursion_errno=EACCES verifier_log=REQUIRED");
	puts("EBPFOS_EXECUTOR_PORTAL_AUTH_PASS caller=SEALED import_cache=IMMUTABLE_COPY external_update=EPERM bpf_map_mutation=VERIFIER_DENIED caller_read=DENIED caller_publish=DENIED provider_recursion=VERIFIER_REJECTED missing_role=ENOENT stale_epoch=ESTALE");

	if (meta_load("caller-wrong-abi", 0, &wrong_abi_meta, &wrong_abi_desc,
		      &wrong_abi_sig, &wrong_abi_sig_size) ||
	    meta_seal(control, &wrong_abi_meta, &wrong_abi_desc, wrong_abi_sig,
		      wrong_abi_sig_size) ||
	    meta_load("caller-wrong-context", 0, &wrong_context_meta,
		      &wrong_context_desc, &wrong_context_sig,
		      &wrong_context_sig_size) ||
	    meta_seal(control, &wrong_context_meta, &wrong_context_desc,
		      wrong_context_sig, wrong_context_sig_size) ||
	    meta_load("caller-wrong-schema", 0, &wrong_schema_meta,
		      &wrong_schema_desc, &wrong_schema_sig,
		      &wrong_schema_sig_size) ||
	    meta_seal(control, &wrong_schema_meta, &wrong_schema_desc,
		      wrong_schema_sig, wrong_schema_sig_size) ||
	    meta_load("caller-wrong-contract", 0, &wrong_contract_meta,
		      &wrong_contract_desc, &wrong_contract_sig,
		      &wrong_contract_sig_size) ||
	    meta_seal(control, &wrong_contract_meta, &wrong_contract_desc,
		      wrong_contract_sig, wrong_contract_sig_size))
		return 1;
	free(wrong_abi_sig);
	free(wrong_context_sig);
	free(wrong_schema_sig);
	free(wrong_contract_sig);
	import_call(&import_input, EBPFOS_EXECUTOR_IMPORT_ACTION_CALL,
		    EBPFOS_EXECUTOR_ROOT_ROLE_0, 1);
	if (run_import(&wrong_abi_meta, &import_input, &import_output, -EPROTOTYPE) ||
	    run_import(&wrong_context_meta, &import_input, &import_output,
		       -EPROTOTYPE) ||
	    run_import(&wrong_schema_meta, &import_input, &import_output,
		       -EPROTOTYPE) ||
	    run_import(&wrong_contract_meta, &import_input, &import_output,
		       -EPROTOTYPE))
		return 1;
	puts("EBPFOS_EXECUTOR_PORTAL_TYPE_PASS abi=REJECT context=REJECT schema=REJECT contract=REJECT typed_output=NOT_YET_PROVEN status=SEPARATE");

	/* Partial bundle, relabel, and stale inputs are rejected before engagement. */
	if (seal_pair(package, control, "split-reader", "split-writer", mutant))
		return 1;
	publish_call(&input, 1, 2, mutant, 0);
	input.request.roles[1].admission_fd = -1;
	if (run_meta(&source_meta, &input, &output, -EINVAL))
		failures++;
	publish_call(&input, 1, 2, mutant, 0);
	input.request.roles[0].role_type ^= 0x100;
	if (run_meta(&source_meta, &input, &output, -EPROTOTYPE))
		failures++;
	publish_call(&input, 0, 1, mutant, 0);
	if (run_meta(&source_meta, &input, &output, -ESTALE) ||
	    admission_state(control, &mutant[0], EBPFOS_ADMISSION_FRESH) ||
	    admission_state(control, &mutant[1], EBPFOS_ADMISSION_FRESH))
		failures++;
	if (!failures)
		puts("EBPFOS_EXECUTOR_ROOT_REJECT_PASS case=partial-relabel-stale grants=FRESH");
	ebpfos_admitted_component_close(&mutant[0]);
	ebpfos_admitted_component_close(&mutant[1]);

	if (meta_load("amplification", 0, &amplification_meta,
		      &amplification_desc, &amplification_sig,
		      &amplification_sig_size) ||
	    meta_seal(control, &amplification_meta, &amplification_desc,
		      amplification_sig, amplification_sig_size) ||
	    seal_pair(package, control, "split-v2-writer", "split-v2-reader", mutant))
		return 1;
	free(amplification_sig);
	amplification_sig = NULL;
	publish_call(&input, 1, 2, mutant, 0);
	if (run_meta(&amplification_meta, &input, &output, -EACCES) ||
	    admission_state(control, &mutant[0], EBPFOS_ADMISSION_FRESH) ||
	    admission_state(control, &mutant[1], EBPFOS_ADMISSION_FRESH))
		failures++;
	else
		puts("EBPFOS_EXECUTOR_ROOT_REJECT_PASS case=authority-amplification");
	ebpfos_admitted_component_close(&mutant[0]);
	ebpfos_admitted_component_close(&mutant[1]);
	meta_close(&amplification_meta);

	if (meta_load("target", 0, &target_meta, &target_desc, &target_sig,
		      &target_sig_size) ||
	    meta_seal(control, &target_meta, &target_desc, target_sig,
		      target_sig_size) ||
	    seal_pair(package, control, "split-v2-reader", "split-v2-writer", failed))
		return 1;
	free(target_sig);
	target_sig = NULL;
	publish_call(&input, 1, 2, failed,
		     EBPFOS_EXECUTOR_ROOT_F_TEST_FAIL_AFTER_STAGE);
	if (run_meta(&target_meta, &input, &output, -ECANCELED) ||
	    admission_state(control, &failed[0], EBPFOS_ADMISSION_BURNED) ||
	    admission_state(control, &failed[1], EBPFOS_ADMISSION_BURNED) ||
	    read_snapshot(&target_meta, &observed) ||
	    memcmp(&observed, &source_expected, sizeof(observed))) {
		perror("executor-root staged rollback");
		return 1;
	}
	{
		uint32_t ids[4] = { failed[0].prog_id, failed[0].map_id,
				    failed[1].prog_id, failed[1].map_id };
		ebpfos_admitted_component_close(&failed[0]);
		ebpfos_admitted_component_close(&failed[1]);
		if (wait_retired(ids[0], 1) || wait_retired(ids[1], 0) ||
		    wait_retired(ids[2], 1) || wait_retired(ids[3], 0))
			return 1;
	}
	puts("EBPFOS_EXECUTOR_ROOT_ROLLBACK_PASS grants=BURNED epoch=1 ids=RETIRED");
	meta_close(&target_meta);

	if (meta_load("portal-v1", 0, &portal_v1_meta, &target_desc,
		      &portal_v1_sig, &portal_v1_sig_size) ||
	    meta_seal(control, &portal_v1_meta, &target_desc, portal_v1_sig,
		      portal_v1_sig_size) ||
	    portal_provider_pair(control, "portal-v1", target) ||
	    expected_snapshot(control, 2, &portal_v1_meta, target,
			      &target_expected))
		return 1;
	free(portal_v1_sig);
	portal_v1_sig = NULL;
	readers.meta = &portal_v1_meta;
	readers.source = &source_expected;
	readers.target = &target_expected;
	for (index = 0; index < READER_THREADS; index++)
		if (pthread_create(&threads[index], NULL, reader_worker, &readers))
			return 1;
	if (wait_count(&readers.pre))
		return 1;
	publish_call(&input, 1, 2, target, 0);
	if (run_meta(&portal_v1_meta, &input, &output, 0) ||
	    memcmp(&output.snapshot, &target_expected, sizeof(target_expected)) ||
	    wait_count(&readers.post))
		atomic_failures++;
	atomic_store(&readers.stop, 1);
	for (index = 0; index < READER_THREADS; index++)
		pthread_join(threads[index], NULL);
	if (atomic_load(&readers.mixed) || atomic_load(&readers.errors) ||
	    admission_state(control, &target[0], EBPFOS_ADMISSION_CONSUMED) ||
	    admission_state(control, &target[1], EBPFOS_ADMISSION_CONSUMED))
		atomic_failures++;
	if (atomic_failures) {
		failures += atomic_failures;
	} else {
		printf("EBPFOS_EXECUTOR_ROOT_ATOMIC_PASS epoch=1->2 roles=2 pre=%u post=%u mixed=%u errors=%u linearization=RCU_BUNDLE_POINTER\n",
		       atomic_load(&readers.pre), atomic_load(&readers.post),
		       atomic_load(&readers.mixed), atomic_load(&readers.errors));
	}

	{
		unsigned char before[32], after[32];

		import_read(&import_input, 2);
		if (run_import(&caller_meta, &import_input, &import_output, 0) ||
		    import_output.portal.observed_epoch != 2 ||
		    import_output.portal.provider_prog_id != target[0].prog_id ||
		    exact_portal_read(&import_output))
			return 1;
		printf("EBPFOS_EXECUTOR_PORTAL_TYPED_PASS epoch=2 prog_id=%u result=1024 visible_size=1024 payload_sha256=%s\n",
		       target[0].prog_id, EBPFOS_EXECUTOR_PORTAL_READ_DATA_SHA256);
		if (provider_map_digest(target[0].map_fd, before))
			return 1;
		import_call(&import_input, EBPFOS_EXECUTOR_IMPORT_ACTION_CALL,
			    EBPFOS_EXECUTOR_ROOT_ROLE_0, 2);
		import_input.portal.context.op = EBPFOS_FILE_OP_WRITE;
		import_input.portal.context.flags = EBPFOS_FILE_F_APPEND;
		import_input.portal.context.sequence = 3;
		import_input.portal.context.offset = EBPFOS_FILE_BPF_DATA_SIZE;
		import_input.portal.context.count = 1;
		import_input.portal.context.visible_size =
			EBPFOS_FILE_BPF_DATA_SIZE;
		import_input.portal.context.data_size = 1;
		import_input.portal.context.data[0] = 0xa5;
		if (run_import(&caller_meta, &import_input, &import_output, -EACCES) ||
		    import_output.portal.observed_epoch ||
		    import_output.portal.provider_prog_id ||
		    import_output.portal.provider_status ||
		    provider_map_digest(target[0].map_fd, after) ||
		    memcmp(before, after, sizeof(before)))
			return 1;
		import_read(&import_input, 2);
		if (run_import(&caller_meta, &import_input, &import_output, 0) ||
		    exact_portal_read(&import_output))
			return 1;
		puts("EBPFOS_EXECUTOR_PORTAL_METHOD_PASS sealed_method=READ requested_op=WRITE errno=EACCES engagement=0 map_digest=UNCHANGED valid_read=PASS");
	}

	if (meta_load("portal-v2", 0, &portal_v2_meta, &target_desc,
		      &portal_v2_sig, &portal_v2_sig_size) ||
	    meta_seal(control, &portal_v2_meta, &target_desc, portal_v2_sig,
		      portal_v2_sig_size) ||
	    portal_provider_pair(control, "portal-v2", portal_failed))
		return 1;
	free(portal_v2_sig);
	portal_v2_sig = NULL;
	publish_call(&input, 2, 3, portal_failed,
		     EBPFOS_EXECUTOR_ROOT_F_TEST_FAIL_AFTER_STAGE);
	if (run_meta(&portal_v2_meta, &input, &output, -ECANCELED) ||
	    admission_state(control, &portal_failed[0], EBPFOS_ADMISSION_BURNED) ||
	    admission_state(control, &portal_failed[1], EBPFOS_ADMISSION_BURNED) ||
	    read_snapshot(&portal_v2_meta, &observed) ||
	    memcmp(&observed, &target_expected, sizeof(observed)))
		return 1;
	import_read(&import_input, 2);
	if (run_import(&caller_meta, &import_input, &import_output, 0) ||
	    import_output.portal.provider_prog_id != target[0].prog_id ||
	    exact_portal_read(&import_output))
		return 1;
	{
		uint32_t ids[4] = {
			portal_failed[0].prog_id, portal_failed[0].map_id,
			portal_failed[1].prog_id, portal_failed[1].map_id,
		};

		ebpfos_admitted_component_close(&portal_failed[0]);
		ebpfos_admitted_component_close(&portal_failed[1]);
		if (wait_retired(ids[0], 1) || wait_retired(ids[1], 0) ||
		    wait_retired(ids[2], 1) || wait_retired(ids[3], 0))
			return 1;
	}
	puts("EBPFOS_EXECUTOR_PORTAL_ROLLBACK_PASS epoch=2 provider=v1 grants=BURNED candidate_ids=RETIRED typed_read=UNCHANGED");

	if (portal_provider_pair(control, "portal-v2", portal_target))
		return portal_failure("pair-load", errno, NULL, 0, 0);
	if (expected_snapshot(control, 3, &portal_v2_meta, portal_target,
			      &portal_target_expected))
		return portal_failure("pair-snapshot", errno, NULL, 0, 0);
	portal_readers.caller = &caller_meta;
	portal_readers.old_prog_id = target[0].prog_id;
	portal_readers.new_prog_id = portal_target[0].prog_id;
	if (portal_pin_publisher())
		return portal_failure("publisher-affinity", errno,
				      &portal_readers, 0, 0);
	for (index = 0; index < PORTAL_READER_THREADS; index++) {
		portal_args[index].state = &portal_readers;
		portal_args[index].cpu = index + 1;
		if ((thread_error = pthread_create(
			     &threads[index], NULL, portal_reader_worker,
			     &portal_args[index])))
			return portal_failure("thread-create", thread_error,
					      &portal_readers, 0, 0);
	}
	if (wait_portal_affinity(&portal_readers))
		return portal_failure("worker-affinity", errno,
				      &portal_readers, 0, 0);
	if (wait_count(&portal_readers.pre))
		return portal_failure("pre-count", errno, &portal_readers, 0, 0);
	if (wait_active_nonzero(control, &target[0], &old_active_before,
				&old_entries_before))
		return portal_failure("wait-active-nonzero", errno,
				      &portal_readers, old_active_before,
				      old_entries_before);
	if (admission_map_rehashes(control, &portal_target[0],
				   &target_map_rehashes_before) ||
	    target_map_rehashes_before)
		return portal_failure("target-rehash-before", EPROTO,
				      &portal_readers, old_active_before,
				      old_entries_before);
	publish_call(&input, 2, 3, portal_target, 0);
	if (run_meta(&portal_v2_meta, &input, &output, 0))
		return portal_failure("publish", errno, &portal_readers,
				      old_active_before, old_entries_before);
	if (memcmp(&output.snapshot, &portal_target_expected,
		   sizeof(portal_target_expected)))
		return portal_failure("publish-snapshot", EPROTO, &portal_readers,
				      old_active_before, old_entries_before);
	if (admission_runtime(control, &target[0], &old_active_current_after,
			      &old_entries_after, &old_retired_epoch,
			      &old_entries_at_publication,
			      &old_active_after, &old_map_rehashes))
		return portal_failure("old-publication-counter-read", errno,
				      &portal_readers, old_active_current_after,
				      old_entries_after);
	if (old_retired_epoch != 3 || !old_active_after ||
	    old_entries_at_publication != old_entries_after || old_map_rehashes ||
	    admission_map_rehashes(control, &portal_target[0],
				   &target_map_rehashes_after) ||
	    target_map_rehashes_after)
		return portal_counter_failure(
			&portal_readers, old_active_current_after, old_entries_after,
			old_retired_epoch, old_active_after,
			old_entries_at_publication);
	atomic_store_explicit(&portal_readers.published, 1, memory_order_release);
	if (wait_count(&portal_readers.post))
		return portal_failure("post-count", errno, &portal_readers,
				      old_active_current_after, old_entries_after);
	if (wait_old_drained(control, &target[0], &old_entries_drained))
		return portal_failure("drain", errno, &portal_readers,
				      old_active_current_after, old_entries_after);
	post_drain_baseline = atomic_load(&portal_readers.post);
	if (wait_count_delta(&portal_readers.post, post_drain_baseline))
		return portal_failure("post-new-call-count", errno,
				      &portal_readers, 0, old_entries_drained);
	atomic_store(&portal_readers.stop, 1);
	for (index = 0; index < PORTAL_READER_THREADS; index++)
		if ((thread_error = pthread_join(threads[index], NULL)))
			return portal_failure("thread-join", thread_error,
					      &portal_readers, 0,
					      old_entries_drained);
	if (admission_runtime(control, &target[0], &old_active_final,
			      &old_entries_final, &final_retired_epoch,
			      &final_entries_at_publication,
			      &final_active_at_publication,
			      &final_old_map_rehashes))
		return portal_failure("final-counter-read", errno,
				      &portal_readers, old_active_final,
				      old_entries_final);
	if (atomic_load(&portal_readers.mixed) ||
	    atomic_load(&portal_readers.errors) ||
	    old_active_final ||
	    old_entries_final != old_entries_drained ||
	    final_retired_epoch != old_retired_epoch ||
	    final_entries_at_publication != old_entries_at_publication ||
	    final_active_at_publication != old_active_after ||
	    final_old_map_rehashes != old_map_rehashes ||
	    admission_state(control, &portal_target[0],
			    EBPFOS_ADMISSION_CONSUMED) ||
	    admission_state(control, &portal_target[1],
			    EBPFOS_ADMISSION_CONSUMED))
		return portal_failure("final-counter-invariants", EPROTO,
				      &portal_readers, old_active_final,
				      old_entries_final);
	printf("EBPFOS_EXECUTOR_PORTAL_ATOMIC_PASS epoch=2->3 old_prog_id=%u new_prog_id=%u pre=%u post=%u old_active_before=%u old_active_after=%u old_active_current_after=%u retired_epoch=%llu old_entries_before=%llu old_entries_at_publication=%llu old_entries_after=%llu old_active_final=%u old_entries_drained=%llu old_entries_final=%llu old_entry_delta=0 old_reentry=0 old_after_publish=%u old_map_rehashes=%llu target_map_rehashes_before=%llu target_map_rehashes_after=%llu diagnostic_only=1 mixed=%u errors=%u typed_payload_sha256=%s identity=CODE_REPLACEMENT load_image=DIFFERENT old_load_image_sha256=%s new_load_image_sha256=%s state_equivalence=ALPHA_READ_EXACT provider_workload=CANONICAL_BPF_BOUNDED hold_iterations=%u topology=publisher-cpu0,workers-cpu1-3 affinity=PINNED cpus=4 evidence=POST_PUBLICATION_RETIREMENT_FENCE_AND_MONOTONIC_ENTRY_COUNTERS\n",
	       target[0].prog_id, portal_target[0].prog_id,
	       atomic_load(&portal_readers.pre), atomic_load(&portal_readers.post),
	       old_active_before, old_active_after, old_active_current_after,
	       (unsigned long long)old_retired_epoch,
	       (unsigned long long)old_entries_before,
	       (unsigned long long)old_entries_at_publication,
	       (unsigned long long)old_entries_after, old_active_final,
	       (unsigned long long)old_entries_drained,
	       (unsigned long long)old_entries_final,
	       atomic_load(&portal_readers.old_after_publish),
	       (unsigned long long)old_map_rehashes,
	       (unsigned long long)target_map_rehashes_before,
	       (unsigned long long)target_map_rehashes_after,
	       atomic_load(&portal_readers.mixed), atomic_load(&portal_readers.errors),
	       EBPFOS_EXECUTOR_PORTAL_READ_DATA_SHA256,
	       EBPFOS_EXECUTOR_PORTAL_PROVIDER_V1_LOAD_IMAGE_SHA256,
	       EBPFOS_EXECUTOR_PORTAL_PROVIDER_V2_LOAD_IMAGE_SHA256,
	       EBPFOS_EXECUTOR_PORTAL_HOLD_ITERATIONS);
	{
		uint32_t old_ids[4] = { target[0].prog_id, target[0].map_id,
					 target[1].prog_id, target[1].map_id };

		if (close_component_keep_ids(&target[0]) ||
		    close_component_keep_ids(&target[1]) ||
		    wait_retired(old_ids[0], 1) || wait_retired(old_ids[1], 0) ||
		    wait_retired(old_ids[2], 1) || wait_retired(old_ids[3], 0))
			return 1;
	}
	puts("EBPFOS_EXECUTOR_PORTAL_LIFETIME_PASS old_active=DRAINED old_reentry=0 old_instance=RETIRED after_callers=STOPPED active_instance=HELD_BY_ROOT");

	if (activate_rotation_policy(control, "g3-stale", ESTALE))
		return rotation_failure("activate-stale-policy");
	if (activate_rotation_policy(control, "g3", 0))
		return rotation_failure("activate-policy");
	import_read(&import_input, 3);
	if (admission_runtime(control, &portal_target[0],
			      &rotation_old_active_before,
			      &rotation_old_entries_before,
			      &rotation_ignored_epoch,
			      &rotation_ignored_entries_at_publication,
			      &rotation_ignored_active_at_publication, NULL) ||
	    rotation_old_active_before ||
	    run_import_denied_before_run(&caller_meta, &import_input, EPERM) ||
	    admission_runtime(control, &portal_target[0],
			      &rotation_old_active_after,
			      &rotation_old_entries_after,
			      &rotation_ignored_epoch,
			      &rotation_ignored_entries_at_publication,
			      &rotation_ignored_active_at_publication, NULL) ||
	    rotation_old_active_after ||
	    rotation_old_entries_after != rotation_old_entries_before)
		return rotation_failure("old-caller-reject");
	if (meta_load("caller-rotation", 0, &rotation_caller_meta,
		      &rotation_caller_desc, &rotation_caller_sig,
		      &rotation_caller_sig_size))
		return rotation_failure("load-new-caller");
	if (meta_seal(control, &rotation_caller_meta, &rotation_caller_desc,
		      rotation_caller_sig, rotation_caller_sig_size))
		return rotation_failure("seal-new-caller");
	free(rotation_caller_sig);
	rotation_caller_sig = NULL;
	import_read(&import_input, 3);
	if (run_import(&rotation_caller_meta, &import_input, &import_output,
		       -ESTALE))
		return rotation_failure("new-caller-old-provider-reject");
	if (meta_load("rotation", 0, &rotation_meta, &rotation_desc,
		      &rotation_sig, &rotation_sig_size))
		return rotation_failure("load-new-publisher");
	if (meta_seal(control, &rotation_meta, &rotation_desc, rotation_sig,
		      rotation_sig_size))
		return rotation_failure("seal-new-publisher");
	if (portal_provider_pair(control, "rotation", rotation_target))
		return rotation_failure("seal-new-providers");
	if (expected_snapshot(control, 4, &rotation_meta, rotation_target,
			      &rotation_expected))
		return rotation_failure("build-new-snapshot");
	free(rotation_sig);
	rotation_sig = NULL;
	publish_call(&input, 3, 4, rotation_target, 0);
	if (run_meta(&rotation_meta, &input, &output, 0) ||
	    memcmp(&output.snapshot, &rotation_expected,
		   sizeof(rotation_expected)) ||
	    admission_state(control, &rotation_target[0],
			    EBPFOS_ADMISSION_CONSUMED) ||
	    admission_state(control, &rotation_target[1],
			    EBPFOS_ADMISSION_CONSUMED))
		return rotation_failure("publish-new-policy-bundle");
	import_read(&import_input, 4);
	if (run_import(&rotation_caller_meta, &import_input, &import_output, 0) ||
	    import_output.portal.observed_epoch != 4 ||
	    import_output.portal.provider_prog_id != rotation_target[0].prog_id ||
	    exact_portal_read(&import_output))
		return rotation_failure("new-policy-typed-read");
	{
		uint32_t old_ids[4] = {
			portal_target[0].prog_id, portal_target[0].map_id,
			portal_target[1].prog_id, portal_target[1].map_id,
		};

		if (close_component_keep_ids(&portal_target[0]) ||
		    close_component_keep_ids(&portal_target[1]) ||
		    wait_retired(old_ids[0], 1) || wait_retired(old_ids[1], 0) ||
		    wait_retired(old_ids[2], 1) || wait_retired(old_ids[3], 0))
			return rotation_failure("retire-old-policy-provider");
	}
	if (emit_rotation_marker(rotation_target[0].prog_id))
		return rotation_failure("emit-pass-marker");

	{
		uint32_t source_ids[4] = { source[0].prog_id, source[0].map_id,
					   source[1].prog_id, source[1].map_id };
		if (close_component_keep_ids(&source[0]) ||
		    close_component_keep_ids(&source[1]) ||
		    wait_retired(source_ids[0], 1) || wait_retired(source_ids[1], 0) ||
		    wait_retired(source_ids[2], 1) || wait_retired(source_ids[3], 0))
			failures++;
	}
	if (close_component_keep_ids(&rotation_target[0]) ||
	    close_component_keep_ids(&rotation_target[1]) ||
	    !id_alive(rotation_target[0].prog_id, 1) ||
	    !id_alive(rotation_target[0].map_id, 0) ||
	    !id_alive(rotation_target[1].prog_id, 1) ||
	    !id_alive(rotation_target[1].map_id, 0))
		failures++;
	if (!failures &&
	    emit_atomic_marker("EBPFOS_EXECUTOR_ROOT_LIFETIME_PASS old=RETIRED active=HELD_BY_ROOT\n"))
		failures++;
	if (emit_atomic_marker("EBPFOS_EXECUTOR_ROOT_BOUNDARY roles_closed=0 hardware_root_claim=NOT_MADE syscall_or_device_policy=NATIVE_NONE admission=SIGNED portal_context=SLEEPABLE_ONLY atomic_irq_coverage=NOT_MADE\n"))
		failures++;

	meta_close(&wrong_abi_meta);
	meta_close(&wrong_context_meta);
	meta_close(&wrong_schema_meta);
	meta_close(&wrong_contract_meta);
	meta_close(&caller_meta);
	meta_close(&source_meta);
	meta_close(&portal_v1_meta);
	meta_close(&portal_v2_meta);
	meta_close(&rotation_caller_meta);
	meta_close(&rotation_meta);
	ebpfos_package_close(package);
	close(control);
	return failures ? 1 : 0;
}
