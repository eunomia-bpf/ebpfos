// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <stdio.h>
#include <stdlib.h>

#ifndef BPF_F_EBPFOS_COMPONENT
#define BPF_F_EBPFOS_COMPONENT (1U << 10)
#endif

static char verifier_log[4 * 1024 * 1024];

int main(int argc, char **argv)
{
    struct bpf_object *obj;
    struct bpf_program *prog;
    struct bpf_map *map;
    int err;

    if (argc != 2)
        return 2;
    obj = bpf_object__open_file(argv[1], NULL);
    err = libbpf_get_error(obj);
    if (err) {
        printf("OPEN_FAIL %d\n", err);
        return 1;
    }
    bpf_object__for_each_map(map, obj) {
        if (bpf_map__type(map) == (enum bpf_map_type)33 &&
            !bpf_map__map_extra(map)) {
            err = bpf_map__set_map_extra(map, 1ull << 44);
            if (err) {
                printf("ARENA_BASE_FAIL %d\n", err);
                bpf_object__close(obj);
                return 1;
            }
        }
    }
    bpf_object__for_each_program(prog, obj) {
        __u32 flags = BPF_F_EBPFOS_COMPONENT;
        if (bpf_program__type(prog) != BPF_PROG_TYPE_RAW_TRACEPOINT)
            flags |= BPF_F_SLEEPABLE;
        printf("PROGRAM_TYPE %d FLAGS %u\n", bpf_program__type(prog), flags);
        bpf_program__set_log_level(prog, 2);
        bpf_program__set_log_buf(prog, verifier_log, sizeof(verifier_log));
        err = bpf_program__set_flags(prog, flags);
        if (err) {
            printf("FLAGS_FAIL %d\n", err);
            bpf_object__close(obj);
            return 1;
        }
    }
    err = bpf_object__load(obj);
    printf("VERIFIER_LOG_BEGIN\n%s\nVERIFIER_LOG_END\n", verifier_log);
    printf("LOAD_RESULT %d\n", err);
    bpf_object__close(obj);
    return err ? 1 : 0;
}
