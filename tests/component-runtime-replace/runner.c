// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include "ebpfos_runtime.h"
#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <linux/ebpfos.h>
#include <linux/ebpfos_root.h>
#include <linux/unistd.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>

#define ROOT "/opt/component-replace"
#define HANDLE_A UINT64_C(0x43414c4c54455354)
#define HANDLE_B UINT64_C(0x43414c4c54455355)
#define ROLE UINT64_C(0x43414c4c524f4c45)
static const uint8_t state_schema[32] = { 0x72, 0x65, 0x70, 0x6c, 0x61, 0x63, 0x65 };

struct object;

struct frame {
	uint32_t version, flags;
	uint64_t method_id, object_id, epoch;
	uint32_t input_size, output_capacity;
	uint8_t input[128];
	int32_t status;
	uint32_t output_size;
	uint8_t output[128];
};
struct version {
	int state_map, provider_fd, provider_admission;
	uint32_t provider_id;
	struct object *owner;
	unsigned int number;
	int program_fds[1];
	struct ebpfos_runtime_package package;
};
struct object {
	const char *directory;
	uint64_t handle;
	struct version versions[3];
	struct ebpfos_runtime *runtime;
	int gate_fd;
	unsigned int import_aborted, candidate_aborted;
	int caller_fd;
	atomic_uint calls, failures, stopped;
};

static int control;

static void fail(const char *what)
{
	fprintf(stderr, "COMPONENT_REPLACE_FAIL %s errno=%d %s\n",
		what, errno, strerror(errno));
	exit(1);
}

static void path(char *buffer, size_t size, const struct object *object,
		 const char *name)
{
	if (snprintf(buffer, size, ROOT "/%s/%s", object->directory, name) >=
	    (int)size)
		fail("path");
}

static void *read_file(const char *name, size_t expected)
{
	struct stat st;
	void *data;
	int fd = open(name, O_RDONLY | O_CLOEXEC);
	if (fd < 0 || fstat(fd, &st) || st.st_size != (off_t)expected)
		fail(name);
	data = malloc(expected);
	if (!data || read(fd, data, expected) != (ssize_t)expected)
		fail(name);
	close(fd);
	return data;
}

static int bpf(enum bpf_cmd command, union bpf_attr *attr)
{
	return syscall(__NR_bpf, command, attr, sizeof(*attr));
}

static int run(int fd, void *context, size_t size, int expected)
{
	union bpf_attr attr = {};
	attr.test.prog_fd = fd;
	attr.test.ctx_in = (uintptr_t)context;
	attr.test.ctx_size_in = size;
	if (bpf(BPF_PROG_TEST_RUN, &attr))
		return -1;
	return (int32_t)attr.test.retval == expected ? 0 : -1;
}

static int map_bytes(const void *value, size_t size, int freeze)
{
	uint32_t key = 0;
	int fd = ebpfos_create_array_map(4, size, 1, 0);
	if (fd < 0 || ebpfos_map_update(fd, &key, value, BPF_ANY) ||
	    (freeze && ebpfos_map_freeze(fd)))
		fail("map");
	return fd;
}

static int map(const struct object *object, const char *name, size_t size)
{
	char filename[256];
	void *value;
	int fd;
	path(filename, sizeof(filename), object, name);
	value = read_file(filename, size);
	fd = map_bytes(value, size, 1);
	free(value);
	return fd;
}

static int program(const struct object *object, const char *filename,
		   const char *section, const char *symbol, int map_fd,
		   const char *kfunc, uint32_t btf_id, uint32_t flags)
{
	struct ebpfos_kfunc_relocation relocation = {
		kfunc, btf_id, EBPFOS_BPF_RELOC_KFUNC
	};
	struct ebpfos_program_load_opts opts = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | flags,
		.map_symbol = symbol,
		.map_fd = map_fd,
		.kfuncs = kfunc ? &relocation : NULL,
		.kfunc_count = kfunc ? 1 : 0,
	};
	char filename_path[256];
	int fd;
	path(filename_path, sizeof(filename_path), object, filename);
	fd = ebpfos_load_program(filename_path, section, &opts);
	if (fd < 0)
		fail(filename);
	return fd;
}

static int seal(const struct object *object, const char *name,
		int program_fd, int map_fd, uint32_t *program_id)
{
	struct ebpfos_ioc_admission_seal request = {
		.prog_fd = program_fd, .map_fd = map_fd, .admission_fd = -1
	};
	char filename[256];
	void *descriptor;
	path(filename, sizeof(filename), object, name);
	if (strlen(filename) + strlen(".descriptor.bin") >= sizeof(filename))
		fail("descriptor path");
	strcat(filename, ".descriptor.bin");
	descriptor = read_file(filename, sizeof(request.descriptor));
	memcpy(&request.descriptor, descriptor, sizeof(request.descriptor));
	free(descriptor);
	if (ioctl(control, EBPFOS_IOC_ADMISSION_SEAL, &request))
		fail(name);
	*program_id = request.prog_id;
	return request.admission_fd;
}


static void prepare_version(struct object *object, unsigned int number,
			    uint64_t initial_state)
{
	struct version *version = &object->versions[number - 1];
	char name[64], state_file[80];
	const char *suffix = number == 1 ? "" : "-v2";
	snprintf(name, sizeof(name), "provider%s", suffix);
	snprintf(state_file, sizeof(state_file), "%s.state.bin", name);
	version->state_map = number == 1 ? map(object, state_file, 8) :
		map_bytes(&initial_state, sizeof(initial_state), 1);
	version->provider_fd = program(object, "provider.bpf.o",
		"syscall/ebpfos_component_call", "component_state",
		version->state_map, NULL, 0, EBPFOS_BPF_F_COMPONENT);
	version->provider_admission = seal(object, name, version->provider_fd,
		version->state_map, &version->provider_id);
	version->program_fds[0] = version->provider_fd;
}

static void prepare_caller(struct object *object)
{
	object->caller_fd = program(object, "caller.bpf.o",
		"syscall/ebpfos_component_import_call", NULL, -1,
		"bpf_ebpfos_executor_root_call", CALL_BTF_ID,
		0);
}

static uint64_t state(int map_fd)
{
	uint32_t key = 0;
	uint64_t value;
	if (ebpfos_map_lookup(map_fd, &key, &value))
		fail("state export");
	return value;
}

static int admit(const struct ebpfos_runtime_package *package, void *context)
{
	struct object *object = context;
	struct version *version = package->context;
	if (package->program_count != 1 || version->owner != object) {
		errno = EINVAL;
		return -1;
	}
	prepare_version(object, version->number, 0);
	return 0;
}

static int quiesce(uint64_t handle, uint64_t epoch, void *context)
{
	struct object *object = context;
	if (handle != object->handle || object->gate_fd >= 0) {
		errno = EINVAL;
		return -1;
	}
	object->gate_fd = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
	if (object->gate_fd < 0)
		return -1;
	if (ebpfos_runtime_kernel_quiesce(object->gate_fd, handle, epoch)) {
		int error = errno;
		close(object->gate_fd);
		object->gate_fd = -1;
		errno = error;
		return -1;
	}
	return 0;
}

static int resume(uint64_t handle, void *context)
{
	struct object *object = context;
	if (handle != object->handle) {
		errno = EINVAL;
		return -1;
	}
	if (object->gate_fd < 0)
		return 0;
	if (ebpfos_runtime_kernel_resume(object->gate_fd))
		return -1;
	close(object->gate_fd);
	object->gate_fd = -1;
	return 0;
}

static int export_state(const struct ebpfos_runtime_package *old,
			struct ebpfos_state_chunk *chunk, void *context)
{
	struct object *object = context;
	uint64_t value = old ? state(((struct version *)old->context)->state_map) : 7;
	if (object->gate_fd < 0) {
		errno = EINVAL;
		return -1;
	}
	chunk->data = malloc(sizeof(value));
	if (!chunk->data)
		return -1;
	chunk->size = sizeof(value);
	memcpy(chunk->data, &value, sizeof(value));
	memcpy(chunk->schema_hash, state_schema, sizeof(state_schema));
	return 0;
}

static int import_state(const struct ebpfos_runtime_package *package,
			const struct ebpfos_state_chunk *chunk, void *context)
{
	struct object *object = context;
	struct version *version = package->context;
	struct frame frame = { .version = 1, .method_id = 10,
		.input_size = 16 };
	uint64_t value, fault = version->number == 3;
	if (object->gate_fd < 0 || chunk->size != sizeof(value)) {
		errno = EINVAL;
		return -1;
	}
	memcpy(&value, chunk->data, sizeof(value));
	memcpy(frame.input, &value, sizeof(value));
	memcpy(frame.input + sizeof(value), &fault, sizeof(fault));
	if (run(version->provider_fd, &frame, sizeof(frame), fault ? -EFAULT : 0) ||
	    state(version->state_map) != value) {
		errno = EIO;
		return -1;
	}
	if (fault) {
		errno = EFAULT;
		return -1;
	}
	return 0;
}

static void abort_import(const struct ebpfos_runtime_package *package,
			 void *context)
{
	struct object *object = context;
	(void)package;
	/* The unpublished candidate state is discarded with its admission FDs. */
	object->import_aborted++;
}

static void abort_candidate(const struct ebpfos_runtime_package *package,
			    void *context)
{
	struct object *object = context;
	struct version *version = package->context;
	close(version->provider_admission);
	close(version->provider_fd);
	close(version->state_map);
	object->candidate_aborted++;
}

static void release_state(struct ebpfos_state_chunk *chunk, void *context)
{
	(void)context;
	free(chunk->data);
}

static int publish(uint64_t handle, uint64_t old_epoch, uint64_t new_epoch,
		   const struct ebpfos_runtime_package *package, void *context)
{
	struct object *object = context;
	struct version *version = package->context;
	struct ebpfos_ioc_root_publish request = {
		.object_id = handle, .expected_epoch = old_epoch,
		.target_epoch = new_epoch, .role_count = 1,
		.roles = { { .admission_fd = version->provider_admission,
			     .role_type = ROLE } },
	};
	if (handle != object->handle) {
		errno = EINVAL;
		return -1;
	}
	return ioctl(control, EBPFOS_IOC_ROOT_PUBLISH, &request);
}

static void *call_loop(void *opaque)
{
	struct object *object = opaque;
	unsigned int calls = 0;
	while (!atomic_load(&object->stopped)) {
		struct frame frame = {
			.version = 1, .method_id = 9,
			.object_id = object->handle,
			.input_size = 8, .output_capacity = 8,
		};
		uint64_t input = 1, output, epoch;
		uint32_t provider_id;
		memcpy(frame.input, &input, 8);
		if (run(object->caller_fd, &frame, sizeof(frame), 0)) {
			atomic_fetch_add(&object->failures, 1);
			break;
		}
		memcpy(&output, frame.output, 8);
		memcpy(&epoch, frame.output + 8, 8);
		memcpy(&provider_id, frame.output + 16, 4);
		if (frame.output_size != 8 || output != (uint64_t)calls + 8 ||
		    epoch < 1 || epoch > 2 ||
		    provider_id != object->versions[epoch - 1].provider_id) {
			atomic_fetch_add(&object->failures, 1);
			break;
		}
		atomic_store(&object->calls, ++calls);
	}
	return NULL;
}

static void wait_calls(struct object *object, unsigned int threshold)
{
	while (atomic_load(&object->calls) < threshold) {
		if (atomic_load(&object->failures))
			fail("call loop");
		sched_yield();
	}
}

static void setup_object(struct object *object)
{
	struct ebpfos_contract_ops ops = {
		.admit = admit, .quiesce = quiesce, .resume = resume,
		.export_state = export_state, .import_state = import_state,
		.abort_import = abort_import, .release_state = release_state,
		.publish = publish, .context = object,
		.abort_candidate = abort_candidate,
	};
	for (unsigned int number = 1; number <= 3; number++) {
		struct version *version = &object->versions[number - 1];
		version->owner = object;
		version->number = number;
		version->program_fds[0] = -1;
		version->package = (struct ebpfos_runtime_package) {
			.name = number == 1 ? "v1" : number == 2 ? "v2" : "v3",
			.program_fds = version->program_fds,
			.program_count = 1,
			.context = version,
		};
	}
	object->runtime = ebpfos_runtime_create();
	if (!object->runtime || ebpfos_runtime_register(object->runtime,
		object->handle, 42, state_schema, &ops))
		fail("runtime register");
}

static void replace(struct object *object, unsigned int number)
{
	if (ebpfos_runtime_replace(object->runtime, object->handle,
		number - 1, &object->versions[number - 1].package))
		fail("runtime replace");
}

int main(void)
{
	struct object a = { .directory = "a", .handle = HANDLE_A, .gate_fd = -1 };
	struct object b = { .directory = "b", .handle = HANDLE_B, .gate_fd = -1 };
	struct ebpfos_handle_info info;
	pthread_t thread_a, thread_b;

	control = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
	if (control < 0)
		fail("control");
	setup_object(&a);
	setup_object(&b);
	replace(&a, 1);
	replace(&b, 1);
	prepare_caller(&a);
	prepare_caller(&b);
	if (pthread_create(&thread_a, NULL, call_loop, &a) ||
	    pthread_create(&thread_b, NULL, call_loop, &b))
		fail("threads");
	wait_calls(&a, 100);
	wait_calls(&b, 100);
	replace(&a, 2);
	replace(&b, 2);
	wait_calls(&a, 500);
	wait_calls(&b, 500);
	errno = 0;
	if (ebpfos_runtime_replace(a.runtime, a.handle, 2,
		&a.versions[2].package) != -1 || errno != EFAULT ||
	    ebpfos_runtime_lookup(a.runtime, a.handle, &info) ||
	    info.epoch != 2 || info.package != &a.versions[1].package ||
	    a.import_aborted != 1 || a.candidate_aborted != 1)
		fail("V3 rollback");
	wait_calls(&a, 1000);
	wait_calls(&b, 1000);
	atomic_store(&a.stopped, 1);
	atomic_store(&b.stopped, 1);
	pthread_join(thread_a, NULL);
	pthread_join(thread_b, NULL);
	if (atomic_load(&a.failures) || atomic_load(&b.failures) ||
	    state(a.versions[1].state_map) != 7 + atomic_load(&a.calls) ||
	    state(b.versions[1].state_map) != 7 + atomic_load(&b.calls))
		fail("counter or epoch mismatch");
	printf("COMPONENT_REPLACE_PASS handles=2 calls_a=%u calls_b=%u "
	       "epochs=1,2 rollback=V3 mixed=0 lost=0 runtime_api=1\n",
	       atomic_load(&a.calls), atomic_load(&b.calls));
	ebpfos_runtime_destroy(a.runtime);
	ebpfos_runtime_destroy(b.runtime);
	return 0;
}
