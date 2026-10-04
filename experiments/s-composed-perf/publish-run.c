// SPDX-License-Identifier: GPL-2.0-only
// Hold a generated scalar provider published while an arbitrary command runs.
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <linux/bpf.h>
#include <linux/ebpfos.h>
#include <linux/ebpfos_root.h>
#include <fcntl.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <sys/ioctl.h>
#include <sys/wait.h>
#include <unistd.h>
#include <dirent.h>
#define HANDLE UINT64_C(0x535045524648414e)
#define ROLE UINT64_C(0x5350455246524f4c)
static char log_buffer[4 * 1024 * 1024];
static void stats(const char *phase, struct ebpfos_ioc_function_route *route)
{
    printf("S_ROUTE_STATS phase=%s symbol=%s compiled=%llu fallback=%llu epoch=%llu provider=%u\n",
           phase, route->symbol, (unsigned long long)route->component_calls,
           (unsigned long long)route->native_fallbacks,
           (unsigned long long)route->last_epoch, route->last_provider_id);
}
struct provider {
    struct bpf_object *object;
    struct ebpfos_ioc_function_route route;
    int admission_fd;
};
static int enable_provider(int ctl, const char *path, const char *symbol,
                           unsigned index, uint64_t epoch, struct provider *item)
{
    uint64_t object_id = HANDLE + index + (getenv("S_FORCE_NATIVE_FALLBACK") ? 0x10000 : 0);
    struct ebpfos_ioc_function_route route = {.enable = 1};
    if (strlen(symbol) >= sizeof(route.symbol)) return 1;
    strcpy(route.symbol, symbol);
    struct bpf_object *object = bpf_object__open_file(path, NULL);
    if (libbpf_get_error(object)) return 1;
    struct bpf_map *map;
    bpf_object__for_each_map(map, object) {
        /* Admission requires private maps; disable libbpf's data mmap. */
        if (bpf_map__type(map) != (enum bpf_map_type)33 &&
            (bpf_map__map_flags(map) & BPF_F_MMAPABLE))
            if (bpf_map__set_map_flags(map, bpf_map__map_flags(map) & ~BPF_F_MMAPABLE)) return 1;
        if (bpf_map__type(map) == (enum bpf_map_type)33 && !bpf_map__map_extra(map) &&
            bpf_map__set_map_extra(map, 1ULL << 44)) return 1;
    }
    struct bpf_program *program = bpf_object__next_program(object, NULL);
    if (!program || bpf_object__next_program(object, program)) return 1;
    bpf_program__set_log_level(program, 1);
    bpf_program__set_log_buf(program, log_buffer, sizeof(log_buffer));
    if (bpf_program__set_flags(program, 1U << 10)) return 1;
    int error = bpf_object__load(object);
    printf("S_ROUTE_VERIFIER_BEGIN\n%s\nS_ROUTE_VERIFIER_END\n", log_buffer);
    if (error) return 1;
    struct ebpfos_ioc_admission_seal seal = {.map_fd = -1, .admission_fd = -1};
    seal.prog_fd = bpf_program__fd(program);
    struct bpf_prog_info info = {};
    uint32_t length = sizeof(info);
    if (bpf_obj_get_info_by_fd(seal.prog_fd, &info, &length)) { perror("program info"); return 1; }
    uint32_t *ids = calloc(info.nr_map_ids, sizeof(*ids));
    int *fds = calloc(info.nr_map_ids, sizeof(*fds));
    if (info.nr_map_ids && (!ids || !fds)) return 1;
    seal.map_count = info.nr_map_ids;
    info = (struct bpf_prog_info){.nr_map_ids = seal.map_count, .map_ids = (uintptr_t)ids};
    if (bpf_obj_get_info_by_fd(seal.prog_fd, &info, &length)) { perror("program maps"); return 1; }
    for (unsigned i = 0; i < info.nr_map_ids; i++) {
        fds[i] = -1;
        bpf_object__for_each_map(map, object) {
            if (bpf_map__fd(map) < 0) continue;
            struct bpf_map_info map_info = {};
            uint32_t map_length = sizeof(map_info);
            if (bpf_obj_get_info_by_fd(bpf_map__fd(map), &map_info, &map_length)) { perror("map info"); return 1; }
            if (map_info.id == ids[i]) fds[i] = bpf_map__fd(map);
        }
        if (fds[i] < 0) return 1;
    }
    seal.map_fds = info.nr_map_ids ? (uintptr_t)fds : 0;
    printf("S_ROUTE_USED_MAPS %u\n", seal.map_count);
    memcpy(seal.descriptor.magic, EBPFOS_COMPONENT_DESC_V1_MAGIC, 8);
    seal.descriptor.format_version = EBPFOS_ADMISSION_FORMAT_VERSION;
    seal.descriptor.header_size = sizeof(seal.descriptor);
    seal.descriptor.total_size = sizeof(seal.descriptor);
    seal.descriptor.domain = EBPFOS_COMPONENT_DOMAIN_COMPONENT;
    seal.descriptor.use = 12;
    seal.descriptor.abi_id = UINT64_C(0x454243414c4c0002);
    seal.descriptor.abi_version = 1;
    seal.descriptor.context_size = 96;
    seal.descriptor.prog_type = BPF_PROG_TYPE_RAW_TRACEPOINT;
    if (ioctl(ctl, EBPFOS_IOC_ADMISSION_SEAL, &seal)) { perror("seal"); return 1; }
    struct ebpfos_ioc_root_publish publish = {
        .version = 1, .object_id = object_id, .expected_epoch = epoch - 1, .target_epoch = epoch,
        .role_count = 1, .roles = {{.role_type = ROLE, .admission_fd = seal.admission_fd}},
    };
    if (epoch == 4 && getenv("S_REPLACE_SYNC")) {
        /* A fully admitted candidate with a stale expected epoch must leave
         * the current provider intact, even while callers are active. */
        publish.expected_epoch = 0;
        if (ioctl(ctl, EBPFOS_IOC_ROOT_PUBLISH, &publish) != -1 || errno != ESTALE) {
            fprintf(stderr, "stale publication was not rejected with ESTALE\n"); return 1;
        }
        printf("S_LIVE_REPLACE_REJECT symbol=%s candidate_epoch=4 expected_error=ESTALE\n", symbol);
        close(seal.admission_fd);
        bpf_object__close(object);
        free(ids); free(fds);
        return 0;
    }
    if (ioctl(ctl, EBPFOS_IOC_ROOT_PUBLISH, &publish)) { perror("publish"); return 1; }
    route.object_id = object_id;
    route.role_type = getenv("S_FORCE_NATIVE_FALLBACK") ? ROLE + 1 : ROLE;
    if (epoch == 1) {
        if (ioctl(ctl, EBPFOS_IOC_FUNCTION_ROUTE, &route)) { perror("route on"); return 1; }
        stats("enabled", &route);
    } else {
        printf("S_LIVE_REPLACE symbol=%s epoch=%llu provider=%u\n", symbol,
               (unsigned long long)epoch, info.id);
    }
    item->route = route;
    item->object = object;
    item->admission_fd = seal.admission_fd;
    free(ids);
    free(fds);
    return 0;
}
static int object_filter(const struct dirent *entry)
{
    size_t length = strlen(entry->d_name);
    return length > 2 && !strcmp(entry->d_name + length - 2, ".o");
}
int main(int argc, char **argv)
{
    setbuf(stdout, NULL);
    if (argc < 4) return 2;
    int ctl = open("/dev/ebpfos", O_RDWR | O_CLOEXEC);
    if (ctl < 0) { perror("control"); return 1; }
    if (!strcmp(argv[1], "--stats")) {
        struct ebpfos_ioc_function_route route = {.enable = 1};
        if (strlen(argv[2]) >= sizeof(route.symbol)) return 2;
        strcpy(route.symbol, argv[2]);
        if (ioctl(ctl, EBPFOS_IOC_FUNCTION_ROUTE, &route)) { perror("route stats"); return 1; }
        stats(argv[3], &route);
        close(ctl);
        return 0;
    }
    struct dirent **names = NULL;
    int count = !strcmp(argv[2], "--set") ? scandir(argv[1], &names, object_filter, alphasort) : 1;
    if (count <= 0) return 1;
    struct provider *items = calloc(count, sizeof(*items));
    if (!items) return 1;
    int active = 0, status = 0, error = 0;
    for (int i = 0; i < count; i++) {
        char path[4096], symbol[64];
        if (names) {
            size_t length = strlen(names[i]->d_name) - 2;
            if (length >= sizeof(symbol)) { error = 1; break; }
            memcpy(symbol, names[i]->d_name, length); symbol[length] = 0;
            if (snprintf(path, sizeof(path), "%s/%s", argv[1], names[i]->d_name) >= (int)sizeof(path)) {
                error = 1; break;
            }
        } else {
            if (strlen(argv[1]) >= sizeof(path) || strlen(argv[2]) >= sizeof(symbol)) {
                error = 1; break;
            }
            strcpy(path, argv[1]); strcpy(symbol, argv[2]);
        }
        if (enable_provider(ctl, path, symbol, i, 1, &items[i])) { error = 1; break; }
        active++;
    }
    if (!error) {
        pid_t child = fork();
        if (child == 0) { execv(argv[3], &argv[3]); _exit(127); }
        const char *replace_sync = getenv("S_REPLACE_SYNC");
        if (child > 0 && replace_sync && names) {
            unsigned attempt;
            for (attempt = 0; attempt < 10000 && access(replace_sync, F_OK); attempt++)
                usleep(1000);
            if (attempt == 10000) { fprintf(stderr, "replace sync timed out\n"); error = 1; }
            for (uint64_t epoch = 2; !error && epoch <= 4; epoch++) {
                char path[4096];
                struct provider replacement = {};
                if (snprintf(path, sizeof(path), "%s/%s", argv[1], names[0]->d_name) >= (int)sizeof(path) ||
                    enable_provider(ctl, path, items[0].route.symbol, 0, epoch, &replacement)) {
                    error = 1; break;
                }
                if (epoch == 4) break;
                close(items[0].admission_fd);
                bpf_object__close(items[0].object);
                items[0].admission_fd = replacement.admission_fd;
                items[0].object = replacement.object;
            }
        }
        if (child < 0 || waitpid(child, &status, 0) != child) { perror("command"); error = 1; }
    }
    for (int i = active - 1; i >= 0; i--) {
        items[i].route.enable = 0;
        if (ioctl(ctl, EBPFOS_IOC_FUNCTION_ROUTE, &items[i].route)) { perror("route drain"); error = 1; }
        stats("drained", &items[i].route);
        close(items[i].admission_fd);
        bpf_object__close(items[i].object);
    }
    for (int i = 0; names && i < count; i++) free(names[i]);
    free(names); free(items); close(ctl);
    return error ? 1 : WIFEXITED(status) ? WEXITSTATUS(status) : 1;
}
