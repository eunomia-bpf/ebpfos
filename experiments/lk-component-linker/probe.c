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
static unsigned loaded_programs;
struct sample { uint64_t seed, result, elapsed_ns; };
static uint64_t now(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)t.tv_sec * 1000000000 + t.tv_nsec;
}
static void fail(const char *why) { fprintf(stderr, "LK_FAIL %s errno=%d\n", why, errno); exit(1); }
static void program_info(struct bpf_program *program, const char *path)
{
    struct bpf_prog_info info = {};
    unsigned size = sizeof(info);
    int fd = bpf_program__fd(program);
    if (bpf_obj_get_info_by_fd(fd, &info, &size) || !info.btf_id)
        fail("kernel must accept function BTF");
    struct bpf_func_info *functions = calloc(info.nr_func_info, sizeof(*functions));
    unsigned *lengths = calloc(info.nr_jited_func_lens, sizeof(*lengths));
    if (!functions || !lengths) fail("function info allocation");
    struct bpf_prog_info header = info;
    memset(&info, 0, sizeof(info));
    info.nr_func_info = header.nr_func_info;
    info.nr_jited_func_lens = header.nr_jited_func_lens;
    info.func_info = (uintptr_t)functions;
    info.func_info_rec_size = sizeof(*functions);
    info.jited_func_lens = (uintptr_t)lengths;
    if (bpf_obj_get_info_by_fd(fd, &info, &size)) fail("function info");
    struct btf *btf = btf__load_from_kernel_by_id(header.btf_id);
    if (!btf || libbpf_get_error(btf)) fail("kernel BTF");
    printf("LK_PROGRAM path=%s entry=%s type=%u id=%u btf_id=%u functions=%u jited_bytes=%u\n",
           path, bpf_program__name(program), header.type, header.id, header.btf_id, info.nr_func_info,
           header.jited_prog_len);
    for (unsigned i = 0; i < info.nr_func_info; i++) {
        const struct btf_type *type = btf__type_by_id(btf, functions[i].type_id);
        if (!type || !btf_is_func(type)) fail("function BTF record");
        printf("LK_FUNCTION path=%s entry=%s symbol=%s global=%u jited_bytes=%u\n",
               path, bpf_program__name(program), btf__name_by_offset(btf, type->name_off),
               btf_vlen(type) == BTF_FUNC_GLOBAL,
               i < info.nr_jited_func_lens ? lengths[i] : 0);
    }
    btf__free(btf); free(lengths); free(functions);
}
static int load(const char *path, struct bpf_object **object)
{
    *object = bpf_object__open_file(path, NULL);
    if (!*object || libbpf_get_error(*object)) fail("open");
    struct bpf_program *program;
    unsigned count = 0;
    bpf_object__for_each_program(program, *object) count++;
    char **logs = calloc(count, sizeof(*logs));
    if (!logs) fail("log allocation");
    unsigned index = 0;
    bpf_object__for_each_program(program, *object) {
        logs[index] = calloc(1, sizeof(logbuf));
        if (!logs[index]) fail("log allocation");
        bpf_program__set_log_level(program, strstr(path, "component") ? 6 : 4);
        bpf_program__set_log_buf(program, logs[index++], sizeof(logbuf));
        if (strstr(path, "census")) {
        /* Match U's existing L1 component admission mode and kfunc catalog. */
        if (bpf_program__set_flags(program, BPF_F_SLEEPABLE | (1U << 10))) fail("component flags");
        puts("LK_LOAD_MODE L1_component flags=sleepable,component");
        }
    }
    uint64_t start = now();
    int rc = bpf_object__load(*object);
    printf("LK_LOAD path=%s programs=%u rc=%d wall_ns=%llu\n",
           path, count, rc, (unsigned long long)(now() - start));
    index = 0;
    bpf_object__for_each_program(program, *object) {
        printf("LK_VERIFIER_BEGIN path=%s entry=%s\n%s\nLK_VERIFIER_END\n",
               path, bpf_program__name(program), logs[index]);
        bpf_program__set_log_buf(program, NULL, 0);
        free(logs[index++]);
    }
    free(logs);
    if (rc) { errno = -rc; fail("load"); }
    loaded_programs += count;
    bpf_object__for_each_program(program, *object) program_info(program, path);
    program = bpf_object__next_program(*object, NULL);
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
    struct bpf_object *component, *target, *stubs;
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
    int copy_fd = load("/target.o", &target);
    int copy_other = bpf_program__fd(bpf_object__find_program_by_name(target, "lk_other"));
    samples(copy_fd, "copy-first"); samples(copy_other, "copy-second");
    int fd = load("/stubs.o", &stubs);
    int other_fd = bpf_program__fd(bpf_object__find_program_by_name(stubs, "lk_other"));
    struct lk_export good, bad, nested;
    logbuf[0] = 0;
    uint64_t start = now();
    int rc = lk_export_load(&good, "/export.o", "lk_export", fd, "lk_import", logbuf, sizeof(logbuf));
    printf("LK_EXT_LOAD rc=%d wall_ns=%llu\nLK_VERIFIER_BEGIN\n%s\nLK_VERIFIER_END\n",
           rc, (unsigned long long)(now() - start), logbuf);
    if (rc) fail("extension load");
    loaded_programs++;
    program_info(good.program, "/export.o");
    struct bpf_link *link = lk_export_bind(&good, fd, "lk_import");
    if (!link || libbpf_get_error(link)) fail("bind");
    struct bpf_link *other_link = lk_export_bind(&good, other_fd, "lk_import");
    if (!other_link || libbpf_get_error(other_link)) fail("second importer bind");
    printf("LK_BIND importers=2 export_programs=1\n");
    samples(fd, "dynamic-first");
    samples(other_fd, "dynamic-second");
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
    if (!getenv("LK_ADMISSION_ONLY")) {
        struct sample ctx = {.seed = 123};
        LIBBPF_OPTS(bpf_test_run_opts, opts, .ctx_in = &ctx, .ctx_size_in = sizeof(ctx));
        if (bpf_prog_test_run_opts(fd, &opts) || opts.retval || ctx.result != 0)
            fail("stub restoration");
        puts("LK_DETACH stub_restored=1");
    }
    lk_export_close(&good);
    bpf_object__close(stubs); bpf_object__close(target); bpf_object__close(component);
    printf("LK_DONE execution=%s programs_loaded=%u cohort_admitted=0 linked_composed=0\n",
           getenv("LK_ADMISSION_ONLY") ? "not_run" : "fixture", loaded_programs);
    return 0;
}
