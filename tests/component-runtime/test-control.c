/* SPDX-License-Identifier: MIT */
#include "ebpfos_runtime.h"

#include <assert.h>
#include <errno.h>
#include <pthread.h>
#include <sched.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CALLS 100000
#define HANDLE 0x50524f5649444552ULL

struct provider { uint64_t counter; int fail_import, prepared; };
static struct ebpfos_runtime *runtime;
static atomic_uint completed;
static atomic_uint mixed;
static int gate_closed;
static int fail_quiesce;
static int fail_quiesce_before_gate;
static int fail_resume;
static int fail_admit;
static int fail_publish;
static uint8_t schema[32] = { 1, 2, 3 };
static unsigned int partial_releases;
static unsigned int candidate_aborts;

static int admit(const struct ebpfos_runtime_package *package, void *unused)
{
	struct provider *p = package->context;
	(void)unused;
	assert(package->program_count == 2);
	p->prepared = 1;
	if (fail_admit) {
		fail_admit = 0;
		errno = EIO;
		return -1;
	}
	p->prepared = 2;
	return 0;
}

static void abort_candidate(const struct ebpfos_runtime_package *package,
			    void *unused)
{
	struct provider *p = package->context;
	(void)unused;
	assert(p->prepared > 0);
	p->prepared = 0;
	candidate_aborts++;
}

static int quiesce(uint64_t handle, uint64_t epoch, void *unused)
{
	(void)unused;
	(void)epoch;
	assert(handle == HANDLE && !gate_closed);
	if (fail_quiesce_before_gate) {
		fail_quiesce_before_gate = 0;
		errno = ENOENT;
		return -1;
	}
	gate_closed = 1;
	if (fail_quiesce) {
		fail_quiesce = 0;
		errno = EFAULT;
		return -1;
	}
	return 0;
}

static int resume(uint64_t handle, void *unused)
{
	(void)unused;
	assert(handle == HANDLE);
	if (!gate_closed)
		return 0;
	if (fail_resume) {
		fail_resume = 0;
		errno = EIO;
		return -1;
	}
	gate_closed = 0;
	return 0;
}

static int export_state(const struct ebpfos_runtime_package *old,
	struct ebpfos_state_chunk *chunk, void *unused)
{
	uint64_t counter = old ? ((struct provider *)old->context)->counter : 0;
	(void)unused;
	assert(gate_closed);
	chunk->data = malloc(sizeof(counter));
	if (!chunk->data)
		return -1;
	chunk->size = sizeof(counter);
	memcpy(chunk->data, &counter, chunk->size);
	memcpy(chunk->schema_hash, schema, sizeof(schema));
	return 0;
}

static int import_state(const struct ebpfos_runtime_package *next,
	const struct ebpfos_state_chunk *chunk, void *unused)
{
	struct provider *p = next->context;
	(void)unused;
	assert(gate_closed && chunk->size == sizeof(p->counter));
	memcpy(&p->counter, chunk->data, chunk->size);
	if (p->fail_import) {
		errno = EFAULT;
		return -1;
	}
	return 0;
}

static void abort_import(const struct ebpfos_runtime_package *next,
	void *unused)
{
	(void)unused;
	((struct provider *)next->context)->counter = 0;
}

static void release_state(struct ebpfos_state_chunk *chunk, void *unused)
{
	(void)unused;
	free(chunk->data);
}

static int export_partial(const struct ebpfos_runtime_package *old,
	struct ebpfos_state_chunk *chunk, void *unused)
{
	(void)old;
	(void)unused;
	chunk->data = malloc(8);
	assert(chunk->data);
	chunk->size = 8;
	errno = EFAULT;
	return -1;
}

static void release_partial(struct ebpfos_state_chunk *chunk, void *unused)
{
	(void)unused;
	assert(chunk->data && chunk->size == 8);
	free(chunk->data);
	partial_releases++;
}

static int publish(uint64_t handle, uint64_t old, uint64_t next,
	const struct ebpfos_runtime_package *package, void *unused)
{
	(void)package;
	(void)unused;
	assert(handle == HANDLE && next > old);
	assert(!old || gate_closed);
	if (fail_publish) {
		fail_publish = 0;
		errno = EIO;
		return -1;
	}
	return 0;
}

static int call(const struct ebpfos_runtime_package *package, uint64_t epoch,
	uint64_t method, const void *input, size_t input_size,
	void *output, size_t *output_size, void *unused)
{
	struct provider *p = package->context;
	uint64_t result;
	(void)input;
	(void)unused;
	assert(method == 7 && input_size == 0 && *output_size >= sizeof(result));
	if (epoch != (uint64_t)(package->program_fds[0]))
		atomic_fetch_add(&mixed, 1);
	result = ++p->counter;
	memcpy(output, &result, sizeof(result));
	*output_size = sizeof(result);
	return 0;
}

static void *loop(void *unused)
{
	uint64_t output;
	size_t size;
	unsigned int i;
	(void)unused;
	for (i = 0; i < CALLS; i++) {
		size = sizeof(output);
		assert(!ebpfos_runtime_call(runtime, HANDLE, 7, NULL, 0,
					    &output, &size));
		assert(output == (uint64_t)i + 1);
		atomic_store(&completed, i + 1);
	}
	return NULL;
}

static void wait_for(unsigned int target)
{
	while (atomic_load(&completed) < target)
		sched_yield();
}

int main(void)
{
	int fd1[] = { 1, 2 }, fd2[] = { 2, 3 }, fd3[] = { 3, 4 };
	struct provider p1 = {}, p2 = {}, p3 = { .fail_import = 1 };
	struct ebpfos_runtime_package v1 = { "v1", fd1, 2, &p1 };
	struct ebpfos_runtime_package v2 = { "v2", fd2, 2, &p2 };
	struct ebpfos_runtime_package v3 = { "v3", fd3, 2, &p3 };
	struct ebpfos_contract_ops ops = {
		.admit = admit, .quiesce = quiesce, .resume = resume,
		.export_state = export_state, .import_state = import_state,
		.abort_import = abort_import, .release_state = release_state,
		.publish = publish, .call = call,
		.abort_candidate = abort_candidate,
	};
	struct ebpfos_contract_ops stateless = {
		.admit = admit, .quiesce = quiesce, .resume = resume,
		.publish = publish, .abort_candidate = abort_candidate,
	};
	struct ebpfos_handle_info info;
	pthread_t thread;

	runtime = ebpfos_runtime_create();
	assert(runtime);
	assert(!ebpfos_runtime_register(runtime, HANDLE, 42, schema, &ops));
	assert(!ebpfos_runtime_replace(runtime, HANDLE, 0, &v1));
	assert(!pthread_create(&thread, NULL, loop, NULL));
	wait_for(10000);
	assert(!ebpfos_runtime_replace(runtime, HANDLE, 1, &v2));
	wait_for(50000);
	errno = 0;
	assert(ebpfos_runtime_replace(runtime, HANDLE, 2, &v3) == -1);
	assert(errno == EFAULT);
	assert(!ebpfos_runtime_lookup(runtime, HANDLE, &info));
	assert(info.epoch == 2 && info.package == &v2);
	assert(candidate_aborts == 1 && !p3.prepared);
	assert(!pthread_join(thread, NULL));
	assert(p2.counter == CALLS && p3.counter == 0);
	assert(!atomic_load(&mixed));
	ebpfos_runtime_destroy(runtime);

	/* A live kernel route does not require a userspace diagnostic callback. */
	ops.call = NULL;
	runtime = ebpfos_runtime_create();
	assert(runtime);
	assert(!ebpfos_runtime_register(runtime, HANDLE, 42, schema, &ops));
	assert(!ebpfos_runtime_replace(runtime, HANDLE, 0, &v1));
	errno = 0;
	assert(ebpfos_runtime_call(runtime, HANDLE, 7, NULL, 0,
				   NULL, &(size_t){ 0 }) == -1);
	assert(errno == ENOTSUP);
	ebpfos_runtime_destroy(runtime);

	/* A stateless contract needs no dummy migration callbacks or schema. */
	runtime = ebpfos_runtime_create();
	assert(runtime);
	assert(!ebpfos_runtime_register(runtime, HANDLE, 0, NULL, &stateless));
	assert(!ebpfos_runtime_replace(runtime, HANDLE, 0, &v1));
	assert(!ebpfos_runtime_replace(runtime, HANDLE, 1, &v2));
	assert(!ebpfos_runtime_lookup(runtime, HANDLE, &info));
	assert(info.contract_id == 0 && info.epoch == 2 && info.package == &v2);
	/* The kernel accepts a strictly increasing epoch with gaps. */
	assert(!ebpfos_runtime_replace_at(runtime, HANDLE, 2, 7, &v1));
	assert(!ebpfos_runtime_lookup(runtime, HANDLE, &info));
	assert(info.epoch == 7 && info.package == &v1);
	errno = 0;
	assert(ebpfos_runtime_replace_at(runtime, HANDLE, 7, 7, &v2) == -1);
	assert(errno == EINVAL && !gate_closed);
	assert(!ebpfos_runtime_replace_at(runtime, HANDLE, 7, 11, &v2));
	assert(!ebpfos_runtime_lookup(runtime, HANDLE, &info));
	assert(info.epoch == 11 && info.package == &v2);
	ebpfos_runtime_destroy(runtime);

	/* An exporter that faults after allocation still releases its chunk. */
	ops.export_state = export_partial;
	ops.release_state = release_partial;
	runtime = ebpfos_runtime_create();
	assert(runtime);
	assert(!ebpfos_runtime_register(runtime, HANDLE, 42, schema, &ops));
	errno = 0;
	assert(ebpfos_runtime_replace(runtime, HANDLE, 0, &v1) == -1);
	assert(errno == EFAULT && partial_releases == 1 && !gate_closed);
	assert(candidate_aborts == 2 && !p1.prepared);
	assert(!ebpfos_runtime_lookup(runtime, HANDLE, &info));
	assert(info.epoch == 0 && !info.package);
	ebpfos_runtime_destroy(runtime);

	/* Publication is committed even if reopening the kernel gate fails. */
	runtime = ebpfos_runtime_create();
	assert(runtime);
	assert(!ebpfos_runtime_register(runtime, HANDLE, 42, NULL, &stateless));
	fail_resume = 1;
	errno = 0;
	assert(ebpfos_runtime_replace(runtime, HANDLE, 0, &v1) == -1);
	assert(errno == EIO && gate_closed);
	assert(!ebpfos_runtime_lookup(runtime, HANDLE, &info));
	assert(info.epoch == 1 && info.package == &v1);
	assert(candidate_aborts == 2 && p1.prepared == 2);
	assert(!resume(HANDLE, NULL));
	ebpfos_runtime_destroy(runtime);

	/* A second gate fault must reopen the first gate before returning. */
	runtime = ebpfos_runtime_create();
	assert(runtime);
	assert(!ebpfos_runtime_register(runtime, HANDLE, 42, NULL, &stateless));
	fail_quiesce = 1;
	errno = 0;
	assert(ebpfos_runtime_replace(runtime, HANDLE, 0, &v1) == -1);
	assert(errno == EFAULT && !gate_closed && candidate_aborts == 3);
	assert(!ebpfos_runtime_lookup(runtime, HANDLE, &info));
	assert(info.epoch == 0 && !info.package);
	ebpfos_runtime_destroy(runtime);

	/* Cleanup after a gate-free failure preserves the original error too. */
	runtime = ebpfos_runtime_create();
	assert(runtime);
	assert(!ebpfos_runtime_register(runtime, HANDLE, 42, NULL, &stateless));
	fail_quiesce_before_gate = 1;
	errno = 0;
	assert(ebpfos_runtime_replace(runtime, HANDLE, 0, &v1) == -1);
	assert(errno == ENOENT && !gate_closed && candidate_aborts == 4);
	assert(!ebpfos_runtime_lookup(runtime, HANDLE, &info));
	assert(info.epoch == 0 && !info.package);
	ebpfos_runtime_destroy(runtime);

	/* A failed admission can have prepared only one of two members. */
	runtime = ebpfos_runtime_create();
	assert(runtime);
	assert(!ebpfos_runtime_register(runtime, HANDLE, 42, NULL, &stateless));
	fail_admit = 1;
	errno = 0;
	assert(ebpfos_runtime_replace(runtime, HANDLE, 0, &v1) == -1);
	assert(errno == EIO && candidate_aborts == 5 && !p1.prepared);
	assert(!ebpfos_runtime_lookup(runtime, HANDLE, &info));
	assert(info.epoch == 0 && !info.package);
	ebpfos_runtime_destroy(runtime);

	/* A failed publish discards the candidate and reopens the old gate. */
	runtime = ebpfos_runtime_create();
	assert(runtime);
	assert(!ebpfos_runtime_register(runtime, HANDLE, 42, NULL, &stateless));
	fail_publish = 1;
	errno = 0;
	assert(ebpfos_runtime_replace(runtime, HANDLE, 0, &v1) == -1);
	assert(errno == EIO && candidate_aborts == 6 && !gate_closed);
	assert(!ebpfos_runtime_lookup(runtime, HANDLE, &info));
	assert(info.epoch == 0 && !info.package);
	ebpfos_runtime_destroy(runtime);
	puts("COMPONENT_RUNTIME_CONTROL_PASS calls=100000 mixed=0 rollback=1 stateless=1 epoch_gap=1 partial_export_released=1 resume_failure=1 partial_quiesce_reopened=1 candidate_abort=6");
	return 0;
}
