// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include "../../tools/componentizer/component_link/loader.h"

static char logbuf[4 * 1024 * 1024];
struct sample { uint64_t seed, result, elapsed_ns; };
static uint64_t now(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)t.tv_sec * 1000000000 + t.tv_nsec;
}
static void fail(const char *why) { fprintf(stderr, "LK_FAIL %s errno=%d\n", why, errno); exit(1); }
static int load(const char *path, struct bpf_object **object)
{
    *object = bpf_object__open_file(path, NULL);
    if (!*object || libbpf_get_error(*object)) fail("open");
    struct bpf_program *program = bpf_object__next_program(*object, NULL);
    bpf_program__set_log_level(program, strstr(path, "component") ? 6 : 4);
    bpf_program__set_log_buf(program, logbuf, sizeof(logbuf));
    if (strstr(path, "census")) {
        /* Match U's existing L1 component admission mode and kfunc catalog. */
        if (bpf_program__set_flags(program, BPF_F_SLEEPABLE | (1U << 10))) fail("component flags");
        puts("LK_LOAD_MODE L1_component flags=sleepable,component");
    }
    logbuf[0] = 0;
    uint64_t start = now();
    int rc = bpf_object__load(*object);
    printf("LK_LOAD path=%s rc=%d wall_ns=%llu\nLK_VERIFIER_BEGIN\n%s\nLK_VERIFIER_END\n",
           path, rc, (unsigned long long)(now() - start), logbuf);
    if (rc) fail("load");
    unsigned count = 0;
    bpf_object__for_each_program(program, *object) count++;
    if (count != 1) fail("expected one carrier");
    program = bpf_object__next_program(*object, NULL);
    struct bpf_prog_info info = {};
    unsigned size = sizeof(info);
    if (bpf_obj_get_info_by_fd(bpf_program__fd(program), &info, &size) || !info.btf_id)
        fail("kernel must accept function BTF");
    printf("LK_PROGRAM btf_id=%u functions=%u\n", info.btf_id, info.nr_func_info);
    return bpf_program__fd(program);
}
static uint64_t expected(uint64_t x)
{
    for (unsigned i = 0; i < 1024; i++) {
        x ^= x << 13; x ^= x >> 7; x ^= x << 17;
    }
    return x;
}
static void samples(int fd, const char *mode)
{
    if (getenv("LK_ADMISSION_ONLY")) return;
    for (unsigned i = 0; i < 33; i++) {
        struct sample ctx = {.seed = 1234567 + i};
        LIBBPF_OPTS(bpf_test_run_opts, opts, .ctx_in = &ctx, .ctx_size_in = sizeof(ctx));
        int rc = bpf_prog_test_run_opts(fd, &opts);
        if (rc || opts.retval || ctx.result != expected(ctx.seed)) fail("call result");
        printf("LK_SAMPLE mode=%s sample=%u calls=1024 body_ns=%llu\n",
               mode, i, (unsigned long long)ctx.elapsed_ns);
    }
}
int main(int argc, char **argv)
{
    printf("LK_CPUS %ld\n", sysconf(_SC_NPROCESSORS_ONLN));
    if (argc == 3 && !strcmp(argv[1], "--load")) {
        struct bpf_object *object;
        load(argv[2], &object);
        bpf_object__close(object);
        puts("LK_CENSUS_ADMITTED");
        return 0;
    }
    if (argc != 1) fail("arguments");
    cpu_set_t cpus;
    CPU_ZERO(&cpus); CPU_SET(1, &cpus);
    if (sched_setaffinity(0, sizeof(cpus), &cpus)) fail("affinity");
    struct bpf_object *component, *target, *other;
    int cfd = load("/component.o", &component);
    const struct btf *btf = bpf_object__btf(component);
    unsigned globals = 0;
    for (unsigned id = 1; id < btf__type_cnt(btf); id++) {
        const struct btf_type *type = btf__type_by_id(btf, id);
        if (btf_is_func(type) && btf_vlen(type) == BTF_FUNC_GLOBAL) globals++;
    }
    printf("LK_COMPONENT programs=1 global_functions=%u\n", globals);
    if (globals != 4) fail("all member BTF functions must be global");
    const uint64_t wanted[] = {27, 26, 28};
    for (unsigned selector = 0; !getenv("LK_ADMISSION_ONLY") && selector < 3; selector++) {
        uint64_t ctx[7] = {selector, 19};
        LIBBPF_OPTS(bpf_test_run_opts, opts, .ctx_in = ctx, .ctx_size_in = sizeof(ctx));
        if (bpf_prog_test_run_opts(cfd, &opts) || opts.retval || ctx[6] != wanted[selector])
            fail("component members");
    }
    int fd = load("/target.o", &target);
    int other_fd = load("/target.o", &other);
    samples(fd, "intra");
    struct lk_export good, bad, nested;
    logbuf[0] = 0;
    uint64_t start = now();
    int rc = lk_export_load(&good, "/export.o", "lk_export", fd, "lk_import", logbuf, sizeof(logbuf));
    printf("LK_EXT_LOAD rc=%d wall_ns=%llu\nLK_VERIFIER_BEGIN\n%s\nLK_VERIFIER_END\n",
           rc, (unsigned long long)(now() - start), logbuf);
    if (rc) fail("extension load");
    struct bpf_link *link = lk_export_bind(&good, fd, "lk_import");
    if (!link || libbpf_get_error(link)) fail("bind");
    struct bpf_link *other_link = lk_export_bind(&good, other_fd, "lk_import");
    if (!other_link || libbpf_get_error(other_link)) fail("second importer bind");
    printf("LK_BIND importers=2 export_programs=1\n");
    samples(fd, "cross");
    samples(other_fd, "cross-second");
    logbuf[0] = 0;
    rc = lk_export_load(&bad, "/bad.o", "lk_export", fd, "lk_import", logbuf, sizeof(logbuf));
    printf("LK_BAD_ABI rc=%d\nLK_VERIFIER_BEGIN\n%s\nLK_VERIFIER_END\n", rc, logbuf);
    if (!rc) fail("bad ABI admitted");
    logbuf[0] = 0;
    rc = lk_export_load(&nested, "/export.o", "lk_export", bpf_program__fd(good.program),
                        "lk_export", logbuf, sizeof(logbuf));
    printf("LK_NESTED rc=%d\nLK_VERIFIER_BEGIN\n%s\nLK_VERIFIER_END\n", rc, logbuf);
    if (!rc || !strstr(logbuf, "Cannot recursively attach")) fail("nested extension oracle");
    LIBBPF_OPTS(bpf_link_update_opts, update);
    rc = bpf_link_update(bpf_link__fd(link), bpf_program__fd(good.program), &update);
    printf("LK_LINK_UPDATE rc=%d errno=%d\n", rc, errno);
    if (!rc) fail("unexpected freplace update support");
    bpf_link__destroy(other_link); bpf_link__destroy(link);
    samples(fd, "rollback-detach");
    lk_export_close(&good);
    bpf_object__close(other); bpf_object__close(target); bpf_object__close(component);
    printf("LK_DONE execution=%s\n", getenv("LK_ADMISSION_ONLY") ? "not_run" : "fixture");
    return 0;
}
