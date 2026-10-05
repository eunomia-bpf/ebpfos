// SPDX-License-Identifier: GPL-2.0-only
// Execute compiler-produced entries through the existing L1 measurement device.
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/ebpfos.h>
#include <linux/ebpfos_root.h>
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <time.h>
#include <unistd.h>
#include "../s-composed-perf/slot-bench.h"
#include "../s-composed-perf/slot-body.h"

static char logs[2][1024 * 1024];
static int ctl, device;
static void require(int ok, const char *message)
{
    if (!ok) { fprintf(stderr, "LK_SLOT_FAIL %s errno=%d\n", message, errno); exit(1); }
}
static uint64_t now(void)
{
    struct timespec t;
    require(!clock_gettime(CLOCK_MONOTONIC, &t), "clock");
    return (uint64_t)t.tv_sec * 1000000000 + t.tv_nsec;
}
static int seal(int fd)
{
    struct ebpfos_ioc_admission_seal s = {.map_fd = -1, .admission_fd = -1, .prog_fd = fd};
    memcpy(s.descriptor.magic, EBPFOS_COMPONENT_DESC_V1_MAGIC, 8);
    s.descriptor.format_version = 1; s.descriptor.header_size = sizeof(s.descriptor);
    s.descriptor.total_size = sizeof(s.descriptor);
    s.descriptor.domain = EBPFOS_COMPONENT_DOMAIN_COMPONENT; s.descriptor.use = 12;
    s.descriptor.abi_id = UINT64_C(0x454243414c4c0002); s.descriptor.abi_version = 1;
    s.descriptor.context_size = 96; s.descriptor.prog_type = BPF_PROG_TYPE_RAW_TRACEPOINT;
    require(!ioctl(ctl, EBPFOS_IOC_ADMISSION_SEAL, &s), "fresh seal");
    return s.admission_fd;
}
static struct bpf_object *reload(int grants[2], const char *first, const char *second, unsigned epoch)
{
    struct bpf_object *object = bpf_object__open_file("/linked.o", NULL);
    require(!libbpf_get_error(object), "open replacement");
    struct bpf_program *p; unsigned count = 0;
    bpf_object__for_each_program(p, object) {
        require(count < 2, "replacement programs");
        logs[count][0] = 0;
        require(!bpf_program__set_log_buf(p, logs[count], sizeof(logs[count])), "replacement log");
        require(!bpf_program__set_log_level(p, 5), "replacement log level");
        require(!bpf_program__set_flags(p, 1U << 10), "replacement component flag");
        count++;
    }
    require(count == 2, "replacement program count");
    int error = bpf_object__load(object);
    for (unsigned i = 0; i < 2; i++) printf("LK_SLOT_VERIFIER_BEGIN epoch=%u program=%u\n%s\nLK_SLOT_VERIFIER_END\n", epoch, i, logs[i]);
    require(!error, "replacement stock verifier");
    struct bpf_program *a = bpf_object__find_program_by_name(object, first);
    struct bpf_program *b = bpf_object__find_program_by_name(object, second);
    require(a && b, "replacement entry symbols");
    grants[0] = seal(bpf_program__fd(a)); grants[1] = seal(bpf_program__fd(b));
    printf("LK_SLOT_RELOAD epoch=%u programs=2\n", epoch);
    return object;
}
static void publish(int grant, int other, uint64_t expected, uint64_t target)
{
    struct ebpfos_ioc_root_publish p = {.version = 1, .object_id = S_SLOT_OBJECT,
        .expected_epoch = expected, .target_epoch = target, .role_count = 2,
        .roles = {{.admission_fd = grant, .role_type = S_SLOT_ROLE},
                  {.admission_fd = other, .role_type = S_SLOT_ROLE + 1}}};
    require(!ioctl(ctl, EBPFOS_IOC_ROOT_PUBLISH, &p), "publish");
}
static struct s_slot_sample sample(unsigned mode, unsigned calls, unsigned delta)
{
    struct s_slot_sample s = {.mode = mode, .calls = calls, .seed = UINT64_C(0xfedcba9812345678)};
    require(!ioctl(device, S_SLOT_SAMPLE, &s), "sample ioctl");
    uint32_t wanted = s_slot_mix(s.seed) + delta;
    require(!s.error && s.result == wanted && s.checksum == (uint64_t)wanted * calls, "sample result");
    return s;
}
int main(void)
{
    setvbuf(stdout, NULL, _IONBF, 0);
    require(sysconf(_SC_NPROCESSORS_ONLN) == 4, "four vCPUs");
    puts("LK_SLOT_CPUS 4");
    printf("LK_SLOT_LIBBPF %s\n", libbpf_version_string());
    cpu_set_t mask;
    CPU_ZERO(&mask); CPU_SET(1, &mask);
    require(!sched_setaffinity(0, sizeof(mask), &mask), "affinity");
    ctl = open("/dev/ebpfos", O_RDWR); device = open("/dev/s-direct-slot", O_RDWR);
    require(ctl >= 0 && device >= 0, "L1 measurement devices");
    FILE *table = fopen("/entries.tsv", "r");
    require(table != NULL, "entries table");
    char line[512], first[256] = {}, second[256] = {};
    require(fgets(line, sizeof(line), table) != NULL, "entry header");
    while (fgets(line, sizeof(line), table)) {
        char source[256], entry[256], policy[32];
        require(sscanf(line, "%255s%255s%31s", source, entry, policy) == 3, "entry row");
        if (!strcmp(source, "lk_slot_first")) strcpy(first, entry);
        if (!strcmp(source, "lk_slot_second")) strcpy(second, entry);
    }
    fclose(table);
    require(*first && *second, "both emitted entries");
    struct bpf_object *object = bpf_object__open_file("/linked.o", NULL);
    require(!libbpf_get_error(object), "open component");
    struct bpf_program *p, *entries[2] = {};
    unsigned count = 0;
    bpf_object__for_each_program(p, object) {
        require(count < 2, "two programs");
        require(!bpf_program__set_log_buf(p, logs[count], sizeof(logs[count])), "log buffer");
        require(!bpf_program__set_log_level(p, 5), "log level and statistics");
        require(!bpf_program__set_flags(p, 1U << 10), "component flag");
        if (!strcmp(bpf_program__name(p), first)) entries[0] = p;
        if (!strcmp(bpf_program__name(p), second)) entries[1] = p;
        count++;
    }
    require(count == 2 && entries[0] && entries[1], "selected programs");
    uint64_t start = now();
    int error = bpf_object__load(object);
    uint64_t load_ns = now() - start;
    for (unsigned i = 0; i < 2; i++) printf("LK_SLOT_VERIFIER_BEGIN %u\n%s\nLK_SLOT_VERIFIER_END\n", i, logs[i]);
    require(!error, "stock verifier load");
    printf("LK_SLOT_LOAD programs=2 wall_ns=%llu\n", (unsigned long long)load_ns);
    uint32_t unique[16] = {}; unsigned unique_count = 0, copies = 0;
    int grants[2];
    for (unsigned i = 0; i < 2; i++) {
        int fd = bpf_program__fd(entries[i]);
        struct bpf_prog_info info = {}; uint32_t length = sizeof(info);
        require(!bpf_obj_get_info_by_fd(fd, &info, &length), "program info");
        require(info.btf_id && info.nr_func_info, "kernel accepted member BTF");
        struct bpf_prog_info header = info;
        struct bpf_func_info functions[16] = {};
        require(info.nr_func_info <= 16, "function info capacity");
        memset(&info, 0, sizeof(info)); info.nr_func_info = header.nr_func_info;
        info.func_info = (uintptr_t)functions; info.func_info_rec_size = sizeof(functions[0]);
        require(!bpf_obj_get_info_by_fd(fd, &info, &length), "function info");
        struct btf *btf = btf__load_from_kernel_by_id(header.btf_id);
        require(!libbpf_get_error(btf) && btf, "kernel BTF");
        printf("LK_SLOT_PROGRAM entry=%s funcs=%u jit_bytes=%u verified_insns=%u\n",
            bpf_program__name(entries[i]), info.nr_func_info, header.jited_prog_len, header.verified_insns);
        for (unsigned f = 0; f < info.nr_func_info; f++) {
            const struct btf_type *type = btf__type_by_id(btf, functions[f].type_id);
            require(type && btf_is_func(type), "function BTF");
            const char *name = btf__name_by_offset(btf, type->name_off);
            printf("LK_SLOT_MEMBER entry=%u name=%s type=%u offset=%u global=%u\n", i, name, functions[f].type_id, functions[f].insn_off,
                   btf_vlen(type) == BTF_FUNC_GLOBAL);
            if (!strcmp(name, first) || !strcmp(name, second)) continue;
            copies++;
            unsigned j;
            for (j = 0; j < unique_count && unique[j] != functions[f].type_id; j++) {}
            if (j == unique_count) { require(unique_count < 16, "member capacity"); unique[unique_count++] = functions[f].type_id; }
        }
        btf__free(btf);
        require(!bpf_object__next_map(object, NULL), "fixture has no state maps");
        grants[i] = seal(fd);
    }
    require(unique_count == 3 && copies == 4, "reachable member duplication");
    printf("LK_SLOT_LAYOUT members=%u copies=%u duplication=%.3f policy=global\n", unique_count, copies, (double)copies / unique_count);
    publish(grants[0], grants[1], 0, 1);
    for (unsigned n = 0; n < 33; n++)
        for (unsigned j = 0; j < 3; j++) {
            unsigned mode = (const unsigned[]){0, 2, 3}[n % 2 ? 2 - j : j];
            struct s_slot_sample s = sample(mode, 1024, 0);
            printf("LK_SLOT_SAMPLE mode=%u sample=%u calls=1024 ns=%llu\n", mode, n, (unsigned long long)s.ns);
        }
    struct ebpfos_ioc_root_publish stale = {.version = 1, .object_id = S_SLOT_OBJECT,
        .expected_epoch = 0, .target_epoch = 2, .role_count = 1,
        .roles = {{.admission_fd = grants[1], .role_type = S_SLOT_ROLE}}};
    require(ioctl(ctl, EBPFOS_IOC_ROOT_PUBLISH, &stale) == -1 && errno == ESTALE, "stale epoch refused");
    sample(2, 1, 0);
    // Sealed program identities are single-use. Reload the exporter artifact
    // for each epoch; the native slot caller remains bound to the same handle.
    int next[2], back[2];
    struct bpf_object *replacement = reload(next, first, second, 2);
    publish(next[1], next[0], 1, 2); sample(2, 1024, 1);
    struct bpf_object *rollback = reload(back, first, second, 3);
    publish(back[0], back[1], 2, 3); sample(2, 1024, 0);
    puts("LK_SLOT_PASS programs_active=2 programs_loaded=6 admitted_fixture_members=3 executed_fixture_members=3 composed_busybox=0 native_imports=0 replacement=pass rollback=pass");
    bpf_object__close(object);
    bpf_object__close(replacement); bpf_object__close(rollback);
    close(grants[0]); close(grants[1]); close(device); close(ctl);
    close(next[0]); close(next[1]); close(back[0]); close(back[1]);
    return 0;
}
