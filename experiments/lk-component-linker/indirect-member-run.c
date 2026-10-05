// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic callback fixture only; no native publication or BusyBox claim.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static void require(int ok, const char *why)
{
    if (!ok) { perror(why); exit(1); }
}
static unsigned field(const struct btf *btf, const struct btf_type *type, const char *name)
{
    require(type && btf_is_datasec(type), "data BTF");
    const struct btf_var_secinfo *vars = btf_var_secinfos(type);
    for (unsigned i = 0; i < btf_vlen(type); i++) {
        const struct btf_type *var = btf__type_by_id(btf, vars[i].type);
        if (!strcmp(btf__name_by_offset(btf, var->name_off), name)) {
            require(vars[i].size == 8, "fixture scalar width");
            return vars[i].offset;
        }
    }
    require(0, "fixture data field"); return 0;
}
static unsigned inspect(struct bpf_program *program, int expected_static)
{
    struct bpf_prog_info info = {};
    unsigned size = sizeof(info);
    require(!bpf_obj_get_info_by_fd(bpf_program__fd(program), &info, &size), "program info");
    unsigned n = info.nr_func_info;
    struct bpf_func_info *functions = calloc(n, sizeof(*functions));
    require(n == 3 && functions, "three actual source functions");
    memset(&info, 0, sizeof(info));
    info.nr_func_info = n; info.func_info = (uintptr_t)functions;
    info.func_info_rec_size = sizeof(*functions);
    require(!bpf_obj_get_info_by_fd(bpf_program__fd(program), &info, &size), "FUNC info");
    struct btf *btf = btf__load_from_kernel_by_id(info.btf_id);
    require(btf && !libbpf_get_error(btf), "loaded BTF");
    unsigned seen = 0;
    for (unsigned i = 0; i < n; i++) {
        const struct btf_type *type = btf__type_by_id(btf, functions[i].type_id);
        require(type && btf_is_func(type), "FUNC BTF");
        const char *name = btf__name_by_offset(btf, type->name_off);
        unsigned bit = !strcmp(name, "root") ? 1 : !strcmp(name, "a") ? 2 : !strcmp(name, "b") ? 4 : 0;
        require(bit && !(seen & bit), "one copy per source function");
        seen |= bit;
        require(btf_vlen(type) == (bit != 1 && expected_static ? BTF_FUNC_STATIC : BTF_FUNC_GLOBAL), "member policy");
        printf("LK_INDIRECT_FUNC symbol=%s linkage=%u\n", name, btf_vlen(type));
    }
    require(seen == 7, "all source members");
    btf__free(btf); free(functions); return n;
}
int main(int argc, char **argv)
{
    setbuf(stdout, NULL);
    require(argc == 4, "three fixture objects");
    require(sysconf(_SC_NPROCESSORS_ONLN) == 4, "four CPUs");
    printf("LK_INDIRECT_CPUS 4 libbpf=%s program_type=raw_tracepoint flags=0 diagnostic_type_override=1\n", libbpf_version_string());
    struct bpf_object *objects[3] = {};
    unsigned total = 0;
    for (int object = 0; object < 3; object++) {
        struct bpf_object *obj = bpf_object__open_file(argv[object + 1], NULL);
        require(obj && !libbpf_get_error(obj), "object open"); objects[object] = obj;
        struct bpf_program *program = bpf_object__next_program(obj, NULL);
        require(program && !bpf_object__next_program(obj, program), "one entry");
        // The compiler fixture entry ignores its context. Raw tracepoint test
        // execution is supported by the stock kernel; this is no native entry
        // publication test or claim about the syscall attach context.
        require(!bpf_program__set_type(program, BPF_PROG_TYPE_RAW_TRACEPOINT), "diagnostic program type");
        char *log = calloc(1, 4 * 1024 * 1024);
        require(log && !bpf_program__set_log_level(program, 5) &&
                !bpf_program__set_log_buf(program, log, 4 * 1024 * 1024), "verifier log");
        int rc = bpf_object__load(obj);
        printf("LK_INDIRECT_VERIFIER_BEGIN object=%s rc=%d\n%s\nLK_INDIRECT_VERIFIER_END\n", argv[object + 1], rc, log);
        require(!rc, "stock admission");
        bpf_program__set_log_buf(program, NULL, 0); free(log);
        unsigned copies = inspect(program, object != 0);
        struct bpf_map *map, *data = NULL;
        const struct btf *btf = bpf_object__btf(obj);
        bpf_object__for_each_map(map, obj) {
            require(!strstr(bpf_map__name(map), "i_native_calls"), "no native target transitions");
            const struct btf_type *type = btf__type_by_id(btf, bpf_map__btf_value_type_id(map));
            if (type && btf_is_datasec(type) && !strcmp(btf__name_by_offset(btf, type->name_off), ".data")) data = map;
        }
        require(data != NULL, "fixture data map");
        const struct btf_type *type = btf__type_by_id(btf, bpf_map__btf_value_type_id(data));
        unsigned pointer_offset = field(btf, type, "current"), value_offset = field(btf, type, "value");
        unsigned bytes = bpf_map__value_size(data), key = 0;
        require(pointer_offset + 8 <= bytes && value_offset + 8 <= bytes, "fixture data bounds");
        char *buffer = calloc(1, bytes); require(buffer != NULL, "fixture data allocation");
        const int64_t values[] = {-123, -1, 0, 1, 42, 123};
        const uint64_t addresses[] = {0x1000, 0x2000, 0x9999};
        unsigned cases = 0;
        for (unsigned cpu = 0; cpu < 4; cpu++)
            for (unsigned i = 0; i < sizeof(values) / sizeof(values[0]); i++)
                for (unsigned target = 0; target < 3; target++) {
                    memcpy(buffer + pointer_offset, &addresses[target], 8);
                    memcpy(buffer + value_offset, &values[i], 8);
                    require(!bpf_map_update_elem(bpf_map__fd(data), &key, buffer, BPF_ANY), "fixture selection");
                    LIBBPF_OPTS(bpf_test_run_opts, opts, .flags = BPF_F_TEST_RUN_ON_CPU, .cpu = cpu);
                    require(!bpf_prog_test_run_opts(bpf_program__fd(program), &opts), "stock invocation");
                    int expected = target == 0 ? values[i] + 7 : target == 1 ? values[i] * 3 : -14;
                    require((int32_t)opts.retval == expected, "source result or dispatch miss");
                    cases++;
                }
        total += cases; free(buffer);
        printf("LK_INDIRECT_RESULT object=%s programs_loaded=1 admitted_functions=3 global=%u static=%u member_copies=%u duplication=1.0 comparisons=%u native_target_transitions=0 per_call_cost=unmeasured linked_busybox_composed=0\n",
               argv[object + 1], object ? 1 : 3, object ? 2 : 0, copies, cases);
    }
    printf("LK_INDIRECT_TOTAL programs_loaded=3 active=3 admitted_functions=3 comparisons=%u fixture_composed=3 linked_busybox_composed=0 per_call_cost=unmeasured\n", total);
    for (int object = 0; object < 3; object++) bpf_object__close(objects[object]);
    puts("LK_INDIRECT_DONE"); return 0;
}
