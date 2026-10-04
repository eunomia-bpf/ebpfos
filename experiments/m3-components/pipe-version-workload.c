// SPDX-License-Identifier: GPL-2.0
/* Migrate a live G-exported pipe buffer array at quiesce, then abort to native. */
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/ebpfos_fops_route.h>
#include <pthread.h>
#include <stdint.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include "live.h"
#include "live_arena.h"
#include "pipe-buffer-upgrade.h"
#include "generated.h"

#define BLOB_BYTES 4096
#define HANDLE 1003
#define OWNER_HANDLE 1004

struct owned_array {
	uint32_t start, count, selected, pointer_offset;
};

struct queued_write {
	int fd;
	ssize_t result;
	atomic_int started, done;
};

static void *write_while_quiesced(void *opaque)
{
	struct queued_write *call = opaque;
	char byte = '!';

	atomic_store(&call->started, 1);
	call->result = write(call->fd, &byte, 1);
	atomic_store(&call->done, 1);
	return NULL;
}

static int route_call(int control, int fd, unsigned long command, uint32_t flags)
{
	struct ebpfos_fops_route_request request = {
		.fd = fd, .handle = HANDLE, .role = 1, .flags = flags,
	};
	return ioctl(control, command, &request);
}

static uint64_t slot(const unsigned char *data, unsigned int size)
{
	uint64_t value = 0;
	memcpy(&value, data, size);
	return value;
}

static const struct gm_type *root_for_owned(const char *child_name)
{
	const struct gm_type *root = NULL;

	for (unsigned int i = 0; i < GM_NTYPES; i++)
		for (unsigned int j = 0; j < gm_types[i].nfields; j++) {
			const struct gm_field *field = &gm_types[i].fields[j];
			if (field->kind != GM_OWNED || field->child >= GM_NTYPES ||
			    strcmp(gm_types[field->child].name, child_name)) continue;
			if (root && root != &gm_types[i]) return NULL;
			root = &gm_types[i];
		}
	return root;
}

static int select_buffer(const unsigned char *blob,
			 const struct g_export_request *request,
			 uint32_t expected_length,
			 struct owned_array *array)
{
	const struct gm_type *root = root_for_owned(GM_OLD_TYPE);
	uint32_t root_relative, found = 0;

	if (!root || request->root_offset < request->origin) return -1;
	root_relative = request->root_offset - request->origin;
	if (root_relative > request->used ||
	    root->arena_size > request->used - root_relative) return -1;
	for (unsigned int i = 0; i < root->nfields; i++) {
		const struct gm_field *field = &root->fields[i];
		const struct gm_type *child;
		uint64_t absolute, count;
		uint32_t relative;

		if (field->kind != GM_OWNED || field->child >= GM_NTYPES ||
		    strcmp(gm_types[field->child].name, GM_OLD_TYPE)) continue;
		if (strcmp(root->name, GM_OWNER_TYPE) ||
		    field->arena_offset != GM_OWNER_POINTER_OFFSET) return -1;
		child = &gm_types[field->child];
		if (child->arena_size != GM_OLD_SIZE || field->arena_size != 8 ||
		    field->arena_count_size != 4) return -1;
		absolute = slot(blob + root_relative + field->arena_offset, 8);
		count = slot(blob + root_relative + field->arena_count_offset, 4);
		if (absolute < request->origin || !count ||
		    count > BLOB_BYTES / GM_NEW_SIZE)
			return -1;
		relative = absolute - request->origin;
		if (relative > request->used ||
		    count * GM_OLD_SIZE > request->used - relative) return -1;
		for (uint32_t j = 0; j < count; j++) {
			uint32_t position = relative + j * GM_OLD_SIZE;
			if (slot(blob + position + GM_OBSERVED_OLD_OFFSET,
				 GM_OBSERVED_SIZE) == expected_length) {
				*array = (struct owned_array){.start = relative,
					.count = count, .selected = j,
					.pointer_offset = root_relative + field->arena_offset};
				found++;
			}
		}
	}
	return found == 1 ? 0 : -1;
}

static int probe_run(struct bpf_program *program, uint32_t expected,
		     const char *label)
{
	struct bpf_test_run_opts test = {.sz = sizeof(test)};

	if (bpf_prog_test_run_opts(bpf_program__fd(program), &test)) return -1;
	printf("G_PIPE_VERSION_%s retval=%u expected=%u\n", label,
	       test.retval, expected);
	return test.retval == expected ? 0 : -1;
}

static int verify_probe(struct gm_live_arena *live, uint64_t epoch, uint32_t length)
{
	struct bpf_object *object;
	struct bpf_program *read_program, *mutate_program;
	struct bpf_map *arena, *roots;
	static char log[256 * 1024];
	int rc = -1;

	object = bpf_object__open_file("/pipe-version-probe.bpf.o", NULL);
	if (libbpf_get_error(object)) return -1;
	arena = bpf_object__find_map_by_name(object, "arena");
	roots = bpf_object__find_map_by_name(object, "z_component_roots");
	read_program = bpf_object__find_program_by_name(object, "g_version_probe");
	mutate_program = bpf_object__find_program_by_name(object, "g_version_mutate");
	if (!arena || !roots || !read_program || !mutate_program ||
	    bpf_map__set_map_extra(arena, 1ULL << 44) ||
	    bpf_map__reuse_fd(arena, live->arena_fd) ||
	    bpf_map__reuse_fd(roots, live->roots_fd)) goto out;
	bpf_program__set_log_level(read_program, 1);
	bpf_program__set_log_buf(read_program, log, sizeof(log));
	bpf_program__set_log_level(mutate_program, 1);
	bpf_program__set_log_buf(mutate_program, log, sizeof(log));
	if (bpf_object__load(object)) {
		printf("G_PIPE_VERSION_LOAD_FAIL errno=%d log=%s\n", errno, log);
		goto out;
	}
	if (probe_run(read_program, (uint32_t)(epoch ^ length), "PROBE") ||
	    probe_run(mutate_program, (uint32_t)((epoch + 1) ^ (length + 1)),
		      "MUTATE") ||
	    probe_run(read_program, (uint32_t)((epoch + 1) ^ (length + 1)),
		      "DIRTY")) goto out;
	rc = 0;
out:
	bpf_object__close(object);
	return rc;
}

int main(int argc, char **argv)
{
	static const char payload[] = "buffered-data";
	int inject_fault = argc == 2 && !strcmp(argv[1], "--fault");
	struct gm_live_arena live;
	struct g_export_request request = {};
	struct queued_write call = {};
	pthread_t writer;
	unsigned char *original = NULL, *upgraded = NULL;
	struct owned_array array = {};
	uint32_t origin, destination, root_offset, child_offset, used;
	uint64_t epoch = 0x12345678, zero = 0;
	char received[sizeof(payload)] = {};
	int route = -1, migrate = -1, pipefd[2] = {-1, -1}, rc = 1;
	int attached = 0, quiesced = 0, writer_started = 0, faulted = 0;

	if (argc != (inject_fault ? 2 : 1)) return 2;
	if (GM_ADDED_SIZE != sizeof(epoch) || GM_OBSERVED_SIZE != 4)
		return 2;
	if (gm_live_arena_open(&live, 4)) return 1;
	if (gm_live_arena_reserve(&live, BLOB_BYTES, &origin)) goto out;
	original = malloc(BLOB_BYTES);
	upgraded = calloc(1, BLOB_BYTES);
	route = open("/dev/ebpfos-route", O_RDWR);
	migrate = open("/dev/g-migrate", O_RDWR);
	if (!original || !upgraded || route < 0 || migrate < 0 || pipe(pipefd))
		goto out;
	if (write(pipefd[1], payload, sizeof(payload) - 1) != sizeof(payload) - 1)
		goto out;
	if (route_call(route, pipefd[0], EBPFOS_FOPS_ROUTE_IOC_ATTACH,
		       EBPFOS_FOPS_ROUTE_F_EXTENDED) ||
	    route_call(route, pipefd[1], EBPFOS_FOPS_ROUTE_IOC_ATTACH,
		       EBPFOS_FOPS_ROUTE_F_EXTENDED)) goto out;
	attached = 1;
	if (route_call(route, pipefd[0], EBPFOS_FOPS_ROUTE_IOC_QUIESCE, 0) ||
	    route_call(route, pipefd[1], EBPFOS_FOPS_ROUTE_IOC_QUIESCE, 0)) goto out;
	quiesced = 1;
	call.fd = pipefd[1];
	if (pthread_create(&writer, NULL, write_while_quiesced, &call)) goto out;
	writer_started = 1;
	for (int i = 0; i < 1000 && !atomic_load(&call.started); i++) usleep(1000);
	if (!atomic_load(&call.started)) goto out;
	usleep(50000);
	if (atomic_load(&call.done)) goto out;
	printf("G_PIPE_VERSION_GATE queued=1 blocked=1\n");
	request = (struct g_export_request){.fd = pipefd[0], .type = 1,
		.origin = origin, .capacity = BLOB_BYTES, .data = (uintptr_t)original};
	if (ioctl(migrate, G_EXPORT, &request) ||
	    select_buffer(original, &request, sizeof(payload) - 1, &array)) goto out;
	if (request.used > BLOB_BYTES - 7) goto out;
	destination = (request.used + 7) & ~7u;
	if (destination > BLOB_BYTES ||
	    array.count * GM_NEW_SIZE > BLOB_BYTES - destination)
		goto out;
	memcpy(upgraded, original, request.used);
	for (uint32_t i = 0; i < array.count; i++) {
		if (inject_fault && i == array.count / 2) {
			if (gm_migrate_generated(original + array.start + i * GM_OLD_SIZE,
						 GM_OLD_SIZE,
						 upgraded + destination + i * GM_NEW_SIZE,
						 GM_NEW_SIZE - 1) != -EINVAL) goto out;
			printf("G_PIPE_VERSION_FAULT migrated=%u error=EINVAL\n", i);
			faulted = 1;
			break;
		}
		if (gm_migrate_generated(original + array.start + i * GM_OLD_SIZE,
					 GM_OLD_SIZE,
					 upgraded + destination + i * GM_NEW_SIZE,
					 GM_NEW_SIZE)) goto out;
	}
	if (faulted) goto rollback;
	child_offset = destination + array.selected * GM_NEW_SIZE;
	if (memcmp(upgraded + child_offset + GM_ADDED_OFFSET,
		   &zero, sizeof(zero))) goto out;
	memcpy(upgraded + child_offset + GM_ADDED_OFFSET, &epoch, sizeof(epoch));
	uint64_t array_pointer = origin + destination;
	memcpy(upgraded + array.pointer_offset, &array_pointer, sizeof(array_pointer));
	used = destination + array.count * GM_NEW_SIZE;
	root_offset = request.root_offset;
	if (gm_live_arena_install(&live, OWNER_HANDLE, origin, upgraded, used,
				  root_offset) ||
	    gm_live_arena_install(&live, HANDLE, origin, upgraded, used,
				  origin + child_offset) ||
	    gm_live_arena_unmap(&live) || verify_probe(&live, epoch, sizeof(payload) - 1))
		goto out;
	printf("G_PIPE_VERSION_STAGE from=%s to=%s length=%zu owner=%u child=%u migrated=%u\n",
	       GM_FROM_VERSION, GM_TO_VERSION, sizeof(payload) - 1, root_offset,
	       origin + child_offset, array.count);
rollback:
	if (atomic_load(&call.done)) goto out;
	if (ioctl(migrate, G_RELEASE) ||
	    route_call(route, pipefd[0], EBPFOS_FOPS_ROUTE_IOC_RESUME, 0) ||
	    route_call(route, pipefd[1], EBPFOS_FOPS_ROUTE_IOC_RESUME, 0)) goto out;
	quiesced = 0;
	int join_error = pthread_join(writer, NULL);
	writer_started = 0;
	if (join_error || call.result != 1) goto out;
	if (read(pipefd[0], received, sizeof(payload)) != sizeof(payload) ||
	    memcmp(received, "buffered-data!", sizeof(payload))) goto out;
	printf("G_PIPE_VERSION_%s native_bytes=%zu candidate_discarded=1\n",
	       faulted ? "FAULT_ROLLBACK" : "ROLLBACK", sizeof(payload));
	rc = 0;
out:
	if (rc) printf("G_PIPE_VERSION_FAIL errno=%d\n", errno);
	if (migrate >= 0) ioctl(migrate, G_RELEASE);
	if (quiesced) {
		if (pipefd[0] >= 0) route_call(route, pipefd[0], EBPFOS_FOPS_ROUTE_IOC_RESUME, 0);
		if (pipefd[1] >= 0) route_call(route, pipefd[1], EBPFOS_FOPS_ROUTE_IOC_RESUME, 0);
	}
	if (writer_started) pthread_join(writer, NULL);
	if (attached) {
		route_call(route, pipefd[0], EBPFOS_FOPS_ROUTE_IOC_DETACH, 0);
		route_call(route, pipefd[1], EBPFOS_FOPS_ROUTE_IOC_DETACH, 0);
	}
	for (int i = 0; i < 2; i++) if (pipefd[i] >= 0) close(pipefd[i]);
	if (migrate >= 0) close(migrate);
	if (route >= 0) close(route);
	gm_live_arena_close(&live);
	free(original);
	free(upgraded);
	return rc;
}
