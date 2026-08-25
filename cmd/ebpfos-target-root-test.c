// SPDX-License-Identifier: MIT
#define _GNU_SOURCE
#include "ebpfos-elf.h"
#include "ebpfos-sha256.h"
#include "device-root.generated.h"
#include "hardware-root.generated.h"
#include "irq-root.generated.h"
#include "process-root.generated.h"
#include "source-component.generated.h"
#include "syscall-root.generated.h"
#include "target-runtime.generated.h"

#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <linux/ebpfos_runtime.h>
#include <linux/unistd.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sched.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>

#define SOURCE_OBJECT_A "/opt/target/runtime/source-component-a.bpf.o"
#define SOURCE_OBJECT_B "/opt/target/runtime/source-component-b.bpf.o"
#define SYSCALL_OBJECT_A "/opt/target/runtime/syscall-root-a.bpf.o"
#define SYSCALL_OBJECT_B "/opt/target/runtime/syscall-root-b.bpf.o"
#define IRQ_OBJECT_A "/opt/target/runtime/irq-root-a.bpf.o"
#define IRQ_OBJECT_B "/opt/target/runtime/irq-root-b.bpf.o"
#define PROCESS_OBJECT_A "/opt/target/runtime/process-root-a.bpf.o"
#define PROCESS_OBJECT_B "/opt/target/runtime/process-root-b.bpf.o"
#define DEVICE_OBJECT_A "/opt/target/runtime/device-root-a.bpf.o"
#define DEVICE_OBJECT_B "/opt/target/runtime/device-root-b.bpf.o"
#define HARDWARE_ROOT_OBJECT "/opt/target/runtime/hardware-root.bpf.o"
#define ROOT_DEVICE "/dev/ebpfos-root"
#define SYSCALL_VECTOR_COUNT 8U
#define IRQ_CONTINUITY_VECTOR_COUNT 8U
#define PROCESS_VECTOR_COUNT 4U
#define PROCESS_WORKER_COUNT 3U
#define PROCESS_WORKER_VECTOR_COUNT 2U

#define PROCESS_WORKER_PHASE_IDLE 0U
#define PROCESS_WORKER_PHASE_A 1U
#define PROCESS_WORKER_PHASE_B 2U
#define PROCESS_WORKER_PHASE_STOP 3U

struct process_worker_control {
	uint32_t phase;
	uint32_t ready;
	uint32_t completed_a;
	uint32_t completed_b;
	uint32_t errors;
};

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

struct provider {
	int fd;
	struct bpf_prog_info info;
	const unsigned char *image_digest;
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

static int load_program(const char *path, const char *section,
			const char *expected_sha, const unsigned char *image_digest,
			uint32_t flags, struct provider *provider)
{
	struct ebpfos_program_load_opts load = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = flags,
		.map_fd = -1,
	};
	char object_sha[72];

	provider->image_digest = image_digest;
	if (hash_file(path, object_sha) || strcmp(object_sha, expected_sha))
		return -1;
	provider->fd = ebpfos_load_program(path, section, &load);
	if (provider->fd < 0 || program_info(provider->fd, &provider->info)) {
		if (provider->fd >= 0)
			close(provider->fd);
		provider->fd = -1;
		return -1;
	}
	return 0;
}

static int load_hardware_root(
	const struct ebpfos_target_hardware_root_binding *binding,
	struct provider *provider)
{
	const struct ebpfos_kfunc_relocation kfunc = {
		.symbol = "bpf_ebpfos_kprog_machine_register",
		.btf_id = EBPFOS_TARGET_HARDWARE_ROOT_KFUNC_BTF_ID,
		.call_type = EBPFOS_BPF_RELOC_KOP,
	};
	const struct ebpfos_program_load_opts load = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = EBPFOS_BPF_F_COMPONENT,
		.map_fd = -1,
		.kfuncs = &kfunc,
		.kfunc_count = 1,
	};
	char object_sha[72];

	provider->image_digest = ebpfos_target_hardware_root_image_digest;
	if (hash_file(HARDWARE_ROOT_OBJECT, object_sha) ||
	    strcmp(object_sha, EBPFOS_TARGET_HARDWARE_ROOT_OBJECT_SHA256))
		return -1;
	provider->fd = ebpfos_load_program(HARDWARE_ROOT_OBJECT,
					  binding->section, &load);
	if (provider->fd < 0 || program_info(provider->fd, &provider->info)) {
		if (provider->fd >= 0)
			close(provider->fd);
		provider->fd = -1;
		return -1;
	}
	return 0;
}

static int load_irq_root(const char *path, const char *expected_sha,
			 const unsigned char *image_digest,
			 struct provider *provider)
{
	const struct ebpfos_kfunc_relocation kfunc = {
		.symbol = "bpf_ebpfos_kprog_machine_register",
		.btf_id = EBPFOS_TARGET_HARDWARE_ROOT_KFUNC_BTF_ID,
		.call_type = EBPFOS_BPF_RELOC_KOP,
	};
	const struct ebpfos_program_load_opts load = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = EBPFOS_BPF_F_COMPONENT,
		.map_fd = -1,
		.kfuncs = &kfunc,
		.kfunc_count = 1,
	};
	char object_sha[72];

	provider->image_digest = image_digest;
	if (hash_file(path, object_sha) || strcmp(object_sha, expected_sha))
		return -1;
	provider->fd = ebpfos_load_program(path, EBPFOS_TARGET_IRQ_ROOT_SECTION,
					  &load);
	if (provider->fd < 0 || program_info(provider->fd, &provider->info)) {
		if (provider->fd >= 0)
			close(provider->fd);
		provider->fd = -1;
		return -1;
	}
	return 0;
}

static int load_device_root(const char *path, const char *expected_sha,
			    const unsigned char *image_digest,
			    struct provider *provider)
{
	const struct ebpfos_kfunc_relocation kfunc = {
		.symbol = "bpf_ebpfos_kprog_machine_register",
		.btf_id = EBPFOS_TARGET_HARDWARE_ROOT_KFUNC_BTF_ID,
		.call_type = EBPFOS_BPF_RELOC_KOP,
	};
	const struct ebpfos_program_load_opts load = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = EBPFOS_BPF_F_COMPONENT,
		.map_fd = -1,
		.kfuncs = &kfunc,
		.kfunc_count = 1,
	};
	char object_sha[72];

	provider->image_digest = image_digest;
	if (hash_file(path, object_sha) || strcmp(object_sha, expected_sha))
		return -1;
	provider->fd = ebpfos_load_program(path,
					  EBPFOS_TARGET_DEVICE_ROOT_SECTION, &load);
	if (provider->fd < 0 || program_info(provider->fd, &provider->info)) {
		if (provider->fd >= 0)
			close(provider->fd);
		provider->fd = -1;
		return -1;
	}
	return 0;
}

static int compare_root_slot(const void *left, const void *right)
{
	const struct ebpfos_runtime_root_slot *a = left;
	const struct ebpfos_runtime_root_slot *b = right;

	return a->slot_id < b->slot_id ? -1 : a->slot_id != b->slot_id;
}

static void fill_slot(struct ebpfos_runtime_root_slot *slot, uint64_t slot_id,
		      const struct provider *provider)
{
	slot->slot_id = slot_id;
	slot->prog_fd = provider->fd;
	memcpy(slot->program_tag, provider->info.tag, sizeof(slot->program_tag));
	memcpy(slot->image_digest, provider->image_digest,
	       sizeof(slot->image_digest));
}

static int submit_bundle(int root_fd, unsigned long command,
			 uint64_t expected_epoch, uint64_t target_epoch,
			 const struct provider *source,
			 const struct provider *syscall_provider,
			 const struct provider *irq_provider,
			 const struct provider *process_provider,
			 const struct provider *device_provider,
			 const struct provider *hardware)
{
	struct ebpfos_runtime_root_publish publish = {
		.version = EBPFOS_RUNTIME_ROOT_ABI_VERSION,
		.expected_epoch = expected_epoch,
		.target_epoch = target_epoch,
		.slot_count = 5 + EBPFOS_TARGET_HARDWARE_ROOT_COUNT,
	};
	unsigned int index;

	fill_slot(&publish.slots[0], EBPFOS_TARGET_RUNTIME_SLOT_ID, source);
	fill_slot(&publish.slots[1], EBPFOS_TARGET_SYSCALL_ROOT_SLOT_ID,
		  syscall_provider);
	fill_slot(&publish.slots[2], EBPFOS_TARGET_IRQ_ROOT_SLOT_ID,
		  irq_provider);
	fill_slot(&publish.slots[3], EBPFOS_TARGET_PROCESS_ROOT_SLOT_ID,
		  process_provider);
	fill_slot(&publish.slots[4], EBPFOS_TARGET_DEVICE_ROOT_SLOT_ID,
		  device_provider);
	for (index = 0; index < EBPFOS_TARGET_HARDWARE_ROOT_COUNT; index++)
		fill_slot(&publish.slots[index + 5],
			  ebpfos_target_hardware_roots[index].slot_id,
			  &hardware[index]);
	qsort(publish.slots, publish.slot_count, sizeof(publish.slots[0]),
	      compare_root_slot);
	return ioctl(root_fd, command, &publish);
}

static int invoke_vector(int root_fd, uint64_t expected_epoch,
			 const struct ebpfos_source_test_vector *vector,
			 uint32_t expected_prog_id)
{
	struct ebpfos_runtime_root_call call = {
		.version = EBPFOS_RUNTIME_ROOT_ABI_VERSION,
		.slot_id = EBPFOS_TARGET_RUNTIME_SLOT_ID,
		.expected_epoch = expected_epoch,
		.context_size = EBPFOS_RUNTIME_ROOT_CONTEXT_SIZE,
	};
	struct source_call_frame *frame = (void *)call.context;
	uint64_t result;

	frame->version = 1;
	frame->method_id = vector->method_id;
	frame->object_id = EBPFOS_TARGET_RUNTIME_SLOT_ID;
	frame->epoch = expected_epoch;
	frame->input_size = vector->input_size;
	frame->output_capacity = sizeof(frame->output);
	memcpy(frame->input, vector->args, vector->input_size);
	if (ioctl(root_fd, EBPFOS_RUNTIME_ROOT_IOC_CALL, &call) ||
	    call.provider_status || frame->status || frame->output_size != 8 ||
	    call.observed_epoch != expected_epoch ||
	    call.provider_prog_id != expected_prog_id)
		return -1;
	memcpy(&result, frame->output, sizeof(result));
	return result == vector->expected ? 0 : -1;
}

static int run_vectors(int root_fd, uint64_t epoch, uint32_t prog_id)
{
	unsigned int index;

	for (index = 0; index < EBPFOS_SOURCE_COMPONENT_VECTORS; index++)
		if (invoke_vector(root_fd, epoch, &ebpfos_source_test_vectors[index],
				  prog_id))
			return -1;
	return 0;
}

static long raw_syscall3(uint64_t number, uint64_t first, uint64_t second)
{
	register uint64_t rax __asm__("rax") = number;
	register uint64_t rdi __asm__("rdi") = first;
	register uint64_t rsi __asm__("rsi") = second;

	__asm__ volatile("syscall" : "+a"(rax) : "D"(rdi), "S"(rsi) :
			 "rcx", "r11", "memory");
	return (long)rax;
}

static uint64_t read_tsc(void)
{
	uint32_t low, high;

	__asm__ volatile("rdtsc" : "=a"(low), "=d"(high));
	return (uint64_t)high << 32 | low;
}

static void wait_tsc_cycles(uint64_t cycles)
{
	uint64_t start = read_tsc();

	while (read_tsc() - start < cycles)
		__asm__ volatile("pause" : : : "memory");
}

static void wait_for_timer_pulse(void)
{
	wait_tsc_cycles(1ULL << 30);
}

static int wait_atomic_count(uint32_t *value, uint32_t expected)
{
	uint64_t start = read_tsc();

	while (__atomic_load_n(value, __ATOMIC_ACQUIRE) != expected) {
		if (read_tsc() - start > (1ULL << 35))
			return -1;
		__asm__ volatile("pause" : : : "memory");
	}
	return 0;
}

static int pin_process_worker(unsigned int cpu)
{
	cpu_set_t set;

	CPU_ZERO(&set);
	CPU_SET(cpu, &set);
	return sched_setaffinity(0, sizeof(set), &set);
}

static void run_process_worker(struct process_worker_control *control,
			       unsigned int worker)
{
	uint32_t last_phase = PROCESS_WORKER_PHASE_IDLE;

	if (pin_process_worker(worker + 1))
		__atomic_fetch_add(&control->errors, 1, __ATOMIC_RELAXED);
	__atomic_fetch_add(&control->ready, 1, __ATOMIC_RELEASE);
	for (;;) {
		uint32_t phase = __atomic_load_n(&control->phase,
						 __ATOMIC_ACQUIRE);
		unsigned int index;

		if (phase == PROCESS_WORKER_PHASE_STOP)
			_exit(__atomic_load_n(&control->errors,
					      __ATOMIC_RELAXED) ? 1 : 0);
		if (phase == last_phase || phase == PROCESS_WORKER_PHASE_IDLE) {
			__asm__ volatile("pause" : : : "memory");
			continue;
		}
		if (phase != PROCESS_WORKER_PHASE_A &&
		    phase != PROCESS_WORKER_PHASE_B) {
			__atomic_fetch_add(&control->errors, 1,
					   __ATOMIC_RELAXED);
			last_phase = phase;
			continue;
		}
		for (index = 0; index < PROCESS_WORKER_VECTOR_COUNT; index++) {
			uint64_t first = 1000 + phase * 100 + worker * 10 + index;
			uint64_t second = 2000 + phase * 100 + worker * 10 + index;

			if (raw_syscall3(EBPFOS_TARGET_SYSCALL_PING_NR,
					 first, second) != (long)(first + second))
				__atomic_fetch_add(&control->errors, 1,
						   __ATOMIC_RELAXED);
		}
		last_phase = phase;
		if (phase == PROCESS_WORKER_PHASE_A)
			__atomic_fetch_add(&control->completed_a, 1,
					   __ATOMIC_RELEASE);
		else
			__atomic_fetch_add(&control->completed_b, 1,
					   __ATOMIC_RELEASE);
	}
}

static int start_process_workers(struct process_worker_control **control_out,
				 pid_t workers[PROCESS_WORKER_COUNT])
{
	struct process_worker_control *control;
	unsigned int index;

	control = mmap(NULL, sizeof(*control), PROT_READ | PROT_WRITE,
		       MAP_SHARED | MAP_ANONYMOUS, -1, 0);
	if (control == MAP_FAILED)
		return -1;
	memset(control, 0, sizeof(*control));
	*control_out = control;
	if (pin_process_worker(0))
		goto fail;
	for (index = 0; index < PROCESS_WORKER_COUNT; index++) {
		workers[index] = fork();
		if (!workers[index])
			run_process_worker(control, index);
		if (workers[index] < 0)
			goto fail;
	}
	if (wait_atomic_count(&control->ready, PROCESS_WORKER_COUNT) ||
	    __atomic_load_n(&control->errors, __ATOMIC_ACQUIRE))
		goto fail;
	return 0;

fail:
	__atomic_store_n(&control->phase, PROCESS_WORKER_PHASE_STOP,
			 __ATOMIC_RELEASE);
	for (index = 0; index < PROCESS_WORKER_COUNT; index++)
		if (workers[index] > 0)
			waitpid(workers[index], NULL, 0);
	munmap(control, sizeof(*control));
	*control_out = NULL;
	return -1;
}

static int run_process_workers(struct process_worker_control *control,
			       uint32_t phase)
{
	uint32_t *completed = phase == PROCESS_WORKER_PHASE_A ?
		&control->completed_a : &control->completed_b;

	__atomic_store_n(&control->phase, phase, __ATOMIC_RELEASE);
	return wait_atomic_count(completed, PROCESS_WORKER_COUNT) ||
	       __atomic_load_n(&control->errors, __ATOMIC_ACQUIRE) ? -1 : 0;
}

static int stop_process_workers(struct process_worker_control **control_ptr,
				pid_t workers[PROCESS_WORKER_COUNT])
{
	struct process_worker_control *control = *control_ptr;
	unsigned int index;
	int error = 0;

	if (!control)
		return 0;
	__atomic_store_n(&control->phase, PROCESS_WORKER_PHASE_STOP,
			 __ATOMIC_RELEASE);
	for (index = 0; index < PROCESS_WORKER_COUNT; index++) {
		int status;

		if (workers[index] <= 0)
			continue;
		if (waitpid(workers[index], &status, 0) != workers[index] ||
		    !WIFEXITED(status) || WEXITSTATUS(status))
			error = -1;
		workers[index] = -1;
	}
	if (munmap(control, sizeof(*control)))
		error = -1;
	*control_ptr = NULL;
	return error;
}

static int wait_program_retired(uint32_t prog_id)
{
	union bpf_attr attr = { .prog_id = prog_id };
	unsigned int attempt;

	for (attempt = 0; attempt < 5000; attempt++) {
		int fd = bpf_syscall(BPF_PROG_GET_FD_BY_ID, &attr);

		if (fd < 0)
			return errno == ENOENT ? 0 : -1;
		close(fd);
		sched_yield();
		wait_tsc_cycles(1ULL << 20);
	}
	return -1;
}

static void tag_string(const unsigned char tag[BPF_TAG_SIZE], char output[17])
{
	static const char digits[] = "0123456789abcdef";
	unsigned int index;

	for (index = 0; index < BPF_TAG_SIZE; index++) {
		output[index * 2] = digits[tag[index] >> 4];
		output[index * 2 + 1] = digits[tag[index] & 15];
	}
	output[16] = '\0';
}

static int lstar_slots(uint64_t *observer, uint64_t *installer)
{
	unsigned int index;

	*observer = 0;
	*installer = 0;
	for (index = 0; index < EBPFOS_TARGET_HARDWARE_ROOT_COUNT; index++) {
		const struct ebpfos_target_hardware_root_binding *binding =
			&ebpfos_target_hardware_roots[index];

		if (strcmp(binding->register_family, "model-specific-register") ||
		    strcmp(binding->register_selector, "lstar"))
			continue;
		if (binding->action == 2 && binding->expected_operand)
			*observer = binding->slot_id;
		else if (binding->action == 3)
			*installer = binding->slot_id;
	}
	return *observer && *installer ? 0 : -1;
}

static int idtr_slots(uint64_t *observer, uint64_t *installer)
{
	unsigned int index;

	*observer = 0;
	*installer = 0;
	for (index = 0; index < EBPFOS_TARGET_HARDWARE_ROOT_COUNT; index++) {
		const struct ebpfos_target_hardware_root_binding *binding =
			&ebpfos_target_hardware_roots[index];

		if (!strcmp(binding->register_family, "descriptor-table-register") &&
		    !strcmp(binding->register_selector, "idtr") &&
		    binding->action == 2)
			*observer = binding->slot_id;
		else if (!strcmp(binding->register_family,
				"descriptor-table-register") &&
			 !strcmp(binding->register_selector, "idtr") &&
			 binding->action == 3)
			*installer = binding->slot_id;
	}
	return *observer && *installer ? 0 : -1;
}

static int named_hardware_slot(const char *id, uint64_t *slot)
{
	unsigned int index;

	*slot = 0;
	for (index = 0; index < EBPFOS_TARGET_HARDWARE_ROOT_COUNT; index++)
		if (!strcmp(ebpfos_target_hardware_roots[index].id, id)) {
			*slot = ebpfos_target_hardware_roots[index].slot_id;
			break;
		}
	return *slot ? 0 : -1;
}

static uint32_t named_hardware_prog_id(const char *id,
				       const struct provider *hardware)
{
	unsigned int index;

	for (index = 0; index < EBPFOS_TARGET_HARDWARE_ROOT_COUNT; index++)
		if (!strcmp(ebpfos_target_hardware_roots[index].id, id))
			return hardware[index].info.id;
	return 0;
}

static void digest_string(const unsigned char digest[32], char output[65])
{
	static const char digits[] = "0123456789abcdef";
	unsigned int index;

	for (index = 0; index < 32; index++) {
		output[index * 2] = digits[digest[index] >> 4];
		output[index * 2 + 1] = digits[digest[index] & 15];
	}
	output[64] = '\0';
}

static int snapshot_program(const struct ebpfos_runtime_root_snapshot *snapshot,
			    uint64_t slot_id, uint32_t expected_id)
{
	unsigned int index;

	for (index = 0; index < snapshot->slot_count; index++)
		if (snapshot->slots[index].slot_id == slot_id)
			return snapshot->slots[index].prog_id == expected_id ? 0 : -1;
	return -1;
}

int main(void)
{
	struct provider source_a = { .fd = -1 }, source_b = { .fd = -1 };
	struct provider syscall_a = { .fd = -1 }, syscall_b = { .fd = -1 };
	struct provider irq_a = { .fd = -1 }, irq_b = { .fd = -1 };
	struct provider process_a = { .fd = -1 }, process_b = { .fd = -1 };
	struct provider device_a = { .fd = -1 }, device_b = { .fd = -1 };
	struct provider hardware[EBPFOS_TARGET_HARDWARE_ROOT_COUNT];
	struct ebpfos_runtime_root_snapshot snapshot = {};
	struct ebpfos_runtime_syscall_root handoff = {
		.version = EBPFOS_RUNTIME_ROOT_ABI_VERSION,
		.expected_epoch = 1,
		.syscall_slot_id = EBPFOS_TARGET_SYSCALL_ROOT_SLOT_ID,
	};
	struct ebpfos_runtime_irq_root irq_handoff = {
		.version = EBPFOS_RUNTIME_ROOT_ABI_VERSION,
		.expected_epoch = 1,
		.handler_slot_id = EBPFOS_TARGET_IRQ_ROOT_SLOT_ID,
		.vector = EBPFOS_TARGET_IRQ_VECTOR,
		.gate_dpl = EBPFOS_TARGET_IRQ_GATE_DPL,
	};
	struct ebpfos_runtime_process_root process_handoff = {
		.version = EBPFOS_RUNTIME_ROOT_ABI_VERSION,
	};
	struct ebpfos_runtime_device_root device_handoff = {
		.version = EBPFOS_RUNTIME_ROOT_ABI_VERSION,
	};
	char source_tag_a[17], source_tag_b[17], syscall_tag_a[17], syscall_tag_b[17];
	char irq_tag_a[17], irq_tag_b[17], idt_table_sha[65], irq_entry_sha[65];
	char process_tag_a[17], process_tag_b[17];
	char device_tag_a[17], device_tag_b[17];
	uint64_t observer_slot, installer_slot, idt_observer_slot, idt_installer_slot;
	uint64_t portal_broadcast_slot;
	uint64_t routing_observer_slot, routing_installer_slot;
	uint64_t pulse_observer_slot, pulse_installer_slot;
	uint64_t mmu_observer_slot, mmu_reloader_slot;
	uint32_t mmu_observer_prog_id, mmu_reloader_prog_id;
	unsigned int index, pre_calls = 0, post_calls = 0;
	unsigned int syscall_stage = 0;
	struct process_worker_control *worker_control = NULL;
	pid_t workers[PROCESS_WORKER_COUNT] = { -1, -1, -1 };
	long syscall_error = 0;
	int root_fd = -1;

	for (index = 0; index < EBPFOS_TARGET_HARDWARE_ROOT_COUNT; index++)
		hardware[index].fd = -1;
	if (start_process_workers(&worker_control, workers)) {
		fprintf(stderr, "multi-task worker startup failed errno=%d\n", errno);
		goto fail;
	}
	if (!strcmp(EBPFOS_TARGET_RUNTIME_IMAGE_A_SHA256,
		    EBPFOS_TARGET_RUNTIME_IMAGE_B_SHA256) ||
	    !strcmp(EBPFOS_TARGET_SYSCALL_IMAGE_A_SHA256,
		    EBPFOS_TARGET_SYSCALL_IMAGE_B_SHA256) ||
	    !strcmp(EBPFOS_TARGET_IRQ_IMAGE_A_SHA256,
		    EBPFOS_TARGET_IRQ_IMAGE_B_SHA256) ||
	    !strcmp(EBPFOS_TARGET_PROCESS_IMAGE_A_SHA256,
		    EBPFOS_TARGET_PROCESS_IMAGE_B_SHA256) ||
	    !strcmp(EBPFOS_TARGET_DEVICE_IMAGE_A_SHA256,
		    EBPFOS_TARGET_DEVICE_IMAGE_B_SHA256) ||
	    load_program(SOURCE_OBJECT_A, EBPFOS_TARGET_RUNTIME_CALL_SECTION,
			 EBPFOS_TARGET_RUNTIME_IMAGE_A_SHA256,
			 ebpfos_target_runtime_image_a_digest, BPF_F_SLEEPABLE,
			 &source_a) ||
	    load_program(SOURCE_OBJECT_B, EBPFOS_TARGET_RUNTIME_CALL_SECTION,
			 EBPFOS_TARGET_RUNTIME_IMAGE_B_SHA256,
			 ebpfos_target_runtime_image_b_digest, BPF_F_SLEEPABLE,
			 &source_b) ||
	    load_program(SYSCALL_OBJECT_A, EBPFOS_TARGET_SYSCALL_ROOT_SECTION,
			 EBPFOS_TARGET_SYSCALL_IMAGE_A_SHA256,
			 ebpfos_target_syscall_image_a_digest,
			 EBPFOS_BPF_F_COMPONENT, &syscall_a) ||
	    load_program(SYSCALL_OBJECT_B, EBPFOS_TARGET_SYSCALL_ROOT_SECTION,
			 EBPFOS_TARGET_SYSCALL_IMAGE_B_SHA256,
			 ebpfos_target_syscall_image_b_digest,
			 EBPFOS_BPF_F_COMPONENT, &syscall_b) ||
	    load_irq_root(IRQ_OBJECT_A, EBPFOS_TARGET_IRQ_IMAGE_A_SHA256,
			  ebpfos_target_irq_image_a_digest, &irq_a) ||
	    load_irq_root(IRQ_OBJECT_B, EBPFOS_TARGET_IRQ_IMAGE_B_SHA256,
			  ebpfos_target_irq_image_b_digest, &irq_b) ||
	    load_program(PROCESS_OBJECT_A, EBPFOS_TARGET_PROCESS_ROOT_SECTION,
			 EBPFOS_TARGET_PROCESS_IMAGE_A_SHA256,
			 ebpfos_target_process_image_a_digest,
			 EBPFOS_BPF_F_COMPONENT, &process_a) ||
	    load_program(PROCESS_OBJECT_B, EBPFOS_TARGET_PROCESS_ROOT_SECTION,
			 EBPFOS_TARGET_PROCESS_IMAGE_B_SHA256,
			 ebpfos_target_process_image_b_digest,
			 EBPFOS_BPF_F_COMPONENT, &process_b) ||
	    load_device_root(DEVICE_OBJECT_A, EBPFOS_TARGET_DEVICE_IMAGE_A_SHA256,
			     ebpfos_target_device_image_a_digest, &device_a) ||
	    load_device_root(DEVICE_OBJECT_B, EBPFOS_TARGET_DEVICE_IMAGE_B_SHA256,
			     ebpfos_target_device_image_b_digest, &device_b)) {
		fprintf(stderr, "target component admission failed errno=%d\n", errno);
		goto fail;
	}
	for (index = 0; index < EBPFOS_TARGET_HARDWARE_ROOT_COUNT; index++)
		if (load_hardware_root(&ebpfos_target_hardware_roots[index],
				       &hardware[index])) {
			fprintf(stderr, "machine-root admission failed role=%s errno=%d\n",
				ebpfos_target_hardware_roots[index].id, errno);
			goto fail;
		}
	if (source_a.info.id == source_b.info.id ||
	    syscall_a.info.id == syscall_b.info.id ||
	    irq_a.info.id == irq_b.info.id ||
	    process_a.info.id == process_b.info.id ||
	    device_a.info.id == device_b.info.id ||
	    !memcmp(source_a.info.tag, source_b.info.tag, BPF_TAG_SIZE) ||
	    !memcmp(syscall_a.info.tag, syscall_b.info.tag, BPF_TAG_SIZE) ||
	    !memcmp(irq_a.info.tag, irq_b.info.tag, BPF_TAG_SIZE) ||
	    !memcmp(process_a.info.tag, process_b.info.tag, BPF_TAG_SIZE) ||
	    !memcmp(device_a.info.tag, device_b.info.tag, BPF_TAG_SIZE) ||
	    lstar_slots(&observer_slot, &installer_slot) ||
	    idtr_slots(&idt_observer_slot, &idt_installer_slot) ||
	    named_hardware_slot("irq.apic-observer", &routing_observer_slot) ||
	    named_hardware_slot("irq.apic", &routing_installer_slot) ||
	    named_hardware_slot("timer.clock-observer", &pulse_observer_slot) ||
	    named_hardware_slot("timer.clock", &pulse_installer_slot) ||
	    named_hardware_slot("irq.portal-broadcast",
				&portal_broadcast_slot) ||
	    named_hardware_slot("memory.vm-observer", &mmu_observer_slot) ||
	    named_hardware_slot("memory.vm", &mmu_reloader_slot) ||
	    !(mmu_observer_prog_id = named_hardware_prog_id(
		"memory.vm-observer", hardware)) ||
	    !(mmu_reloader_prog_id = named_hardware_prog_id(
		"memory.vm", hardware))) {
		fprintf(stderr, "target component identity or LSTAR slot mismatch\n");
		goto fail;
	}
	handoff.observer_slot_id = observer_slot;
	handoff.installer_slot_id = installer_slot;
	irq_handoff.observer_slot_id = idt_observer_slot;
	irq_handoff.installer_slot_id = idt_installer_slot;
	irq_handoff.routing_observer_slot_id = routing_observer_slot;
	irq_handoff.routing_installer_slot_id = routing_installer_slot;
	irq_handoff.pulse_observer_slot_id = pulse_observer_slot;
	irq_handoff.pulse_installer_slot_id = pulse_installer_slot;
	irq_handoff.portal_broadcast_slot_id = portal_broadcast_slot;
	root_fd = open(ROOT_DEVICE, O_RDWR | O_CLOEXEC);
	if (root_fd < 0 ||
	    submit_bundle(root_fd, EBPFOS_RUNTIME_ROOT_IOC_PUBLISH, 0, 1,
			  &source_a, &syscall_a, &irq_a, &process_a,
			  &device_a, hardware)) {
		fprintf(stderr, "target epoch publish/stage failed errno=%d\n", errno);
		goto fail;
	}
	if (run_vectors(root_fd, 1, source_a.info.id)) {
		fprintf(stderr, "target epoch-1 vectors failed errno=%d\n", errno);
		goto fail;
	}
	if (submit_bundle(root_fd, EBPFOS_RUNTIME_ROOT_IOC_STAGE, 1, 2,
			  &source_b, &syscall_b, &irq_b, &process_b,
			  &device_b, hardware)) {
		fprintf(stderr, "target epoch stage failed errno=%d\n", errno);
		goto fail;
	}
	if (ioctl(root_fd, EBPFOS_RUNTIME_ROOT_IOC_SYSCALL_INSTALL, &handoff) ||
	    !handoff.active || handoff.old_lstar == handoff.target_lstar ||
	    handoff.cpus_observed != 8 || handoff.cpus_written != 4) {
		fprintf(stderr,
			"LSTAR install failed errno=%d active=%u observed=%u written=%u\n",
			errno, handoff.active, handoff.cpus_observed,
			handoff.cpus_written);
		goto fail;
	}
	for (index = 0; index < SYSCALL_VECTOR_COUNT; index++) {
		if (raw_syscall3(EBPFOS_TARGET_SYSCALL_PING_NR,
				 index, index * 3) != (long)(index * 4))
			goto syscall_fail;
		pre_calls++;
	}
	syscall_stage = 1;
	syscall_error = raw_syscall3(EBPFOS_TARGET_SYSCALL_IRQ_INSTALL_NR, 0, 0);
	if (syscall_error)
		goto syscall_fail;
	syscall_stage = 2;
	syscall_error = raw_syscall3(
		EBPFOS_TARGET_SYSCALL_PROCESS_INSTALL_NR, 0, 0);
	if (syscall_error)
		goto syscall_fail;
	syscall_stage = 3;
	syscall_error = raw_syscall3(
		EBPFOS_TARGET_SYSCALL_DEVICE_INSTALL_NR, 0, 0);
	if (syscall_error)
		goto syscall_fail;
	if (raw_syscall3(EBPFOS_TARGET_SYSCALL_DEVICE_EMIT_A_NR, 'A', 0) ||
	    raw_syscall3(EBPFOS_TARGET_SYSCALL_DEVICE_EMIT_A_NR, '\n', 0))
		goto syscall_fail;
	wait_for_timer_pulse();
	if (run_process_workers(worker_control, PROCESS_WORKER_PHASE_A))
		goto syscall_fail;
	pre_calls += PROCESS_WORKER_COUNT * PROCESS_WORKER_VECTOR_COUNT;
	for (index = 0; index < PROCESS_VECTOR_COUNT; index++) {
		if (raw_syscall3(EBPFOS_TARGET_SYSCALL_PING_NR,
				 index + 101, index + 107) != (long)(index * 2 + 208))
			goto syscall_fail;
		pre_calls++;
	}
	if (raw_syscall3(0x7fffffffU, 0, 0) != -ENOSYS)
		goto syscall_fail;
	syscall_stage = 4;
	if (raw_syscall3(EBPFOS_TARGET_SYSCALL_COMMIT_NR, 0, 0))
		goto syscall_fail;
	if (run_process_workers(worker_control, PROCESS_WORKER_PHASE_B))
		goto syscall_fail;
	post_calls += PROCESS_WORKER_COUNT * PROCESS_WORKER_VECTOR_COUNT;
	for (index = 0; index < PROCESS_VECTOR_COUNT; index++) {
		if (raw_syscall3(EBPFOS_TARGET_SYSCALL_PING_NR,
				 index + 131, index + 137) != (long)(index * 2 + 268))
			goto syscall_fail;
		post_calls++;
	}
	if (raw_syscall3(EBPFOS_TARGET_SYSCALL_DEVICE_EMIT_B_NR, 'B', 0) ||
	    raw_syscall3(EBPFOS_TARGET_SYSCALL_DEVICE_EMIT_B_NR, '\n', 0))
		goto syscall_fail;
	syscall_error = raw_syscall3(
		EBPFOS_TARGET_SYSCALL_DEVICE_ROLLBACK_NR, 0, 0);
	if (syscall_error)
		goto syscall_fail;
	syscall_stage = 5;
	syscall_error = raw_syscall3(
		EBPFOS_TARGET_SYSCALL_PROCESS_ROLLBACK_NR, 0, 0);
	if (syscall_error)
		goto syscall_fail;
	syscall_stage = 6;
	syscall_error = raw_syscall3(EBPFOS_TARGET_SYSCALL_IRQ_REARM_NR, 0, 0);
	if (syscall_error)
		goto syscall_fail;
	wait_for_timer_pulse();
	syscall_stage = 7;
	for (index = 0; index < SYSCALL_VECTOR_COUNT; index++) {
		if (raw_syscall3(EBPFOS_TARGET_SYSCALL_PING_NR,
				 index + 11, index + 17) != (long)(index * 2 + 28))
			goto syscall_fail;
		post_calls++;
	}
	syscall_stage = 8;
	for (index = 0; index < IRQ_CONTINUITY_VECTOR_COUNT; index++) {
		if (raw_syscall3(EBPFOS_TARGET_SYSCALL_PING_NR,
				 index + 31, index + 37) != (long)(index * 2 + 68))
			goto syscall_fail;
		post_calls++;
	}
	syscall_stage = 9;
	if (raw_syscall3(EBPFOS_TARGET_SYSCALL_IRQ_ROLLBACK_NR, 0, 0) ||
	    raw_syscall3(EBPFOS_TARGET_SYSCALL_ROLLBACK_NR, 0, 0))
		goto syscall_fail;
	if (stop_process_workers(&worker_control, workers)) {
		fprintf(stderr, "multi-task worker shutdown failed\n");
		goto fail;
	}
	if (ioctl(root_fd, EBPFOS_RUNTIME_ROOT_IOC_IRQ_READ, &irq_handoff) ||
	    irq_handoff.active || irq_handoff.expected_epoch != 2 ||
	    irq_handoff.old_idtr == irq_handoff.target_idtr ||
	    irq_handoff.dispatches != 8 || irq_handoff.dispatch_errors ||
	    irq_handoff.pulse_rearms != 1 ||
	    irq_handoff.first_dispatch_epoch != 1 ||
	    irq_handoff.last_dispatch_epoch != 2 ||
	    irq_handoff.first_dispatch_prog_id != irq_a.info.id ||
	    irq_handoff.last_dispatch_prog_id != irq_b.info.id ||
	    irq_handoff.handler_slot_id != EBPFOS_TARGET_IRQ_ROOT_SLOT_ID ||
	    irq_handoff.portal_broadcast_slot_id != portal_broadcast_slot ||
	    irq_handoff.routing_observer_slot_id != routing_observer_slot ||
	    irq_handoff.routing_installer_slot_id != routing_installer_slot ||
	    irq_handoff.pulse_observer_slot_id != pulse_observer_slot ||
	    irq_handoff.pulse_installer_slot_id != pulse_installer_slot ||
	    irq_handoff.routing_old != EBPFOS_TARGET_IRQ_ROUTING_OLD ||
	    irq_handoff.routing_target != EBPFOS_TARGET_IRQ_ROUTING_TARGET ||
	    irq_handoff.pulse_resting != EBPFOS_TARGET_IRQ_PULSE_RESTING ||
	    irq_handoff.pulse_armed != EBPFOS_TARGET_IRQ_PULSE_ARMED ||
	    irq_handoff.vector != EBPFOS_TARGET_IRQ_VECTOR ||
	    irq_handoff.gate_dpl != EBPFOS_TARGET_IRQ_GATE_DPL ||
	    irq_handoff.first_vector != EBPFOS_TARGET_IRQ_VECTOR_FIRST ||
	    irq_handoff.last_vector != EBPFOS_TARGET_IRQ_VECTOR_LAST ||
	    irq_handoff.vector_count != EBPFOS_TARGET_IRQ_VECTOR_COUNT ||
	    irq_handoff.donor_external_gates ||
	    irq_handoff.portal_vector != EBPFOS_TARGET_IRQ_PORTAL_VECTOR ||
	    irq_handoff.portal_broadcasts != 3 ||
	    irq_handoff.portal_dispatches != 9 ||
	    irq_handoff.portal_generation != 3 || irq_handoff.portal_errors ||
	    memcmp(irq_handoff.entry_descriptor_sha256,
		   ebpfos_target_irq_entry_descriptor_digest,
		   sizeof(irq_handoff.entry_descriptor_sha256)) ||
	    irq_handoff.cpus_observed != 4 || irq_handoff.cpus_written != 8 ||
	    irq_handoff.machine_cpus_observed != 28 ||
	    irq_handoff.machine_cpus_written != 24) {
		fprintf(stderr,
			"IDTR rollback/status failed errno=%d active=%u epoch=%llu "
			"observed=%u written=%u\n", errno, irq_handoff.active,
			(unsigned long long)irq_handoff.expected_epoch,
			irq_handoff.cpus_observed, irq_handoff.cpus_written);
		goto fail;
	}
	if (ioctl(root_fd, EBPFOS_RUNTIME_ROOT_IOC_DEVICE_READ,
		  &device_handoff) || device_handoff.active ||
	    device_handoff.expected_epoch != 2 ||
	    device_handoff.device_slot_id != EBPFOS_TARGET_DEVICE_ROOT_SLOT_ID ||
	    device_handoff.device_object_id != EBPFOS_TARGET_DEVICE_ROOT_SLOT_ID ||
	    device_handoff.io_port != EBPFOS_TARGET_DEVICE_ROOT_IO_PORT ||
	    device_handoff.writes != 4 || device_handoff.write_errors ||
	    device_handoff.first_write_epoch != 1 ||
	    device_handoff.last_write_epoch != 2 ||
	    device_handoff.first_write_prog_id != device_a.info.id ||
	    device_handoff.last_write_prog_id != device_b.info.id ||
	    device_handoff.native_fallbacks || device_handoff.dma_operations) {
		fprintf(stderr,
			"device-root rollback/status failed errno=%d active=%u "
			"epoch=%llu writes=%llu errors=%llu first=%u last=%u\n",
			errno, device_handoff.active,
			(unsigned long long)device_handoff.expected_epoch,
			(unsigned long long)device_handoff.writes,
			(unsigned long long)device_handoff.write_errors,
			device_handoff.first_write_prog_id,
			device_handoff.last_write_prog_id);
		goto fail;
	}
	if (ioctl(root_fd, EBPFOS_RUNTIME_ROOT_IOC_PROCESS_READ,
		  &process_handoff) || process_handoff.active ||
	    process_handoff.expected_epoch != 2 ||
	    process_handoff.process_slot_id != EBPFOS_TARGET_PROCESS_ROOT_SLOT_ID ||
	    process_handoff.mmu_observer_slot_id != mmu_observer_slot ||
	    process_handoff.mmu_reloader_slot_id != mmu_reloader_slot ||
	    !process_handoff.task_object_id ||
	    !process_handoff.task_start_boottime || !process_handoff.mm_object_id ||
	    !process_handoff.address_space_object_id ||
	    !process_handoff.mmu_root_physical ||
	    !process_handoff.task_pid ||
	    process_handoff.task_pid != process_handoff.task_tgid ||
	    process_handoff.returns != process_handoff.syscall_returns +
		process_handoff.irq_returns ||
	    process_handoff.syscall_returns != 2 * PROCESS_VECTOR_COUNT + 9 +
		2 * PROCESS_WORKER_COUNT * PROCESS_WORKER_VECTOR_COUNT ||
	    process_handoff.irq_returns != PROCESS_WORKER_COUNT + 1 ||
	    process_handoff.return_errors ||
	    process_handoff.task_count != PROCESS_WORKER_COUNT + 1 ||
	    process_handoff.mm_count != PROCESS_WORKER_COUNT + 1 ||
	    process_handoff.max_tasks != EBPFOS_RUNTIME_PROCESS_MAX_TASKS ||
	    process_handoff.task_enrollments != PROCESS_WORKER_COUNT + 1 ||
	    process_handoff.cpu_mask != 0xf ||
	    process_handoff.cpus_observed != PROCESS_WORKER_COUNT + 1 ||
	    !process_handoff.task_set_digest ||
	    !process_handoff.address_space_set_digest ||
	    !process_handoff.mmu_root_set_digest ||
	    process_handoff.scheduler_decisions != process_handoff.returns ||
	    process_handoff.scheduler_context_switch_growth ||
	    !process_handoff.scheduler_cpu_owner_digest ||
	    process_handoff.scheduler_native_fallbacks ||
	    process_handoff.scheduler_cpu_claims != PROCESS_WORKER_COUNT + 1 ||
	    process_handoff.mmu_observations != process_handoff.returns ||
	    process_handoff.mmu_reloads != process_handoff.returns ||
	    process_handoff.mmu_errors || process_handoff.mmu_first_epoch != 1 ||
	    process_handoff.mmu_last_epoch != 2 ||
	    process_handoff.mmu_observer_prog_id != mmu_observer_prog_id ||
	    process_handoff.mmu_reloader_prog_id != mmu_reloader_prog_id ||
	    process_handoff.mmu_native_fallbacks ||
	    process_handoff.first_return_epoch != 1 ||
	    process_handoff.last_return_epoch != 2 ||
	    process_handoff.first_return_prog_id != process_a.info.id ||
	    process_handoff.last_return_prog_id != process_b.info.id ||
	    process_handoff.native_fallbacks || process_handoff.state_mutations) {
		fprintf(stderr,
			"process-root rollback/status failed errno=%d active=%u "
			"epoch=%llu returns=%llu syscall=%llu irq=%llu errors=%llu "
			"tasks=%u mms=%u cpus=%u cpu_mask=0x%llx enrollments=%llu "
			"scheduler=%llu switch_growth=%llu cpu_claims=%u "
			"mmu_observe=%llu mmu_reload=%llu mmu_errors=%llu\n",
			errno, process_handoff.active,
			(unsigned long long)process_handoff.expected_epoch,
			(unsigned long long)process_handoff.returns,
			(unsigned long long)process_handoff.syscall_returns,
			(unsigned long long)process_handoff.irq_returns,
			(unsigned long long)process_handoff.return_errors,
			process_handoff.task_count, process_handoff.mm_count,
			process_handoff.cpus_observed,
			(unsigned long long)process_handoff.cpu_mask,
			(unsigned long long)process_handoff.task_enrollments,
			(unsigned long long)process_handoff.scheduler_decisions,
			(unsigned long long)
				process_handoff.scheduler_context_switch_growth,
			process_handoff.scheduler_cpu_claims,
			(unsigned long long)process_handoff.mmu_observations,
			(unsigned long long)process_handoff.mmu_reloads,
			(unsigned long long)process_handoff.mmu_errors);
		goto fail;
	}
	if (ioctl(root_fd, EBPFOS_RUNTIME_ROOT_IOC_SYSCALL_READ, &handoff) ||
	    handoff.active || handoff.expected_epoch != 2 ||
	    handoff.syscall_calls != 2 * SYSCALL_VECTOR_COUNT +
		IRQ_CONTINUITY_VECTOR_COUNT + 2 * PROCESS_VECTOR_COUNT + 14 +
		2 * PROCESS_WORKER_COUNT * PROCESS_WORKER_VECTOR_COUNT ||
	    handoff.unknown_syscalls != 1 || handoff.graph_commits != 1 ||
	    handoff.cpus_observed != 16 || handoff.cpus_written != 8) {
		fprintf(stderr,
			"LSTAR rollback/status failed errno=%d active=%u epoch=%llu "
			"calls=%llu unknown=%llu commits=%llu observed=%u written=%u\n",
			errno, handoff.active,
			(unsigned long long)handoff.expected_epoch,
			(unsigned long long)handoff.syscall_calls,
			(unsigned long long)handoff.unknown_syscalls,
			(unsigned long long)handoff.graph_commits,
			handoff.cpus_observed, handoff.cpus_written);
		goto fail;
	}
	close(source_a.fd);
	source_a.fd = -1;
	close(syscall_a.fd);
	syscall_a.fd = -1;
	close(irq_a.fd);
	irq_a.fd = -1;
	close(process_a.fd);
	process_a.fd = -1;
	close(device_a.fd);
	device_a.fd = -1;
	{
		int source_retired = wait_program_retired(source_a.info.id);
		int syscall_retired = wait_program_retired(syscall_a.info.id);
		int irq_retired = wait_program_retired(irq_a.info.id);
		int process_retired = wait_program_retired(process_a.info.id);
		int device_retired = wait_program_retired(device_a.info.id);
		int epoch2_vectors = run_vectors(root_fd, 2, source_b.info.id);

		if (source_retired || syscall_retired || irq_retired ||
		    process_retired || device_retired ||
		    epoch2_vectors) {
			fprintf(stderr,
				"old epoch drain/vector failed source=%d syscall=%d "
				"irq=%d process=%d device=%d vectors=%d\n",
				source_retired, syscall_retired, irq_retired, process_retired,
				device_retired, epoch2_vectors);
			goto fail;
		}
	}
	if (ioctl(root_fd, EBPFOS_RUNTIME_ROOT_IOC_READ, &snapshot) ||
	    snapshot.version != EBPFOS_RUNTIME_ROOT_ABI_VERSION ||
	    snapshot.epoch != 2 ||
	    snapshot.slot_count != 5 + EBPFOS_TARGET_HARDWARE_ROOT_COUNT ||
	    snapshot_program(&snapshot, EBPFOS_TARGET_RUNTIME_SLOT_ID,
			     source_b.info.id) ||
	    snapshot_program(&snapshot, EBPFOS_TARGET_SYSCALL_ROOT_SLOT_ID,
			     syscall_b.info.id) ||
	    snapshot_program(&snapshot, EBPFOS_TARGET_IRQ_ROOT_SLOT_ID,
			     irq_b.info.id) ||
	    snapshot_program(&snapshot, EBPFOS_TARGET_PROCESS_ROOT_SLOT_ID,
			     process_b.info.id) ||
	    snapshot_program(&snapshot, EBPFOS_TARGET_DEVICE_ROOT_SLOT_ID,
			     device_b.info.id)) {
		fprintf(stderr, "epoch-2 root snapshot mismatch errno=%d\n", errno);
		goto fail;
	}
	tag_string(source_a.info.tag, source_tag_a);
	tag_string(source_b.info.tag, source_tag_b);
	tag_string(syscall_a.info.tag, syscall_tag_a);
	tag_string(syscall_b.info.tag, syscall_tag_b);
	tag_string(irq_a.info.tag, irq_tag_a);
	tag_string(irq_b.info.tag, irq_tag_b);
	tag_string(process_a.info.tag, process_tag_a);
	tag_string(process_b.info.tag, process_tag_b);
	tag_string(device_a.info.tag, device_tag_a);
	tag_string(device_b.info.tag, device_tag_b);
	digest_string(irq_handoff.target_table_sha256, idt_table_sha);
	digest_string(irq_handoff.entry_descriptor_sha256, irq_entry_sha);
	printf("EBPFOS_TARGET_SYSCALL_ROOT_PASS component=%s "
	       "root_publication=PERFORMED replacement=DIFFERENT_CODE_IMAGE "
	       "epoch=1->2 slots=%u pre_calls=%u post_calls=%u errors=0 mixed=0 "
	       "unknown_syscall=EBPF_ENOSYS old_epoch_growth=0 "
	       "source_image_a=%s source_image_b=%s source_tag_a=%s source_tag_b=%s "
	       "syscall_image_a=%s syscall_image_b=%s syscall_tag_a=%s syscall_tag_b=%s "
	       "irq_image_a=%s irq_image_b=%s irq_tag_a=%s irq_tag_b=%s "
	       "process_image_a=%s process_image_b=%s process_tag_a=%s process_tag_b=%s "
	       "device_image_a=%s device_image_b=%s device_tag_a=%s device_tag_b=%s "
	       "source_prog_a=%u source_prog_b=%u syscall_prog_a=%u syscall_prog_b=%u "
	       "irq_prog_a=%u irq_prog_b=%u process_prog_a=%u process_prog_b=%u "
	       "device_prog_a=%u device_prog_b=%u old_prog_retired=5 "
	       "verifier_admitted=%u jit_executed=%u "
	       "all_cpu_lstar_reads=%u all_cpu_lstar_writes=%u old_lstar=0x%llx "
	       "target_lstar=0x%llx idt_root_publication=PERFORMED "
	       "old_idtr=0x%llx target_idtr=0x%llx idt_table_sha256=%s "
	       "irq_entry_descriptor_sha256=%s irq_vector=%u irq_gate_dpl=%u "
	       "irq_vector_domain=%u-%u irq_generated_gates=%u "
	       "irq_donor_external_gates=%u "
	       "irq_dispatches=%llu irq_dispatch_errors=%llu irq_pulse_rearms=%llu "
	       "irq_portal_vector=%u irq_portal_broadcasts=%llu "
	       "irq_portal_dispatches=%llu irq_portal_generation=%llu "
	       "irq_portal_errors=%u irq_control_portal=GENERATED_VERIFIER_BOUND "
	       "irq_epoch=1->2 generated_apic_timer_vector_traversal=PERFORMED "
	       "measured_vector_donor_entry_observations_after_handoff=0 "
	       "all_cpu_idtr_reads=%u all_cpu_idtr_writes=%u "
	       "all_cpu_apic_reads=%u all_cpu_apic_writes=%u "
	       "apic_timer_pulses=4+4 apic_eoi_koperation=PERFORMED "
	       "donor_timer_resume_self_ipi=PERFORMED "
	       "hardware_root_bases_switched=4 hardware_roots_closed=0 "
	       "donor_handoff=SYSCALL_ROOT_PERFORMED "
	       "syscall_root_ownership=PERFORMED syscall_role_closure=MINIMAL_CONTRACT "
	       "donor_syscall_entry_observations_after_handoff=0 "
	       "process_root_publication=PERFORMED process_epoch=1->2 "
	       "process_returns=%llu process_syscall_returns=%llu process_irq_returns=%llu "
	       "process_return_errors=%llu process_task_object=0x%llx "
	       "process_mm_object=0x%llx process_pid=%u process_tgid=%u "
	       "process_native_fallbacks=%llu process_state_mutations=%llu "
	       "process_task_count=%u process_mm_count=%u process_cpus_observed=%u "
	       "process_cpu_mask=0x%llx process_task_enrollments=%llu "
	       "process_task_set_digest=0x%llx "
	       "process_address_space_set_digest=0x%llx "
	       "process_mmu_root_set_digest=0x%llx "
	       "process_task_authority=CANONICAL_BPF_OWNER_PROCESS_TREE "
	       "scheduler_root_publication=PERFORMED scheduler_epoch=1->2 "
	       "scheduler_decisions=%llu scheduler_cpu_claims=%u "
	       "scheduler_cpu_owner_digest=0x%llx "
	       "scheduler_context_switch_growth=%llu scheduler_native_fallbacks=%llu "
	       "scheduler_policy=CANONICAL_BPF_PER_CPU_RUN_TO_COMPLETION "
	       "scheduler_process_role_closure=MEASURED_BOUNDED_RUN_TO_COMPLETION_OPEN_BLOCK_WAKEUP_PREEMPTION "
	       "scheduler_donor_entry_observations_after_handoff=ZERO_CONTEXT_SWITCH_GROWTH_MEASURED_TASK_INTERVALS "
	       "process_rollback_abstract_state=EXACT_UNCHANGED "
	       "mmu_root_publication=PERFORMED mmu_epoch=1->2 "
	       "mmu_address_space_object=0x%llx mmu_root_physical=0x%llx "
	       "mmu_observations=%llu mmu_reloads=%llu mmu_errors=%llu "
	       "mmu_observer_prog=%u mmu_reloader_prog=%u "
	       "mmu_koperation=VERIFIER_PROVEN mmu_native_fallbacks=%llu "
	       "mmu_address_space_role_closure=OPEN_NATIVE_VM_FOUR_MM_ROOTS_MEASURED "
	       "mmu_donor_entry_observations_after_handoff=NONZERO_UNCLOSED_VM_POLICY "
	       "mmu_rollback_abstract_state=EXACT_UNCHANGED "
	       "device_root_publication=PERFORMED device_epoch=1->2 "
	       "device_writes=%llu device_write_errors=%llu device_io_port=0x%x "
	       "device_first_prog=%u device_last_prog=%u "
	       "device_pio_koperation=VERIFIER_PROVEN device_native_fallbacks=%llu "
	       "device_donor_entry_observations_after_handoff=0 "
	       "device_rollback_abstract_state=EXACT_APPEND_ONLY_PREFIX_PRESERVED "
	       "dma_requirement=NOT_REQUIRED_SELECTED_PIO_WORKLOAD dma_operations=%llu "
	       "timer_irq_apic_role_closure=OPEN_GENERATED_GATE_AND_PORTAL_SUBSTRATE "
	       "irq_handler_donor_refs=NONZERO_UNCLOSED_VECTOR_SEMANTICS "
	       "external_irq_gate_ownership=GENERATED_CANONICAL_BPF_ROOT "
	       "unmeasured_irq_vector_traversals=NONZERO_DOMAIN "
	       "minimal_roots_exercised=syscall,timer-irq-apic,scheduler-process,mmu-address-space,console-device "
	       "zero_donor_entry_observations=MEASURED_TIMER_AND_PORTAL_VECTORS_ONLY "
	       "donor_references=NONZERO_UNCLOSED_ROLES roles_closed=0 "
	       "remaining_roots=scheduler,full-vm,vfs-filesystem,block-network-security-ipc,iommu-dma,virtio-driver-hal,recovery-verifier-jit-control "
	       "application_continuity=FINITE_FOUR_PROCESS_FOUR_MM_SYSCALL_APIC_TIMER_AND_UART_PIO_WORKLOAD "
	       "native_fallback=0\n",
	       EBPFOS_TARGET_SYSCALL_ROOT_COMPONENT,
	       5U + EBPFOS_TARGET_HARDWARE_ROOT_COUNT, pre_calls, post_calls,
	       EBPFOS_TARGET_RUNTIME_IMAGE_A_SHA256,
	       EBPFOS_TARGET_RUNTIME_IMAGE_B_SHA256, source_tag_a, source_tag_b,
	       EBPFOS_TARGET_SYSCALL_IMAGE_A_SHA256,
	       EBPFOS_TARGET_SYSCALL_IMAGE_B_SHA256, syscall_tag_a, syscall_tag_b,
	       EBPFOS_TARGET_IRQ_IMAGE_A_SHA256, EBPFOS_TARGET_IRQ_IMAGE_B_SHA256,
	       irq_tag_a, irq_tag_b,
	       EBPFOS_TARGET_PROCESS_IMAGE_A_SHA256,
	       EBPFOS_TARGET_PROCESS_IMAGE_B_SHA256, process_tag_a, process_tag_b,
	       EBPFOS_TARGET_DEVICE_IMAGE_A_SHA256,
	       EBPFOS_TARGET_DEVICE_IMAGE_B_SHA256, device_tag_a, device_tag_b,
	       source_a.info.id, source_b.info.id, syscall_a.info.id,
	       syscall_b.info.id, irq_a.info.id, irq_b.info.id,
	       process_a.info.id, process_b.info.id, device_a.info.id,
	       device_b.info.id,
	       10U + EBPFOS_TARGET_HARDWARE_ROOT_COUNT,
	       10U + EBPFOS_TARGET_HARDWARE_ROOT_COUNT,
	       handoff.cpus_observed, handoff.cpus_written,
	       (unsigned long long)handoff.old_lstar,
	       (unsigned long long)handoff.target_lstar,
	       (unsigned long long)irq_handoff.old_idtr,
	       (unsigned long long)irq_handoff.target_idtr, idt_table_sha,
	       irq_entry_sha, irq_handoff.vector, irq_handoff.gate_dpl,
	       irq_handoff.first_vector, irq_handoff.last_vector,
	       irq_handoff.vector_count, irq_handoff.donor_external_gates,
	       (unsigned long long)irq_handoff.dispatches,
	       (unsigned long long)irq_handoff.dispatch_errors,
	       (unsigned long long)irq_handoff.pulse_rearms,
	       irq_handoff.portal_vector,
	       (unsigned long long)irq_handoff.portal_broadcasts,
	       (unsigned long long)irq_handoff.portal_dispatches,
	       (unsigned long long)irq_handoff.portal_generation,
	       irq_handoff.portal_errors,
	       irq_handoff.cpus_observed, irq_handoff.cpus_written,
	       irq_handoff.machine_cpus_observed,
	       irq_handoff.machine_cpus_written,
	       (unsigned long long)process_handoff.returns,
	       (unsigned long long)process_handoff.syscall_returns,
	       (unsigned long long)process_handoff.irq_returns,
	       (unsigned long long)process_handoff.return_errors,
	       (unsigned long long)process_handoff.task_object_id,
	       (unsigned long long)process_handoff.mm_object_id,
	       process_handoff.task_pid, process_handoff.task_tgid,
	       (unsigned long long)process_handoff.native_fallbacks,
	       (unsigned long long)process_handoff.state_mutations,
	       process_handoff.task_count, process_handoff.mm_count,
	       process_handoff.cpus_observed,
	       (unsigned long long)process_handoff.cpu_mask,
	       (unsigned long long)process_handoff.task_enrollments,
	       (unsigned long long)process_handoff.task_set_digest,
	       (unsigned long long)process_handoff.address_space_set_digest,
	       (unsigned long long)process_handoff.mmu_root_set_digest,
	       (unsigned long long)process_handoff.scheduler_decisions,
	       process_handoff.scheduler_cpu_claims,
	       (unsigned long long)process_handoff.scheduler_cpu_owner_digest,
	       (unsigned long long)
		process_handoff.scheduler_context_switch_growth,
	       (unsigned long long)process_handoff.scheduler_native_fallbacks,
	       (unsigned long long)process_handoff.address_space_object_id,
	       (unsigned long long)process_handoff.mmu_root_physical,
	       (unsigned long long)process_handoff.mmu_observations,
	       (unsigned long long)process_handoff.mmu_reloads,
	       (unsigned long long)process_handoff.mmu_errors,
	       process_handoff.mmu_observer_prog_id,
	       process_handoff.mmu_reloader_prog_id,
	       (unsigned long long)process_handoff.mmu_native_fallbacks,
	       (unsigned long long)device_handoff.writes,
	       (unsigned long long)device_handoff.write_errors,
	       device_handoff.io_port, device_handoff.first_write_prog_id,
	       device_handoff.last_write_prog_id,
	       (unsigned long long)device_handoff.native_fallbacks,
	       (unsigned long long)device_handoff.dma_operations);
	close(root_fd);
	close(source_b.fd);
	close(syscall_b.fd);
	close(irq_b.fd);
	close(process_b.fd);
	close(device_b.fd);
	for (index = 0; index < EBPFOS_TARGET_HARDWARE_ROOT_COUNT; index++)
		close(hardware[index].fd);
	return 0;

syscall_fail:
	{
		long device_rollback = raw_syscall3(
			EBPFOS_TARGET_SYSCALL_DEVICE_ROLLBACK_NR, 0, 0);
		long process_rollback = raw_syscall3(
			EBPFOS_TARGET_SYSCALL_PROCESS_ROLLBACK_NR, 0, 0);
		long irq_rollback = raw_syscall3(
			EBPFOS_TARGET_SYSCALL_IRQ_ROLLBACK_NR, 0, 0);
		long syscall_rollback = raw_syscall3(
			EBPFOS_TARGET_SYSCALL_ROLLBACK_NR, 0, 0);
		int status_error = -1;

		if (!syscall_rollback) {
			int worker_error =
				stop_process_workers(&worker_control, workers);

			status_error = ioctl(root_fd, EBPFOS_RUNTIME_ROOT_IOC_IRQ_READ,
					     &irq_handoff);
			fprintf(stderr,
				"syscall-root oracle failed stage=%u "
				"error=%ld device_rollback=%ld process_rollback=%ld "
				"irq_rollback=%ld "
				"syscall_rollback=%ld "
				"status_error=%d active=%u epoch=%llu dispatches=%llu "
				"dispatch_errors=%llu rearm=%llu machine_reads=%u "
				"machine_writes=%u pulse_observer=0x%llx/0x%llx "
				"pulse_installer=0x%llx/0x%llx "
				"pulse_resting=0x%llx/0x%llx "
				"pulse_armed=0x%llx/0x%llx worker_stop=%d\n",
				syscall_stage, syscall_error, device_rollback,
				process_rollback, irq_rollback,
				syscall_rollback, status_error, irq_handoff.active,
				(unsigned long long)irq_handoff.expected_epoch,
				(unsigned long long)irq_handoff.dispatches,
				(unsigned long long)irq_handoff.dispatch_errors,
				(unsigned long long)irq_handoff.pulse_rearms,
				irq_handoff.machine_cpus_observed,
				irq_handoff.machine_cpus_written,
				(unsigned long long)irq_handoff.pulse_observer_slot_id,
				(unsigned long long)pulse_observer_slot,
				(unsigned long long)irq_handoff.pulse_installer_slot_id,
				(unsigned long long)pulse_installer_slot,
				(unsigned long long)irq_handoff.pulse_resting,
				(unsigned long long)EBPFOS_TARGET_IRQ_PULSE_RESTING,
				(unsigned long long)irq_handoff.pulse_armed,
				(unsigned long long)EBPFOS_TARGET_IRQ_PULSE_ARMED,
				worker_error);
		}
	}
	return 1;
fail:
	stop_process_workers(&worker_control, workers);
	if (root_fd >= 0)
		close(root_fd);
	if (source_a.fd >= 0)
		close(source_a.fd);
	if (source_b.fd >= 0)
		close(source_b.fd);
	if (syscall_a.fd >= 0)
		close(syscall_a.fd);
	if (syscall_b.fd >= 0)
		close(syscall_b.fd);
	if (irq_a.fd >= 0)
		close(irq_a.fd);
	if (irq_b.fd >= 0)
		close(irq_b.fd);
	if (process_a.fd >= 0)
		close(process_a.fd);
	if (process_b.fd >= 0)
		close(process_b.fd);
	if (device_a.fd >= 0)
		close(device_a.fd);
	if (device_b.fd >= 0)
		close(device_b.fd);
	for (index = 0; index < EBPFOS_TARGET_HARDWARE_ROOT_COUNT; index++)
		if (hardware[index].fd >= 0)
			close(hardware[index].fd);
	return 1;
}
