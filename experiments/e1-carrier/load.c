// SPDX-License-Identifier: GPL-2.0
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <errno.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/utsname.h>
#include <unistd.h>

static char verifier_log[4 * 1024 * 1024];
#define E1_ARENA_MAP_TYPE 33 /* pinned Linux 7.1.8 BPF_MAP_TYPE_ARENA */

static int show(enum libbpf_print_level level, const char *fmt, va_list ap)
{
    if (level == LIBBPF_DEBUG) return 0;
    return vfprintf(stderr, fmt, ap);
}

int main(int argc, char **argv)
{
    struct bpf_object_open_opts opts = {};
    struct bpf_object *obj;
    struct bpf_program *prog;
    struct bpf_map *map;
    struct utsname uts;
    int err;
    int log_level = getenv("E1_LOG_LEVEL") ? atoi(getenv("E1_LOG_LEVEL")) : 1;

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
    map = bpf_object__find_map_by_name(obj, "arena");
    if (map) bpf_map__set_map_extra(map, 1ull << 44);
    if (map && getenv("E1_COMPONENT")) {
        struct bpf_map_create_opts create = {
            .sz = sizeof(create),
            .map_flags = BPF_F_MMAPABLE,
            .map_extra = 1ull << 44,
        };
        int fd = bpf_map_create(E1_ARENA_MAP_TYPE, "e1_arena", 0, 0,
                                64, &create);
        if (fd < 0 || bpf_map__reuse_fd(map, fd)) {
            fprintf(stderr, "ARENA_REUSE_FAIL errno=%d\n", errno);
            if (fd >= 0) close(fd);
            bpf_object__close(obj);
            return 1;
        }
        close(fd);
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
    if (!err && map && getenv("E1_COMPONENT")) {
        void *mapping = mmap((void *)(1ull << 44), 64 * 4096, PROT_READ,
                             MAP_SHARED | MAP_FIXED, bpf_map__fd(map), 0);
        printf("ARENA_MMAP_AFTER_LEASE %s errno=%d\n",
               mapping == MAP_FAILED ? "DENIED" : "ALLOWED",
               mapping == MAP_FAILED ? errno : 0);
        if (mapping != MAP_FAILED)
            munmap(mapping, 64 * 4096);
    }
    bpf_object__close(obj);
    return err ? 1 : 0;
}
