// SPDX-License-Identifier: MIT
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include "linux-pipe-export.h"
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

struct pipe_ring_snapshot {
	unsigned valid, head, tail, ring_size, readers, writers;
	unsigned first_len, first_offset;
};

int main(void)
{
	struct bpf_object *object;
	struct bpf_program *program;
	struct bpf_link *link;
	struct bpf_map *map;
	struct pipe_ring_snapshot snapshot = {};
	static struct ebpfos_pipe_v1_state state;
	char byte;
	unsigned key = 0;
	int pipefd[2], error, available;

	libbpf_set_strict_mode(LIBBPF_STRICT_ALL);
	object = bpf_object__open_file("/opt/export-pipe.bpf.o", NULL);
	if (!object || libbpf_get_error(object)) {
		fprintf(stderr, "export open failed\n");
		return 1;
	}
	error = bpf_object__load(object);
	if (error) {
		fprintf(stderr, "export load failed: %d\n", error);
		return 1;
	}
	program = bpf_object__find_program_by_name(object, "export_pipe_ring");
	map = bpf_object__find_map_by_name(object, "latest_pipe_ring");
	if (!program || !map) return 1;
	link = bpf_program__attach(program);
	if (!link || libbpf_get_error(link)) {
		fprintf(stderr, "export attach failed: %ld\n", libbpf_get_error(link));
		return 1;
	}
	if (pipe(pipefd) || write(pipefd[1], "xy", 2) != 2 ||
	    ioctl(pipefd[0], FIONREAD, &available) || available != 2 ||
	    read(pipefd[0], &byte, 1) != 1 || byte != 'x') {
		perror("fixture pipe");
		return 1;
	}
	if (bpf_map_lookup_elem(bpf_map__fd(map), &key, &snapshot)) {
		perror("snapshot lookup");
		return 1;
	}
	printf("E3_EXPORT_TRACE valid=%u head=%u tail=%u ring=%u readers=%u "
	       "writers=%u first_len=%u first_offset=%u\n",
	       snapshot.valid, snapshot.head, snapshot.tail,
	       snapshot.ring_size, snapshot.readers, snapshot.writers,
	       snapshot.first_len, snapshot.first_offset);
	if (!snapshot.valid || !snapshot.ring_size || !snapshot.readers ||
	    !snapshot.writers || snapshot.first_len != 2) return 1;
	if (e3_export_linux_pipe(pipefd[0], snapshot.readers,
				 snapshot.writers, &state) ||
	    state.head - state.tail != 1 || state.bytes[0] != 'y' ||
	    read(pipefd[0], &byte, 1) != 1 || byte != 'y') {
		perror("ordered pipe bytes export");
		return 1;
	}
	printf("E3_EXPORT_BYTES_PASS length=%u source_unchanged=1\n",
	       state.head - state.tail);
	close(pipefd[0]); close(pipefd[1]);
	bpf_link__destroy(link);
	bpf_object__close(object);
	return 0;
}
