// SPDX-License-Identifier: GPL-2.0
/* Stage live BTF-exported graphs in Z's arena/root-map ABI before admission. */
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/ebpfos_fops_route.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/eventfd.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include "live.h"
#include "../../tools/componentizer/migrate/live_arena.h"

#define BLOB_BYTES 65536

static int route_call(int control, int fd, uint64_t handle, unsigned long cmd,
		      uint32_t flags)
{
	struct ebpfos_fops_route_request request = {
		.fd = fd, .handle = handle, .role = 1, .flags = flags,
	};
	return ioctl(control, cmd, &request);
}

static uint32_t digest(const unsigned char *data)
{
	uint32_t value = 0;
	for (int i = 0; i < 16; i++) value = value * 33 + data[i];
	return value;
}

static int verify_probe(struct gm_live_arena *live, uint32_t expected)
{
	struct bpf_object *object;
	struct bpf_program *program;
	struct bpf_map *arena, *roots;
	struct bpf_test_run_opts test = {.sz = sizeof(test)};
	static char log[256 * 1024];
	int rc = -1;

	object = bpf_object__open_file("/arena-probe.bpf.o", NULL);
	if (libbpf_get_error(object)) return -1;
	arena = bpf_object__find_map_by_name(object, "arena");
	roots = bpf_object__find_map_by_name(object, "z_component_roots");
	program = bpf_object__find_program_by_name(object, "g_arena_probe");
	if (!arena || !roots || !program ||
	    bpf_map__set_map_extra(arena, 1ULL << 44) ||
	    bpf_map__reuse_fd(arena, live->arena_fd) ||
	    bpf_map__reuse_fd(roots, live->roots_fd)) goto out;
	bpf_program__set_log_level(program, 1);
	bpf_program__set_log_buf(program, log, sizeof(log));
	if (bpf_object__load(object)) {
		printf("G_ARENA_PROBE_LOAD_FAIL errno=%d log=%s\n", errno, log);
		goto out;
	}
	if (bpf_prog_test_run_opts(bpf_program__fd(program), &test)) {
		printf("G_ARENA_PROBE_RUN_FAIL errno=%d\n", errno);
		goto out;
	}
	printf("G_ARENA_PROBE retval=%u expected=%u\n", test.retval,
	       expected);
	rc = test.retval == expected ? 0 : -1;
out:
	bpf_object__close(object);
	return rc;
}

int main(void)
{
	static const char payload[] = "buffered-data";
	struct gm_live_arena live;
	struct g_export_request event_req = {}, pipe_req = {};
	unsigned char *event_blob = NULL, *pipe_blob = NULL;
	uint32_t event_origin, pipe_origin, expected;
	uint64_t count = 0;
	char received[sizeof(payload)] = {};
	int route = -1, event_control = -1, pipe_control = -1;
	int event = -1, pipefd[2] = {-1, -1}, rc = 1;

	if (gm_live_arena_open(&live, 1024)) { perror("arena open"); return 1; }
	if (gm_live_arena_reserve(&live, BLOB_BYTES, &event_origin) ||
	    gm_live_arena_reserve(&live, BLOB_BYTES, &pipe_origin))
		goto out;
	event_blob = malloc(BLOB_BYTES);
	pipe_blob = malloc(BLOB_BYTES);
	route = open("/dev/ebpfos-route", O_RDWR);
	event_control = open("/dev/g-migrate", O_RDWR);
	pipe_control = open("/dev/g-migrate", O_RDWR);
	event = eventfd(7, 0);
	if (!event_blob || !pipe_blob || route < 0 || event_control < 0 ||
	    pipe_control < 0 || event < 0 || pipe(pipefd)) goto out;
	if (write(pipefd[1], payload, sizeof(payload) - 1) !=
	    sizeof(payload) - 1) goto out;
	if (route_call(route, event, 1001, EBPFOS_FOPS_ROUTE_IOC_ATTACH,
		       EBPFOS_FOPS_ROUTE_F_EXTENDED) ||
	    route_call(route, pipefd[0], 1002, EBPFOS_FOPS_ROUTE_IOC_ATTACH,
		       EBPFOS_FOPS_ROUTE_F_EXTENDED) ||
	    route_call(route, pipefd[1], 1002, EBPFOS_FOPS_ROUTE_IOC_ATTACH,
		       EBPFOS_FOPS_ROUTE_F_EXTENDED)) goto out;
	if (route_call(route, event, 1001, EBPFOS_FOPS_ROUTE_IOC_QUIESCE, 0) ||
	    route_call(route, pipefd[0], 1002, EBPFOS_FOPS_ROUTE_IOC_QUIESCE, 0) ||
	    route_call(route, pipefd[1], 1002, EBPFOS_FOPS_ROUTE_IOC_QUIESCE, 0))
		goto out;
	event_req = (struct g_export_request){.fd = event, .origin = event_origin,
		.capacity = BLOB_BYTES, .data = (uintptr_t)event_blob};
	pipe_req = (struct g_export_request){.fd = pipefd[0], .type = 1,
		.origin = pipe_origin, .capacity = BLOB_BYTES,
		.data = (uintptr_t)pipe_blob};
	if (ioctl(event_control, G_EXPORT, &event_req) ||
	    ioctl(pipe_control, G_EXPORT, &pipe_req)) goto out;
	if (gm_live_arena_install(&live, 1001, event_origin, event_blob,
				  event_req.used, event_req.root_offset) ||
	    gm_live_arena_install(&live, 1002, pipe_origin, pipe_blob,
				  pipe_req.used, pipe_req.root_offset)) goto out;
	expected = digest(event_blob + event_req.root_offset - event_origin) ^
		digest(pipe_blob + pipe_req.root_offset - pipe_origin);
	printf("G_ARENA_STAGE eventfd_root=%u pipe_root=%u eventfd_bytes=%u pipe_bytes=%u\n",
	       event_req.root_offset, pipe_req.root_offset,
	       event_req.used, pipe_req.used);
	if (gm_live_arena_unmap(&live) || verify_probe(&live, expected))
		goto out;
	if (route_call(route, event, 1001, EBPFOS_FOPS_ROUTE_IOC_RESUME, 0) ||
	    route_call(route, pipefd[0], 1002, EBPFOS_FOPS_ROUTE_IOC_RESUME, 0) ||
	    route_call(route, pipefd[1], 1002, EBPFOS_FOPS_ROUTE_IOC_RESUME, 0))
		goto out;
	if (read(event, &count, sizeof(count)) != sizeof(count) || count != 7 ||
	    read(pipefd[0], received, sizeof(payload) - 1) !=
	    sizeof(payload) - 1 ||
	    memcmp(received, payload, sizeof(payload) - 1)) goto out;
	puts("G_LIVE_ARENA_PASS native_retained=1");
	rc = 0;
out:
	if (rc) perror("G_LIVE_ARENA_FAIL");
	if (event_control >= 0) { ioctl(event_control, G_RELEASE); close(event_control); }
	if (pipe_control >= 0) { ioctl(pipe_control, G_RELEASE); close(pipe_control); }
	if (route >= 0) {
		if (event >= 0) {
			route_call(route, event, 1001, EBPFOS_FOPS_ROUTE_IOC_RESUME, 0);
			route_call(route, event, 1001, EBPFOS_FOPS_ROUTE_IOC_DETACH, 0);
		}
		for (int i = 0; i < 2; i++) if (pipefd[i] >= 0) {
			route_call(route, pipefd[i], 1002,
				   EBPFOS_FOPS_ROUTE_IOC_RESUME, 0);
			route_call(route, pipefd[i], 1002,
				   EBPFOS_FOPS_ROUTE_IOC_DETACH, 0);
		}
		close(route);
	}
	if (event >= 0) close(event);
	for (int i = 0; i < 2; i++) if (pipefd[i] >= 0) close(pipefd[i]);
	free(event_blob);
	free(pipe_blob);
	gm_live_arena_close(&live);
	return rc;
}
