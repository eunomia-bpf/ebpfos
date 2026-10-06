// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/ebpfos.h>
#include <linux/ebpfos_root.h>
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <sched.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include "bridge-fixture.h"
#include "slot-bench.h"

static int ctl, device;
static char log_buffer[4*1024*1024];
static atomic_bool stop_calls;
static pthread_barrier_t start_calls;
struct caller { unsigned cpu, kind; uint64_t calls; };
static void require(int ok, const char *what)
{
    if (!ok) { fprintf(stderr, "S_BRIDGE_FAIL %s errno=%d\n", what, errno); exit(1); }
}
static int load(const char *path)
{
    struct bpf_object *object = bpf_object__open_file(path, NULL);
    require(!libbpf_get_error(object), "ELF open");
    struct bpf_program *program = bpf_object__next_program(object, NULL);
    require(program && !bpf_object__next_program(object, program), "one checked root");
    require(!bpf_program__set_log_buf(program, log_buffer, sizeof(log_buffer)) &&
            !bpf_program__set_log_level(program, 1) && !bpf_program__set_flags(program, 1U << 10), "load options");
    int error = bpf_object__load(object);
    printf("S_BRIDGE_VERIFIER_BEGIN path=%s\n%s\nS_BRIDGE_VERIFIER_END\n", path, log_buffer);
    require(!error, "stock verifier load");
    struct bpf_prog_info info = {};
    uint32_t len = sizeof(info);
    require(!bpf_obj_get_info_by_fd(bpf_program__fd(program), &info, &len) && info.jited_prog_len, "stock JIT");
    printf("S_BRIDGE_ADMITTED path=%s id=%u jit_bytes=%u\n", path, info.id, info.jited_prog_len);
    struct ebpfos_ioc_admission_seal seal = {.map_fd=-1, .admission_fd=-1, .prog_fd=bpf_program__fd(program)};
    memcpy(seal.descriptor.magic, EBPFOS_COMPONENT_DESC_V1_MAGIC, 8);
    seal.descriptor.format_version=1; seal.descriptor.header_size=sizeof(seal.descriptor);
    seal.descriptor.total_size=sizeof(seal.descriptor); seal.descriptor.domain=EBPFOS_COMPONENT_DOMAIN_COMPONENT;
    seal.descriptor.use=12; seal.descriptor.abi_id=UINT64_C(0x454243414c4c0003);
    seal.descriptor.abi_version=1; seal.descriptor.context_size=96; seal.descriptor.prog_type=BPF_PROG_TYPE_TRACING;
    seal.map_count=info.nr_map_ids;
    uint32_t *ids=calloc(seal.map_count ? seal.map_count : 1, sizeof(*ids));
    int *fds=calloc(seal.map_count ? seal.map_count : 1, sizeof(*fds));
    require(ids && fds, "map arrays");
    struct bpf_prog_info maps={.nr_map_ids=seal.map_count, .map_ids=(uintptr_t)ids};
    len=sizeof(maps);
    require(!bpf_obj_get_info_by_fd(bpf_program__fd(program), &maps, &len), "actual program maps");
    for (unsigned i=0; i<seal.map_count; i++) {
        fds[i]=bpf_map_get_fd_by_id(ids[i]); require(fds[i]>=0, "map FD");
    }
    seal.map_fds=(uintptr_t)fds;
    require(!ioctl(ctl, EBPFOS_IOC_ADMISSION_SEAL, &seal), "seal actual maps");
    for (unsigned i=0; i<seal.map_count; i++) close(fds[i]);
    free(ids); free(fds);
    return seal.admission_fd;
}
static struct ebpfos_ioc_admission_runtime_info info(int admission)
{
    struct ebpfos_ioc_admission_runtime_info result={.admission_fd=admission};
    require(!ioctl(ctl, EBPFOS_IOC_ADMISSION_RUNTIME_INFO, &result), "entry accounting");
    return result;
}
static int publish(int admission, unsigned kind, uint64_t role, uint64_t expected, uint64_t target)
{
    struct ebpfos_ioc_root_publish request={.version=1, .object_id=S_BRIDGE_OBJECT+kind,
        .expected_epoch=expected, .target_epoch=target, .role_count=1,
        .roles={{.admission_fd=admission, .role_type=role}}};
    return ioctl(ctl, EBPFOS_IOC_ROOT_PUBLISH, &request);
}
static void check(unsigned kind, unsigned compiled, unsigned fallback)
{
    struct s_bridge_sample before={.kind=kind}, sample={.kind=kind, .calls=1000};
    require(!ioctl(device, S_BRIDGE_STATS, &before), "bridge stats");
    require(!ioctl(device, S_BRIDGE_CHECK, &sample), "native differential ioctl");
    if (sample.mismatches) printf("S_BRIDGE_MISMATCH kind=%u calls=1000 mismatches=%llu\n",
                                kind, (unsigned long long)sample.mismatches);
    require(!sample.mismatches, "native differential");
    require(sample.compiled-before.compiled==compiled && sample.fallback-before.fallback==fallback,
            "compiled and fallback counters");
    printf("S_BRIDGE_COMPARE kind=%u calls=1000 compiled=%u fallback=%u mismatches=0\n", kind, compiled, fallback);
}
static void model_depth(void)
{
    int model_device=open("/dev/s-direct-slot",O_RDWR);
    require(model_device>=0,"model device");
    for (unsigned depth=31;depth<=32;depth++) {
        struct btf *btf=btf__new_empty();
        require(!libbpf_get_error(btf),"depth BTF");
        int integer=btf__add_int(btf,"unsigned long",8,0),type=integer;
        require(integer>0,"depth integer");
        for (unsigned i=0;i<depth;i++) {
            int nested=btf__add_struct(btf,NULL,8);
            require(nested>0 && !btf__add_field(btf,"child",type,0,0),"depth record");
            type=nested;
        }
        int prototype=btf__add_func_proto(btf,integer);
        require(prototype>0 && !btf__add_func_param(btf,"arg",type) &&
                btf__add_func(btf,"s_model_depth",BTF_FUNC_GLOBAL,prototype)>0,"depth prototype");
        require(!btf__load_into_kernel(btf),"stock deep BTF validation");
        struct s_slot_model model={.name="s_model_depth",.btf_fd=btf__fd(btf)};
        require(!ioctl(model_device,S_SLOT_MODEL_FROM_BTF,&model),"depth model");
        require(model.error==(depth==31 ? 0 : -E2BIG),"bounded native type walk");
        printf("S_BRIDGE_MODEL_DEPTH depth=%u stock_btf=accepted model_error=%d\n",depth,model.error);
        btf__free(btf);
    }
    close(model_device);
}
static void model_bitfields(void)
{
    int model_device=open("/dev/s-direct-slot",O_RDWR);
    struct btf *btf=btf__parse("/bitfield-layouts.o",NULL);
    require(model_device>=0 && !libbpf_get_error(btf),"bitfield model inputs");
    require(!btf__load_into_kernel(btf),"stock bitfield BTF validation");
    const char *names[]={"s_bf_natural","s_bf_packed","s_bf_compact",
                         "s_bf_aligned","s_bf_definite_memory",
                         "s_bf_return_natural","s_bf_return_packed",
                         "s_bf_return_compact","s_bf_return_aligned"};
    for (unsigned i=0;i<sizeof(names)/sizeof(names[0]);i++) {
        struct s_slot_model model={.btf_fd=btf__fd(btf)};
        strcpy(model.name,names[i]);
        require(!ioctl(model_device,S_SLOT_MODEL_FROM_BTF,&model),"bitfield model");
        printf("S_BRIDGE_MODEL_BITFIELD name=%s stock_btf=accepted model_error=%d memory=%u\n",
               names[i],model.error,!!(model.arg_flags[1]&4));
        require(model.error==(i<2 || i==5 || i==6 ? -EOPNOTSUPP : 0),"unambiguous bitfield native ABI");
        if (!model.error) require(!!(model.arg_flags[1]&4)==(i==4),"bitfield memory classification");
    }
    const char *aligned_names[]={"s_bf_bytes_natural", "s_bf_bytes_overaligned", "s_bf_bytes_safe",
        "s_bf_bytes_compact", "s_bf_bytes_memory", "s_bf_bytes_return_natural",
        "s_bf_bytes_return_overaligned", "s_bf_bytes_return_safe", "s_bf_bytes_return_compact",
        "s_bf_stack_natural", "s_bf_stack_overaligned", "s_bf_stack_safe"};
    bool valid_alignment=true;
    for (unsigned i=0; i<sizeof(aligned_names)/sizeof(aligned_names[0]); i++) {
        struct s_slot_model model={.btf_fd=btf__fd(btf)};
        strcpy(model.name,aligned_names[i]);
        require(!ioctl(model_device,S_SLOT_MODEL_FROM_BTF,&model),"overaligned record model");
        unsigned argument=i==11 ? 6 : i>=9 ? 7 : 1;
        printf("S_BRIDGE_MODEL_ALIGNMENT name=%s stock_btf=accepted model_error=%d argument=%u memory=%u\n",
               aligned_names[i],model.error,argument,!!(model.arg_flags[argument]&4));
        valid_alignment &= model.error==(i<2 || i==5 || i==6 || i==9 || i==10 ? -EOPNOTSUPP : 0);
        if (!model.error && i<5) valid_alignment &= !!(model.arg_flags[1]&4)==(i==4);
    }
    require(valid_alignment,"unambiguous record alignment ABI");
    btf__free(btf);
    close(model_device);
}
static void clock_check(void)
{
    FILE *file=fopen("/sys/devices/system/clocksource/clocksource0/current_clocksource", "r");
    char source[32];
    require(file && fscanf(file, "%31s", source)==1 && !strcmp(source, "hpet"), "HPET timing");
    fclose(file);
}
static void timing(int admission, unsigned base_kind)
{
    enum { repeats = 64 };
    struct ebpfos_ioc_admission_runtime_info before=info(admission);
    for (unsigned round=0; round<33; round++) for (unsigned pair=0; pair<2; pair++) {
        unsigned count=(round%2==pair) ? 2048 : 4096;
        for (unsigned variant=0; variant<2; variant++) {
            unsigned kind=(round+pair+variant)%2;
            uint64_t ns=0;
            uint64_t durations[repeats];
            clock_check();
            for (unsigned repeat=0; repeat<repeats; repeat++) {
                struct s_bridge_sample sample={.kind=base_kind+kind, .calls=count};
                require(!ioctl(device, S_BRIDGE_TIME, &sample), "timing sample");
                uint64_t expected=(UINT64_C(0xfedcba9812345678)-100)*count+(uint64_t)count*(count-1)/2;
                if (base_kind == 2) {
                    expected=0;
                    for (unsigned i=0;i<count;i++)
                        expected+=i+(UINT64_C(0xfedcba9812345678)+i)*3+(i&255)*7+(uint64_t)i*17*11;
                } else if (base_kind == 4) {
                    expected = UINT64_C(0xfedcba9812345678) * (count / 2);
                }
                require(sample.checksum==expected, "full-width timing checksum");
                durations[repeat]=sample.ns;
                ns+=sample.ns;
            }
            clock_check();
            const char *name=base_kind == 4 ? (kind ? "compiled-pointer" : "native-pointer") :
                   base_kind == 2 ? (kind ? "compiled-packed" : "native-packed") :
                               (kind ? "compiled-bridge" : "native-oracle");
            /* Print only after the full sample; serial output must not sit
             * between the measured sub-batches. Retain pauses, not just sums.
             */
            printf("S_BRIDGE_SUB_BATCHES mode=%s sample=%u base_calls=%u ns=", name, round, count);
            for (unsigned repeat=0; repeat<repeats; repeat++)
                printf("%s%llu", repeat ? "," : "", (unsigned long long)durations[repeat]);
            putchar('\n');
            printf("S_BRIDGE_BATCH mode=%s sample=%u calls=%u ns=%llu sub_batches=%u base_calls=%u\n",
                   name, round, count*repeats, (unsigned long long)ns, repeats, count);
        }
    }
    struct ebpfos_ioc_admission_runtime_info after=info(admission);
    require(after.invocation_entries-before.invocation_entries==33*6144*repeats && !after.active_invocations,
            "timing exact entries");
    printf("S_BRIDGE_TIMING_PASS kind=%u compiled_entries=%u active=0 failures=0\n",base_kind,33*6144*repeats);
}
static void *rebind_caller(void *argument)
{
    struct caller *caller=argument;
    cpu_set_t cpus; CPU_ZERO(&cpus); CPU_SET(caller->cpu, &cpus);
    require(!pthread_setaffinity_np(pthread_self(), sizeof(cpus), &cpus), "rebind caller CPU");
    pthread_barrier_wait(&start_calls);
    do {
        struct s_bridge_sample sample={.kind=caller->kind, .calls=1000};
        require(!ioctl(device, S_BRIDGE_CHECK, &sample) && !sample.mismatches,
                "concurrent rebind differential");
        caller->calls+=sample.calls;
    } while (!atomic_load_explicit(&stop_calls, memory_order_acquire));
    return NULL;
}
static void concurrent_rebind(int initial, uint64_t role, unsigned kind, const char *path)
{
    enum { replacements=128 };
    int admissions[replacements+1]; admissions[0]=initial;
    struct caller callers[2]={{.cpu=2,.kind=kind},{.cpu=3,.kind=kind}};
    pthread_t threads[2];
    struct s_bridge_sample before={.kind=kind}, after={.kind=kind};
    uint64_t initial_entries=info(initial).invocation_entries;
    require(!ioctl(device, S_BRIDGE_STATS, &before), "rebind counters before");
    atomic_store_explicit(&stop_calls, false, memory_order_relaxed);
    require(!pthread_barrier_init(&start_calls, NULL, 3), "caller barrier");
    for (unsigned i=0; i<2; i++)
        require(!pthread_create(&threads[i], NULL, rebind_caller, &callers[i]), "rebind caller");
    pthread_barrier_wait(&start_calls);
    for (unsigned i=1; i<=replacements; i++) {
        admissions[i]=load(path);
        require(!publish(admissions[i], kind, role, i+1, i+2), "concurrent publication");
    }
    atomic_store_explicit(&stop_calls, true, memory_order_release);
    for (unsigned i=0; i<2; i++) require(!pthread_join(threads[i], NULL), "caller join");
    require(!pthread_barrier_destroy(&start_calls), "caller barrier destroy");
    require(!ioctl(device, S_BRIDGE_STATS, &after), "rebind counters after");
    uint64_t entries=0, calls=callers[0].calls+callers[1].calls;
    for (unsigned i=0; i<=replacements; i++) {
        struct ebpfos_ioc_admission_runtime_info counted=info(admissions[i]);
        require(!counted.active_invocations, "rebind active counts");
        if (i<replacements) require(counted.retired_epoch==i+3, "retired rebind epoch");
        else require(!counted.retired_epoch, "current rebind epoch");
        entries+=counted.invocation_entries;
    }
    entries-=initial_entries;
    uint64_t compiled=after.compiled-before.compiled, fallback=after.fallback-before.fallback;
    printf("S_BRIDGE_REBIND kind=%u replacements=%u callers=2 calls=%llu compiled=%llu fallback=%llu entries=%llu mismatches=0 active=0\n",
        kind, replacements, (unsigned long long)calls, (unsigned long long)compiled,
        (unsigned long long)fallback, (unsigned long long)entries);
    require(compiled+fallback==calls && entries==compiled, "exact concurrent accounting");
    require(!fallback, "ordinary rebind fallback");
    puts("S_BRIDGE_REBIND_PASS");
}
int main(int argc, char **argv)
{
    setbuf(stdout, NULL); require(argc==5, "usage SCALAR_ROLE POINTER_ROLE PACKED_ROLE MIXED_ROLE");
    require(sysconf(_SC_NPROCESSORS_ONLN)==4, "four vCPUs");
    cpu_set_t cpus; CPU_ZERO(&cpus); CPU_SET(1, &cpus);
    require(!sched_setaffinity(0, sizeof(cpus), &cpus), "CPU pin");
    ctl=open("/dev/ebpfos", O_RDWR); device=open("/dev/s-compiled-bridge", O_RDWR);
    require(ctl>=0 && device>=0, "devices");
    model_depth();
    model_bitfields();
    uint64_t roles[]={strtoull(argv[1], NULL, 10), strtoull(argv[2], NULL, 10),
                      strtoull(argv[3], NULL, 10), strtoull(argv[4], NULL, 10)};
    const char *paths[]={"/bridge-scalar.o", "/bridge-pointer.o", "/bridge-packed.o", "/bridge-mixed.o"};
    int first[4], next[4];
    for (unsigned kind=0; kind<4; kind++) {
        unsigned shape=kind>=2 ? kind+1 : kind;
        check(shape, 0, 1000);
        first[kind]=load(paths[kind]);
        require(!publish(first[kind], kind, roles[kind], 0, 1), "initial publish");
        struct s_bridge_sample select={.kind=shape};
        require(!ioctl(device, S_BRIDGE_BIND, &select), "bind generated storage");
        check(shape, 1000, 0);
        struct ebpfos_ioc_admission_runtime_info counted=info(first[kind]);
        require(counted.invocation_entries==1000 && !counted.active_invocations, "initial accounting");
        struct ebpfos_ioc_root_quiesce quiesce={.object_id=S_BRIDGE_OBJECT+kind, .expected_epoch=1};
        require(!ioctl(ctl, EBPFOS_IOC_ROOT_QUIESCE, &quiesce), "drain generated bridge");
        check(shape, 0, 1000);
        require(!ioctl(ctl, EBPFOS_IOC_ROOT_RESUME), "resume generated bridge");
        check(shape, 1000, 0);
        next[kind]=load(paths[kind]);
        require(publish(next[kind], kind, roles[kind], 0, 2)==-1 && errno==ESTALE, "stale rollback");
        check(shape, 1000, 0);
        require(!publish(next[kind], kind, roles[kind], 1, 2), "atomic rebind");
        check(shape, 1000, 0);
        counted=info(first[kind]);
        require(counted.invocation_entries==3000 && !counted.active_invocations && counted.retired_epoch==2,
                "old epoch accounting");
        counted=info(next[kind]);
        require(counted.invocation_entries==1000 && !counted.active_invocations, "new epoch accounting");
    }
    /* The compiler preserves the native nullable parameter contract. A
     * checked context root therefore handles NULL without native fallback.
     */
    check(2, 1000, 0);
    require(info(next[1]).invocation_entries==2000, "NULL compiled entry accounting");
    puts("S_BRIDGE_PASS fixtures=4 composed=4 exercised=4 ordinary_compiled=17000 ordinary_fallbacks=0 intentional_fallbacks=8000 mismatches=0 drain=1 rebind=1 rollback=ESTALE active=0 attach_links=0 cohort_gain=0");
    timing(next[0],0);
    timing(next[2],2);
    timing(next[1],4);
    concurrent_rebind(next[0], roles[0], 0, paths[0]);
    concurrent_rebind(next[1], roles[1], 1, paths[1]);
    return 0;
}
