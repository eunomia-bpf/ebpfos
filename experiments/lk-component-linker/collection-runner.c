// SPDX-License-Identifier: GPL-2.0-only
// Load separately verified component objects, execute R's command once per phase.
#define LK_BUNDLE_MAIN lk_single_bundle_main
#include "bundle-runner.c"

struct package {
    char path[128];
    char symbols[64][64], entries[64][128];
    int statics[64];
    unsigned count;
    uint64_t object_id, epoch, imports_before;
    uint64_t before[64], fallback_before[64];
    struct ebpfos_ioc_function_route routes[64];
    struct bundle initial, replaced, rollback, *active;
    int upgraded;
};
static struct package packages[64];
static unsigned package_count;
static void activate(struct package *package)
{
    member_count = package->count; current_object = package->object_id;
    memcpy(symbols, package->symbols, sizeof(symbols));
    memcpy(entry_names, package->entries, sizeof(entry_names));
    memcpy(member_static, package->statics, sizeof(member_static));
}
static int read_packages(void)
{
    FILE *list = fopen("/packages.tsv", "r");
    char line[300], entries_path[128], policy[32];
    if (!list || !fgets(line, sizeof(line), list)) return -1;
    while (fgets(line, sizeof(line), list)) {
        if (package_count == 64) return -1;
        struct package *package = &packages[package_count];
        if (sscanf(line, "%127s %127s", package->path, entries_path) != 2) return -1;
        FILE *entries = fopen(entries_path, "r");
        if (!entries || !fgets(line, sizeof(line), entries)) return -1;
        while (fgets(line, sizeof(line), entries)) {
            unsigned i = package->count;
            if (i == 64 || sscanf(line, "%63s %127s %31s", package->symbols[i],
                package->entries[i], policy) != 3) return -1;
            if (strcmp(policy, "global") && strcmp(policy, "static")) return -1;
            for (unsigned p = 0; p <= package_count; p++)
                for (unsigned j = 0; j < packages[p].count; j++)
                    if (!strcmp(package->symbols[i], packages[p].symbols[j])) return -1;
            package->statics[i] = !strcmp(policy, "static");
            package->count++;
        }
        fclose(entries);
        if (!package->count) return -1;
        package->object_id = LK_OBJECT + package_count;
        package->epoch = 1; package->active = &package->initial;
        package_count++;
    }
    fclose(list);
    return package_count ? 0 : -1;
}
static int collection_phase(int ctl, const char *name, const char *native, int native_size)
{
    unsigned exercised = 0, source_exercised = 0, linked_exercised = 0;
    unsigned programs = provider_count, admitted = provider_count;
    uint64_t calls = 0, fallbacks = 0, imports = 0, traced;
    for (unsigned p = 0; p < package_count; p++) {
        struct package *package = &packages[p];
        struct provider counter = {.object = package->active->object};
        if (native_import_count(&counter, &package->imports_before)) return -1;
        for (unsigned i = 0; i < package->count; i++) {
            if (ioctl(ctl, EBPFOS_IOC_FUNCTION_ROUTE, &package->routes[i])) return -1;
            package->before[i] = package->routes[i].component_calls;
            package->fallback_before[i] = package->routes[i].native_fallbacks;
        }
        for (unsigned i = 0; i < package->active->trace_count; i++)
            if (trace_count(&package->active->traces[i], &package->active->traces[i].before)) return -1;
    }
    for (unsigned i = 0; i < provider_count; i++) {
        if (ioctl(ctl, EBPFOS_IOC_FUNCTION_ROUTE, &providers[i].route)) return -1;
        providers[i].before = providers[i].route.component_calls;
        providers[i].before_fallbacks = providers[i].route.native_fallbacks;
        if (native_import_count(&providers[i], &providers[i].before_native_imports)) return -1;
    }
    char composed[256];
    int size = traced_command(composed, sizeof(composed), &traced);
    for (unsigned p = 0; p < package_count; p++) {
        struct package *package = &packages[p];
        struct bundle *bundle = package->active;
        unsigned hit[64] = {};
        activate(package);
        programs += bundle->count; admitted += package->count;
        struct provider counter = {.object = bundle->object};
        uint64_t after;
        if (native_import_count(&counter, &after)) return -1;
        imports += after - package->imports_before;
        for (unsigned i = 0; i < package->count; i++) {
            struct ebpfos_ioc_function_route *route = &package->routes[i];
            if (ioctl(ctl, EBPFOS_IOC_FUNCTION_ROUTE, route)) return -1;
            uint64_t delta = route->component_calls - package->before[i];
            uint64_t fallback = route->native_fallbacks - package->fallback_before[i];
            struct bpf_prog_info info = {};
            unsigned info_size = sizeof(info);
            if (bpf_obj_get_info_by_fd(bpf_program__fd(bundle->programs[i]), &info, &info_size)) return -1;
            if (delta && (route->last_epoch != package->epoch || route->last_provider_id != info.id)) return -1;
            printf("LK_COMPOSED phase=%s symbol=%s calls=%llu fallbacks=%llu epoch=%llu provider=%u\n",
                   name, symbols[i], (unsigned long long)delta, (unsigned long long)fallback,
                   (unsigned long long)route->last_epoch, route->last_provider_id);
            hit[i] = !!delta; exercised += !!delta; calls += delta; fallbacks += fallback;
        }
        for (unsigned i = 0; i < bundle->trace_count; i++) {
            struct member_trace *trace = &bundle->traces[i];
            if (trace_count(trace, &after)) return -1;
            uint64_t delta = after - trace->before;
            hit[trace->member] |= !!delta;
            printf("LK_SUBPROGRAM phase=%s entry=%s member=%s calls=%llu\n", name,
                   entry_names[trace->entry], symbols[trace->member], (unsigned long long)delta);
        }
        for (unsigned i = 0; i < package->count; i++) linked_exercised += hit[i];
    }
    source_exercised = linked_exercised;
    for (unsigned i = 0; i < provider_count; i++) {
        struct provider *item = &providers[i];
        uint64_t after;
        if (ioctl(ctl, EBPFOS_IOC_FUNCTION_ROUTE, &item->route) || native_import_count(item, &after)) return -1;
        uint64_t delta = item->route.component_calls - item->before;
        uint64_t fallback = item->route.native_fallbacks - item->before_fallbacks;
        struct bpf_prog_info info = {};
        unsigned info_size = sizeof(info);
        struct bpf_program *program = bpf_object__next_program(item->object, NULL);
        if (!program || bpf_obj_get_info_by_fd(bpf_program__fd(program), &info, &info_size)) return -1;
        printf("LK_LEGACY phase=%s symbol=%s calls=%llu fallbacks=%llu epoch=%llu provider=%u\n",
               name, item->name, (unsigned long long)delta, (unsigned long long)fallback,
               (unsigned long long)item->route.last_epoch, item->route.last_provider_id);
        if (delta && (item->route.last_epoch != 1 || item->route.last_provider_id != info.id)) {
            printf("LK_IDENTITY_REJECT symbol=%s expected_epoch=1 expected_provider=%u\n", item->name, info.id);
            return -1;
        }
        exercised += !!delta; source_exercised += !!delta; calls += delta; fallbacks += fallback;
        imports += after - item->before_native_imports;
    }
    int equal = native_size >= 0 && native_size == size && !memcmp(native, composed, size);
    printf("LK_OUTPUT phase=%s native=%d composed=%d equal=%d\n%s", name, native_size, size, equal, composed);
    printf("LK_PHASE phase=%s programs=%u admitted_members=%u substituted=%u exercised=%u calls=%llu fallbacks=%llu native_imports=%llu\n",
           name, programs, admitted, admitted, exercised, (unsigned long long)calls,
           (unsigned long long)fallbacks, (unsigned long long)imports);
    printf("LK_SOURCE_EXECUTION phase=%s linked_exercised=%u source_exercised=%u\n",
           name, linked_exercised, source_exercised);
    return equal && linked_exercised && !fallbacks ? 0 : -1;
}
int main(int argc, char **argv)
{
    if (argc < 3 || argc > 4 || read_packages()) return 1;
    printf("LK_CPUS %ld\n", sysconf(_SC_NPROCESSORS_ONLN));
    trace_members = getenv("LK_TRACE_MEMBERS") && !strcmp(getenv("LK_TRACE_MEMBERS"), "1");
    int ctl = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
    if (ctl < 0) return 1;
    int admit_only = argc == 4 && !strcmp(argv[3], "--admit-only");
    unsigned loaded = 0, members = 0;
    for (unsigned p = 0; p < package_count; p++) {
        struct package *package = &packages[p];
        activate(package);
        if (bundle_load(ctl, package->path, package->active, !admit_only)) return 1;
        loaded += package->active->count; members += package->count;
    }
    if (admit_only) {
        printf("LK_ADMITTED programs=%u members=%u\n", loaded, members); return 0;
    }
    char native[256];
    uint64_t traced;
    int native_size = traced_command(native, sizeof(native), &traced);
    if (native_size < 0) return 1;
    for (unsigned p = 0; p < package_count; p++) {
        struct package *package = &packages[p];
        activate(package);
        if (publish(ctl, package->active, 0, 1)) return 1;
        for (unsigned i = 0; i < package->count; i++) {
            strcpy(package->routes[i].symbol, symbols[i]);
            package->routes[i].object_id = package->object_id;
            package->routes[i].role_type = ROLE + i; package->routes[i].enable = 1;
            if (ioctl(ctl, EBPFOS_IOC_FUNCTION_ROUTE, &package->routes[i])) return 1;
        }
    }
    if (!access("/opt/providers.txt", R_OK)) {
        if (load_provider_names()) return 1;
        for (unsigned i = 0; i < provider_count; i++) if (publish_provider(ctl, &providers[i], i)) return 1;
    }
    loaded += provider_count;
    if (collection_phase(ctl, "initial", native, native_size)) return 1;
    if (argc == 4 && !strcmp(argv[3], "--epochs")) {
        struct package *package = &packages[0];
        struct bundle stale;
        activate(package);
        if (bundle_load(ctl, package->path, &package->replaced, 1) || publish(ctl, &package->replaced, 1, 2)) return 1;
        loaded += package->replaced.count; package->active = &package->replaced; package->epoch = 2;
        if (collection_phase(ctl, "replaced", native, native_size)) return 1;
        activate(package);
        if (bundle_load(ctl, package->path, &stale, 1)) return 1;
        loaded += stale.count;
        if (publish(ctl, &stale, 0, 3) != -1 || errno != ESTALE) return 1;
        bundle_close(&stale);
        if (collection_phase(ctl, "stale-rejected", native, native_size)) return 1;
        activate(package);
        if (bundle_load(ctl, package->path, &package->rollback, 1) || publish(ctl, &package->rollback, 2, 3)) return 1;
        loaded += package->rollback.count; package->active = &package->rollback; package->epoch = 3;
        if (collection_phase(ctl, "rollback", native, native_size)) return 1;
        package->upgraded = 1;
        puts("LK_EPOCH_PASS importer_routes_reloaded=0");
    }
    for (unsigned p = 0; p < package_count; p++) {
        struct package *package = &packages[p];
        for (unsigned i = 0; i < package->count; i++) {
            package->routes[i].enable = 0;
            if (ioctl(ctl, EBPFOS_IOC_FUNCTION_ROUTE, &package->routes[i])) return 1;
        }
        bundle_close(&package->initial);
        if (package->upgraded) {
            bundle_close(&package->rollback); bundle_close(&package->replaced);
        }
    }
    for (unsigned i = 0; i < provider_count; i++) {
        providers[i].route.enable = 0;
        if (ioctl(ctl, EBPFOS_IOC_FUNCTION_ROUTE, &providers[i].route)) return 1;
        close(providers[i].admission_fd); bpf_object__close(providers[i].object);
    }
    printf("LK_DONE programs_loaded=%u linked_admitted_members=%u substituted=%u\n",
           loaded, members, members + (unsigned)provider_count);
    printf("LK_OBSERVERS programs_loaded=%u\n", observer_loads);
    close(ctl); return 0;
}
