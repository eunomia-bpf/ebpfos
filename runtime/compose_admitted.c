// SPDX-License-Identifier: GPL-2.0-only
/* Compose exact admitted objects; signatures and roles come from C++ reports. */
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <linux/ebpfos.h>
#include <linux/ebpfos_root.h>
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include "cohort_bindings.h"
#include "field_access.h"

static char verifier[4 * 1024 * 1024];
struct provider {
    struct bpf_object *object;
    struct ebpfos_cohort_binding before;
    uint64_t role;
    int admission, bound;
};

static int seal_program(int control, int program)
{
    struct bpf_prog_info info = {};
    uint32_t length = sizeof(info);
    struct ebpfos_ioc_admission_seal seal = {.map_fd = -1, .admission_fd = -1,
                                            .prog_fd = program};
    uint32_t *ids = NULL;
    int *fds = NULL, result = -1;
    unsigned opened = 0;
    if (bpf_obj_get_info_by_fd(program, &info, &length)) return -1;
    ids = calloc(info.nr_map_ids + 1, sizeof(*ids));
    fds = calloc(info.nr_map_ids + 1, sizeof(*fds));
    if (!ids || !fds) goto done;
    /* Returned JIT/BTF lengths are output, not requests for a second copy. */
    info = (struct bpf_prog_info){.nr_map_ids = info.nr_map_ids,
                                 .map_ids = (uintptr_t)ids};
    length = sizeof(info);
    if (bpf_obj_get_info_by_fd(program, &info, &length)) goto done;
    for (; opened < info.nr_map_ids; opened++) {
        fds[opened] = bpf_map_get_fd_by_id(ids[opened]);
        if (fds[opened] < 0) goto done;
    }
    memcpy(seal.descriptor.magic, EBPFOS_COMPONENT_DESC_V1_MAGIC, 8);
    seal.descriptor.format_version = 1;
    seal.descriptor.header_size = sizeof(seal.descriptor);
    seal.descriptor.total_size = sizeof(seal.descriptor);
    seal.descriptor.domain = EBPFOS_COMPONENT_DOMAIN_COMPONENT;
    seal.descriptor.use = 12;
    seal.descriptor.abi_id = UINT64_C(0x454243414c4c0003);
    seal.descriptor.abi_version = 1;
    seal.descriptor.context_size = 96;
    seal.descriptor.prog_type = BPF_PROG_TYPE_TRACING;
    seal.map_count = opened;
    seal.map_fds = opened ? (uintptr_t)fds : 0;
    if (!ioctl(control, EBPFOS_IOC_ADMISSION_SEAL, &seal)) result = seal.admission_fd;
done:
    while (opened) close(fds[--opened]);
    free(ids); free(fds);
    return result;
}

static int install(int control, int owner, struct provider *provider,
                   unsigned id, const char *function, uint64_t role)
{
    char path[128];
    struct bpf_program *program;
    snprintf(path, sizeof(path), "/objects/%u__unit__closure.o", id);
    snprintf(provider->before.function, sizeof(provider->before.function), "%s", function);
    provider->before.object_id = UINT64_C(0x5200000000000000) | id;
    provider->role = role;
    provider->admission = -1;
    printf("F_CASE_BEGIN %u__unit__closure\n", id);
    memset(verifier, 0, sizeof(verifier));
    provider->object = bpf_object__open_file(path, NULL);
    int error = libbpf_get_error(provider->object);
    if (!error) {
        bpf_object__for_each_program(program, provider->object) {
            bpf_program__set_flags(program, 1U << 10);
            bpf_program__set_log_buf(program, verifier, sizeof(verifier));
            bpf_program__set_log_level(program, 1);
        }
        error = component_object_load(provider->object, path);
    } else provider->object = NULL;
    program = error ? NULL : bpf_object__find_program_by_name(provider->object, "ebpfos_program");
    if (!error && !program) error = -ENOENT;
    if (!error) printf("PROGRAM ebpfos_program PASS fd=%d\n", bpf_program__fd(program));
    printf("VERIFIER_LOG_BEGIN\n%s\nVERIFIER_LOG_END\nLOAD_RESULT %d\n", verifier, error);
    printf("F_CASE_RC %u__unit__closure %d\nF_CASE_END %u__unit__closure\n", id, !!error, id);
    if (error) { printf("COMPOSED_REJECT symbol=%s stage=load error=%d\n", function, error); return -1; }
    printf("UNIFIED_STOCK_LOADED symbol=%s\n", function);
    provider->admission = program ? seal_program(control, bpf_program__fd(program)) : -1;
    if (provider->admission < 0) {
        printf("COMPOSED_REJECT symbol=%s stage=seal errno=%d\n", function, errno); return -1;
    }
    struct ebpfos_ioc_root_publish publish = {.version = 1,
        .object_id = provider->before.object_id, .expected_epoch = 0,
        .target_epoch = 1, .role_count = 1,
        .roles = {{.admission_fd = provider->admission, .role_type = role}}};
    if (ioctl(control, EBPFOS_IOC_ROOT_PUBLISH, &publish)) {
        printf("COMPOSED_REJECT symbol=%s stage=publish errno=%d\n", function, errno); return -1;
    }
    printf("UNIFIED_PUBLISHED symbol=%s\n", function);
    if (ioctl(owner, EBPFOS_COHORT_BIND, &provider->before)) {
        printf("COMPOSED_REJECT symbol=%s stage=bind errno=%d\n", function, errno); return -1;
    }
    provider->bound = 1;
    printf("COMPOSED_ENABLED symbol=%s native_btf_id=%u\n", function, provider->before.native_btf_id);
    return 0;
}

int main(int argc, char **argv)
{
    struct provider *providers = NULL;
    unsigned count = 0, substituted = 0, exercised = 0, id;
    unsigned long long role;
    char function[128];
    uint64_t calls = 0, fallbacks = 0;
    const char *workload = access("/workload", R_OK) == 0 ? "/bin/busybox sh /workload" :
        "/bin/busybox sh -c 'echo EBPFOS | /bin/busybox cat; /bin/busybox cat /hello'";
    char command[256];
    if (argc != 2) return 2;
    setbuf(stdout, NULL);
    FILE *input = fopen(argv[1], "r");
    int control = open("/dev/ebpfos", O_RDWR), owner = open("/dev/ebpfos-cohort", O_RDWR);
    if (!input || control < 0 || owner < 0) { perror("composition devices/manifest"); return 1; }
    snprintf(command, sizeof(command), "%s > /tmp/native.out", workload);
    if (system(command)) return 1;
    while (fscanf(input, "%u %127s %llu", &id, function, &role) == 3) {
        struct provider *next = realloc(providers, (count + 1) * sizeof(*providers));
        if (!next) return 1;
        providers = next;
        memset(&providers[count], 0, sizeof(*providers));
        if (!install(control, owner, &providers[count], id, function, role)) substituted++;
        count++;
    }
    fclose(input);
    /* Refresh all baselines after installation. Counters cover the workload
     * interval and its two control boundaries, not the earlier admission IO.
     */
    for (unsigned i = 0; i < count; i++)
        if (providers[i].bound && ioctl(owner, EBPFOS_COHORT_STATS, &providers[i].before)) {
            perror("baseline stats"); return 1;
        }
    snprintf(command, sizeof(command), "%s > /tmp/composed.out", workload);
    int workload_status = system(command);
    for (unsigned i = 0; i < count; i++) {
        struct provider *p = &providers[i];
        if (!p->bound) continue;
        struct ebpfos_cohort_binding after = p->before;
        if (ioctl(owner, EBPFOS_COHORT_STATS, &after)) { perror("final stats"); return 1; }
        uint64_t compiled = after.compiled - p->before.compiled;
        uint64_t fallback = after.fallback - p->before.fallback;
        calls += compiled; fallbacks += fallback; exercised += compiled != 0;
        printf("COMPOSED_PROVIDER symbol=%s provider=1 compiled=%llu fallback=%llu\n",
               p->before.function, (unsigned long long)compiled, (unsigned long long)fallback);
        if (ioctl(owner, EBPFOS_COHORT_CLEAR, &after)) { perror("clear binding"); return 1; }
        struct ebpfos_ioc_root_quiesce drain = {.object_id = p->before.object_id, .expected_epoch = 1};
        if (ioctl(control, EBPFOS_IOC_ROOT_QUIESCE, &drain)) { perror("quiesce root"); return 1; }
        /* A control session holds one quiesced object until resume/close. */
        if (ioctl(control, EBPFOS_IOC_ROOT_RESUME)) { perror("release quiesce"); return 1; }
    }
    int equal = !system("/bin/busybox cmp /tmp/native.out /tmp/composed.out");
    printf("COMPOSED_RESULT substituted=%u exercised=%u compiled_calls=%llu fallbacks=%llu "
           "first_divergence=%d\n", substituted, exercised,
           (unsigned long long)calls, (unsigned long long)fallbacks, equal ? -1 : 0);
    for (unsigned i = 0; i < count; i++) {
        if (providers[i].admission >= 0) close(providers[i].admission);
        if (providers[i].object) bpf_object__close(providers[i].object);
    }
    free(providers); close(owner); close(control);
    return workload_status || !equal;
}
