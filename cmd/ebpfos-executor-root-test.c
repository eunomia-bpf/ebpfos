// SPDX-License-Identifier: MIT
#define _GNU_SOURCE
#include <endian.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <linux/ebpfos.h>
#include <linux/unistd.h>
#include <pthread.h>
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
#include "ebpfos-package.h"
#include "executor-root.generated.h"

#define CONTROL_PATH "/dev/ebpfos"
#define PACKAGE_PATH "/opt/admission"
#define ROOT_PATH "/opt/executor-root"
#define RETIRE_ATTEMPTS 5000U
#define READER_THREADS 4U
#define READER_MIN 128U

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

_Static_assert(sizeof(struct ebpfos_executor_root_manifest) == 6200,
	       "executor-root manifest ABI drift");
_Static_assert(sizeof(struct ebpfos_executor_root_request) ==
	       EBPFOS_EXECUTOR_ROOT_REQUEST_SIZE, "root request ABI drift");
_Static_assert(sizeof(struct ebpfos_executor_root_snapshot) ==
	       EBPFOS_EXECUTOR_ROOT_SNAPSHOT_SIZE, "root snapshot ABI drift");
_Static_assert(sizeof(struct ebpfos_executor_root_call) ==
	       EBPFOS_EXECUTOR_ROOT_CONTEXT_SIZE, "root call ABI drift");

static int bpf_syscall(enum bpf_cmd command, union bpf_attr *attr)
{
	return (int)syscall(__NR_bpf, command, attr, sizeof(*attr));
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

static int meta_load(const char *phase, int mutate_map, struct meta_image *meta,
		     struct ebpfos_component_desc_v1 *descriptor,
		     void **signature, size_t *signature_size)
{
	static const struct ebpfos_kfunc_relocation kfuncs[] = {
		{ "bpf_ebpfos_executor_root_publish",
		  EBPFOS_EXECUTOR_ROOT_PUBLISH_KFUNC_BTF_ID },
		{ "bpf_ebpfos_executor_root_read",
		  EBPFOS_EXECUTOR_ROOT_READ_KFUNC_BTF_ID },
	};
	struct ebpfos_program_load_opts load = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_META,
		.map_symbol = "ebpfos_executor_root_manifest",
		.kfuncs = kfuncs,
		.kfunc_count = sizeof(kfuncs) / sizeof(kfuncs[0]),
	};
	char path[256];
	void *image = NULL;
	size_t size;
	uint32_t key = 0;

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
	image = read_file(path, sizeof(struct ebpfos_executor_root_manifest),
			  sizeof(struct ebpfos_executor_root_manifest), &size);
	if (!image)
		return -1;
	if (mutate_map)
		((unsigned char *)image)[sizeof(struct ebpfos_executor_root_manifest) - 1] ^= 1;
	meta->map_fd = ebpfos_create_array_map(sizeof(key),
					       sizeof(struct ebpfos_executor_root_manifest), 1, 0);
	if (meta->map_fd < 0 || ebpfos_map_update(meta->map_fd, &key, image, BPF_ANY) ||
	    ebpfos_map_freeze(meta->map_fd)) {
		free(image);
		return -1;
	}
	free(image);
	load.map_fd = meta->map_fd;
	meta->prog_fd = ebpfos_load_program(ROOT_PATH "/executor-root.bpf.o",
		"syscall/ebpfos_executor_root_publish", &load);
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

int main(void)
{
	static const struct ebpfos_package_expectation expectation = {
		.profile = "fault-test",
		.realm_id = "44306f2b7acc4442b4ea2e690c9e18d5",
		.root_bundle_id = "file-provider-fault-test-root-v1",
		.kernel_abi_sha256 =
			"sha256:30fc0136de419c62cf4a21257c2188d382af4b02a1506865889a8089803df83b",
	};
	struct ebpfos_admitted_component source[2], target[2], failed[2], mutant[2];
	struct ebpfos_executor_root_snapshot source_expected, target_expected, observed;
	struct ebpfos_component_desc_v1 source_desc, target_desc, amplification_desc;
	struct meta_image source_meta, target_meta, amplification_meta, wrong_map;
	struct ebpfos_executor_root_call input, output;
	struct ebpfos_package *package = NULL;
	struct reader_state readers = {};
	pthread_t threads[READER_THREADS];
	void *source_sig = NULL, *target_sig = NULL, *amplification_sig = NULL;
	void *wrong_sig = NULL;
	size_t source_sig_size = 0, target_sig_size = 0, amplification_sig_size = 0;
	size_t wrong_sig_size = 0;
	unsigned int index;
	int atomic_failures = 0;
	int control = -1;
	int failures = 0;

	memset(source, 0, sizeof(source));
	memset(target, 0, sizeof(target));
	memset(failed, 0, sizeof(failed));
	memset(mutant, 0, sizeof(mutant));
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

	if (seal_pair(package, control, "split-v2-reader", "split-v2-writer", target) ||
	    expected_snapshot(control, 2, &target_meta, target, &target_expected))
		return 1;
	readers.meta = &target_meta;
	readers.source = &source_expected;
	readers.target = &target_expected;
	for (index = 0; index < READER_THREADS; index++)
		if (pthread_create(&threads[index], NULL, reader_worker, &readers))
			return 1;
	if (wait_count(&readers.pre))
		return 1;
	publish_call(&input, 1, 2, target, 0);
	if (run_meta(&target_meta, &input, &output, 0) ||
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
		uint32_t source_ids[4] = { source[0].prog_id, source[0].map_id,
					   source[1].prog_id, source[1].map_id };
		if (close_component_keep_ids(&source[0]) ||
		    close_component_keep_ids(&source[1]) ||
		    wait_retired(source_ids[0], 1) || wait_retired(source_ids[1], 0) ||
		    wait_retired(source_ids[2], 1) || wait_retired(source_ids[3], 0))
			failures++;
	}
	if (close_component_keep_ids(&target[0]) ||
	    close_component_keep_ids(&target[1]) ||
	    !id_alive(target[0].prog_id, 1) || !id_alive(target[0].map_id, 0) ||
	    !id_alive(target[1].prog_id, 1) || !id_alive(target[1].map_id, 0))
		failures++;
	if (!failures)
		puts("EBPFOS_EXECUTOR_ROOT_LIFETIME_PASS old=RETIRED active=HELD_BY_ROOT");
	puts("EBPFOS_EXECUTOR_ROOT_BOUNDARY roles_closed=0 hardware_root_claim=NOT_MADE syscall_or_device_policy=NATIVE_NONE admission=SIGNED");

	meta_close(&source_meta);
	meta_close(&target_meta);
	ebpfos_package_close(package);
	close(control);
	return failures ? 1 : 0;
}
