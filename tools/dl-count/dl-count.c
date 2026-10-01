// SPDX-License-Identifier: MIT
#include "dl-count.h"
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdlib.h>

struct e3_dl_probe {
	struct bpf_object *object;
	struct bpf_link *links[11];
	int armed_fd;
	int count_fd;
};

void e3_dl_close(struct e3_dl_probe *probe)
{
	if (!probe)
		return;
	for (unsigned i = 0; i < sizeof(probe->links) / sizeof(probe->links[0]); i++)
		if (probe->links[i] && !libbpf_get_error(probe->links[i]))
			bpf_link__destroy(probe->links[i]);
	if (probe->object && !libbpf_get_error(probe->object))
		bpf_object__close(probe->object);
	free(probe);
}

struct e3_dl_probe *e3_dl_open(const char *object_path)
{
	struct e3_dl_probe *probe = calloc(1, sizeof(*probe));
	struct bpf_program *program;
	struct bpf_map *map;
	unsigned i = 0;
	int error;

	if (!probe)
		return NULL;
	probe->object = bpf_object__open_file(object_path, NULL);
	if (!probe->object || libbpf_get_error(probe->object))
		goto fail;
	error = bpf_object__load(probe->object);
	if (error)
		goto fail;
	map = bpf_object__find_map_by_name(probe->object, "armed_classes");
	if (!map)
		goto fail;
	probe->armed_fd = bpf_map__fd(map);
	map = bpf_object__find_map_by_name(probe->object, "native_entries");
	if (!map)
		goto fail;
	probe->count_fd = bpf_map__fd(map);
	bpf_object__for_each_program(program, probe->object) {
		if (i >= sizeof(probe->links) / sizeof(probe->links[0]))
			goto fail;
		probe->links[i] = bpf_program__attach(program);
		if (!probe->links[i] || libbpf_get_error(probe->links[i]))
			goto fail;
		i++;
	}
	if (i != sizeof(probe->links) / sizeof(probe->links[0]))
		goto fail;
	return probe;
fail:
	e3_dl_close(probe);
	errno = EINVAL;
	return NULL;
}

int e3_dl_arm(struct e3_dl_probe *probe, unsigned int classes)
{
	uint32_t key = 0;

	if (!probe || (classes & ~(E3_DL_PIPE | E3_DL_TMPFS | E3_DL_TTY))) {
		errno = EINVAL;
		return -1;
	}
	return bpf_map_update_elem(probe->armed_fd, &key, &classes, BPF_ANY);
}

int e3_dl_snapshot(struct e3_dl_probe *probe, struct e3_dl_counts *counts)
{
	uint32_t key = 0;

	if (!probe || !counts) {
		errno = EINVAL;
		return -1;
	}
	return bpf_map_lookup_elem(probe->count_fd, &key, counts);
}
