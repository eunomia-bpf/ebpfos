// SPDX-License-Identifier: MIT
#include "ebpfos-elf.h"
#include "ebpfos-sha256.h"
#include "hardware-root.generated.h"
#include "source-component.generated.h"
#include "target-runtime.generated.h"

#include <errno.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <linux/ebpfos_runtime.h>
#include <linux/unistd.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <unistd.h>

#define SOURCE_OBJECT_A "/opt/target/runtime/source-component-a.bpf.o"
#define SOURCE_OBJECT_B "/opt/target/runtime/source-component-b.bpf.o"
#define HARDWARE_ROOT_OBJECT "/opt/target/runtime/hardware-root.bpf.o"
#define ROOT_DEVICE "/dev/ebpfos-root"
#define CLIENT_CALL_TARGET 64ULL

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

struct client_state {
	int root_fd;
	uint32_t prog_a_id;
	uint32_t prog_b_id;
	atomic_bool stop;
	atomic_ullong pre_calls;
	atomic_ullong post_calls;
	atomic_ullong errors;
	atomic_ullong mixed;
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

static int load_provider(const char *path, const char *expected_sha,
			 const unsigned char *image_digest,
			 struct provider *provider)
{
	struct ebpfos_program_load_opts load = {
		.prog_type = BPF_PROG_TYPE_SYSCALL,
		.prog_flags = BPF_F_SLEEPABLE,
		.map_fd = -1,
	};
	char object_sha[72];

	provider->image_digest = image_digest;
	if (hash_file(path, object_sha) || strcmp(object_sha, expected_sha))
		return -1;
	provider->fd = ebpfos_load_program(path,
					   EBPFOS_TARGET_RUNTIME_CALL_SECTION, &load);
	if (provider->fd < 0 || program_info(provider->fd, &provider->info)) {
		if (provider->fd >= 0)
			close(provider->fd);
		provider->fd = -1;
		return -1;
	}
	return 0;
}

static int load_hardware_root(const struct ebpfos_target_hardware_root_binding *binding,
                              struct provider *provider)
{
       const struct ebpfos_kfunc_relocation kfunc = {
               .symbol = "bpf_ebpfos_kprog_machine_register",
               .btf_id = EBPFOS_TARGET_HARDWARE_ROOT_KFUNC_BTF_ID,
               .call_type = EBPFOS_BPF_RELOC_KOP,
       };
       const struct ebpfos_program_load_opts load = {
               .prog_type = BPF_PROG_TYPE_SYSCALL,
               .prog_flags = BPF_F_SLEEPABLE | EBPFOS_BPF_F_COMPONENT,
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

static int compare_root_slot(const void *left, const void *right)
{
       const struct ebpfos_runtime_root_slot *a = left;
       const struct ebpfos_runtime_root_slot *b = right;

       return a->slot_id < b->slot_id ? -1 : a->slot_id != b->slot_id;
}

static int publish_bundle(int root_fd, uint64_t expected_epoch,
                          uint64_t target_epoch,
                          const struct provider *provider,
                          const struct provider *hardware)
{
       struct ebpfos_runtime_root_publish publish = {
		.version = EBPFOS_RUNTIME_ROOT_ABI_VERSION,
		.expected_epoch = expected_epoch,
		.target_epoch = target_epoch,
               .slot_count = 1 + EBPFOS_TARGET_HARDWARE_ROOT_COUNT,
       };
       unsigned int index;

       publish.slots[0].slot_id = EBPFOS_TARGET_RUNTIME_SLOT_ID;
	publish.slots[0].prog_fd = provider->fd;
	memcpy(publish.slots[0].program_tag, provider->info.tag,
	       sizeof(publish.slots[0].program_tag));
       memcpy(publish.slots[0].image_digest, provider->image_digest,
              sizeof(publish.slots[0].image_digest));
       for (index = 0; index < EBPFOS_TARGET_HARDWARE_ROOT_COUNT; index++) {
               struct ebpfos_runtime_root_slot *slot = &publish.slots[index + 1];

               slot->slot_id = ebpfos_target_hardware_roots[index].slot_id;
               slot->prog_fd = hardware[index].fd;
               memcpy(slot->program_tag, hardware[index].info.tag,
                      sizeof(slot->program_tag));
               memcpy(slot->image_digest, hardware[index].image_digest,
                      sizeof(slot->image_digest));
       }
       qsort(publish.slots, publish.slot_count, sizeof(publish.slots[0]),
             compare_root_slot);
       return ioctl(root_fd, EBPFOS_RUNTIME_ROOT_IOC_PUBLISH, &publish);
}

static int invoke_hardware_observers(int root_fd, uint64_t epoch,
                                     const struct provider *hardware,
                                     unsigned int *executed)
{
       unsigned int index;

       *executed = 0;
       for (index = 0; index < EBPFOS_TARGET_HARDWARE_ROOT_COUNT; index++) {
               const struct ebpfos_target_hardware_root_binding *binding =
                       &ebpfos_target_hardware_roots[index];
               struct ebpfos_runtime_root_call call = {
                       .version = EBPFOS_RUNTIME_ROOT_ABI_VERSION,
                       .slot_id = binding->slot_id,
                       .expected_epoch = epoch,
                       .context_size = EBPFOS_RUNTIME_ROOT_CONTEXT_SIZE,
               };
               struct source_call_frame *frame = (void *)call.context;
               uint64_t result;

               if (binding->action != 2 || !binding->expected_operand)
                       continue;
               memcpy(frame->input, &binding->expected_operand,
                      sizeof(binding->expected_operand));
               if (ioctl(root_fd, EBPFOS_RUNTIME_ROOT_IOC_CALL, &call) ||
                   call.provider_status || frame->status || frame->output_size != 8 ||
                   call.observed_epoch != epoch ||
                   call.provider_prog_id != hardware[index].info.id) {
                       fprintf(stderr,
                               "machine observer detail role=%s expected=0x%llx "
                               "provider_status=%u status=%d output_size=%u "
                               "epoch=%llu prog_id=%u errno=%d\n",
                               binding->id, binding->expected_operand,
                               call.provider_status, frame->status,
                               frame->output_size, call.observed_epoch,
                               call.provider_prog_id, errno);
                       return -1;
               }
               memcpy(&result, frame->output, sizeof(result));
               if (result != binding->expected_operand)
                       return -1;
               (*executed)++;
       }
       return *executed == 1 ? 0 : -1;
}

static int invoke_vector(int root_fd, uint64_t expected_epoch,
			 const struct ebpfos_source_test_vector *vector,
			 uint64_t *observed_epoch, uint32_t *provider_prog_id)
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
	    call.provider_status || frame->status || frame->output_size != 8)
		return -1;
	memcpy(&result, frame->output, sizeof(result));
	if (result != vector->expected)
		return -1;
	*observed_epoch = call.observed_epoch;
	*provider_prog_id = call.provider_prog_id;
	return 0;
}

static int run_vectors(int root_fd, uint64_t epoch, uint32_t prog_id)
{
	unsigned int index;

	for (index = 0; index < EBPFOS_SOURCE_COMPONENT_VECTORS; index++) {
		uint64_t observed_epoch;
		uint32_t observed_prog;

		if (invoke_vector(root_fd, epoch, &ebpfos_source_test_vectors[index],
				  &observed_epoch, &observed_prog) ||
		    observed_epoch != epoch || observed_prog != prog_id)
			return -1;
	}
	return 0;
}

static void *continuous_client(void *argument)
{
	struct client_state *state = argument;
	unsigned int index = 0;

	while (!atomic_load_explicit(&state->stop, memory_order_acquire)) {
		uint64_t epoch;
		uint32_t prog_id;

		if (invoke_vector(state->root_fd, 0,
				  &ebpfos_source_test_vectors[index], &epoch, &prog_id)) {
			atomic_fetch_add(&state->errors, 1);
		} else if (epoch == 1) {
			if (prog_id != state->prog_a_id)
				atomic_fetch_add(&state->mixed, 1);
			else
				atomic_fetch_add(&state->pre_calls, 1);
		} else if (epoch == 2) {
			if (prog_id != state->prog_b_id)
				atomic_fetch_add(&state->mixed, 1);
			else
				atomic_fetch_add(&state->post_calls, 1);
		} else {
			atomic_fetch_add(&state->mixed, 1);
		}
		index = (index + 1) % EBPFOS_SOURCE_COMPONENT_VECTORS;
	}
	return NULL;
}

static int wait_counter(atomic_ullong *counter, unsigned long long target)
{
	unsigned int attempt;

	for (attempt = 0; attempt < 5000; attempt++) {
		if (atomic_load_explicit(counter, memory_order_acquire) >= target)
			return 0;
		usleep(1000);
	}
	return -1;
}

static int wait_program_retired(uint32_t prog_id)
{
	union bpf_attr attr = { .prog_id = prog_id };
	unsigned int attempt;

	for (attempt = 0; attempt < 5000; attempt++) {
		int fd = bpf_syscall(BPF_PROG_GET_FD_BY_ID, &attr);

		if (fd < 0) {
			if (errno == ENOENT)
				return 0;
			return -1;
		}
		close(fd);
		usleep(1000);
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

int main(void)
{
       struct provider provider_a = { .fd = -1 };
       struct provider provider_b = { .fd = -1 };
       struct provider hardware[EBPFOS_TARGET_HARDWARE_ROOT_COUNT];
       struct ebpfos_runtime_root_snapshot snapshot;
       struct client_state client = {};
       pthread_t thread;
       char tag_a[17], tag_b[17];
       unsigned long long pre_at_retirement, post_at_retirement;
       unsigned int hardware_observers = 0, index;
       int root_fd = -1, thread_started = 0;

       for (index = 0; index < EBPFOS_TARGET_HARDWARE_ROOT_COUNT; index++)
               hardware[index].fd = -1;
       if (!strcmp(EBPFOS_TARGET_RUNTIME_IMAGE_A_SHA256,
                   EBPFOS_TARGET_RUNTIME_IMAGE_B_SHA256) ||
	    load_provider(SOURCE_OBJECT_A, EBPFOS_TARGET_RUNTIME_IMAGE_A_SHA256,
			  ebpfos_target_runtime_image_a_digest, &provider_a) ||
	    load_provider(SOURCE_OBJECT_B, EBPFOS_TARGET_RUNTIME_IMAGE_B_SHA256,
			  ebpfos_target_runtime_image_b_digest, &provider_b)) {
               fprintf(stderr, "target runtime provider admission failed errno=%d\n", errno);
               goto fail;
       }
       for (index = 0; index < EBPFOS_TARGET_HARDWARE_ROOT_COUNT; index++) {
               if (load_hardware_root(&ebpfos_target_hardware_roots[index],
                                      &hardware[index])) {
                       fprintf(stderr,
                               "generated hardware-root admission failed role=%s errno=%d\n",
                               ebpfos_target_hardware_roots[index].id, errno);
                       goto fail;
               }
       }
	if (provider_a.info.id == provider_b.info.id ||
	    !memcmp(provider_a.info.tag, provider_b.info.tag, BPF_TAG_SIZE)) {
		fprintf(stderr, "target runtime codegen images are not distinct\n");
		goto fail;
       }
       root_fd = open(ROOT_DEVICE, O_RDWR | O_CLOEXEC);
       if (root_fd < 0) {
		fprintf(stderr, "target runtime root open failed errno=%d\n", errno);
		goto fail;
	}
       if (publish_bundle(root_fd, 0, 1, &provider_a, hardware)) {
		fprintf(stderr, "target runtime epoch-1 publication failed errno=%d\n", errno);
		goto fail;
	}
       if (invoke_hardware_observers(root_fd, 1, hardware,
                                     &hardware_observers)) {
		fprintf(stderr, "target runtime machine observer failed errno=%d\n", errno);
		goto fail;
	}
       if (run_vectors(root_fd, 1, provider_a.info.id)) {
		fprintf(stderr, "target runtime epoch-1 vectors failed errno=%d\n", errno);
		goto fail;
	}
	client.root_fd = root_fd;
	client.prog_a_id = provider_a.info.id;
	client.prog_b_id = provider_b.info.id;
	if (pthread_create(&thread, NULL, continuous_client, &client)) {
		fprintf(stderr, "target runtime client creation failed\n");
		goto fail;
	}
       thread_started = 1;
       if (wait_counter(&client.pre_calls, CLIENT_CALL_TARGET) ||
           publish_bundle(root_fd, 1, 2, &provider_b, hardware)) {
		fprintf(stderr, "target runtime epoch-2 publication failed errno=%d\n", errno);
		goto fail;
	}
	close(provider_a.fd);
	provider_a.fd = -1;
	if (wait_counter(&client.post_calls, CLIENT_CALL_TARGET) ||
	    wait_program_retired(provider_a.info.id)) {
		fprintf(stderr, "target runtime replacement did not drain old program\n");
		goto fail;
	}
	pre_at_retirement = atomic_load(&client.pre_calls);
	post_at_retirement = atomic_load(&client.post_calls);
	if (wait_counter(&client.post_calls,
			 post_at_retirement + CLIENT_CALL_TARGET) ||
	    atomic_load(&client.pre_calls) != pre_at_retirement) {
		fprintf(stderr, "target runtime old epoch grew after retirement\n");
		goto fail;
	}
	atomic_store_explicit(&client.stop, true, memory_order_release);
	pthread_join(thread, NULL);
	thread_started = 0;
	if (run_vectors(root_fd, 2, provider_b.info.id) ||
	    atomic_load(&client.errors) || atomic_load(&client.mixed)) {
		fprintf(stderr, "target runtime post-replacement continuity failed\n");
		goto fail;
	}
       memset(&snapshot, 0, sizeof(snapshot));
       if (ioctl(root_fd, EBPFOS_RUNTIME_ROOT_IOC_READ, &snapshot) ||
           snapshot.version != EBPFOS_RUNTIME_ROOT_ABI_VERSION ||
           snapshot.epoch != 2 ||
           snapshot.slot_count != 1 + EBPFOS_TARGET_HARDWARE_ROOT_COUNT) {
               fprintf(stderr, "target runtime epoch-2 snapshot mismatch errno=%d\n", errno);
               goto fail;
       }
       for (index = 0; index < snapshot.slot_count; index++) {
               if (snapshot.slots[index].slot_id == EBPFOS_TARGET_RUNTIME_SLOT_ID)
                       break;
       }
       if (index == snapshot.slot_count ||
           snapshot.slots[index].prog_id != provider_b.info.id ||
           memcmp(snapshot.slots[index].program_tag, provider_b.info.tag,
                  BPF_TAG_SIZE) ||
           memcmp(snapshot.slots[index].image_digest,
                  ebpfos_target_runtime_image_b_digest, 32)) {
               fprintf(stderr, "target runtime source slot mismatch\n");
               goto fail;
       }
	tag_string(provider_a.info.tag, tag_a);
	tag_string(provider_b.info.tag, tag_b);
	printf("EBPFOS_TARGET_RUNTIME_ROOT_PASS component=%s root_publication=PERFORMED "
              "replacement=DIFFERENT_CODE_IMAGE slot_stable=1 epoch=1->2 slots=%u "
	       "profiles=%s,%s pre_vectors=%u post_vectors=%u pre_calls=%llu "
	       "post_calls=%llu errors=0 mixed=0 observed_epochs=1,2 old_epoch_growth=0 "
	       "image_a_sha256=%s image_b_sha256=%s tag_a=%s tag_b=%s "
	       "prog_id_a=%u prog_id_b=%u old_prog_retired=1 verifier_admitted=2 "
              "jit_executed=2 jit_bytes_a=%u jit_bytes_b=%u native_nucleus_objects=%u "
              "native_nucleus_bytes=%u native_nucleus_sha256=%s "
              "generated_machine_roots=%u machine_root_verifier_admitted=%u "
              "lstar_observers_executed=%u hardware_root_claim=NOT_MADE "
              "donor_handoff=NOT_PERFORMED roles_closed=0 "
	       "application_continuity=NOT_CLAIMED native_fallback=0\n",
              EBPFOS_TARGET_RUNTIME_COMPONENT_ID,
              1U + EBPFOS_TARGET_HARDWARE_ROOT_COUNT,
              EBPFOS_TARGET_RUNTIME_PROFILE_A,
	       EBPFOS_TARGET_RUNTIME_PROFILE_B, EBPFOS_SOURCE_COMPONENT_VECTORS,
	       EBPFOS_SOURCE_COMPONENT_VECTORS,
	       (unsigned long long)atomic_load(&client.pre_calls),
	       (unsigned long long)atomic_load(&client.post_calls),
	       EBPFOS_TARGET_RUNTIME_IMAGE_A_SHA256,
	       EBPFOS_TARGET_RUNTIME_IMAGE_B_SHA256, tag_a, tag_b,
	       provider_a.info.id, provider_b.info.id,
	       provider_a.info.jited_prog_len, provider_b.info.jited_prog_len,
              EBPFOS_TARGET_RUNTIME_NUCLEUS_OBJECTS,
              EBPFOS_TARGET_RUNTIME_NUCLEUS_BYTES,
              EBPFOS_TARGET_RUNTIME_NUCLEUS_SHA256,
              EBPFOS_TARGET_HARDWARE_ROOT_COUNT,
              EBPFOS_TARGET_HARDWARE_ROOT_COUNT, hardware_observers);
       close(root_fd);
       close(provider_b.fd);
       for (index = 0; index < EBPFOS_TARGET_HARDWARE_ROOT_COUNT; index++)
               close(hardware[index].fd);
       return 0;

fail:
	if (thread_started) {
		atomic_store_explicit(&client.stop, true, memory_order_release);
		pthread_join(thread, NULL);
	}
	if (root_fd >= 0)
		close(root_fd);
	if (provider_a.fd >= 0)
		close(provider_a.fd);
       if (provider_b.fd >= 0)
               close(provider_b.fd);
       for (index = 0; index < EBPFOS_TARGET_HARDWARE_ROOT_COUNT; index++)
               if (hardware[index].fd >= 0)
                       close(hardware[index].fd);
       return 1;
}
