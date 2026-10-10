// SPDX-License-Identifier: GPL-2.0-only
// Stock-verifier admission diagnostic. No fixture or native OS call execution.
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

static unsigned loaded, globals, statics;
static uint64_t load_wall_ns;
static void require(int ok, const char *why)
{
    if (!ok) { fprintf(stderr, "LK_SCOPE_FAIL %s\n", why); exit(1); }
}
static uint64_t now(void)
{
    struct timespec time;
    require(!clock_gettime(CLOCK_MONOTONIC, &time), "clock");
    return (uint64_t)time.tv_sec * 1000000000 + time.tv_nsec;
}
static void members(struct bpf_program *program)
{
    struct bpf_prog_info info = {};
    unsigned size = sizeof(info);
    require(!bpf_obj_get_info_by_fd(bpf_program__fd(program), &info, &size) && info.btf_id,
            "kernel must retain function BTF");
    struct bpf_func_info *functions = calloc(info.nr_func_info, sizeof(*functions));
    require(functions != NULL, "function info allocation");
    unsigned count = info.nr_func_info;
    memset(&info, 0, sizeof(info));
    info.nr_func_info = count;
    info.func_info = (uintptr_t)functions;
    info.func_info_rec_size = sizeof(*functions);
    require(!bpf_obj_get_info_by_fd(bpf_program__fd(program), &info, &size), "function info");
    struct btf *btf = btf__load_from_kernel_by_id(info.btf_id);
    require(btf && !libbpf_get_error(btf), "kernel function BTF");
    unsigned found = 0;
    for (unsigned index = 0; index < info.nr_func_info; index++) {
        const struct btf_type *type = btf__type_by_id(btf, functions[index].type_id);
        require(type && btf_is_func(type), "function type");
        const char *name = btf__name_by_offset(btf, type->name_off);
        int opening = !strcmp(name, "lk_scope_open") || !strcmp(name, "lk_rcu_open");
        int using = !strcmp(name, "lk_scope_use") || !strcmp(name, "lk_rcu_use");
        printf("LK_SCOPE_FUNCTION program=%s symbol=%s global=%u\n",
               bpf_program__name(program), name, btf_vlen(type) == BTF_FUNC_GLOBAL);
        if (!opening && !using) continue;
        require(btf_vlen(type) == (opening ? BTF_FUNC_STATIC : BTF_FUNC_GLOBAL), "member policy");
        globals += using; statics += opening; found++;
    }
    require(found == 2, "one body per reachable source member");
    btf__free(btf); free(functions);
}
static struct bpf_object *check(const char *path, const char *selected, int accepted)
{
    struct bpf_object *object = bpf_object__open_file(path, NULL);
    require(object && !libbpf_get_error(object), "open object");
    struct bpf_program *program;
    unsigned count = 0;
    char *logs[2] = {};
    bpf_object__for_each_program(program, object) {
        int enabled = !selected || !strcmp(selected, bpf_program__name(program));
        require(!bpf_program__set_autoload(program, enabled), "autoload");
        if (!enabled) continue;
        require(count < 2, "program count");
        logs[count] = calloc(1, 1024 * 1024);
        require(logs[count] != NULL, "verifier log allocation");
        require(!bpf_program__set_log_level(program, 5), "log level");
        require(!bpf_program__set_log_buf(program, logs[count++], 1024 * 1024), "log buffer");
    }
    require(count != 0, "selected program exists");
    uint64_t start = now();
    int error = bpf_object__load(object);
    uint64_t elapsed = now() - start;
    printf("LK_SCOPE_LOAD path=%s selected=%s programs=%u rc=%d wall_ns=%llu expected=%s\n",
           path, selected ? selected : "all", count, error, (unsigned long long)elapsed,
           accepted ? "accept" : "reject");
    unsigned index = 0;
    bpf_object__for_each_program(program, object) {
        if (!bpf_program__autoload(program)) continue;
        printf("LK_SCOPE_VERIFIER_BEGIN program=%s\n%s\nLK_SCOPE_VERIFIER_END\n",
               bpf_program__name(program), logs[index]);
        bpf_program__set_log_buf(program, NULL, 0);
        free(logs[index++]);
    }
    require(accepted ? error == 0 : error < 0, "stock verdict");
    if (!accepted) { bpf_object__close(object); return NULL; }
    loaded += count; load_wall_ns += elapsed;
    bpf_object__for_each_program(program, object) members(program);
    return object;
}
int main(int argc, char **argv)
{
    require(argc == 2, "compiler pair count argument");
    char *end;
    unsigned long joined = strtoul(argv[1], &end, 10);
    require(*argv[1] && !*end, "compiler pair count");
    setbuf(stdout, NULL);
    printf("LK_SCOPE_CPUS %ld\n", sysconf(_SC_NPROCESSORS_ONLN));
    printf("LK_SCOPE_LIBBPF %s\n", libbpf_version_string());
    check("/baseline.o", "lk_scope_entry", 0);
    check("/baseline.o", "lk_rcu_entry", 0);
    if (!access("/before.o", F_OK)) {
        check("/before.o", "lk_scope_entry", 0);
        check("/before.o", "lk_rcu_entry", 0);
    }
    struct bpf_object *positive = check("/default.o", NULL, 1);
    check("/unbalanced.o", NULL, 0);
    require(loaded == 2 && globals == 2 && statics == 2, "admitted source totals");
    printf("LK_SCOPE_PASS programs_loaded=%u active=%u admitted_members=%u global=%u static=%u "
           "joined_pair_candidates=%lu member_copies=4 duplication=1.0 load_wall_ns=%llu "
           "execution=not_run per_call_cost=unmeasured composed_count=0\n",
           loaded, loaded, globals + statics, globals, statics,
           joined, (unsigned long long)load_wall_ns);
    bpf_object__close(positive);
    return 0;
}
