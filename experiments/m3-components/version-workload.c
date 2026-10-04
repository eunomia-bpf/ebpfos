// SPDX-License-Identifier: GPL-2.0
/* Stage a BTF-versioned live eventfd, mutate the candidate, then abort. */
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
#include <sys/eventfd.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include "live.h"
#include "live_arena.h"
#include "eventfd-upgrade.h"

#define BLOB_BYTES 4096
#define HANDLE 1003

struct gated_write {
	int fd;
	uint64_t value;
	ssize_t result;
	atomic_int started;
	atomic_int done;
};

static void *write_while_quiesced(void *opaque)
{
	struct gated_write *call = opaque;

	atomic_store(&call->started, 1);
	call->result = write(call->fd, &call->value, sizeof(call->value));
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

static int run_probe(struct bpf_program *program, uint32_t expected,
		     const char *label)
{
	struct bpf_test_run_opts test = {.sz = sizeof(test)};

	if (bpf_prog_test_run_opts(bpf_program__fd(program), &test)) {
		printf("G_VERSION_RUN_FAIL phase=%s errno=%d\n", label, errno);
		return -1;
	}
	printf("G_VERSION_%s retval=%u expected=%u\n", label, test.retval,
	       expected);
	return test.retval == expected ? 0 : -1;
}

static int verify_probe(struct gm_live_arena *live, uint32_t before,
			uint32_t after)
{
	struct bpf_object *object;
	struct bpf_program *read_program, *mutate_program;
	struct bpf_map *arena, *roots;
	static char log[256 * 1024];
	int rc = -1;

	object = bpf_object__open_file("/version-probe.bpf.o", NULL);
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
		printf("G_VERSION_LOAD_FAIL errno=%d log=%s\n", errno, log);
		goto out;
	}
	if (run_probe(read_program, before, "PROBE") ||
	    run_probe(mutate_program, after, "MUTATE") ||
	    run_probe(read_program, after, "DIRTY")) goto out;
	rc = 0;
out:
	bpf_object__close(object);
	return rc;
}

int main(void)
{
	struct gm_live_arena live;
	struct g_export_request request = {};
	struct gated_write call = {};
	pthread_t writer;
	unsigned char *original = NULL, *upgraded = NULL;
	uint32_t origin = 0, relative, used;
	uint64_t epoch = 0x12345678, initial_count = 17, zero = 0, count = 0;
	uint64_t copied_count = 0, migrated_count = 0;
	int route = -1, migrate = -1, fd = -1, rc = 1;
	int attached = 0, quiesced = 0, writer_started = 0, join_error;

	if (GM_ADDED_SIZE != sizeof(epoch) ||
	    GM_OBSERVED_SIZE != sizeof(copied_count) ||
	    GM_OBSERVED_OLD_OFFSET + GM_OBSERVED_SIZE > GM_OLD_SIZE ||
	    GM_OBSERVED_OFFSET + GM_OBSERVED_SIZE > GM_NEW_SIZE) return 2;
	if (gm_live_arena_open(&live, 4)) return 1;
	if (gm_live_arena_reserve(&live, BLOB_BYTES, &origin)) goto out;
	original = malloc(BLOB_BYTES);
	upgraded = calloc(1, BLOB_BYTES);
	route = open("/dev/ebpfos-route", O_RDWR);
	migrate = open("/dev/g-migrate", O_RDWR);
	fd = eventfd(initial_count, 0);
	if (!original || !upgraded || route < 0 || migrate < 0 || fd < 0) goto out;
	if (route_call(route, fd, EBPFOS_FOPS_ROUTE_IOC_ATTACH,
		       EBPFOS_FOPS_ROUTE_F_EXTENDED)) goto out;
	attached = 1;
	if (route_call(route, fd, EBPFOS_FOPS_ROUTE_IOC_QUIESCE, 0)) goto out;
	quiesced = 1;
	call.fd = fd;
	if (pthread_create(&writer, NULL, write_while_quiesced, &call)) goto out;
	writer_started = 1;
	for (int i = 0; i < 1000 && !atomic_load(&call.started); i++) usleep(1000);
	if (!atomic_load(&call.started)) goto out;
	usleep(50000);
	if (atomic_load(&call.done)) goto out;
	printf("G_VERSION_GATE queued=1 blocked=1\n");
	request = (struct g_export_request){.fd = fd, .origin = origin,
		.capacity = BLOB_BYTES, .data = (uintptr_t)original};
	if (ioctl(migrate, G_EXPORT, &request)) goto out;
	if (request.root_offset < origin) goto out;
	relative = request.root_offset - origin;
	/* This root has no owned children in G's generated eventfd graph. */
	if (relative + GM_OLD_SIZE != request.used ||
	    relative + GM_NEW_SIZE > BLOB_BYTES) goto out;
	memcpy(&copied_count, original + relative + GM_OBSERVED_OLD_OFFSET,
	       sizeof(copied_count));
	if (copied_count != initial_count) goto out;
	memcpy(upgraded, original, relative);
	if (gm_migrate_generated(original + relative, GM_OLD_SIZE,
				  upgraded + relative, GM_NEW_SIZE)) goto out;
	if (memcmp(upgraded + relative + GM_ADDED_OFFSET,
		   &zero, sizeof(zero))) goto out;
	memcpy(&migrated_count, upgraded + relative + GM_OBSERVED_OFFSET,
	       sizeof(migrated_count));
	if (migrated_count != initial_count) goto out;
	memcpy(upgraded + relative + GM_ADDED_OFFSET, &epoch, sizeof(epoch));
	printf("G_VERSION_SOURCE field=%s value=%llu epoch=%llu\n",
	       GM_OBSERVED_NAME, (unsigned long long)migrated_count,
	       (unsigned long long)epoch);
	used = relative + GM_NEW_SIZE;
	if (gm_live_arena_install(&live, HANDLE, origin, upgraded,
				  used, request.root_offset) ||
	    gm_live_arena_unmap(&live) ||
	    verify_probe(&live, (uint32_t)(epoch ^ migrated_count),
			 (uint32_t)((epoch + 1) ^ (migrated_count + 1))))
		goto out;
	printf("G_VERSION_STAGE old=%s new=%s old_bytes=%u new_bytes=%u root=%u\n",
	       GM_FROM_VERSION, GM_TO_VERSION, request.used, used,
	       request.root_offset);
	if (atomic_load(&call.done)) goto out;
	/* Abort candidate publication; the authoritative native object is retained. */
	if (ioctl(migrate, G_RELEASE)) goto out;
	if (route_call(route, fd, EBPFOS_FOPS_ROUTE_IOC_RESUME, 0)) goto out;
	quiesced = 0;
	join_error = pthread_join(writer, NULL);
	writer_started = 0;
	if (join_error || call.result != (ssize_t)sizeof(call.value)) goto out;
	printf("G_VERSION_GATE released=1 zero_write=%zd\n", call.result);
	if (read(fd, &count, sizeof(count)) != sizeof(count) || count != initial_count)
		goto out;
	printf("G_VERSION_ROLLBACK native_count=%llu candidate_discarded=1\n",
	       (unsigned long long)count);
	rc = 0;
out:
	if (rc) printf("G_VERSION_FAIL errno=%d\n", errno);
	if (migrate >= 0) ioctl(migrate, G_RELEASE);
	if (quiesced) route_call(route, fd, EBPFOS_FOPS_ROUTE_IOC_RESUME, 0);
	if (writer_started) pthread_join(writer, NULL);
	if (attached) route_call(route, fd, EBPFOS_FOPS_ROUTE_IOC_DETACH, 0);
	if (fd >= 0) close(fd);
	if (migrate >= 0) close(migrate);
	if (route >= 0) close(route);
	gm_live_arena_close(&live);
	free(original);
	free(upgraded);
	return rc;
}
