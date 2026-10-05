// SPDX-License-Identifier: GPL-2.0-only
// Reuse I/S's differential unchanged, adding stock load diagnostics only.
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

static uint64_t lk_now(void)
{
    struct timespec value;
    if (clock_gettime(CLOCK_MONOTONIC, &value)) abort();
    return (uint64_t)value.tv_sec * 1000000000 + value.tv_nsec;
}
static int lk_log(struct bpf_program *program, unsigned level)
{
    (void)level;
    return bpf_program__set_log_level(program, 5); // failures plus stock stats
}
static int lk_load(struct bpf_object *object)
{
    uint64_t start = lk_now();
    int error = bpf_object__load(object);
    printf("LK_NATIVE_CONTEXT_LOAD rc=%d wall_ns=%llu\n", error,
           (unsigned long long)(lk_now() - start));
    if (error) return error;
    struct bpf_program *program;
    bpf_object__for_each_program(program, object) {
        struct bpf_prog_info info = {};
        unsigned size = sizeof(info);
        if (bpf_obj_get_info_by_fd(bpf_program__fd(program), &info, &size)) {
            fprintf(stderr, "LK_NATIVE_CONTEXT_INFO_FAIL errno=%d\n", errno); abort();
        }
        printf("LK_NATIVE_CONTEXT_INFO btf_id=%u functions=%u\n", info.btf_id, info.nr_func_info);
        struct btf *btf = btf__load_from_kernel_by_id(info.btf_id);
        if (!btf || libbpf_get_error(btf) || !info.nr_func_info) abort();
        struct bpf_func_info *functions = calloc(info.nr_func_info, sizeof(*functions));
        if (!functions) abort();
        struct bpf_prog_info query = {.nr_func_info = info.nr_func_info,
            .func_info = (uintptr_t)functions, .func_info_rec_size = sizeof(*functions)};
        size = sizeof(query);
        if (bpf_obj_get_info_by_fd(bpf_program__fd(program), &query, &size)) {
            fprintf(stderr, "LK_NATIVE_CONTEXT_FUNCTION_INFO_FAIL errno=%d\n", errno); abort();
        }
        for (unsigned i = 0; i < query.nr_func_info; i++) {
            const struct btf_type *type = btf__type_by_id(btf, functions[i].type_id);
            if (!type || !btf_is_func(type)) abort();
            printf("LK_NATIVE_CONTEXT_FUNCTION program=%s symbol=%s linkage=%u\n",
                   bpf_program__name(program), btf__name_by_offset(btf, type->name_off), btf_vlen(type));
        }
        btf__free(btf);
        free(functions);
    }
    return 0;
}
#define bpf_program__set_log_level lk_log
#define bpf_object__load lk_load
#ifdef LK_POINTER_ENTRY
#include "../i-indirect/typed-entry/pointer-run.c"
#elif defined(LK_SOURCE_CALLER_ENTRY)
#include "../p-planner/source-caller/run.c"
#elif defined(LK_TYPED_EXPORT_REFUSALS)
#include "typed-export-refusal-run.c"
#else
#include "../i-indirect/typed-entry/wide-run.c"
#endif
