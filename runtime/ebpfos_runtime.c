/* SPDX-License-Identifier: MIT */
#include "include/ebpfos_runtime.h"

#include <errno.h>
#include <pthread.h>
#include <stdlib.h>
#include <string.h>

struct object {
	uint64_t handle, contract_id, epoch;
	uint8_t schema_hash[32];
	const struct ebpfos_runtime_package *package;
	struct ebpfos_contract_ops ops;
	size_t active;
	int replacing;
};

struct ebpfos_runtime {
	pthread_mutex_t lock;
	pthread_cond_t changed;
	struct object *objects;
	size_t count, capacity;
};

static struct object *find(struct ebpfos_runtime *runtime, uint64_t handle)
{
	size_t i;
	for (i = 0; i < runtime->count; i++)
		if (runtime->objects[i].handle == handle)
			return &runtime->objects[i];
	return NULL;
}

struct ebpfos_runtime *ebpfos_runtime_create(void)
{
	struct ebpfos_runtime *runtime = calloc(1, sizeof(*runtime));
	if (!runtime)
		return NULL;
	if (pthread_mutex_init(&runtime->lock, NULL)) {
		free(runtime);
		errno = ENOMEM;
		return NULL;
	}
	if (pthread_cond_init(&runtime->changed, NULL)) {
		pthread_mutex_destroy(&runtime->lock);
		free(runtime);
		errno = ENOMEM;
		return NULL;
	}
	return runtime;
}

void ebpfos_runtime_destroy(struct ebpfos_runtime *runtime)
{
	if (!runtime)
		return;
	pthread_mutex_lock(&runtime->lock);
	/* The owner must join callers and publishers before destruction. */
	for (size_t i = 0; i < runtime->count; i++)
		while (runtime->objects[i].active || runtime->objects[i].replacing)
			pthread_cond_wait(&runtime->changed, &runtime->lock);
	pthread_mutex_unlock(&runtime->lock);
	pthread_cond_destroy(&runtime->changed);
	pthread_mutex_destroy(&runtime->lock);
	free(runtime->objects);
	free(runtime);
}

int ebpfos_runtime_register(struct ebpfos_runtime *runtime, uint64_t handle,
	uint64_t contract_id, const uint8_t schema_hash[32],
	const struct ebpfos_contract_ops *ops)
{
	struct object *objects, *object;
	size_t capacity;
	int stateful;
	if (!runtime || !handle || !ops ||
	    !ops->admit || !ops->quiesce || !ops->resume ||
	    !ops->publish) {
		errno = EINVAL;
		return -1;
	}
	stateful = !!(ops->export_state || ops->import_state ||
		      ops->abort_import || ops->release_state);
	if (stateful && (!schema_hash || !ops->export_state ||
			 !ops->import_state || !ops->abort_import ||
			 !ops->release_state)) {
		errno = EINVAL;
		return -1;
	}
	pthread_mutex_lock(&runtime->lock);
	if (find(runtime, handle)) {
		errno = EEXIST;
		goto fail;
	}
	if (runtime->count == runtime->capacity) {
		capacity = runtime->capacity ? runtime->capacity * 2 : 4;
		objects = realloc(runtime->objects, capacity * sizeof(*objects));
		if (!objects) {
			errno = ENOMEM;
			goto fail;
		}
		runtime->objects = objects;
		runtime->capacity = capacity;
	}
	object = &runtime->objects[runtime->count++];
	memset(object, 0, sizeof(*object));
	object->handle = handle;
	object->contract_id = contract_id;
	if (stateful)
		memcpy(object->schema_hash, schema_hash, 32);
	object->ops = *ops;
	pthread_mutex_unlock(&runtime->lock);
	return 0;
fail:
	pthread_mutex_unlock(&runtime->lock);
	return -1;
}

int ebpfos_runtime_lookup(struct ebpfos_runtime *runtime, uint64_t handle,
	struct ebpfos_handle_info *info)
{
	struct object *object;
	if (!runtime || !info) {
		errno = EINVAL;
		return -1;
	}
	pthread_mutex_lock(&runtime->lock);
	object = find(runtime, handle);
	if (!object) {
		pthread_mutex_unlock(&runtime->lock);
		errno = ENOENT;
		return -1;
	}
	*info = (struct ebpfos_handle_info){object->handle, object->contract_id,
		object->epoch, object->package};
	pthread_mutex_unlock(&runtime->lock);
	return 0;
}

int ebpfos_runtime_call(struct ebpfos_runtime *runtime, uint64_t handle,
	uint64_t method, const void *input, size_t input_size,
	void *output, size_t *output_size)
{
	struct object *object;
	const struct ebpfos_runtime_package *package;
	struct ebpfos_contract_ops ops;
	uint64_t epoch;
	int result;
	if (!runtime || !output_size) {
		errno = EINVAL;
		return -1;
	}
	pthread_mutex_lock(&runtime->lock);
	object = find(runtime, handle);
	if (!object) {
		pthread_mutex_unlock(&runtime->lock);
		errno = ENOENT;
		return -1;
	}
	while (object->replacing) {
		pthread_cond_wait(&runtime->changed, &runtime->lock);
		object = find(runtime, handle);
	}
	if (!object->package) {
		pthread_mutex_unlock(&runtime->lock);
		errno = ENOENT;
		return -1;
	}
	if (!object->ops.call) {
		pthread_mutex_unlock(&runtime->lock);
		errno = ENOTSUP;
		return -1;
	}
	object->active++;
	package = object->package;
	epoch = object->epoch;
	ops = object->ops;
	pthread_mutex_unlock(&runtime->lock);
	result = ops.call(package, epoch, method, input, input_size,
			  output, output_size, ops.context);
	pthread_mutex_lock(&runtime->lock);
	object = find(runtime, handle);
	object->active--;
	pthread_cond_broadcast(&runtime->changed);
	pthread_mutex_unlock(&runtime->lock);
	return result;
}

int ebpfos_runtime_replace_at(struct ebpfos_runtime *runtime, uint64_t handle,
	uint64_t expected_epoch, uint64_t target_epoch,
	const struct ebpfos_runtime_package *package)
{
	struct object *object;
	struct ebpfos_contract_ops ops;
	const struct ebpfos_runtime_package *old;
	struct ebpfos_state_chunk chunk = {};
	uint8_t schema_hash[32];
	int exported = 0, imported = 0, quiesced = 0, published = 0;
	int result = -1, saved_errno;
	if (!runtime || !package || !package->program_fds ||
	    !package->program_count || target_epoch <= expected_epoch) {
		errno = EINVAL;
		return -1;
	}
	pthread_mutex_lock(&runtime->lock);
	object = find(runtime, handle);
	if (!object || object->epoch != expected_epoch || object->replacing) {
		errno = !object ? ENOENT : EAGAIN;
		pthread_mutex_unlock(&runtime->lock);
		return -1;
	}
	object->replacing = 1;
	while (object->active) {
		pthread_cond_wait(&runtime->changed, &runtime->lock);
		object = find(runtime, handle);
	}
	old = object->package;
	ops = object->ops;
	memcpy(schema_hash, object->schema_hash, 32);
	pthread_mutex_unlock(&runtime->lock);

	if (ops.admit(package, ops.context))
		goto finish;
	if (ops.quiesce(handle, expected_epoch, ops.context)) {
		saved_errno = errno ? errno : EIO;
		/* Quiesce may have closed one gate before a later gate failed. */
		if (ops.resume(handle, ops.context))
			saved_errno = errno ? errno : EIO;
		errno = saved_errno;
		goto finish;
	}
	quiesced = 1;
	if (ops.export_state) {
		exported = 1;
		if (ops.export_state(old, &chunk, ops.context))
			goto finish;
		if (memcmp(chunk.schema_hash, schema_hash, 32)) {
			errno = EPROTO;
			goto finish;
		}
		imported = 1;
		if (ops.import_state(package, &chunk, ops.context))
			goto finish;
	}
	if (ops.publish(handle, expected_epoch, target_epoch,
			package, ops.context))
		goto finish;
	pthread_mutex_lock(&runtime->lock);
	object = find(runtime, handle);
	object->package = package;
	object->epoch = target_epoch;
	pthread_mutex_unlock(&runtime->lock);
	published = 1;
	result = 0;
finish:
	saved_errno = errno;
	if (!published && imported)
		ops.abort_import(package, ops.context);
	if (exported)
		ops.release_state(&chunk, ops.context);
	if (quiesced) {
		errno = 0;
		if (ops.resume(handle, ops.context)) {
			saved_errno = errno ? errno : EIO;
			result = -1;
		}
	}
	if (!published && ops.abort_candidate)
		ops.abort_candidate(package, ops.context);
	pthread_mutex_lock(&runtime->lock);
	object = find(runtime, handle);
	object->replacing = 0;
	pthread_cond_broadcast(&runtime->changed);
	pthread_mutex_unlock(&runtime->lock);
	if (result)
		errno = saved_errno ? saved_errno : EIO;
	return result;
}

int ebpfos_runtime_replace(struct ebpfos_runtime *runtime, uint64_t handle,
	uint64_t expected_epoch, const struct ebpfos_runtime_package *package)
{
	if (expected_epoch == UINT64_MAX) {
		errno = EINVAL;
		return -1;
	}
	return ebpfos_runtime_replace_at(runtime, handle, expected_epoch,
					expected_epoch + 1, package);
}
