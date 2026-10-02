/* SPDX-License-Identifier: MIT */
#ifndef EBPFOS_RUNTIME_H
#define EBPFOS_RUNTIME_H

#include <stddef.h>
#include <stdint.h>

/* Stable application object identity; a package may contain 1..N programs. */
struct ebpfos_runtime;
struct ebpfos_runtime_package {
	const char *name;
	const int *program_fds;
	size_t program_count;
	void *context;
};

/* Release an export's chunk after success or failure; import copies kept data. */
struct ebpfos_state_chunk {
	void *data;
	size_t size;
	uint8_t schema_hash[32];
};

struct ebpfos_contract_ops {
	/* Prepare all package members and their migration schema as a unit. */
	int (*admit)(const struct ebpfos_runtime_package *package, void *context);
	/* Drain the live object boundary. For epoch 0, gate its native route too. */
	int (*quiesce)(uint64_t handle, uint64_t expected_epoch, void *context);
	/* Reopen acquired gates; safe after quiesce fails with none or some held. */
	int (*resume)(uint64_t handle, void *context);
	/* State hooks are all present or all absent for a stateless contract. */
	/* old_package is NULL for the first Linux-to-component migration. */
	int (*export_state)(const struct ebpfos_runtime_package *old_package,
			    struct ebpfos_state_chunk *chunk, void *context);
	int (*import_state)(const struct ebpfos_runtime_package *new_package,
			    const struct ebpfos_state_chunk *chunk, void *context);
	/* Undo a partial or completed import if import/publication fails. */
	void (*abort_import)(const struct ebpfos_runtime_package *new_package,
			     void *context);
	void (*release_state)(struct ebpfos_state_chunk *chunk, void *context);
	/* Invoke the kernel's compare-and-publish for the complete package. */
	int (*publish)(uint64_t handle, uint64_t expected_epoch,
		       uint64_t next_epoch, const struct ebpfos_runtime_package *package,
		       void *context);
	/* Optional diagnostic callback. Kernel object dispatch uses the kernel root. */
	int (*call)(const struct ebpfos_runtime_package *package, uint64_t epoch,
		    uint64_t method, const void *input, size_t input_size,
		    void *output, size_t *output_size, void *context);
	void *context;
	/* Optional: discard a partially admitted or rejected candidate package.
	 * Called once after every pre-publication failure, even if admit fails.
	 * Never called for a published package, including a failed resume.
	 */
	void (*abort_candidate)(const struct ebpfos_runtime_package *package,
				void *context);
};

struct ebpfos_handle_info {
	uint64_t handle;
	uint64_t contract_id;
	uint64_t epoch;
	const struct ebpfos_runtime_package *package;
};

struct ebpfos_runtime *ebpfos_runtime_create(void);
void ebpfos_runtime_destroy(struct ebpfos_runtime *runtime);
int ebpfos_runtime_register(struct ebpfos_runtime *runtime, uint64_t handle,
	uint64_t contract_id, const uint8_t schema_hash[32],
	const struct ebpfos_contract_ops *ops);
int ebpfos_runtime_lookup(struct ebpfos_runtime *runtime, uint64_t handle,
	struct ebpfos_handle_info *info);
int ebpfos_runtime_replace(struct ebpfos_runtime *runtime, uint64_t handle,
	uint64_t expected_epoch, const struct ebpfos_runtime_package *package);
/* Publish at any target_epoch greater than expected_epoch. */
int ebpfos_runtime_replace_at(struct ebpfos_runtime *runtime, uint64_t handle,
	uint64_t expected_epoch, uint64_t target_epoch,
	const struct ebpfos_runtime_package *package);
/* Test/diagnostic entry. Live OS calls must never route through this API. */
int ebpfos_runtime_call(struct ebpfos_runtime *runtime, uint64_t handle,
	uint64_t method, const void *input, size_t input_size,
	void *output, size_t *output_size);

/* Root gate adapters; a native route has a separate gate for first handoff. */
int ebpfos_runtime_kernel_quiesce(int control_fd, uint64_t handle,
	uint64_t expected_epoch);
int ebpfos_runtime_kernel_resume(int control_fd);

#endif
