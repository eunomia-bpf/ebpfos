/* SPDX-License-Identifier: GPL-2.0 */
/* Publish generated diagnostic accessors over G's exported live state. */
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/ebpfos.h>
#include <linux/ebpfos_root.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include "version-publication.h"

struct frame {
	uint32_t version, flags; uint64_t method, object, epoch;
	uint32_t input_size, output_capacity; unsigned char input[128];
	int32_t status; uint32_t output_size; unsigned char output[128];
};

static struct bpf_object *load(const char *path, struct gm_live_arena *live,
			      int component)
{
	struct bpf_object *object = bpf_object__open_file(path, NULL);
	struct bpf_program *program;
	struct bpf_map *map;
	if (libbpf_get_error(object)) return NULL;
	if (live) {
		map = bpf_object__find_map_by_name(object, "arena");
		if (!map || bpf_map__set_map_extra(map, 1ULL << 44) ||
		    bpf_map__reuse_fd(map, live->arena_fd)) goto fail;
		map = bpf_object__find_map_by_name(object, "z_component_roots");
		if (!map || bpf_map__reuse_fd(map, live->roots_fd)) goto fail;
	}
	bpf_object__for_each_program(program, object)
		if (bpf_program__set_flags(program, BPF_F_SLEEPABLE |
					  (component ? BPF_F_EBPFOS_COMPONENT : 0))) goto fail;
	if (bpf_object__load(object)) goto fail;
	return object;
fail:
	bpf_object__close(object);
	return NULL;
}

static int admit(int control, struct bpf_object *object, struct gm_live_arena *live)
{
	int32_t maps[] = {live->arena_fd, live->roots_fd};
	struct ebpfos_ioc_admission_seal seal = {
		.prog_fd = bpf_program__fd(bpf_object__next_program(object, NULL)),
		.map_fd = -1, .map_count = 2, .map_fds = (uintptr_t)maps,
	};
	seal.descriptor.abi_id = 0x454243414c4c0001ULL;
	seal.descriptor.abi_version = 1;
	seal.descriptor.context_size = sizeof(struct frame);
	seal.descriptor.prog_type = BPF_PROG_TYPE_SYSCALL;
	return ioctl(control, EBPFOS_IOC_ADMISSION_SEAL, &seal) ? -1 : seal.admission_fd;
}

static int publish(int control, int admission, uint64_t from, uint64_t to)
{
	struct ebpfos_ioc_root_quiesce gate = {.object_id = 1003, .expected_epoch = from};
	struct ebpfos_ioc_root_publish request = {
		.object_id = 1003, .expected_epoch = from, .target_epoch = to,
		.role_count = 1, .roles = {{.admission_fd = admission, .role_type = 2}},
	};
	int rc;
	if (ioctl(control, EBPFOS_IOC_ROOT_QUIESCE, &gate)) return -1;
	rc = ioctl(control, EBPFOS_IOC_ROOT_PUBLISH, &request);
	if (ioctl(control, EBPFOS_IOC_ROOT_RESUME)) return -1;
	return rc;
}

static int call(struct bpf_object *object, uint64_t epoch, unsigned int method,
		uint64_t expected, const char *label)
{
	struct frame frame = {.version = 1, .method = method, .object = 1003,
		.epoch = epoch, .output_capacity = 8};
	struct bpf_test_run_opts test = {.sz = sizeof(test),
		.ctx_in = &frame, .ctx_size_in = sizeof(frame)};
	uint64_t value;
	int rc = bpf_prog_test_run_opts(bpf_program__fd(bpf_object__next_program(object, NULL)),
				      &test);
	if (rc || test.retval || frame.epoch != epoch || frame.output_size != 8) {
		printf("G_PIPE_VERSION_CALL_FAIL label=%s rc=%d retval=%d epoch=%llu output=%u errno=%d\n",
		       label, rc, (int32_t)test.retval, (unsigned long long)frame.epoch,
		       frame.output_size, errno);
		return -1;
	}
	memcpy(&value, frame.output, sizeof(value));
	printf("G_PIPE_VERSION_%s retval=%llu expected=%llu epoch=%llu\n", label,
	       (unsigned long long)value, (unsigned long long)expected,
	       (unsigned long long)frame.epoch);
	return value == expected ? 0 : -1;
}

static int stage_original(struct gm_live_arena *live, const void *original,
                          unsigned int used, unsigned int origin,
                          unsigned int owner, unsigned int child)
{
	unsigned int reserved;
	if (gm_live_arena_open(live, 4)) return -1;
	return gm_live_arena_reserve(live, 4096, &reserved) || reserved != origin ||
		gm_live_arena_install(live, 1004, origin, original, used, owner) ||
		gm_live_arena_install(live, 1003, origin, original, used, child) ||
		gm_live_arena_unmap(live) || bpf_map_freeze(live->roots_fd) ? -1 : 0;
}

int version_publication(struct gm_live_arena *candidate, const void *original,
			unsigned int used, unsigned int origin,
			unsigned int owner, unsigned int child,
			unsigned long long added, unsigned int copied)
{
	struct gm_live_arena old = {.arena_fd = -1, .roots_fd = -1};
	struct gm_live_arena rollback = {.arena_fd = -1, .roots_fd = -1};
	struct bpf_object *old_program = NULL, *new_program = NULL, *caller = NULL;
	struct bpf_object *rollback_program = NULL;
	int control = -1, old_admission = -1, new_admission = -1;
	int rollback_admission = -1, rc = -1;
	uint64_t epoch = 0;
	/* Admission grants are consumed on publication. Rollback uses a fresh
	 * package over the preserved original graph, with its own maps/grant. */
	if (stage_original(&old, original, used, origin, owner, child) ||
	    stage_original(&rollback, original, used, origin, owner, child) ||
	    bpf_map_freeze(candidate->roots_fd)) goto out;
	control = open("/dev/ebpfos", O_RDWR);
	old_program = load("/version-old.bpf.o", &old, 1);
	new_program = load("/version-new.bpf.o", candidate, 1);
	rollback_program = load("/version-old.bpf.o", &rollback, 1);
	caller = load("/version-caller.bpf.o", NULL, 0);
	if (control < 0 || !old_program || !new_program || !rollback_program || !caller)
		goto out;
	old_admission = admit(control, old_program, &old);
	new_admission = admit(control, new_program, candidate);
	rollback_admission = admit(control, rollback_program, &rollback);
	if (old_admission < 0 || new_admission < 0 || rollback_admission < 0 ||
	    publish(control, old_admission, 0, 1)) goto out;
	epoch = 1;
	if (call(caller, epoch, 1, copied, "PUBLISHED_OLD") ||
	    publish(control, new_admission, epoch, 2)) goto out;
	epoch = 2;
	if (call(caller, epoch, 1, added ^ copied, "PROBE") ||
	    call(caller, epoch, 2, (added + 1) ^ (copied + 1), "MUTATE") ||
	    call(caller, epoch, 1, (added + 1) ^ (copied + 1), "DIRTY") ||
	    publish(control, rollback_admission, epoch, 3)) goto out;
	epoch = 3;
	if (call(caller, epoch, 1, copied, "PUBLISHED_ROLLBACK")) goto out;
	printf("G_PIPE_VERSION_PUBLISH old_epoch=1 new_epoch=2 rollback_epoch=3\n");
	rc = 0;
out:
	if (rc) printf("G_PIPE_VERSION_PUBLICATION_FAIL epoch=%llu errno=%d\n",
		       (unsigned long long)epoch, errno);
	if (epoch == 2) publish(control, rollback_admission, epoch, 3);
	if (control >= 0) close(control);
	if (old_admission >= 0) close(old_admission);
	if (new_admission >= 0) close(new_admission);
	if (rollback_admission >= 0) close(rollback_admission);
	bpf_object__close(caller);
	bpf_object__close(old_program);
	bpf_object__close(new_program);
	bpf_object__close(rollback_program);
	gm_live_arena_close(&old);
	gm_live_arena_close(&rollback);
	return rc;
}
