// SPDX-License-Identifier: GPL-2.0
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <errno.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/utsname.h>

static char verifier_log[4 * 1024 * 1024];
/* BPF_MAP_TYPE_ARENA in the pinned kernel; host UAPI headers can lag it. */
static const enum bpf_map_type arena_map_type = (enum bpf_map_type)33;

static int show(enum libbpf_print_level level, const char *fmt, va_list ap)
{
    return vfprintf(stderr, fmt, ap);
}

int main(int argc, char **argv)
{
    struct bpf_object_open_opts opts = {};
    struct bpf_object *obj;
    struct bpf_program *prog;
    struct bpf_map *map;
    struct bpf_map *arena_map = NULL;
    struct utsname uts;
    int err;
    int log_level = getenv("E1_LOG_LEVEL") ? atoi(getenv("E1_LOG_LEVEL")) : 2;

    if (argc != 2) {
        fprintf(stderr, "usage: %s object.o\n", argv[0]);
        return 2;
    }
    uname(&uts);
    printf("KERNEL %s %s\n", uts.release, uts.version);
    printf("OBJECT %s\n", argv[1]);
    fflush(stdout);
    libbpf_set_print(show);
    opts.sz = sizeof(opts);
    opts.kernel_log_level = 0;
    obj = bpf_object__open_file(argv[1], &opts);
    err = libbpf_get_error(obj);
    if (err) {
        fprintf(stderr, "OPEN_FAIL %d\n", err);
        return 1;
    }
    bpf_object__for_each_map(map, obj) {
        if (bpf_map__type(map) != arena_map_type)
            continue;
        if (!arena_map)
            arena_map = map;
        if (!bpf_map__map_extra(map)) {
            err = bpf_map__set_map_extra(map, 1ull << 44);
            if (err) {
                fprintf(stderr, "ARENA_BASE_FAIL %d\n", err);
                bpf_object__close(obj);
                return 1;
            }
        }
    }
    bpf_object__for_each_program(prog, obj) {
        bpf_program__set_log_level(prog, log_level);
        bpf_program__set_log_buf(prog, verifier_log, sizeof(verifier_log));
        if (getenv("E1_COMPONENT")) {
            err = bpf_program__set_flags(prog,
                    BPF_F_SLEEPABLE | (1U << 10));
            if (err) {
                fprintf(stderr, "COMPONENT_FLAGS_FAIL %d\n", err);
                bpf_object__close(obj);
                return 1;
            }
        }
    }
    err = bpf_object__load(obj);
    printf("VERIFIER_LOG_BEGIN\n%s\nVERIFIER_LOG_END\n", verifier_log);
    fflush(stdout);
    bpf_object__for_each_program(prog, obj)
        printf("PROGRAM %s %s fd=%d\n", bpf_program__name(prog),
               err ? "FAIL" : "PASS", bpf_program__fd(prog));
    printf("LOAD_RESULT %d\n", err);
    if (!err && arena_map && getenv("E1_COMPONENT")) {
        void *mapping = mmap(NULL, 64 * 4096, PROT_READ,
                             MAP_SHARED, bpf_map__fd(arena_map), 0);
        printf("ARENA_MMAP_AFTER_LEASE %s errno=%d\n",
               mapping == MAP_FAILED ? "DENIED" : "ALLOWED",
               mapping == MAP_FAILED ? errno : 0);
        if (mapping != MAP_FAILED)
            munmap(mapping, 64 * 4096);
    }
    bpf_object__close(obj);
    return err ? 1 : 0;
}
