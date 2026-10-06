// SPDX-License-Identifier: GPL-2.0-only
/* Test orchestration only: all executable entries are compiler output. */
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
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
#include <unistd.h>
#include "aggregate-result-fixture.h"
#include "slot-bench.h"

static int ctl, device;
static char log_buffer[1024 * 1024];
static void require(int good, const char *what)
{
    if (!good) { printf("S_RESULT_FAIL %s errno=%d\n", what, errno); exit(1); }
}
static int load(unsigned kind)
{
    char path[64]; snprintf(path, sizeof(path), "/result-%u.o", kind);
    struct bpf_object *object = bpf_object__open_file(path, NULL);
    require(!libbpf_get_error(object), "open compiled object");
    struct bpf_program *program = bpf_object__next_program(object, NULL);
    require(program != NULL, "compiled program");
    require(!bpf_program__set_flags(program, 1U << 10), "component flag");
    require(!bpf_program__set_log_buf(program, log_buffer, sizeof(log_buffer)), "stock log");
    require(!bpf_program__set_log_level(program, 1), "stock logging");
    log_buffer[0] = 0;
    int error = bpf_object__load(object);
    printf("S_RESULT_VERIFIER kind=%u error=%d\n%s\n", kind, error, log_buffer);
    require(!error, "stock verifier load");
    struct ebpfos_ioc_admission_seal seal = {.map_fd = -1, .admission_fd = -1,
        .prog_fd = bpf_program__fd(program)};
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
    require(!ioctl(ctl, EBPFOS_IOC_ADMISSION_SEAL, &seal), "seal");
    return seal.admission_fd;
}
static struct ebpfos_ioc_admission_runtime_info info(int admission)
{
    struct ebpfos_ioc_admission_runtime_info info = {.admission_fd = admission};
    require(!ioctl(ctl, EBPFOS_IOC_ADMISSION_RUNTIME_INFO, &info), "runtime info");
    return info;
}
static int publish(int admission, unsigned kind, uint64_t role, uint64_t old, uint64_t next)
{
    struct ebpfos_ioc_root_publish request = {.version = 1, .object_id = S_RESULT_OBJECT + kind,
        .expected_epoch = old, .target_epoch = next, .role_count = 1,
        .roles = {{.admission_fd = admission, .role_type = role}}};
    return ioctl(ctl, EBPFOS_IOC_ROOT_PUBLISH, &request);
}
static void check(unsigned kind, unsigned compiled, unsigned fallback)
{
    struct s_result_sample before = {.kind = kind}, after = {.kind = kind, .calls = 1000};
    require(!ioctl(device, S_RESULT_STATS, &before), "counters before");
    require(!ioctl(device, S_RESULT_CHECK, &after) && !after.mismatches, "native output equality");
    require(after.compiled - before.compiled == compiled &&
        after.fallback - before.fallback == fallback, "exact compiled/fallback count");
}
static void negative(unsigned kind, const char *reason)
{
    char path[64]; snprintf(path, sizeof(path), "/result-bad-%u.o", kind);
    struct bpf_object *object = bpf_object__open_file(path, NULL);
    require(!libbpf_get_error(object), "negative object");
    struct bpf_program *program = bpf_object__next_program(object, NULL);
    require(program != NULL, "negative program");
    require(!bpf_program__set_flags(program, 1U << 10), "negative component flag");
    require(!bpf_program__set_log_buf(program, log_buffer, sizeof(log_buffer)), "negative log");
    require(!bpf_program__set_log_level(program, 1), "negative logging");
    log_buffer[0] = 0;
    int error = bpf_object__load(object);
    printf("S_RESULT_NEGATIVE kind=%u error=%d\n%s\n", kind, error, log_buffer);
    require(error < 0 && strstr(log_buffer, reason), "unsupported native return or service rejected");
    bpf_object__close(object);
}
static void negative_model(void)
{
    /* LLVM/pahole omits the packed hidden-result-pointer fixture's FUNC.
     * Query the real kernel model with diagnostic BTF instead; this creates
     * no executable entry and makes no admission claim.
     */
    struct btf *btf = btf__new_empty();
    require(!libbpf_get_error(btf), "diagnostic BTF");
    int byte = btf__add_int(btf, "byte", 1, 0);
    int word = btf__add_int(btf, "word", 4, 0);
    int floating = btf__add_float(btf, "double", 8);
    int packed = btf__add_struct(btf, "packed_result", 5);
    require(byte > 0 && word > 0 && floating > 0 && packed > 0, "diagnostic types");
    require(!btf__add_field(btf, "tag", byte, 0, 0) &&
        !btf__add_field(btf, "value", word, 8, 0), "unaligned result fields");
    int sse = btf__add_struct(btf, "sse_result", 8);
    require(sse > 0 && !btf__add_field(btf, "value", floating, 0, 0), "SSE result field");
    int wide = btf__add_struct(btf, "memory_result", 24);
    require(wide > 0 && !btf__add_field(btf, "first", word, 0, 0) &&
        !btf__add_field(btf, "second", word, 64, 0) &&
        !btf__add_field(btf, "third", word, 128, 0), "memory result fields");
    int types[] = {packed, sse, wide};
    const char *names[] = {"packed_return", "sse_return", "memory_return"};
    for (unsigned i = 0; i < 3; i++) {
        int proto = btf__add_func_proto(btf, types[i]);
        require(proto > 0 && btf__add_func(btf, names[i], BTF_FUNC_GLOBAL, proto) > 0,
            "diagnostic prototype");
    }
    require(!btf__load_into_kernel(btf), "diagnostic BTF load");
    int model_device = open("/dev/s-direct-slot", O_RDWR);
    require(model_device >= 0, "model device");
    for (unsigned i = 0; i < 3; i++) {
        struct s_slot_model model = {.btf_fd = btf__fd(btf)};
        strcpy(model.name, names[i]);
        require(!ioctl(model_device, S_SLOT_MODEL_FROM_BTF, &model) &&
            model.func_id && model.error == -EINVAL, "unsupported result model rejected");
        printf("S_RESULT_MODEL_NEGATIVE name=%s error=%d executable=0\n", names[i], model.error);
    }
    close(model_device);
    btf__free(btf);
}
static void tracing_guard(void)
{
    /* Ordinary tracing's saved return is still RAX-only. The new native
     * model must not silently expose its two-register form through fexit.
     */
    struct bpf_object *object = bpf_object__open_file("/result-tracing.o", NULL);
    require(!libbpf_get_error(object), "tracing guard object");
    struct bpf_program *program = bpf_object__next_program(object, NULL);
    require(program != NULL, "tracing guard program");
    log_buffer[0] = 0;
    require(!bpf_program__set_log_buf(program, log_buffer, sizeof(log_buffer)) &&
        !bpf_program__set_log_level(program, 1), "tracing guard log");
    int load_error = bpf_object__load(object);
    printf("S_RESULT_TRACE_LOAD error=%d\n%s\n", load_error, log_buffer);
    require(!load_error, "tracing guard stock load");
    struct bpf_link *link = bpf_program__attach_trace(program);
    long error = libbpf_get_error(link);
    printf("S_RESULT_TRACE_GUARD attach_error=%ld\n", error);
    require(error == -EOPNOTSUPP, "unsupported RAX-only trampoline rejected");
    bpf_object__close(object);
}
static void timing(unsigned kind, int admission)
{
    const unsigned sizes[] = {2048, 4096};
    struct ebpfos_ioc_admission_runtime_info before = info(admission);
    for (unsigned round = 0; round < 33; round++) {
        for (unsigned j = 0; j < 2; j++) {
            unsigned size = sizes[(j + round) % 2];
            uint64_t checksums[2] = {};
            for (unsigned p = 0; p < 2; p++) {
                unsigned native = (p + round) % 2;
                uint64_t ns = 0;
                for (unsigned batch = 0; batch < 8; batch++) {
                    struct s_result_sample s = {.kind = kind, .native = native};
                    require(!ioctl(device, S_RESULT_STATS, &s), "timing before");
                    uint64_t compiled = s.compiled, fallback = s.fallback;
                    s.calls = size;
                    require(!ioctl(device, S_RESULT_TIME, &s) && !s.mismatches, "timed native entry");
                    require(s.compiled - compiled == (native ? 0 : size) && s.fallback == fallback,
                        "timing executes exact compiled count");
                    ns += s.ns; checksums[native] += s.checksum;
                }
                printf("S_RESULT_BATCH kind=%u native=%u sample=%u calls=%u ns=%llu\n",
                    kind, native, round, size * 8, (unsigned long long)ns);
            }
            require(checksums[0] == checksums[1], "every timed output equals native");
        }
    }
    struct ebpfos_ioc_admission_runtime_info after = info(admission);
    require(after.invocation_entries - before.invocation_entries == 1622016 && !after.active_invocations,
        "exact timed program entries");
    printf("S_RESULT_TIMING_PASS kind=%u entries=1622016 active=0 fallback=0\n", kind);
}
int main(int argc, char **argv)
{
    setbuf(stdout, NULL);
    require(argc == 5 && sysconf(_SC_NPROCESSORS_ONLN) == 4, "roles / four vCPUs");
    cpu_set_t cpus; CPU_ZERO(&cpus); CPU_SET(1, &cpus);
    require(!sched_setaffinity(0, sizeof(cpus), &cpus), "CPU pin");
    ctl = open("/dev/ebpfos", O_RDWR); device = open("/dev/s-aggregate-result", O_RDWR);
    require(ctl >= 0 && device >= 0, "devices");
    negative(0, "return type STRUCT is unsupported");
    negative(3, "is not allowed");
    negative(4, "is not allowed");
    negative_model();
    tracing_guard();
    int admissions[4];
    for (unsigned kind = 0; kind < 4; kind++) {
        uint64_t role = strtoull(argv[kind + 1], NULL, 10);
        check(kind, 0, 1000);
        int first = load(kind), next = load(kind);
        require(!publish(first, kind, role, 0, 1), "initial publication");
        struct s_result_sample select = {.kind = kind};
        require(!ioctl(device, S_RESULT_BIND, &select), "bind compiler storage");
        check(kind, 1000, 0);
        struct ebpfos_ioc_root_quiesce gate = {.object_id = S_RESULT_OBJECT + kind, .expected_epoch = 1};
        require(!ioctl(ctl, EBPFOS_IOC_ROOT_QUIESCE, &gate), "drain");
        check(kind, 0, 1000);
        require(!ioctl(ctl, EBPFOS_IOC_ROOT_RESUME, &gate), "resume");
        check(kind, 1000, 0);
        require(publish(next, kind, role, 0, 2) < 0 && errno == ESTALE, "stale rollback");
        check(kind, 1000, 0);
        require(info(first).invocation_entries == 3000 && !info(first).active_invocations, "old exact entries");
        require(!publish(next, kind, role, 1, 2), "rebind");
        check(kind, 1000, 0);
        require(info(first).invocation_entries == 3000 && info(next).invocation_entries == 1000 &&
            !info(first).active_invocations && !info(next).active_invocations, "rebound exact identity");
        admissions[kind] = next;
    }
    for (unsigned kind = 0; kind < 4; kind++) timing(kind, admissions[kind]);
    puts("S_RESULT_PASS composed=4 exercised=4 ordinary_compiled=16000 ordinary_fallbacks=0 intentional_fallbacks=8000 failures=0 attach_links=0 rollback=ESTALE drain=1");
    return 0;
}
