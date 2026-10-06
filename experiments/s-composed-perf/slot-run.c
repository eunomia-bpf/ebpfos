// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <linux/ebpfos.h>
#include <linux/ebpfos_root.h>
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <sched.h>
#include <stdbool.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
#include "slot-bench.h"
#include "slot-body.h"
#include "slot-linked.h"
#include "../p-planner/loop-steps/direct-slot.h"

static char log_buffer[4 * 1024 * 1024];
static int ctl, device;
struct provider { struct bpf_object *object; int grant, prog; };
static struct ebpfos_ioc_admission_runtime_info info(struct provider *p);
static void require(int ok, const char *what)
{
    if (!ok) { fprintf(stderr, "S_SLOT_FAIL %s errno=%d\n", what, errno); exit(1); }
}
static uint64_t now(void)
{
    struct timespec ts;
    require(!clock_gettime(CLOCK_MONOTONIC, &ts), "clock");
    return (uint64_t)ts.tv_sec * 1000000000 + ts.tv_nsec;
}
static void pin(unsigned cpu)
{
    cpu_set_t mask;
    CPU_ZERO(&mask); CPU_SET(cpu, &mask);
    require(!sched_setaffinity(0, sizeof(mask), &mask), "affinity");
}
static struct provider load(const char *path, int component)
{
    struct provider p = {};
    p.object = bpf_object__open_file(path, NULL);
    require(!libbpf_get_error(p.object), "open object");
    struct bpf_program *program = bpf_object__next_program(p.object, NULL);
    require(program != NULL, "program");
    log_buffer[0] = 0;
    require(!bpf_program__set_log_buf(program, log_buffer, sizeof(log_buffer)), "log buffer");
    /* Long diagnostic timer loops overflowed the instruction trace buffer.
     * Stats-only logging preserves stock verification and its budgets.
     */
    require(!bpf_program__set_log_level(program, component ? 1 : 4), "log level");
    if (component) require(!bpf_program__set_flags(program, 1U << 10), "component flag");
    int error = bpf_object__load(p.object);
    printf("S_SLOT_VERIFIER_BEGIN path=%s\n%s\nS_SLOT_VERIFIER_END\n", path, log_buffer);
    require(!error, "stock verifier load");
    p.prog = bpf_program__fd(program);
    struct bpf_prog_info info = {};
    uint32_t len = sizeof(info);
    require(!bpf_obj_get_info_by_fd(p.prog, &info, &len) && info.jited_prog_len, "stock JIT");
    printf("S_SLOT_PROGRAM path=%s id=%u jit_bytes=%u xlated_bytes=%u\n", path, info.id,
           info.jited_prog_len, info.xlated_prog_len);
    if (!component) return p;
    struct ebpfos_ioc_admission_seal seal = {.map_fd = -1, .admission_fd = -1, .prog_fd = p.prog};
    memcpy(seal.descriptor.magic, EBPFOS_COMPONENT_DESC_V1_MAGIC, 8);
    seal.descriptor.format_version = 1;
    seal.descriptor.header_size = sizeof(seal.descriptor);
    seal.descriptor.total_size = sizeof(seal.descriptor);
    seal.descriptor.domain = EBPFOS_COMPONENT_DOMAIN_COMPONENT;
    seal.descriptor.use = 12;
    seal.descriptor.abi_id = bpf_program__type(program) == BPF_PROG_TYPE_TRACING ?
        UINT64_C(0x454243414c4c0003) : UINT64_C(0x454243414c4c0002);
    seal.descriptor.abi_version = 1;
    seal.descriptor.context_size = 96;
    seal.descriptor.prog_type = bpf_program__type(program);
    struct bpf_map *map;
    bpf_object__for_each_map(map, p.object) seal.map_count++;
    int *map_fds = calloc(seal.map_count ? seal.map_count : 1, sizeof(*map_fds));
    require(map_fds != NULL, "map lease array");
    unsigned map_index = 0;
    bpf_object__for_each_map(map, p.object) map_fds[map_index++] = bpf_map__fd(map);
    seal.map_fds = (uintptr_t)map_fds;
    require(!ioctl(ctl, EBPFOS_IOC_ADMISSION_SEAL, &seal), "seal");
    free(map_fds);
    p.grant = seal.admission_fd;
    return p;
}
static int publish_at(struct provider *p, uint64_t object, uint64_t expected, uint64_t target)
{
    struct ebpfos_ioc_root_publish request = {.version = 1, .object_id = object,
        .expected_epoch = expected, .target_epoch = target, .role_count = 1,
        .roles = {{.admission_fd = p->grant, .role_type = S_SLOT_ROLE}}};
    return ioctl(ctl, EBPFOS_IOC_ROOT_PUBLISH, &request);
}
static int publish(struct provider *p, uint64_t expected, uint64_t target)
{
    return publish_at(p, S_SLOT_OBJECT, expected, target);
}
static unsigned scope_info(uint64_t object)
{
    struct s_slot_scope_info info = {.object = object};
    require(!ioctl(device, S_SLOT_SCOPE_INFO, &info), "scope info");
    return info.needs_steps;
}
static struct s_slot_sample call(unsigned mode, unsigned calls, unsigned cmd)
{
    struct s_slot_sample s = {.mode = mode, .calls = calls, .seed = UINT64_C(0xfedcba9812345678)};
    require(!ioctl(device, cmd, &s), "sample ioctl");
    return s;
}
static void samples(void)
{
    for (unsigned i = 0; i < 33; i++)
        /* Reverse path order every round; all paths share this image. */
        for (unsigned j = 0; j < 5; j++) {
            unsigned mode = i % 2 ? 4 - j : j;
            struct s_slot_sample s = call(mode, mode == 4 ? 32 : 1024, S_SLOT_SAMPLE);
            uint32_t wanted = s_slot_mix(s.seed);
            if (mode == 4) wanted *= 32;
            require(!s.error && s.result == wanted &&
                    s.checksum == (uint64_t)s.result * s.calls, "sample value");
            printf("S_SLOT_SAMPLE mode=%s sample=%u calls=%u ns=%llu checksum=%llu\n",
                (const char *[]) {"native", "control", "direct", "borrowed", "component"}[mode], i,
                mode == 4 ? s.calls * 32 : s.calls,
                (unsigned long long)s.ns, (unsigned long long)s.checksum);
        }
}
static void native_samples(const char *mode)
{
    for (unsigned i = 0; i < 33; i++) {
        struct s_slot_sample s = call(6, 1024, S_SLOT_SAMPLE);
        require(!s.error && s.result == s_slot_mix(s.seed) &&
                s.checksum == (uint64_t)s.result * s.calls, "native marshalling sample");
        printf("S_SLOT_SAMPLE mode=%s sample=%u calls=%u ns=%llu checksum=%llu\n",
               mode, i, s.calls, (unsigned long long)s.ns, (unsigned long long)s.checksum);
    }
}
static void model_census(int canonical)
{
    FILE *cohort = fopen("/cohort.tsv", "r");
    char line[1024];
    unsigned total = 0, accepted = 0, missing = 0, rejected = 0;
    struct btf *btf = canonical ? btf__parse("/canonical.btf", NULL) : btf__load_vmlinux_btf();
    require(!libbpf_get_error(btf), "matching guest BTF");
    if (canonical) require(!btf__load_into_kernel(btf), "canonical BTF type load");
    require(cohort && fgets(line, sizeof(line), cohort), "cohort header");
    while (fgets(line, sizeof(line), cohort)) {
        char *tab = strchr(line, '\t');
        require(tab != NULL, "cohort TSV"); *tab = 0;
        struct s_slot_model model = {};
        model.btf_fd = canonical ? btf__fd(btf) : -1;
        require(strlen(line) < sizeof(model.name), "cohort function name");
        strcpy(model.name, line);
        require(!ioctl(device, canonical ? S_SLOT_MODEL_FROM_BTF : S_SLOT_MODEL, &model), "stock BTF model");
        total++;
        if (!model.error) accepted++;
        else if (!model.func_id) missing++;
        else rejected++;
        const char *reason = "accepted";
        if (model.error) {
            reason = "stock_model_or_arch_limit";
            if (!model.func_id) reason = "missing_matching_btf";
            else {
                const struct btf_type *function = btf__type_by_id(btf, model.func_id);
                const struct btf_type *prototype = btf__type_by_id(btf, function->type);
                const struct btf_type *result = btf__type_by_id(btf, btf__resolve_type(btf, prototype->type));
                if (result && btf_is_ptr(result)) reason = "pointer_nonstruct_result";
                else if (result && (btf_is_struct(result) || btf_is_union(result))) reason = "aggregate_result";
                else {
                    const struct btf_param *parameters = btf_params(prototype);
                    for (unsigned a = 0; a < btf_vlen(prototype); a++) {
                        const struct btf_type *type = btf__type_by_id(btf, btf__resolve_type(btf, parameters[a].type));
                        if (!parameters[a].type) reason = "variadic";
                        else if (type && btf_is_union(type)) reason = "union_argument";
                        else if (type && btf_is_struct(type) && type->size > 16) reason = "large_struct_argument";
                    }
                }
            }
        }
        printf("S_SLOT_MODEL btf=%s function=%s id=%u error=%d args=%u result_bytes=%u reason=%s\n",
               canonical ? "canonical" : "guest", model.name, model.func_id,
               model.error, model.nr_args, model.ret_size, reason);
    }
    fclose(cohort);
    btf__free(btf);
    require(total == 1031, "complete pinned cohort");
    printf("S_SLOT_CENSUS btf=%s total=%u accepted=%u missing=%u rejected=%u\n",
           canonical ? "canonical" : "guest", total, accepted, missing, rejected);
}
static void aggregate_calls(void)
{
    struct provider provider = load("/aggregate.o", 1);
    require(!publish(&provider, 9, 10), "aggregate publish");
    require(!ioctl(device, S_SLOT_NATIVE_CHECK), "wide aggregate differential calls");
    struct ebpfos_ioc_admission_runtime_info counted = info(&provider);
    require(!counted.active_invocations && counted.invocation_entries == 1000,
            "aggregate invocation accounting");
    uint64_t epoch = 10;
    require(!ioctl(device, S_SLOT_QUIESCE, &epoch), "aggregate gate close");
    require(!ioctl(device, S_SLOT_NATIVE_CHECK), "restore registers and stack for native fallback");
    counted = info(&provider);
    require(!counted.active_invocations && counted.invocation_entries == 1000,
            "native fallback does not enter provider");
    require(!ioctl(device, S_SLOT_RESUME), "aggregate gate reopen");
    printf("S_SLOT_NATIVE_ABI_PASS compiled=1000 fallback=1000 wide_result=1 mixed_register_stack_struct=1 active=0\n");
    struct provider typed = load("/typed-aggregate.o", 1);
    require(!publish(&typed, 10, 11), "stock typed aggregate publish");
    require(!ioctl(device, S_SLOT_NATIVE_CHECK), "stock typed aggregate calls");
    counted = info(&typed);
    require(!counted.active_invocations && counted.invocation_entries == 1000,
            "typed aggregate invocation accounting");
    require(!ioctl(device, S_SLOT_LEASE_AGGREGATE_CHECK), "native lease mixed register/stack aggregate ABI");
    counted = info(&typed);
    require(!counted.active_invocations && counted.invocation_entries == 2000,
            "typed aggregate lease accounting");
    struct provider pointer = load("/typed-pointer.o", 1);
    require(!publish_at(&pointer, S_SLOT_OBJECT + 3, 0, 1), "typed pointer publish");
    require(!ioctl(device, S_SLOT_POINTER_PREPARE), "typed pointer native entry");
    require(!ioctl(device, S_SLOT_POINTER_CHECK), "stock verified pointer reads");
    counted = info(&pointer);
    require(!counted.active_invocations && counted.invocation_entries == 1000,
            "typed pointer accounting");
    require(!ioctl(device, S_SLOT_LEASE_POINTER_CHECK), "native lease pointer and signed tag ABI");
    counted = info(&pointer);
    require(!counted.active_invocations && counted.invocation_entries == 2000,
            "typed pointer lease accounting");
    struct provider wrong = load("/typed-pointer.o", 1);
    require(!publish(&wrong, 11, 12), "different typed contract publish");
    require(!ioctl(device, S_SLOT_NATIVE_CHECK), "different prototype native fallback");
    counted = info(&wrong);
    require(!counted.active_invocations && !counted.invocation_entries,
            "wrong prototype never executes");
    puts("S_SLOT_TYPED_PASS aggregate_calls=1000 pointer_calls=1000 wrong_prototype_fallback=1000 attach_links=0 active=0");
    struct provider cpp = load("/cpp-provider.o", 1);
    require(!publish(&cpp, 12, 13), "compiler emitted provider publish");
    struct s_slot_sample actual = call(6, 1000, S_SLOT_SAMPLE);
    require(!actual.error && actual.result == s_slot_mix(actual.seed) &&
            actual.checksum == (uint64_t)actual.result * 1000, "compiler entry native calls");
    counted = info(&cpp);
    require(!counted.active_invocations && counted.invocation_entries == 1000,
            "compiler entry accounting");
    puts("S_SLOT_COMPILER_ENTRY_PASS compiled=1000 fallback=0 actual_kbuild_definition=1 cpp_context_adapter=1 attach_links=0");
    struct provider typed_scalar = load("/typed-scalar.o", 1);
    require(!publish(&typed_scalar, 13, 14), "typed scalar performance publish");
    native_samples("btf-native");
    counted = info(&typed_scalar);
    require(!counted.active_invocations && counted.invocation_entries == 33 * 1024,
            "typed native timing accounting");
    puts("S_SLOT_TYPED_TIMING_PASS calls=33792 errors=0 fallbacks=0 attach_links=0 active=0");
}
static void pointer_channel_calls(void)
{
    struct provider pointer = load("/pointer-return.o", 1);
    require(!publish_at(&pointer, S_SLOT_OBJECT + 4, 0, 1), "typed pointer result publish");
    require(!ioctl(device, S_SLOT_POINTER_RETURN_PREPARE), "pointer return native entry");
    require(!ioctl(device, S_SLOT_POINTER_RETURN_CHECK), "borrowed pointer and null differentials");
    struct ebpfos_ioc_admission_runtime_info counted = info(&pointer);
    require(counted.invocation_entries == 1000 && !counted.active_invocations,
            "pointer result accounting");
    struct provider wrong = load("/pointer-return-wrong.o", 1);
    require(publish_at(&wrong, S_SLOT_OBJECT + 4, 1, 2) == -1 && errno == EPROTOTYPE,
            "reject native result and channel type mismatch");
    require(!ioctl(device, S_SLOT_POINTER_RETURN_CHECK), "pointer result retained after rejected publish");
    counted = info(&wrong);
    require(!counted.invocation_entries && !counted.active_invocations,
            "mismatched channel never runs");
    counted = info(&pointer);
    require(counted.invocation_entries == 2000 && !counted.active_invocations,
            "old pointer route remains live");
    puts("S_SLOT_POINTER_CHANNEL_PASS calls=2000 borrowed_identity=1 null_result=1 wrong_channel=EPROTOTYPE active=0 fallbacks=0");
    int pointer_lease_error = ioctl(device, S_SLOT_LEASE_POINTER_RETURN_CHECK);
    printf("S_SLOT_CONTEXT_NULL_OBSERVE calls=1000 null_input=500 null_bitmap=1 error=%d\n",
           pointer_lease_error ? errno : 0);
    require(!pointer_lease_error, "native lease returns checked borrowed pointer or NULL");
    counted = info(&pointer);
    require(counted.invocation_entries == 3000 && !counted.active_invocations,
            "native pointer-result lease accounting");
    puts("S_SLOT_CONTEXT_LEASE_PASS aggregate_calls=1000 pointer_arg_calls=1000 pointer_result_calls=1000 null_inputs=500 scalar_mask_rejects=1000 nonnullable_rejects=1000 null_result=1 active=0 fallbacks=0");
    const char *selection_failures[]={"/pointer-channel-wrong.o", "/pointer-channel-ambiguous.o",
                                      "/pointer-channel-undeclared.o"};
    for (unsigned i=0;i<3;i++) {
        struct provider rejected=load(selection_failures[i],1);
        require(publish_at(&rejected,S_SLOT_OBJECT+4,1,2)==-1 && errno==EPROTOTYPE,
                "result declaration cannot authorize wrong or ambiguous channel");
        require(!ioctl(device,S_SLOT_LEASE_POINTER_RETURN_CHECK),"declared return survives rejection");
        counted=info(&rejected);
        require(!counted.invocation_entries && !counted.active_invocations,"rejected return never enters");
        printf("S_SLOT_POINTER_SELECTION_REJECT path=%s publish=EPROTOTYPE entries=0 active=0\n",
               selection_failures[i]);
    }
    counted=info(&pointer);
    require(counted.invocation_entries==6000 && !counted.active_invocations,"result selection accounting");
    puts("S_SLOT_POINTER_SELECTION_PASS maps=2 declared=1 native_equal=3000 rejected=3 active=0");
    struct provider stale = load("/pointer-return-stale.o", 1);
    require(!publish_at(&stale, S_SLOT_OBJECT + 4, 1, 2), "pointer channel omission provider");
    require(!ioctl(device, S_SLOT_POINTER_RETURN_STALE_CHECK), "borrowed channel cleared across invocations");
    counted = info(&stale);
    require(counted.invocation_entries == 2000 && !counted.active_invocations,
            "pointer channel omission accounting");
    puts("S_SLOT_POINTER_CHANNEL_STALE_PASS calls=2000 native_equal=1 omitted_capture=1 omitted_store=1 active=0 fallbacks=0");
}
static void negative_load(const char *path, const char *expected, const char *name)
{
    struct bpf_object *object = bpf_object__open_file(path, NULL);
    require(!libbpf_get_error(object), "pointer result negative ELF");
    struct bpf_program *program = bpf_object__next_program(object, NULL);
    require(program != NULL, "pointer result negative program");
    log_buffer[0] = 0;
    require(!bpf_program__set_log_buf(program, log_buffer, sizeof(log_buffer)) &&
            !bpf_program__set_log_level(program, 1) &&
            !bpf_program__set_flags(program, 1U << 10), "pointer result negative options");
    int error = bpf_object__load(object);
    printf("S_SLOT_POINTER_RESULT_VERIFIER_BEGIN path=%s error=%d\n%s\nS_SLOT_POINTER_RESULT_VERIFIER_END\n", path, error, log_buffer);
    require((error == -EINVAL || error == -EACCES) && strstr(log_buffer, expected),
            "stock verifier rejects unsafe pointer transport");
    bpf_object__close(object);
    printf("S_SLOT_POINTER_RESULT_REJECT_PASS case=%s expected_verifier_rejection=1\n", name);
}
static void pointer_result_negative(void)
{
    negative_load("/typed-tail.o", "invalid bpf_context access", "typed-tail");
    negative_load("/pointer-result-negative.o", "is not a scalar", "scalar");
    negative_load("/pointer-return-stack.o", "invalid kptr access", "stack");
    negative_load("/pointer-return-forged.o", "kptr", "forged");
}
static void *owned_hold_thread(void *unused)
{
    (void)unused;
    pin(2);
    struct s_slot_sample request = {.mode = 6};
    require(!ioctl(device, S_SLOT_OWNED_POINTER_CHECK, &request), "held owned return reference");
    return NULL;
}
static pthread_t owned_hold_start(void)
{
    pthread_t thread;
    require(!ioctl(device, S_SLOT_HOLD_ARM), "arm owned hold");
    require(!pthread_create(&thread, NULL, owned_hold_thread, NULL), "owned hold thread");
    uint64_t deadline = now() + 2000000000;
    uint32_t state;
    do {
        require(!ioctl(device, S_SLOT_HOLD_STATE, &state), "owned hold state");
        require(now() < deadline, "owned hold timeout");
    } while (state != 1);
    return thread;
}
static void hold_release(void)
{
    require(!ioctl(device, S_SLOT_HOLD_RELEASE), "release active held call");
}
static void hold_completed(void)
{
    uint32_t state;
    require(!ioctl(device, S_SLOT_HOLD_STATE, &state) && state == 2,
            "held call released before diagnostic timeout");
}
static void *drain_release_thread(void *arg)
{
    pin(3);
    struct s_slot_hold_gate request = {.object = (uintptr_t)arg};
    uint64_t deadline = now() + 2000000000;
    do {
        require(!ioctl(device, S_SLOT_HOLD_GATE, &request), "drain gate state");
        require(now() < deadline, "drain gate timeout");
    } while (!request.closed);
    usleep(200000);
    hold_release();
    return NULL;
}
static pthread_t drain_release_start(uint64_t object)
{
    pthread_t thread;
    require(!pthread_create(&thread, NULL, drain_release_thread,
                            (void *)(uintptr_t)object), "drain release thread");
    return thread;
}
static void nullable_calls(void)
{
    struct provider nullable = load("/nullable.o", 1);
    require(!publish_at(&nullable, S_SLOT_OBJECT + 7, 0, 1), "nullable global publish");
    struct s_slot_sample request = {.mode = 0};
    require(!ioctl(device, S_SLOT_NULLABLE_CHECK, &request), "stock nullable global accepts NULL");
    struct ebpfos_ioc_admission_runtime_info counted = info(&nullable);
    require(counted.invocation_entries == 1000 && !counted.active_invocations,
            "nullable invocation accounting");
    request.mode = 2;
    require(!ioctl(device, S_SLOT_NULLABLE_CHECK, &request), "scalar argument cannot claim NULL contract");
    counted = info(&nullable);
    require(counted.invocation_entries == 1000 && !counted.active_invocations,
            "invalid NULL mask enters no program");
    struct provider nonnull = load("/nonnull.o", 1);
    require(!publish_at(&nonnull, S_SLOT_OBJECT + 7, 1, 2), "nonnull global publish");
    request.mode = 1;
    require(!ioctl(device, S_SLOT_NULLABLE_CHECK, &request), "nonnull replacement rejects NULL before entry");
    counted = info(&nonnull);
    require(counted.invocation_entries == 500 && !counted.active_invocations,
            "only non-null replacement invocations counted");
    struct provider stale = load("/nullable.o", 1);
    require(publish_at(&stale, S_SLOT_OBJECT + 7, 1, 3) == -1 && errno == ESTALE,
            "stale nullable replacement preserves nonnull contract");
    require(!ioctl(device, S_SLOT_NULLABLE_CHECK, &request), "nonnull contract retained after stale publish");
    counted = info(&nonnull);
    require(counted.invocation_entries == 1000 && !counted.active_invocations,
            "rollback nonnull invocation accounting");
    counted = info(&stale);
    require(!counted.invocation_entries && !counted.active_invocations, "stale nullable entry never runs");
    negative_load("/nullable-unchecked.o", "invalid mem access", "nullable-unchecked");
    puts("S_SLOT_NULLABLE_PASS nullable=1000 nonnull=1000 null_rejects=1000 scalar_mask_rejects=1000 rollback=ESTALE active=0");
    struct provider caller = load("/nullable-caller.o", 1);
    require(!publish_at(&caller, S_SLOT_OBJECT + 7, 2, 3), "nullable caller publish");
    request.mode = 3;
    require(!ioctl(device, S_SLOT_NULLABLE_CHECK, &request), "NULL bitmap and full-width caller coexist");
    request.mode = 4;
    require(!ioctl(device, S_SLOT_NULLABLE_CHECK, &request), "missing caller first fault without replay");
    request.mode = 5;
    require(!ioctl(device, S_SLOT_NULLABLE_CHECK, &request), "caller upper bits preserved");
    require(publish_at(&nonnull, S_SLOT_OBJECT + 7, 2, 4) == -1 && errno == ESTALE,
            "stale nonnull replacement preserves nullable caller contract");
    request.mode = 3;
    require(!ioctl(device, S_SLOT_NULLABLE_CHECK, &request), "nullable caller contract after rollback");
    counted = info(&caller);
    require(counted.invocation_entries == 4000 && !counted.active_invocations,
            "nullable caller and fault accounting");
    puts("S_SLOT_NULLABLE_CALLER_PASS native_equal=2000 missing_caller=ENODATA:1000 wrong_upper_bits=EPROTO:1000 rollback=ESTALE entries=4000 active=0 replay=0");
}
static void owned_pointer_calls(void)
{
    const char *paths[] = {"/owned-return.o", "/owned-omit.o", "/owned-fault.o",
        "/owned-recapture.o", "/owned-step.o"};
    for (unsigned mode = 0; mode < 5; mode++) {
        struct provider p = load(paths[mode], 1);
        require(!publish_at(&p, S_SLOT_OBJECT + 5, mode, mode + 1), "owned pointer publish");
        struct s_slot_sample request = {.mode = mode};
        require(!ioctl(device, S_SLOT_OWNED_POINTER_CHECK, &request),
                "owned pointer identity, NULL and balanced native task references");
        struct ebpfos_ioc_admission_runtime_info counted = info(&p);
        require(counted.invocation_entries == 1000 && !counted.active_invocations,
                "owned pointer logical invocation accounting");
        printf("S_SLOT_OWNED_POINTER_PASS mode=%u calls=1000 null_result=1 refcount_balanced=1 active=0 fallbacks=0\n", mode);
    }
    struct provider stale = load("/owned-return.o", 1);
    require(publish_at(&stale, S_SLOT_OBJECT + 5, 4, 6) == -1 && errno == ESTALE,
            "owned pointer stale publication rollback");
    struct s_slot_sample request = {.mode = 4};
    require(!ioctl(device, S_SLOT_OWNED_POINTER_CHECK, &request), "owned step route retained after stale publish");
    struct ebpfos_ioc_admission_runtime_info counted = info(&stale);
    require(!counted.invocation_entries && !counted.active_invocations, "stale owned provider never executes");
    puts("S_SLOT_OWNED_ROLLBACK_PASS calls=1000 epoch=5 stale=ESTALE refcount_balanced=1 active=0");
    struct provider hold = load("/owned-hold.o", 1), next = load("/owned-return.o", 1);
    require(!publish_at(&hold, S_SLOT_OBJECT + 5, 5, 6), "owned hold publish");
    pthread_t thread = owned_hold_start();
    pthread_t release = drain_release_start(S_SLOT_OBJECT + 5);
    struct ebpfos_ioc_root_quiesce quiesce = {.object_id = S_SLOT_OBJECT + 5, .expected_epoch = 6};
    uint64_t start = now();
    require(!ioctl(ctl, EBPFOS_IOC_ROOT_QUIESCE, &quiesce), "owned drain");
    uint64_t drain_ns = now() - start;
    require(!pthread_join(release, NULL), "join owned drain release");
    require(!pthread_join(thread, NULL) && drain_ns > 150000000, "owned held call drains");
    hold_completed();
    request.mode = 6;
    require(ioctl(device, S_SLOT_OWNED_POINTER_CHECK, &request) == -1 && errno == EAGAIN,
            "owned closed gate enters no program");
    require(!ioctl(ctl, EBPFOS_IOC_ROOT_RESUME), "owned gate reopen");
    thread = owned_hold_start();
    uint64_t observed = now();
    require(publish_at(&next, S_SLOT_OBJECT + 5, 5, 7) == -1 && errno == ESTALE,
            "owned active-call stale rollback");
    require(!publish_at(&next, S_SLOT_OBJECT + 5, 6, 7), "owned rebind under held reference");
    counted = info(&hold);
    printf("S_SLOT_OWNED_RETIRE_OBSERVE elapsed_ns=%llu retired=%llu active=%llu entries=%llu\n",
           (unsigned long long)(now() - observed),
           (unsigned long long)counted.retired_epoch,
           (unsigned long long)counted.active_at_publication,
           (unsigned long long)counted.entries_at_publication);
    require(counted.retired_epoch == 7 && counted.active_at_publication == 1 &&
            counted.entries_at_publication == 2, "owned exact retirement observation");
    require(!ioctl(device, S_SLOT_OWNED_POINTER_CHECK, &request), "owned new route identity");
    hold_release();
    require(!pthread_join(thread, NULL), "owned old reference completes");
    hold_completed();
    counted = info(&hold);
    require(counted.invocation_entries == 2 && !counted.active_invocations, "owned old bundle drained");
    printf("S_SLOT_OWNED_LIFECYCLE_PASS epoch=7 old_entries=2 active_at_publication=1 drain_ns=%llu closed=EAGAIN rollback=ESTALE refcount_balanced=1 active=0\n",
           (unsigned long long)drain_ns);
    for (unsigned mode = 7; mode <= 8; mode++) {
        struct provider wrong = load(mode == 7 ? "/owned-wrong-map.o" : "/owned-wrong-map-fault.o", 1);
        require(!publish_at(&wrong, S_SLOT_OBJECT + 5, mode, mode + 1), "wrong-result channel publish");
        request.mode = mode;
        require(!ioctl(device, S_SLOT_OWNED_POINTER_CHECK, &request),
                "wrong-result channel faults, preserves first fault and balances references");
        counted = info(&wrong);
        require(counted.invocation_entries == 1000 && !counted.active_invocations,
                "wrong-result channel invocation accounting");
        printf("S_SLOT_OWNED_CHANNEL_FAULT_PASS mode=%u calls=1000 fault=%s refcount_balanced=1 active=0 fallbacks=0\n",
               mode, mode == 7 ? "EPROTO" : "EIO");
    }
    negative_load("/owned-borrowed.o", "referenced", "owned-borrowed");
    negative_load("/owned-leak.o", "Unreleased reference", "owned-leak");
}
static void linked_samples(struct provider *p)
{
    struct bpf_map *map = bpf_object__find_map_by_name(p->object, "slot_timer");
    require(map != NULL, "linked state map");
    int attached = bpf_raw_tracepoint_open("sys_enter", p->prog);
    require(attached >= 0, "stock linked timer trigger");
    for (unsigned i = 0; i < 33; i++) {
        unsigned key = 0;
        struct s_slot_linked_state ctx = {.seed = UINT64_C(0xfedcba9812345678), .owner_pid = getpid(), .armed = 1};
        require(!bpf_map_update_elem(bpf_map__fd(map), &key, &ctx, BPF_ANY), "arm linked");
        syscall(SYS_getpid);
        require(!bpf_map_lookup_elem(bpf_map__fd(map), &key, &ctx), "read linked");
        require(ctx.runs == 1 && !ctx.armed, "one linked invocation");
        require(ctx.checksum == (uint64_t)s_slot_mix(ctx.seed) * 32, "linked result");
        printf("S_SLOT_SAMPLE mode=linked sample=%u calls=32 ns=%llu checksum=%llu\n",
               i, ctx.ns, ctx.checksum);
    }
    close(attached);
}
static struct s_slot_sample held;
static unsigned hold_mode;
static void *hold_thread(void *unused)
{
    (void)unused;
    pin(2);
    held = call(hold_mode, 1, S_SLOT_HOLD);
    return NULL;
}
static pthread_t hold_start(void)
{
    pthread_t thread;
    require(!ioctl(device, S_SLOT_HOLD_ARM), "arm hold");
    require(!pthread_create(&thread, NULL, hold_thread, NULL), "hold thread");
    uint32_t state = 0;
    uint64_t deadline = now() + 2000000000;
    do {
        require(!ioctl(device, S_SLOT_HOLD_STATE, &state), "hold state");
        require(now() < deadline, "hold timeout");
    } while (state != 1);
    return thread;
}
static struct ebpfos_ioc_admission_runtime_info info(struct provider *p)
{
    struct ebpfos_ioc_admission_runtime_info request = {.admission_fd = p->grant};
    require(!ioctl(ctl, EBPFOS_IOC_ADMISSION_RUNTIME_INFO, &request), "runtime info");
    return request;
}
static pthread_barrier_t parallel_start;
static unsigned parallel_mode;
static void *parallel_thread(void *argument)
{
    unsigned cpu = (unsigned)(uintptr_t)argument;
    pin(cpu);
    int status = pthread_barrier_wait(&parallel_start);
    require(!status || status == PTHREAD_BARRIER_SERIAL_THREAD, "parallel start");
    for (unsigned i = 0; i < 64; i++) {
        unsigned mode = parallel_mode ? parallel_mode : (unsigned[]){2, 3, 6}[i % 3];
        struct s_slot_sample sample = call(mode, 1024, S_SLOT_SAMPLE);
        require(!sample.error && sample.checksum == (uint64_t)s_slot_mix(sample.seed) * 1024,
                "parallel result");
    }
    return NULL;
}
static void parallel(struct provider *p, unsigned mode)
{
    struct ebpfos_ioc_admission_runtime_info before = info(p);
    pthread_t threads[4];
    parallel_mode = mode;
    require(!pthread_barrier_init(&parallel_start, NULL, 4), "parallel barrier");
    for (unsigned cpu = 0; cpu < 4; cpu++)
        require(!pthread_create(&threads[cpu], NULL, parallel_thread, (void *)(uintptr_t)cpu),
                "parallel create");
    for (unsigned cpu = 0; cpu < 4; cpu++)
        require(!pthread_join(threads[cpu], NULL), "parallel join");
    require(!pthread_barrier_destroy(&parallel_start), "parallel barrier destroy");
    struct ebpfos_ioc_admission_runtime_info after = info(p);
    require(!after.active_invocations && after.invocation_entries - before.invocation_entries == 4 * 64 * 1024,
            "exact parallel count");
    printf("S_SLOT_PARALLEL_PASS mode=%s workers=4 calls=262144 active=0 errors=0\n",
           mode ? "native-lease" : "context-slot");
}
struct rebind_caller { unsigned cpu, mode; uint64_t calls; };
static atomic_bool rebind_stop;
static pthread_barrier_t rebind_start;
static void *rebind_thread(void *argument)
{
    struct rebind_caller *caller = argument;
    pin(caller->cpu);
    int status = pthread_barrier_wait(&rebind_start);
    require(!status || status == PTHREAD_BARRIER_SERIAL_THREAD, "rebind barrier");
    do {
        struct s_slot_sample sample = call(caller->mode, 1024, S_SLOT_SAMPLE);
        if (sample.error || sample.checksum != (uint64_t)s_slot_mix(sample.seed) * 1024)
            printf("S_SLOT_RAPID_CALL_FAIL cpu=%u mode=%u error=%d calls=%u checksum=%llu\n",
                caller->cpu, caller->mode, sample.error, sample.calls,
                (unsigned long long)sample.checksum);
        require(!sample.error && sample.checksum == (uint64_t)s_slot_mix(sample.seed) * 1024,
                "rebind native result");
        caller->calls += 1024;
    } while (!atomic_load_explicit(&rebind_stop, memory_order_acquire));
    return NULL;
}
static void context_rebind(bool tracing)
{
    enum { rounds = 8, replacements = 64 };
    const char *path = tracing ? "/typed-scalar.o" : "/provider.o";
    struct provider current = load(path, 1);
    uint64_t epoch = 1, total = 0;
    require(!publish(&current, 0, epoch), "rebind initial publish");
    require(!ioctl(device, S_SLOT_NATIVE_PREPARE), "rebind native entry");
    for (unsigned round = 0; round < rounds; round++) {
        struct provider providers[replacements + 1];
        providers[0] = current;
        uint64_t before = info(&current).invocation_entries;
        for (unsigned i = 1; i <= replacements; i++) providers[i] = load(path, 1);
        struct rebind_caller callers[3] = {{.cpu=0,.mode=tracing ? 6 : 2},
            {.cpu=2,.mode=tracing ? 6 : 3}, {.cpu=3,.mode=6}};
        pthread_t threads[3];
        atomic_store_explicit(&rebind_stop, false, memory_order_relaxed);
        require(!pthread_barrier_init(&rebind_start, NULL, 4), "rebind start");
        for (unsigned i = 0; i < 3; i++)
            require(!pthread_create(&threads[i], NULL, rebind_thread, &callers[i]), "rebind create");
        int status = pthread_barrier_wait(&rebind_start);
        require(!status || status == PTHREAD_BARRIER_SERIAL_THREAD, "publisher barrier");
        for (unsigned i = 1; i <= replacements; i++) {
            require(!publish(&providers[i], epoch, epoch + 1), "rapid context publish");
            epoch++;
        }
        atomic_store_explicit(&rebind_stop, true, memory_order_release);
        uint64_t calls = 0, entries = 0;
        for (unsigned i = 0; i < 3; i++) {
            require(!pthread_join(threads[i], NULL), "rebind join");
            calls += callers[i].calls;
        }
        require(!pthread_barrier_destroy(&rebind_start), "rebind destroy");
        for (unsigned i = 0; i <= replacements; i++) {
            struct ebpfos_ioc_admission_runtime_info state = info(&providers[i]);
            require(!state.active_invocations, "retired context drain");
            entries += state.invocation_entries;
        }
        entries -= before;
        printf("S_SLOT_RAPID_REBIND backend=%s round=%u replacements=%u callers=3 calls=%llu entries=%llu fallbacks=%llu active=0 errors=0\n",
            tracing ? "typed-context" : "raw-context", round, replacements,
            (unsigned long long)calls, (unsigned long long)entries,
            (unsigned long long)(calls - entries));
        require(calls == entries, "publication causes no native fallback");
        total += calls;
        require(publish(&providers[0], epoch - 1, epoch + 1) == -1 && errno == ESTALE,
                "rapid stale publication retains current route");
        current = providers[replacements];
        for (unsigned i = 0; i < replacements; i++) {
            close(providers[i].grant);
            bpf_object__close(providers[i].object);
        }
    }
    uint64_t before = info(&current).invocation_entries;
    struct s_slot_sample sample = call(6, 1000, S_SLOT_SAMPLE);
    require(!sample.error && sample.checksum == (uint64_t)s_slot_mix(sample.seed) * 1000 &&
            info(&current).invocation_entries == before + 1000, "stale rollback native calls");
    require(!ioctl(device, S_SLOT_QUIESCE, &epoch), "rapid current epoch drain");
    before = info(&current).invocation_entries;
    sample = call(6, 1000, S_SLOT_SAMPLE);
    require(!sample.error && sample.checksum == (uint64_t)s_slot_mix(sample.seed) * 1000 &&
            info(&current).invocation_entries == before, "closed native fallback is not compiled");
    require(!ioctl(device, S_SLOT_RESUME), "rapid current epoch resume");
    sample = call(6, 1000, S_SLOT_SAMPLE);
    require(!sample.error && info(&current).invocation_entries == before + 1000 &&
            !info(&current).active_invocations, "resumed native entry");
    printf("S_SLOT_RAPID_REBIND_PASS backend=%s replacements=%u callers=3 calls=%llu ordinary_fallbacks=0 intentional_fallbacks=1000 rollback=ESTALE drain=1 active=0\n",
        tracing ? "typed-context" : "raw-context", rounds * replacements, (unsigned long long)total);
}
static void stages(struct provider *p)
{
    static const char *const names[] = {
        "gate-lookup", "callbacks", "accounting", "step-scope", "jit-return", "callbacks-direct"
    };
    struct ebpfos_ioc_admission_runtime_info before = info(p);
    for (unsigned round = 0; round < 33; round++)
        for (unsigned j = 0; j < 6; j++) {
            unsigned mode = round % 2 ? 5 - j : j;
            struct s_slot_sample sample = call(mode, 1024, S_SLOT_STAGE);
            require(!sample.error && sample.result &&
                    sample.checksum == (uint64_t)sample.result * sample.calls,
                    "stage result");
            if (mode == S_SLOT_STAGE_JIT)
                require(sample.result == s_slot_mix(sample.seed), "stage JIT value");
            else if (mode != S_SLOT_STAGE_GATE)
                require(sample.result == 1, "stage pair value");
            printf("S_SLOT_STAGE mode=%s sample=%u calls=%u ns=%llu checksum=%llu\n",
                   names[mode], round, sample.calls,
                   (unsigned long long)sample.ns, (unsigned long long)sample.checksum);
        }
    struct ebpfos_ioc_admission_runtime_info after = info(p);
    require(!after.active_invocations && after.invocation_entries - before.invocation_entries == 33 * 1024,
            "stage exact accounting");
    printf("S_SLOT_STAGE_PASS acquisitions=33792 active=0 errors=0\n");
}
static void lifecycle(struct provider *p, struct provider *next, unsigned mode, uint64_t base)
{
    hold_mode = mode;
    require(!publish(p, base, base + 1), "hold publish");
    pthread_t thread = hold_start();
    pthread_t release = drain_release_start(S_SLOT_OBJECT);
    uint64_t epoch = base + 1, start = now();
    require(!ioctl(device, S_SLOT_QUIESCE, &epoch), "drain");
    uint64_t drain_ns = now() - start;
    require(!pthread_join(release, NULL), "join drain release");
    require(!pthread_join(thread, NULL), "join drain");
    hold_completed();
    printf("S_SLOT_DRAIN_OBSERVE mode=%u call_ns=%llu drain_ns=%llu error=%d\n",
           mode,(unsigned long long)held.ns,(unsigned long long)drain_ns,held.error);
    require(!held.error && held.result == s_slot_mix(held.seed) && drain_ns > 150000000,
            "drain held call");
    struct s_slot_sample closed = call(mode, 1, S_SLOT_SAMPLE);
    require(mode == 6 ? !closed.error && closed.result == held.result :
            closed.error == -EAGAIN && !closed.checksum, "closed gate");
    if (mode == 6) {
        struct ebpfos_ioc_admission_runtime_info closed_info = info(p);
        require(!closed_info.active_invocations && closed_info.invocation_entries == 1,
                "native thunk fallback executes no program");
    }
    struct s_slot_sample fallback = call(0, 1, S_SLOT_SAMPLE);
    require(!fallback.error && fallback.result == held.result, "native fallback");
    require(!ioctl(device, S_SLOT_RESUME), "resume");
    printf("S_SLOT_DRAIN_PASS mode=%u call_ns=%llu drain_ns=%llu closed=%s fallback_equal=1\n",
           mode, (unsigned long long)held.ns, (unsigned long long)drain_ns,
           mode == 6 ? "native" : "EAGAIN");
    thread = hold_start();
    require(publish(next, 0, base + 2) == -1 && errno == ESTALE, "stale rollback");
    struct ebpfos_ioc_admission_runtime_info before = info(p);
    require(before.active_invocations == 1 && before.invocation_entries == 2 && !before.retired_epoch,
            "rollback preserved live binding");
    require(!publish(next, base + 1, base + 2), "replace during call");
    struct ebpfos_ioc_admission_runtime_info retired = info(p);
    require(retired.retired_epoch == base + 2 && retired.active_at_publication == 1 &&
            retired.entries_at_publication == 2, "exact retirement observation");
    struct s_slot_sample current = call(mode, 1, S_SLOT_SAMPLE);
    require(!current.error && current.result == s_slot_mix(current.seed) + 1, "new binding");
    hold_release();
    require(!pthread_join(thread, NULL) && !held.error && held.result == s_slot_mix(held.seed),
            "old call finishes old body");
    hold_completed();
    struct ebpfos_ioc_admission_runtime_info after = info(p);
    require(!after.active_invocations && after.invocation_entries == 2, "old binding drained");
    printf("S_SLOT_REBIND_PASS mode=%u old_result=%u new_result=%u epoch=%llu old_entries=2 active_at_publication=1 rollback=ESTALE\n",
           mode, held.result, current.result, (unsigned long long)(base + 2));
    /* The direct path's stock callbacks count once with statistics enabled. */
    int stats = bpf_enable_stats(BPF_STATS_RUN_TIME);
    require(stats >= 0, "enable stock statistics");
    struct bpf_prog_info b = {}, a = {};
    uint32_t len = sizeof(b);
    require(!bpf_obj_get_info_by_fd(next->prog, &b, &len), "stats before");
    current = call(mode, 7, S_SLOT_SAMPLE);
    require(!current.error, "stats calls");
    len = sizeof(a);
    require(!bpf_obj_get_info_by_fd(next->prog, &a, &len), "stats after");
    require(a.run_cnt - b.run_cnt == 7, "stock statistics counted once");
    close(stats);
    printf("S_SLOT_STATS_PASS mode=%u calls=7 counted=7\n", mode);
}
static void component_rebind(struct provider *old, struct provider *next)
{
    hold_mode = 4;
    require(!publish(old, 5, 6), "component old publish");
    pthread_t thread = hold_start();
    struct ebpfos_ioc_admission_runtime_info before = info(old);
    require(before.active_invocations == 1 && before.invocation_entries == 1,
            "component old active");
    require(!publish(next, 6, 7), "component live replace");
    struct ebpfos_ioc_admission_runtime_info retired = info(old);
    require(retired.retired_epoch == 7 && retired.active_at_publication == 1 &&
            retired.entries_at_publication == 1, "component retirement observation");
    hold_release();
    require(!pthread_join(thread, NULL) && !held.error, "component old finishes");
    hold_completed();
    uint32_t wanted = s_slot_mix(held.seed);
    wanted += (s_slot_mix(held.seed) + 1) * 31;
    require(held.result == wanted, "each import observes live binding");
    struct ebpfos_ioc_admission_runtime_info drained = info(old), current = info(next);
    require(!drained.active_invocations && drained.invocation_entries == 1 &&
            !current.active_invocations && current.invocation_entries == 31,
            "component exact counts after rebind");
    printf("S_SLOT_COMPONENT_REBIND_PASS old_calls=1 new_calls=31 old_active=0 new_active=0 epoch=7 importer_reloads=0 errors=0\n");
}
static void stepped_calls(void)
{
    /* Reuse P's fixed child fixture, compiled by its actual C++ loop pass.
     * 129 iterations need three bounded JIT entries per logical invocation.
     */
    struct provider stepped = load("/steps.o", 1);
    require(!publish(&stepped, 7, 8), "stepped publish");
    require(scope_info(S_SLOT_OBJECT) == 1, "continuation retains scope");
    for (unsigned mode = 2; mode <= 4; mode++) {
        struct s_slot_sample sample = {.mode = mode, .calls = mode == 4 ? 1 : 3, .seed = 129};
        require(!ioctl(device, S_SLOT_SAMPLE, &sample), "stepped sample");
        uint32_t wanted = 129 * 130 / 2;
        if (mode == 4) wanted *= 32;
        require(!sample.error && sample.result == wanted &&
                sample.checksum == (uint64_t)wanted * sample.calls,
                "stepped final return");
    }
    struct bpf_map *map = bpf_object__find_map_by_name(stepped.object, "counts");
    struct p_step_counts states[4] = {};
    unsigned key = 0;
    require(map && !bpf_map_lookup_elem(bpf_map__fd(map), &key, states), "stepped counts");
    for (unsigned cpu = 0; cpu < 4; cpu++) {
        struct p_step_counts *state = &states[cpu];
        if (cpu == 1)
            require(state->entries == 114 && state->starts == 38 && state->completed == 38 &&
                    state->value == 8385 && !state->cpu_errors && !state->child_errors,
                    "stepped logical accounting");
        else
            require(!state->entries && !state->starts && !state->completed,
                    "stepped CPU pinning");
    }
    struct ebpfos_ioc_admission_runtime_info counts = info(&stepped);
    require(!counts.active_invocations && counts.invocation_entries == 38,
            "stepped invocation lease");
    printf("S_SLOT_STEPS_PASS logical_calls=38 jit_entries=114 active=0 errors=0 nested_child_calls=32\n");
    puts("S_SLOT_SCOPE_PASS ordinary=0 importer=1 stepped=1");
}
static void recursion(void)
{
    struct provider recursive = load("/recursive.o", 1);
    require(!publish_at(&recursive, S_SLOT_OBJECT + 2, 0, 1), "recursive publish");
    struct bpf_prog_info before = {}, after = {};
    uint32_t len = sizeof(before);
    require(!bpf_obj_get_info_by_fd(recursive.prog, &before, &len), "misses before");
    struct s_slot_sample sample = call(5, 7, S_SLOT_SAMPLE);
    require(!sample.error && sample.result == EBUSY && sample.checksum == 7 * EBUSY,
            "stock recursion rejection");
    len = sizeof(after);
    require(!bpf_obj_get_info_by_fd(recursive.prog, &after, &len) &&
            after.recursion_misses - before.recursion_misses == 7, "stock recursion misses");
    struct ebpfos_ioc_admission_runtime_info counts = info(&recursive);
    require(!counts.active_invocations && counts.invocation_entries == 7,
            "rejected recursion has no binding invocation");
    printf("S_SLOT_RECURSION_PASS logical_calls=7 rejected=7 counted_misses=7 active=0 errors=0\n");
}
static void subprogram_steps(void)
{
    struct provider p = load("/step-subprogram.o", 1);
    require(!publish(&p, 8, 9), "subprogram step publish");
    require(scope_info(S_SLOT_OBJECT) == 1, "subprogram retains scope");
    for (unsigned mode = 2; mode <= 4; mode++) {
        struct s_slot_sample sample = call(mode, mode == 4 ? 1 : 3, S_SLOT_SAMPLE);
        uint32_t wanted = s_slot_mix(sample.seed) * (mode == 4 ? 32 : 1);
        require(!sample.error && sample.result == wanted &&
                sample.checksum == (uint64_t)wanted * sample.calls,
                "subprogram continuation value");
    }
    struct bpf_map *map = bpf_object__find_map_by_name(p.object, "slot_step_entries");
    uint64_t entries[4] = {};
    unsigned key = 0;
    require(map && !bpf_map_lookup_elem(bpf_map__fd(map), &key, entries), "subprogram entries");
    for (unsigned cpu = 0; cpu < 4; cpu++)
        require(entries[cpu] == (cpu == 1 ? 76 : 0), "subprogram exact JIT entries");
    struct ebpfos_ioc_admission_runtime_info counts = info(&p);
    require(!counts.active_invocations && counts.invocation_entries == 38,
            "subprogram logical invocation count");
    puts("S_SLOT_SUBPROGRAM_STEPS_PASS logical_calls=38 jit_entries=76 active=0 errors=0 nested_child_calls=32 native_wrapper=1");
}
static void typed_exports(void)
{
    struct provider p = load("/export.o", 1);
    require(!publish(&p, 16, 17), "typed export publish");
    require(!scope_info(S_SLOT_OBJECT), "service-free global export omits result scope");
    struct s_slot_sample s = call(7, 1000, S_SLOT_SAMPLE);
    require(!s.error && s.result == s_slot_mix(s.seed) &&
            s.checksum == (uint64_t)s.result * 1000, "native ABI export result");
    parallel(&p, 7);
    struct ebpfos_ioc_admission_runtime_info before = info(&p);
    s = call(8, 1, S_SLOT_SAMPLE);
    require(s.error == -EPROTOTYPE && !s.checksum, "typed export wrong native target");
    struct ebpfos_ioc_admission_runtime_info after = info(&p);
    require(!after.active_invocations && after.invocation_entries == before.invocation_entries,
            "wrong target executes no program");
    s = call(2, 1, S_SLOT_SAMPLE);
    require(s.error == -EPROTOTYPE && !s.checksum, "context slot rejects typed admission root");
    struct provider parent = load("/typed-scalar.o", 1);
    require(!publish_at(&parent, S_SLOT_CONTEXT_OBJECT, 0, 1), "entry rejection parent publish");
    before = info(&p);
    for (unsigned mode = 0; mode < 3; mode++) {
        for (unsigned round = 0; round < 100; round++) {
            s = (struct s_slot_sample){.mode = mode, .calls = 1,
                .seed = UINT64_C(0xfedcba9812345678), .result = p.prog};
            require(!ioctl(device, S_SLOT_ENTRY_REJECTION, &s), "entry rejection ioctl");
            printf("S_SLOT_ENTRY_REJECTION mode=%u round=%u error=%d result=%u parent_result=%llu\n",
                   mode, round, s.error, s.result, (unsigned long long)s.checksum);
            require(s.error == (mode == 1 ? -EIO : -EPROTOTYPE) && !s.result &&
                    s.checksum == (mode == 2 ? 0 : s_slot_mix(s.seed)),
                    "entry rejection faults child and preserves parent");
            s = call(7, 1, S_SLOT_SAMPLE);
            require(!s.error && s.result == s_slot_mix(s.seed), "fresh lease clears entry fault");
        }
    }
    after = info(&p);
    require(!after.active_invocations && after.invocation_entries == before.invocation_entries + 600,
            "entry rejection child lease accounting");
    after = info(&parent);
    require(!after.active_invocations && after.invocation_entries == 200, "entry rejection parent accounting");
    puts("S_SLOT_ENTRY_REJECTION_PASS mismatched_program=100 first_fault=100 wrong_backend=100 parent_calls=200 fresh_calls=300 active=0 replay=0");
    struct provider fault = load("/export-fault.o", 1);
    require(!publish(&fault, 17, 18), "fault export publish");
    require(scope_info(S_SLOT_OBJECT), "opaque call in global export retains scope");
    s = call(7, 1, S_SLOT_SAMPLE);
    require(s.error == -EIO && s.result == s_slot_mix(s.seed) && !s.checksum,
            "first fault separate from native result");
    after = info(&fault);
    require(!after.active_invocations && after.invocation_entries == 1, "fault releases lease");
    struct provider held_export = load("/export-hold.o", 1), next = load("/export-next.o", 1);
    lifecycle(&held_export, &next, 7, 18);
    puts("S_SLOT_TYPED_EXPORT_PASS native_calls=1000 faults=1 wrong_target=EPROTOTYPE context_root=EPROTOTYPE active=0 replay=0");
    struct provider context = load("/typed-scalar.o", 1);
    require(!publish(&context, 20, 21), "context native entry publish");
    require(scope_info(S_SLOT_OBJECT), "checked context entry retains result scope");
    s = call(7, 1000, S_SLOT_SAMPLE);
    require(!s.error && s.result == s_slot_mix(s.seed) && s.checksum == (uint64_t)s.result * 1000,
            "native lease marshals the checked context root");
    parallel(&context, 7);
    struct provider context_fault = load("/context-fault.o", 1);
    require(!publish(&context_fault, 21, 22), "context fault publish");
    s = call(7, 1, S_SLOT_SAMPLE);
    require(s.error == -EIO && s.result == s_slot_mix(s.seed) && !s.checksum,
            "context fault distinct from result and no replay");
    after = info(&context_fault);
    require(!after.active_invocations && after.invocation_entries == 1, "context fault releases lease");
    struct provider context_hold = load("/context-hold.o", 1), context_next = load("/context-next.o", 1);
    lifecycle(&context_hold, &context_next, 7, 22);
    puts("S_SLOT_CONTEXT_LIFECYCLE_PASS native_calls=1000 fault=EIO gate=EAGAIN epoch=24 active=0 replay=0");
    puts("S_SLOT_TYPED_SCOPE_PASS pure_global=0 opaque_global=1 context=1 active=0");
}
enum { TIMING_ROUNDS = 33, TIMING_REPEATS = 64 };
static void timing_clock(void)
{
    FILE *file = fopen("/sys/devices/system/clocksource/clocksource0/current_clocksource", "r");
    char source[32];
    require(file && fscanf(file, "%31s", source) == 1 && !strcmp(source, "hpet"),
            "HPET remains selected for timing");
    fclose(file);
}
static void timing_sample(const char *name, unsigned mode, unsigned command, unsigned round, unsigned count)
{
    timing_clock();
    uint64_t ns = 0;
    uint64_t durations[TIMING_REPEATS];
    for (unsigned repeat = 0; repeat < TIMING_REPEATS; repeat++) {
        struct s_slot_sample sample = call(mode, count, command);
        require(!sample.error && sample.checksum == (uint64_t)sample.result * count,
                "timing batch result and error");
        if (command == S_SLOT_SAMPLE || mode == S_SLOT_STAGE_JIT)
            require(sample.result == s_slot_mix(sample.seed), "timing native result");
        else if (mode != S_SLOT_STAGE_GATE)
            require(sample.result == 1, "timing stage result");
        durations[repeat] = sample.ns;
        ns += sample.ns;
    }
    timing_clock();
    printf("S_SLOT_SUB_BATCHES mode=%s sample=%u base_calls=%u ns=", name, round, count);
    for (unsigned repeat = 0; repeat < TIMING_REPEATS; repeat++)
        printf("%s%llu", repeat ? "," : "", (unsigned long long)durations[repeat]);
    putchar('\n');
    printf("S_SLOT_BATCH mode=%s sample=%u calls=%u ns=%llu sub_batches=%u base_calls=%u\n",
           name, round, count * TIMING_REPEATS, (unsigned long long)ns,
           TIMING_REPEATS, count);
}
static void timing_linked(void)
{
    struct provider providers[] = {load("/linked-2048.o", 0), load("/linked-4096.o", 0)};
    int maps[2], attached[2];
    for (unsigned i = 0; i < 2; i++) {
        struct bpf_map *map = bpf_object__find_map_by_name(providers[i].object, "slot_timer");
        require(map != NULL, "timing linked map");
        maps[i] = bpf_map__fd(map);
        attached[i] = bpf_raw_tracepoint_open("sys_enter", providers[i].prog);
        require(attached[i] >= 0, "timing linked trigger");
    }
    for (unsigned round = 0; round < TIMING_ROUNDS; round++) {
      for (unsigned pair = 0; pair < 2; pair++) {
        unsigned i = (round % 2 == pair) ? 0 : 1;
        unsigned count = i ? 4096 : 2048;
        unsigned key = 0;
        uint64_t ns = 0;
        uint64_t durations[TIMING_REPEATS];
        timing_clock();
        for (unsigned repeat = 0; repeat < TIMING_REPEATS; repeat++) {
            struct s_slot_linked_state state = {.seed = UINT64_C(0xfedcba9812345678), .owner_pid = getpid(), .armed = 1};
            require(!bpf_map_update_elem(maps[i], &key, &state, BPF_ANY), "timing linked arm");
            syscall(SYS_getpid);
            require(!bpf_map_lookup_elem(maps[i], &key, &state), "timing linked read");
            require(state.runs == 1 && !state.armed &&
                    state.checksum == (uint64_t)s_slot_mix(state.seed) * count, "timing linked result");
            durations[repeat] = state.ns;
            ns += state.ns;
        }
        timing_clock();
        printf("S_SLOT_SUB_BATCHES mode=linked sample=%u base_calls=%u ns=", round, count);
        for (unsigned repeat = 0; repeat < TIMING_REPEATS; repeat++)
            printf("%s%llu", repeat ? "," : "", (unsigned long long)durations[repeat]);
        putchar('\n');
        printf("S_SLOT_BATCH mode=linked sample=%u calls=%u ns=%llu sub_batches=%u base_calls=%u\n",
               round, count * TIMING_REPEATS, (unsigned long long)ns,
               TIMING_REPEATS, count);
      }
    }
    for (unsigned i = 0; i < 2; i++) {
        close(attached[i]);
        bpf_object__close(providers[i].object);
    }
}
static void timing_entry_pair(const char *legacy, const char *null_aware)
{
    for (unsigned round = 0; round < TIMING_ROUNDS; round++) {
        for (unsigned pair = 0; pair < 2; pair++) {
            unsigned count = (round % 2 == pair) ? 2048 : 4096;
            /* Alternate API order as well as batch size, retaining the
             * same published export and epoch for the paired comparison.
             */
            for (unsigned variant = 0; variant < 2; variant++) {
                bool args = (round + pair + variant) % 2;
                timing_sample(args ? null_aware : legacy, args ? 9 : 7,
                              S_SLOT_SAMPLE, round, count);
            }
        }
    }
}
static void timing_native_slot(struct provider *provider, const char *name)
{
    uint64_t before = info(provider).invocation_entries;
    for (unsigned round = 0; round < TIMING_ROUNDS; round++)
        for (unsigned pair = 0; pair < 2; pair++) {
            unsigned count = (round % 2 == pair) ? 2048 : 4096;
            timing_sample(name, 6, S_SLOT_SAMPLE, round, count);
        }
    struct ebpfos_ioc_admission_runtime_info counts = info(provider);
    require(counts.invocation_entries - before == TIMING_ROUNDS * (2048 + 4096) * TIMING_REPEATS &&
            !counts.active_invocations, "native slot timing exact entries");
    printf("S_SLOT_TIMING_COUNTS backend=%s entries=%llu active=0\n", name,
           (unsigned long long)(counts.invocation_entries - before));
}
static void timing_batches(void)
{
    struct provider raw = load("/provider.o", 1);
    require(!publish(&raw, 0, 1), "timing raw publish");
    require(!ioctl(device, S_SLOT_NATIVE_PREPARE), "timing full-signature slot entry");
    const char *names[] = {"gate-lease", "callbacks-indirect", "accounting", "step-scope", "jit", "callbacks-direct"};
    for (unsigned round = 0; round < TIMING_ROUNDS; round++) {
        for (unsigned pair = 0; pair < 2; pair++) {
            unsigned count = (round % 2 == pair) ? 2048 : 4096;
            timing_sample("native", 0, S_SLOT_SAMPLE, round, count);
            for (unsigned stage = 0; stage < 6; stage++)
                timing_sample(names[stage], stage, S_SLOT_STAGE, round, count);
        }
    }
    timing_native_slot(&raw, "native-slot-raw");
    struct provider global = load("/export.o", 1);
    require(!publish(&global, 1, 2), "timing typed export publish");
    printf("S_SLOT_TIMING_SCOPE mode=native-lease-global needed=%d\n", scope_info(S_SLOT_OBJECT));
    timing_entry_pair("native-lease-global", "native-lease-global-args");
    struct ebpfos_ioc_admission_runtime_info counts = info(&global);
    require(counts.invocation_entries == 2 * TIMING_ROUNDS * (2048 + 4096) * TIMING_REPEATS && !counts.active_invocations,
            "timing global lease accounting");
    printf("S_SLOT_TIMING_COUNTS backend=global entries=%llu active=%llu APIs=2\n",
           (unsigned long long)counts.invocation_entries,
           (unsigned long long)counts.active_invocations);
    struct provider context = load("/typed-scalar.o", 1);
    require(!publish(&context, 2, 3), "timing context publish");
    printf("S_SLOT_TIMING_SCOPE mode=native-lease-context needed=%d\n", scope_info(S_SLOT_OBJECT));
    timing_entry_pair("native-lease-context", "native-lease-context-args");
    counts = info(&context);
    require(counts.invocation_entries == 2 * TIMING_ROUNDS * (2048 + 4096) * TIMING_REPEATS && !counts.active_invocations,
            "timing context lease accounting");
    printf("S_SLOT_TIMING_COUNTS backend=context entries=%llu active=%llu APIs=2\n",
           (unsigned long long)counts.invocation_entries,
           (unsigned long long)counts.active_invocations);
    timing_native_slot(&context, "native-slot-context");
    timing_linked();
    puts("S_SLOT_TIMING_PASS failures=0 fallbacks=0 active=0 attach_links_on_entry=0");
}
static uint64_t role_key(unsigned index, unsigned count)
{
    return index ? UINT64_MAX - 2 * (count - index - 1) : 1;
}
static void role_bundles(void)
{
    const unsigned sizes[] = {1, 2, 3, 4, 8, 16, 32, EBPFOS_ROOT_MAX_ROLES};
    const unsigned sub_batches = 64;
    unsigned checks = 0, missing = 0;
    uint64_t total = 0;

    for (unsigned native = 0; native < 2; native++)
        for (unsigned size = 0; size < sizeof(sizes) / sizeof(sizes[0]); size++) {
            unsigned count = sizes[size];
            struct provider providers[EBPFOS_ROOT_MAX_ROLES];
            uint64_t entries[EBPFOS_ROOT_MAX_ROLES] = {};
            uint64_t object = S_SLOT_OBJECT + 100 + native * 16 + size;
            struct ebpfos_ioc_root_publish publish = {
                .version = 1, .object_id = object, .target_epoch = 1, .role_count = count};

            for (unsigned i = 0; i < count; i++) {
                providers[i] = load(native ? "/export.o" : "/provider.o", 1);
                /* Reverse input order: publication must sort unsigned keys. */
                publish.roles[count - i - 1] = (struct ebpfos_ioc_root_role) {
                    .admission_fd = providers[i].grant, .role_type = role_key(i, count)};
            }
            require(!ioctl(ctl, EBPFOS_IOC_ROOT_PUBLISH, &publish), "multi-role publication");
            for (unsigned i = 0; i < count; i++) {
                struct s_slot_roles request = {.object = object, .role = role_key(i, count),
                    .native = native, .calls = 1};
                require(!ioctl(device, S_SLOT_ROLES, &request) && !request.error &&
                    request.checksum == s_slot_mix(UINT64_C(0xfedcba9812345678)),
                    "each multi-role entry result");
                entries[i]++;
                /* Identical bodies cannot hide selecting another role. */
                for (unsigned j = 0; j < count; j++) {
                    struct ebpfos_ioc_admission_runtime_info observed = info(&providers[j]);
                    require(observed.invocation_entries == entries[j] && !observed.active_invocations,
                            "each multi-role binding identity and accounting");
                }
                checks++;
            }
            const uint64_t absent[] = {0, 2, UINT64_MAX - 1};
            for (unsigned i = 0; i < sizeof(absent) / sizeof(absent[0]); i++) {
                struct s_slot_roles request = {.object = object, .role = absent[i],
                    .native = native, .calls = 1};
                require(!ioctl(device, S_SLOT_ROLES, &request) &&
                    request.error == (native ? -EPROTOTYPE : -ENOENT) && !request.checksum,
                    "missing multi-role executes no BPF");
                missing++;
            }
            if (count == 1 || count == EBPFOS_ROOT_MAX_ROLES) {
                unsigned positions[] = {0, count / 2, count - 1};
                unsigned positions_count = count == 1 ? 1 : 3;
                for (unsigned round = 0; round < 33; round++)
                    for (unsigned j = 0; j < positions_count; j++) {
                        unsigned position = positions[round % 2 ? positions_count - 1 - j : j];
                        for (unsigned pair = 0; pair < 2; pair++) {
                            unsigned calls = (round % 2 ? !pair : pair) ? 4096 : 2048;
                            uint64_t sum = 0, durations[64];
                            timing_clock();
                            for (unsigned sub = 0; sub < sub_batches; sub++) {
                                struct s_slot_roles request = {.object = object,
                                    .role = role_key(position, count), .native = native, .calls = calls};
                                require(!ioctl(device, S_SLOT_ROLES, &request) && !request.error &&
                                    request.checksum == (uint64_t)s_slot_mix(UINT64_C(0xfedcba9812345678)) * calls,
                                    "multi-role timed result");
                                durations[sub] = request.ns;
                                sum += request.ns;
                                entries[position] += calls;
                            }
                            timing_clock();
                            printf("S_SLOT_ROLE_BATCH native=%u roles=%u position=%u sample=%u calls=%u ns=%llu sub_batches=%u durations=",
                                native, count, position, round, calls * sub_batches,
                                (unsigned long long)sum, sub_batches);
                            for (unsigned sub = 0; sub < sub_batches; sub++)
                                printf("%s%llu", sub ? "," : "", (unsigned long long)durations[sub]);
                            putchar('\n');
                        }
                    }
            }
            for (unsigned i = 0; i < count; i++) {
                struct ebpfos_ioc_admission_runtime_info observed = info(&providers[i]);
                require(observed.invocation_entries == entries[i] && !observed.active_invocations,
                        "complete multi-role exact accounting");
                total += entries[i];
            }
            if (count == EBPFOS_ROOT_MAX_ROLES) {
                struct provider replacements[EBPFOS_ROOT_MAX_ROLES - 1];

                publish.expected_epoch = 1;
                publish.target_epoch = 2;
                publish.role_count = count - 1;
                for (unsigned i = 0; i < count - 1; i++) {
                    replacements[i] = load(native ? "/export.o" : "/provider.o", 1);
                    publish.roles[i] = (struct ebpfos_ioc_root_role) {
                        .admission_fd = replacements[i].grant, .role_type = role_key(i, count)};
                }
                require(!ioctl(ctl, EBPFOS_IOC_ROOT_PUBLISH, &publish), "replace multi-role bundle");
                for (unsigned i = 0; i < count; i++) {
                    struct s_slot_roles request = {.object = object, .role = role_key(i, count),
                        .native = native, .calls = 1};
                    require(!ioctl(device, S_SLOT_ROLES, &request), "rebound multi-role call");
                    if (i == count - 1) {
                        require(request.error == (native ? -EPROTOTYPE : -ENOENT) && !request.checksum,
                                "removed role cannot enter retired provider");
                        missing++;
                    } else {
                        require(!request.error && request.checksum == s_slot_mix(UINT64_C(0xfedcba9812345678)),
                                "rebound multi-role value");
                        struct ebpfos_ioc_admission_runtime_info observed = info(&replacements[i]);
                        require(observed.invocation_entries == 1 && !observed.active_invocations,
                                "rebound multi-role identity");
                        checks++;
                        total++;
                    }
                }
                for (unsigned i = 0; i < count; i++) {
                    struct ebpfos_ioc_admission_runtime_info observed = info(&providers[i]);
                    require(observed.invocation_entries == entries[i] && !observed.active_invocations,
                            "retired multi-role count unchanged");
                }
                for (unsigned i = 0; i < count - 1; i++) {
                    close(replacements[i].grant);
                    bpf_object__close(replacements[i].object);
                }
                printf("S_SLOT_ROLE_REBIND_PASS native=%u old_roles=64 new_roles=63 epoch=2 retired_entries=0 removed_role_entries=0 active=0\n", native);
            }
            for (unsigned i = 0; i < count; i++) {
                close(providers[i].grant);
                bpf_object__close(providers[i].object);
            }
            printf("S_SLOT_ROLE_BUNDLE_PASS native=%u roles=%u sorted_input=0 epoch=1 missing=3 active=0 errors=0\n",
                   native, count);
        }
    printf("S_SLOT_ROLES_PASS checked_roles=%u missing=%u calls=%llu active=0 failures=0\n",
           checks, missing, (unsigned long long)total);
}

int main(int argc, char **argv)
{
    setbuf(stdout, NULL);
    require(sysconf(_SC_NPROCESSORS_ONLN) == 4, "four vCPUs");
    pin(1);
    ctl = open("/dev/ebpfos", O_RDWR);
    device = open("/dev/s-direct-slot", O_RDWR);
    require(ctl >= 0 && device >= 0, "devices");
    if (argc == 2 && !strcmp(argv[1], "--roles")) {
        role_bundles();
        return 0;
    }
    if (argc == 2 && !strcmp(argv[1], "--timing")) {
        timing_batches();
        return 0;
    }
    if (argc == 2 && (!strcmp(argv[1], "--rebind-raw") || !strcmp(argv[1], "--rebind-context"))) {
        context_rebind(!strcmp(argv[1], "--rebind-context"));
        return 0;
    }
    require(argc == 1, "arguments");
    require(!ioctl(device, S_SLOT_ACCOUNTING_LIMITS), "packed accounting boundaries");
    puts("S_SLOT_ACCOUNTING_LIMITS_PASS states=524288 null=EINVAL retirement=ESHUTDOWN limits=EOVERFLOW paired_exit=1 snapshot=1");
    struct s_slot_sample missing = call(2, 1, S_SLOT_SAMPLE);
    require(missing.error == -ENOENT && !missing.checksum, "unpublished fallback");
    struct provider p = load("/provider.o", 1), linked = load("/linked.o", 0);
    require(!publish(&p, 0, 1), "initial publish");
    require(!ioctl(device, S_SLOT_NATIVE_PREPARE), "prepare BTF native entries");
    model_census(0);
    model_census(1);
    struct provider parent = load("/parent.o", 1);
    require(!publish_at(&parent, S_SLOT_OBJECT + 1, 0, 1), "parent publish");
    require(!scope_info(S_SLOT_OBJECT) && scope_info(S_SLOT_OBJECT + 1),
            "native imports conservatively retain scope");
    samples(); linked_samples(&linked);
    struct ebpfos_ioc_admission_runtime_info counted = info(&p);
    require(!counted.active_invocations && counted.invocation_entries == 33 * 1024 * 4,
            "exact ordinary invocation count");
    printf("S_SLOT_ORDINARY_PASS calls=%llu errors=0\n", (unsigned long long)counted.invocation_entries);
    struct ebpfos_ioc_admission_runtime_info parents = info(&parent);
    require(!parents.active_invocations && parents.invocation_entries == 33 * 32,
            "exact parent invocation count");
    printf("S_SLOT_COMPONENT_PASS parent_calls=%llu child_calls=%u errors=0\n",
           (unsigned long long)parents.invocation_entries, 33 * 32 * 32);
    native_samples("typed-native");
    puts("S_SLOT_RAW_TAIL_PASS initialized_word=11 native_entry=1");
    parallel(&p, 0);
    stages(&p);
    recursion();
    struct provider hold = load("/hold.o", 1), next = load("/next.o", 1);
    lifecycle(&hold, &next, 2, 1);
    struct provider held_borrowed = load("/hold.o", 1), next_borrowed = load("/next.o", 1);
    lifecycle(&held_borrowed, &next_borrowed, 3, 3);
    struct provider old_component = load("/hold.o", 1), next_component = load("/next.o", 1);
    component_rebind(&old_component, &next_component);
    stepped_calls();
    subprogram_steps();
    aggregate_calls();
    pointer_channel_calls();
    pointer_result_negative();
    struct provider zero = load("/typed-zero.o", 1);
    require(!publish_at(&zero,S_SLOT_OBJECT + 8,0,1),"zero-argument context publish");
    require(!ioctl(device,S_SLOT_LEASE_ZERO_CHECK),"zero-argument native lease and metadata");
    counted = info(&zero);
    require(counted.invocation_entries == 1000 && !counted.active_invocations,"zero-argument exact entries");
    puts("S_SLOT_ZERO_PASS compiled=1000 helpers=ip_and_arg_count active=0 fallbacks=0");
    owned_pointer_calls();
    nullable_calls();
    struct provider native_hold = load("/hold.o", 1), native_next = load("/next.o", 1);
    lifecycle(&native_hold, &native_next, 6, 14);
    typed_exports();
    puts("S_SLOT_PASS");
    return 0;
}
