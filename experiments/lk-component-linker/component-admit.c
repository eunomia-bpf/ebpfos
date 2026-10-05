// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic only: load entire linked objects through stock libbpf/verifier.
// No attachment/publication; optional expected-result table invokes fixtures.
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <stdint.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

static void require(int ok, const char *why)
{
    if (!ok) { fprintf(stderr, "LK_COMPONENT_HARNESS_FAIL %s\n", why); exit(1); }
}
static uint64_t now(void)
{
    struct timespec time;
    require(!clock_gettime(CLOCK_MONOTONIC, &time), "clock");
    return (uint64_t)time.tv_sec * 1000000000 + time.tv_nsec;
}
struct member { char *name; unsigned global, local; };
static unsigned loaded_total, admitted_total;
static unsigned comparisons;
static char **admitted_names;
static void admitted_name(const char *name)
{
    for (unsigned i = 0; i < admitted_total; i++)
        if (!strcmp(admitted_names[i], name)) return;
    admitted_names = realloc(admitted_names, (admitted_total + 1) * sizeof(*admitted_names));
    require(admitted_names != NULL, "admitted names allocation");
    admitted_names[admitted_total] = strdup(name);
    require(admitted_names[admitted_total] != NULL, "admitted name allocation");
    admitted_total++;
}
static void inspect(struct bpf_program *program, struct member *members, unsigned count)
{
    struct bpf_prog_info info = {};
    unsigned size = sizeof(info);
    require(!bpf_obj_get_info_by_fd(bpf_program__fd(program), &info, &size), "program info");
    unsigned n = info.nr_func_info;
    struct bpf_func_info *functions = calloc(n, sizeof(*functions));
    require(n && functions, "function info allocation");
    memset(&info, 0, sizeof(info));
    info.nr_func_info = n;
    info.func_info = (uintptr_t)functions;
    info.func_info_rec_size = sizeof(*functions);
    require(!bpf_obj_get_info_by_fd(bpf_program__fd(program), &info, &size), "function info");
    struct btf *btf = btf__load_from_kernel_by_id(info.btf_id);
    require(btf && !libbpf_get_error(btf), "loaded BTF");
    for (unsigned i = 0; i < info.nr_func_info; i++) {
        const struct btf_type *type = btf__type_by_id(btf, functions[i].type_id);
        require(type && btf_is_func(type), "BTF function");
        const char *name = btf__name_by_offset(btf, type->name_off);
        printf("LK_COMPONENT_FUNCTION program=%s symbol=%s linkage=%u\n",
               bpf_program__name(program), name, btf_vlen(type));
        for (unsigned j = 0; j < count; j++) if (!strcmp(members[j].name, name)) {
            require(btf_vlen(type) == BTF_FUNC_GLOBAL || btf_vlen(type) == BTF_FUNC_STATIC,
                    "source function linkage");
            if (btf_vlen(type) == BTF_FUNC_GLOBAL) members[j].global++;
            else members[j].local++;
        }
    }
    btf__free(btf); free(functions);
}
static void invoke(struct bpf_program *program)
{
    const char *path = getenv("LK_TEST_RETURNS");
    if (!path) return;
    FILE *file = fopen(path, "r");
    require(file != NULL, "test return table");
    char name[256]; unsigned expected;
    int found = 0;
    while (fscanf(file, "%255s %u", name, &expected) == 2)
        if (!strcmp(name, bpf_program__name(program))) {
            found++;
            for (unsigned cpu = 0; cpu < 4; cpu++) {
                cpu_set_t affinity; CPU_ZERO(&affinity); CPU_SET(cpu, &affinity);
                require(!sched_setaffinity(0, sizeof(affinity), &affinity), "test CPU affinity");
                for (unsigned repeat = 0; repeat < 6; repeat++) {
                    LIBBPF_OPTS(bpf_test_run_opts, opts);
                    int error = bpf_prog_test_run_opts(bpf_program__fd(program), &opts);
                    if (error)
                        fprintf(stderr, "LK_COMPONENT_TEST_ERROR program=%s error=%d errno=%d\n",
                                bpf_program__name(program), error, errno);
                    require(!error, "stock test invocation");
                    require(opts.retval == expected, "source test result");
                    comparisons++;
                }
            }
        }
    fclose(file);
    require(found == 1, "one expected result per program");
    printf("LK_COMPONENT_EXECUTION program=%s comparisons=24 cpus=4\n", bpf_program__name(program));
}
static void native_transitions(struct bpf_object *obj, const char *path)
{
    struct bpf_map *map = bpf_object__find_map_by_name(obj, "i_native_calls");
    if (!map) return;
    enum bpf_map_type type = bpf_map__type(map);
    require((type == BPF_MAP_TYPE_ARRAY || type == BPF_MAP_TYPE_PERCPU_ARRAY) &&
            bpf_map__value_size(map) == sizeof(uint64_t), "native transition map ABI");
    int values = type == BPF_MAP_TYPE_PERCPU_ARRAY ? libbpf_num_possible_cpus() : 1;
    require(values > 0, "native transition value count");
    uint64_t *counts = calloc(values, sizeof(*counts));
    require(counts != NULL, "native transition values allocation");
    unsigned key = 0;
    require(!bpf_map_lookup_elem(bpf_map__fd(map), &key, counts), "native transition values");
    uint64_t total = 0;
    for (int value = 0; value < values; value++) total += counts[value];
    printf("LK_COMPONENT_NATIVE_TRANSITIONS object=%s count=%llu map_type=%u values=%d\n",
           path, (unsigned long long)total, type, values);
    free(counts);
}
static struct bpf_object *admit(const char *path, const char *inventory)
{
    unsigned before_comparisons = comparisons;
    FILE *file = fopen(inventory, "r");
    require(file != NULL, "member inventory");
    struct member *members = NULL;
    unsigned count = 0;
    char *line = NULL;
    size_t capacity = 0;
    require(getline(&line, &capacity, file) > 0, "inventory header");
    while (getline(&line, &capacity, file) > 0) {
        char *end = strpbrk(line, "\t\r\n");
        if (end) *end = 0;
        require(*line != 0, "member name");
        members = realloc(members, (count + 1) * sizeof(*members));
        require(members != NULL, "member allocation");
        members[count++] = (struct member){.name = strdup(line)};
        require(members[count - 1].name != NULL, "member name allocation");
    }
    free(line); fclose(file);
    require(count != 0, "source members");
    struct bpf_object *obj = bpf_object__open_file(path, NULL);
    require(obj && !libbpf_get_error(obj), "open object");
    unsigned programs = 0;
    struct bpf_program *program;
    bpf_object__for_each_program(program, obj) programs++;
    require(programs != 0, "programs");
    char **logs = calloc(programs, sizeof(*logs));
    require(logs != NULL, "log array");
    unsigned index = 0;
    bpf_object__for_each_program(program, obj) {
        const char *l1 = getenv("LK_USE_L1");
        unsigned flags = l1 && !strcmp(l1, "1") ? BPF_F_EBPFOS_COMPONENT : 0;
        require(!bpf_program__set_flags(program, flags), "program flags");
        // The MC division fixture exhausted the old diagnostic log buffer.
        // Keep failure details and statistics without tracing every successful
        // instruction/state to the serial console. No analysis budget changes.
        const size_t log_bytes = 4 * 1024 * 1024;
        logs[index] = calloc(1, log_bytes);
        require(logs[index] != NULL, "verifier log");
        require(!bpf_program__set_log_level(program, 5) &&
                !bpf_program__set_log_buf(program, logs[index++], log_bytes), "log setup");
    }
    uint64_t start = now();
    int error = bpf_object__load(obj);
    uint64_t elapsed = now() - start;
    printf("LK_COMPONENT_LOAD object=%s rc=%d object_programs=%u load_wall_ns=%llu\n",
           path, error, programs, (unsigned long long)elapsed);
    index = 0;
    bpf_object__for_each_program(program, obj) {
        printf("LK_COMPONENT_VERIFIER_BEGIN object=%s program=%s\n%s\nLK_COMPONENT_VERIFIER_END\n",
               path, bpf_program__name(program), logs[index]);
        bpf_program__set_log_buf(program, NULL, 0);
        free(logs[index++]);
        if (!error) { inspect(program, members, count); invoke(program); }
    }
    if (comparisons > before_comparisons) native_transitions(obj, path);
    unsigned admitted = 0, global = 0, local = 0, copies = 0;
    for (unsigned j = 0; j < count; j++) {
        admitted += members[j].global || members[j].local;
        if (members[j].global || members[j].local) admitted_name(members[j].name);
        global += members[j].global != 0; local += members[j].local != 0;
        copies += members[j].global + members[j].local;
        free(members[j].name);
    }
    printf("LK_COMPONENT_RESULT object=%s rc=%d object_programs=%u programs_loaded=%u "
           "admitted_functions=%u global=%u static=%u member_copies=%u "
           "verification_load_wall_ns=%llu per_call_cost=unmeasured composed_count=0 execution=%s comparisons=%u\n",
           path, error, programs, error ? 0 : programs, admitted, global, local, copies,
           (unsigned long long)elapsed, comparisons > before_comparisons ? "fixture_test_run" : "not_run",
           comparisons - before_comparisons);
    free(members); free(logs);
    if (error) { bpf_object__close(obj); return NULL; }
    loaded_total += programs;
    return obj;
}
int main(int argc, char **argv)
{
    setbuf(stdout, NULL);
    require(argc > 1 && argc % 2 == 1, "object/inventory argument pairs");
    const char *l1 = getenv("LK_USE_L1");
    printf("LK_COMPONENT_CPUS %ld\nLK_COMPONENT_LIBBPF %s\nLK_COMPONENT_FLAGS %u\n",
           sysconf(_SC_NPROCESSORS_ONLN), libbpf_version_string(),
           l1 && !strcmp(l1, "1") ? BPF_F_EBPFOS_COMPONENT : 0);
    struct bpf_object **objects = calloc(argc / 2, sizeof(*objects));
    require(objects != NULL, "object collection");
    for (int i = 1; i < argc; i += 2) objects[i / 2] = admit(argv[i], argv[i + 1]);
    printf("LK_COMPONENT_TOTAL programs_loaded=%u active=%u admitted_functions=%u "
           "per_call_cost=unmeasured composed_count=0 execution=%s comparisons=%u\n",
           loaded_total, loaded_total, admitted_total, comparisons ? "fixture_test_run" : "not_run", comparisons);
    for (int i = 0; i < argc / 2; i++) bpf_object__close(objects[i]);
    for (unsigned i = 0; i < admitted_total; i++) free(admitted_names[i]);
    free(admitted_names); free(objects);
    puts("LK_COMPONENT_DIAGNOSTIC_DONE");
    return 0;
}
