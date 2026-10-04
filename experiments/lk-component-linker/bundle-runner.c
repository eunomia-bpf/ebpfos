// SPDX-License-Identifier: GPL-2.0-only
// Reuse R's exact BusyBox command, tracing and output oracle.
#define main lk_per_function_oracle_main
#include "../m2-busybox-set/composed-runner.c"
#undef main
#include <bpf/btf.h>
#include <time.h>

#define LK_OBJECT UINT64_C(0x4c4b434f4d504f4e)
struct bundle {
    struct bpf_object *object;
    struct bpf_program *programs[64];
    int grants[64];
    unsigned count;
};
static char symbols[64][64], entry_names[64][128];
static int member_static[64];
static unsigned member_count;
static uint64_t monotonic_ns(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)t.tv_sec * 1000000000 + t.tv_nsec;
}
static void bundle_close(struct bundle *bundle)
{
    for (unsigned i = 0; i < bundle->count; i++)
        if (bundle->grants[i] >= 0) close(bundle->grants[i]);
    bpf_object__close(bundle->object);
}
static int bundle_load(int ctl, const char *path, struct bundle *bundle, int seal)
{
    memset(bundle, 0, sizeof(*bundle));
    for (unsigned i = 0; i < 64; i++) bundle->grants[i] = -1;
    bundle->object = bpf_object__open_file(path, NULL);
    if (!bundle->object || libbpf_get_error(bundle->object)) return -1;
    struct bpf_program *program;
    struct bpf_map *map;
    char *logs[64] = {};
    bpf_object__for_each_map(map, bundle->object) {
        if (bpf_map__type(map) == (enum bpf_map_type)33 && !bpf_map__map_extra(map))
            if (bpf_map__set_map_extra(map, 1ULL << 44)) return -1;
        if (bpf_map__map_flags(map) & BPF_F_MMAPABLE)
            if (bpf_map__set_map_flags(map, bpf_map__map_flags(map) & ~BPF_F_MMAPABLE)) return -1;
    }
    bpf_object__for_each_program(program, bundle->object) {
        unsigned i = bundle->count++;
        if (i >= 64) return -1;
        bundle->programs[i] = program;
        logs[i] = calloc(1, sizeof(verifier_log));
        if (!logs[i] || bpf_program__set_flags(program, COMPONENT_FLAG)) return -1;
        bpf_program__set_log_level(program, 6);
        bpf_program__set_log_buf(program, logs[i], sizeof(verifier_log));
    }
    uint64_t start = monotonic_ns();
    int rc = bpf_object__load(bundle->object);
    printf("LK_BUNDLE_LOAD programs=%u rc=%d wall_ns=%llu\n", bundle->count, rc,
           (unsigned long long)(monotonic_ns() - start));
    for (unsigned i = 0; i < bundle->count; i++) {
        printf("LK_VERIFIER_BEGIN entry=%s\n%s\nLK_VERIFIER_END\n",
               bpf_program__name(bundle->programs[i]), logs[i]);
        bpf_program__set_log_buf(bundle->programs[i], NULL, 0);
        free(logs[i]);
    }
    if (rc) { errno = -rc; return -1; }
    unsigned copies[64] = {};
    for (unsigned i = 0; i < member_count; i++) {
        program = bpf_object__find_program_by_name(bundle->object, entry_names[i]);
        if (!program) return -1;
        struct bpf_prog_info header = {};
        unsigned size = sizeof(header);
        int fd = bpf_program__fd(program);
        if (bpf_obj_get_info_by_fd(fd, &header, &size) || !header.btf_id) return -1;
        printf("LK_PROGRAM symbol=%s entry=%s id=%u functions=%u jited_bytes=%u\n",
               symbols[i], entry_names[i], header.id, header.nr_func_info, header.jited_prog_len);
        struct bpf_func_info *functions = calloc(header.nr_func_info, sizeof(*functions));
        struct bpf_prog_info info = {.nr_func_info = header.nr_func_info,
            .func_info_rec_size = sizeof(*functions), .func_info = (uintptr_t)functions};
        if (!functions || bpf_obj_get_info_by_fd(fd, &info, &size)) return -1;
        struct btf *btf = btf__load_from_kernel_by_id(header.btf_id);
        if (!btf || libbpf_get_error(btf)) return -1;
        for (unsigned j = 0; j < info.nr_func_info; j++) {
            const struct btf_type *type = btf__type_by_id(btf, functions[j].type_id);
            printf("LK_FUNCTION entry=%s member=%s policy=%s\n", entry_names[i],
                   btf__name_by_offset(btf, type->name_off),
                   btf_vlen(type) == BTF_FUNC_GLOBAL ? "global" : "static");
            for (unsigned k = 0; k < member_count; k++) {
                if (strcmp(symbols[k], btf__name_by_offset(btf, type->name_off))) continue;
                // Hidden ELF linkage previously caused libbpf to demote globals.
                if ((btf_vlen(type) != BTF_FUNC_GLOBAL) != member_static[k]) return -1;
                copies[k]++;
            }
        }
        btf__free(btf); free(functions);
        bundle->programs[i] = program;
        if (!seal) continue;
        unsigned *map_ids = calloc(header.nr_map_ids, sizeof(*map_ids));
        int *map_fds = calloc(header.nr_map_ids, sizeof(*map_fds));
        info = (struct bpf_prog_info){.nr_map_ids = header.nr_map_ids, .map_ids = (uintptr_t)map_ids};
        if (bpf_obj_get_info_by_fd(fd, &info, &size)) return -1;
        for (unsigned j = 0; j < info.nr_map_ids; j++)
            if ((map_fds[j] = bpf_map_get_fd_by_id(map_ids[j])) < 0) return -1;
        struct ebpfos_ioc_admission_seal request = {.prog_fd = fd, .map_fd = -1,
            .admission_fd = -1, .map_count = info.nr_map_ids, .map_fds = (uintptr_t)map_fds};
        memcpy(request.descriptor.magic, EBPFOS_COMPONENT_DESC_V1_MAGIC, 8);
        request.descriptor.format_version = EBPFOS_ADMISSION_FORMAT_VERSION;
        request.descriptor.header_size = sizeof(request.descriptor);
        request.descriptor.total_size = sizeof(request.descriptor);
        request.descriptor.domain = EBPFOS_COMPONENT_DOMAIN_COMPONENT;
        request.descriptor.use = 12;
        request.descriptor.abi_id = IRQ_ABI_ID;
        request.descriptor.abi_version = 1;
        request.descriptor.context_size = 96;
        request.descriptor.prog_type = BPF_PROG_TYPE_RAW_TRACEPOINT;
        rc = ioctl(ctl, EBPFOS_IOC_ADMISSION_SEAL, &request);
        for (unsigned j = 0; j < info.nr_map_ids; j++) close(map_fds[j]);
        free(map_fds); free(map_ids);
        printf("LK_SEAL symbol=%s rc=%d errno=%d\n", symbols[i], rc, rc ? errno : 0);
        if (rc) return -1;
        bundle->grants[i] = request.admission_fd;
    }
    unsigned globals = 0, statics = 0, total_copies = 0;
    for (unsigned i = 0; i < member_count; i++) {
        if (!copies[i]) return -1;
        globals += !member_static[i]; statics += member_static[i]; total_copies += copies[i];
        printf("LK_MEMBER symbol=%s policy=%s loaded_copies=%u\n", symbols[i],
               member_static[i] ? "static" : "global", copies[i]);
    }
    printf("LK_MEMBERS global=%u static=%u copies=%u duplication=%.3f\n", globals, statics,
           total_copies, (double)total_copies / member_count);
    return 0;
}
static int publish(int ctl, struct bundle *bundle, uint64_t expected, uint64_t epoch)
{
    struct ebpfos_ioc_root_publish request = {.version = 1, .object_id = LK_OBJECT,
        .expected_epoch = expected, .target_epoch = epoch, .role_count = member_count};
    for (unsigned i = 0; i < member_count; i++) {
        request.roles[i].role_type = ROLE + i;
        request.roles[i].admission_fd = bundle->grants[i];
    }
    int rc = ioctl(ctl, EBPFOS_IOC_ROOT_PUBLISH, &request);
    printf("LK_PUBLISH expected=%llu epoch=%llu roles=%u rc=%d errno=%d\n",
           (unsigned long long)expected, (unsigned long long)epoch, member_count, rc, rc ? errno : 0);
    return rc;
}
static int phase(int ctl, struct ebpfos_ioc_function_route *routes, struct bundle *bundle,
                 uint64_t epoch, const char *name, const char *native, int native_size)
{
    uint64_t before[64], fallback_before[64], calls = 0, fallbacks = 0, traced_calls;
    uint64_t import_before, import_after;
    struct provider counter = {.object = bundle->object};
    unsigned exercised = 0;
    for (unsigned i = 0; i < member_count; i++) {
        if (ioctl(ctl, EBPFOS_IOC_FUNCTION_ROUTE, &routes[i])) return -1;
        before[i] = routes[i].component_calls;
        fallback_before[i] = routes[i].native_fallbacks;
    }
    if (native_import_count(&counter, &import_before)) return -1;
    for (unsigned i = 0; i < provider_count; i++) {
        if (ioctl(ctl, EBPFOS_IOC_FUNCTION_ROUTE, &providers[i].route)) return -1;
        providers[i].before = providers[i].route.component_calls;
        providers[i].before_fallbacks = providers[i].route.native_fallbacks;
        if (native_import_count(&providers[i], &providers[i].before_native_imports)) return -1;
    }
    char composed[256];
    int composed_size = traced_command(composed, sizeof(composed), &traced_calls);
    if (native_import_count(&counter, &import_after)) return -1;
    for (unsigned i = 0; i < member_count; i++) {
        if (ioctl(ctl, EBPFOS_IOC_FUNCTION_ROUTE, &routes[i])) return -1;
        uint64_t delta = routes[i].component_calls - before[i];
        uint64_t fallback = routes[i].native_fallbacks - fallback_before[i];
        struct bpf_prog_info info = {};
        unsigned size = sizeof(info);
        if (bpf_obj_get_info_by_fd(bpf_program__fd(bundle->programs[i]), &info, &size)) return -1;
        printf("LK_COMPOSED phase=%s symbol=%s calls=%llu fallbacks=%llu epoch=%llu provider=%u\n",
               name, symbols[i], (unsigned long long)delta, (unsigned long long)fallback,
               (unsigned long long)routes[i].last_epoch, routes[i].last_provider_id);
        if (delta && (routes[i].last_epoch != epoch || routes[i].last_provider_id != info.id)) return -1;
        exercised += !!delta; calls += delta; fallbacks += fallback;
    }
    uint64_t imports = import_after - import_before;
    for (unsigned i = 0; i < provider_count; i++) {
        struct provider *item = &providers[i];
        uint64_t after;
        if (ioctl(ctl, EBPFOS_IOC_FUNCTION_ROUTE, &item->route) || native_import_count(item, &after)) return -1;
        uint64_t delta = item->route.component_calls - item->before;
        uint64_t fallback = item->route.native_fallbacks - item->before_fallbacks;
        struct bpf_prog_info info = {};
        unsigned size = sizeof(info);
        struct bpf_program *program = bpf_object__next_program(item->object, NULL);
        if (!program || bpf_obj_get_info_by_fd(bpf_program__fd(program), &info, &size)) return -1;
        if (delta && (item->route.last_epoch != 1 || item->route.last_provider_id != info.id)) return -1;
        printf("LK_LEGACY phase=%s symbol=%s calls=%llu fallbacks=%llu epoch=%llu provider=%u\n",
               name, item->name, (unsigned long long)delta, (unsigned long long)fallback,
               (unsigned long long)item->route.last_epoch, item->route.last_provider_id);
        exercised += !!delta; calls += delta; fallbacks += fallback;
        imports += after - item->before_native_imports;
    }
    int equal = native_size >= 0 && native_size == composed_size && !memcmp(native, composed, native_size);
    printf("LK_OUTPUT phase=%s native=%d composed=%d equal=%d\n%s", name,
           native_size, composed_size, equal, composed);
    printf("LK_PHASE phase=%s programs=%u admitted_members=%u substituted=%u exercised=%u calls=%llu fallbacks=%llu native_imports=%llu\n",
           name, bundle->count + (unsigned)provider_count, member_count + (unsigned)provider_count,
           member_count + (unsigned)provider_count, exercised,
           (unsigned long long)calls, (unsigned long long)fallbacks,
           (unsigned long long)imports);
    return equal && exercised && !fallbacks ? 0 : -1;
}
int main(int argc, char **argv)
{
    if (argc < 3 || argc > 4) return 1;
    printf("LK_CPUS %ld\n", sysconf(_SC_NPROCESSORS_ONLN));
    FILE *manifest = fopen(argv[2], "r");
    char line[300], policy[32];
    if (!manifest || !fgets(line, sizeof(line), manifest)) return 1;
    while (fgets(line, sizeof(line), manifest)) {
        if (member_count == 64 || sscanf(line, "%63s %127s %31s", symbols[member_count],
            entry_names[member_count], policy) != 3) return 1;
        if (strcmp(policy, "global") && strcmp(policy, "static")) return 1;
        member_static[member_count] = !strcmp(policy, "static");
        member_count++;
    }
    fclose(manifest);
    int ctl = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
    if (ctl < 0 || !member_count) return 1;
    struct bundle initial;
    int admit_only = argc == 4 && !strcmp(argv[3], "--admit-only");
    if (bundle_load(ctl, argv[1], &initial, !admit_only)) {
        puts("LK_BUNDLE_REJECT"); return 1;
    }
    if (admit_only) {
        printf("LK_ADMITTED programs=%u members=%u\n", initial.count, member_count);
        bundle_close(&initial); return 0;
    }
    char native[256];
    uint64_t native_calls;
    int native_size = traced_command(native, sizeof(native), &native_calls);
    if (native_size < 0 || publish(ctl, &initial, 0, 1)) return 1;
    if (!access("/opt/providers.txt", R_OK)) {
        if (load_provider_names()) return 1;
        for (unsigned i = 0; i < provider_count; i++)
            if (publish_provider(ctl, &providers[i], i)) return 1;
    }
    struct ebpfos_ioc_function_route routes[64] = {};
    for (unsigned i = 0; i < member_count; i++) {
        strcpy(routes[i].symbol, symbols[i]);
        routes[i].object_id = LK_OBJECT; routes[i].role_type = ROLE + i; routes[i].enable = 1;
        if (ioctl(ctl, EBPFOS_IOC_FUNCTION_ROUTE, &routes[i])) return 1;
    }
    unsigned loaded = initial.count + provider_count;
    if (phase(ctl, routes, &initial, 1, "initial", native, native_size)) return 1;
    if (argc == 4 && !strcmp(argv[3], "--epochs")) {
        struct bundle replaced, stale, rollback;
        if (bundle_load(ctl, argv[1], &replaced, 1) || publish(ctl, &replaced, 1, 2)) return 1;
        loaded += replaced.count;
        if (phase(ctl, routes, &replaced, 2, "replaced", native, native_size)) return 1;
        if (bundle_load(ctl, argv[1], &stale, 1)) return 1;
        loaded += stale.count;
        if (publish(ctl, &stale, 0, 3) != -1 || errno != ESTALE) return 1;
        bundle_close(&stale);
        if (phase(ctl, routes, &replaced, 2, "stale-rejected", native, native_size)) return 1;
        // Returning to the original bytes is a new epoch with fresh grants.
        if (bundle_load(ctl, argv[1], &rollback, 1) || publish(ctl, &rollback, 2, 3)) return 1;
        loaded += rollback.count;
        if (phase(ctl, routes, &rollback, 3, "rollback", native, native_size)) return 1;
        bundle_close(&rollback); bundle_close(&replaced);
        puts("LK_EPOCH_PASS importer_routes_reloaded=0");
    }
    for (unsigned i = 0; i < member_count; i++) {
        routes[i].enable = 0;
        if (ioctl(ctl, EBPFOS_IOC_FUNCTION_ROUTE, &routes[i])) return 1;
    }
    for (unsigned i = 0; i < provider_count; i++) {
        providers[i].route.enable = 0;
        if (ioctl(ctl, EBPFOS_IOC_FUNCTION_ROUTE, &providers[i].route)) return 1;
        close(providers[i].admission_fd); bpf_object__close(providers[i].object);
    }
    printf("LK_DONE programs_loaded=%u linked_admitted_members=%u substituted=%u\n",
           loaded, member_count, member_count + (unsigned)provider_count);
    bundle_close(&initial); close(ctl);
    return 0;
}
