// SPDX-License-Identifier: GPL-2.0-only
#include "shift_bounds_control.h"
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <stdio.h>
static char log_data[4<<20];
int main(int argc, char **argv)
{
    if (argc != 2) return 2;
    struct bpf_object_open_opts opts = { .sz = sizeof(opts),
        .kernel_log_buf = log_data, .kernel_log_size = sizeof(log_data), .kernel_log_level = 2 };
    struct bpf_object *object = bpf_object__open_file(argv[1], &opts);
    if (libbpf_get_error(object)) return 3;
    struct bpf_program *program = bpf_object__next_program(object, NULL);
    bpf_program__set_flags(program, BPF_F_SLEEPABLE);
    int rc = bpf_object__load(object);
    printf("load,%d\n", rc); fputs(log_data, stderr);
    if (rc) return 4;
    int fd = bpf_program__fd(program), map = bpf_object__find_map_fd_by_name(object, "request"), key = 0;
    unsigned long pairs = 0;
    for (unsigned mode = 0; mode < 3; ++mode)
        for (unsigned n = 0; n < 256; ++n)
            for (unsigned limit = 0; limit < 256; ++limit) {
                struct shift_request value = { mode, n, limit, ~0UL };
                if (bpf_map_update_elem(map, &key, &value, BPF_ANY)) return 5;
                struct bpf_test_run_opts run = { .sz = sizeof(run) };
                if (bpf_prog_test_run_opts(fd, &run) || run.retval ||
                    bpf_map_lookup_elem(map, &key, &value)) return 6;
                if (value.mode != mode || value.input != n || value.limit != limit ||
                    value.result != shift_control(mode, n, limit)) {
                    printf("mismatch,%u,%u,%u,%lu\n", mode, n, limit, value.result);
                    return 7;
                }
                ++pairs;
            }
    printf("native_bpf_pairs,%lu\n", pairs);
    bpf_object__close(object);
    return 0;
}
