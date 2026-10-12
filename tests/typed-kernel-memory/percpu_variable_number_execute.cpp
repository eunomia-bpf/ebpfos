// SPDX-License-Identifier: GPL-2.0-only
// The source's zero-index branch must precede selection. Native GS names a
// private word; the BPF arm reads the original, read-only Linux CPU-number slot.
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <vector>
#include <sched.h>
#include <unistd.h>
#include <sys/syscall.h>
#ifdef NATIVE
#include <asm/prctl.h>
extern "C" int __v_scalar_driver(void *);
extern "C" char __percpu_area[];
#else
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#endif
int main(int argc, char **argv) {
    if (argc!=3) return 2;
#ifndef NATIVE
    std::vector<char> log(8<<20);
    LIBBPF_OPTS(bpf_object_open_opts, opts, .kernel_log_buf=log.data(),
                .kernel_log_size=log.size(), .kernel_log_level=4);
    auto *object=bpf_object__open_file(argv[1], &opts);
    if (libbpf_get_error(object)) return 3;
    int rc=bpf_object__load(object);
    std::ofstream("/output/execute.verifier")<<log.data();
    if (rc) return 4;
    auto *program=bpf_object__find_program_by_name(object, "__v_scalar_driver");
    if (!program) return 5;
#endif
    FILE *file=fopen(argv[2], "rb");
    if (!file) return 6;
    unsigned cases=0; uint64_t data[6], before[6];
    while (fread(data, sizeof(data), 1, file)==1) {
        memcpy(before, data, sizeof(data));
        if (data[0]>=4) return 7;
        cpu_set_t cpus; CPU_ZERO(&cpus); CPU_SET(data[0], &cpus);
        if (sched_setaffinity(0, sizeof(cpus), &cpus)) return 8;
#ifdef NATIVE
        int selected=int(data[0]);
        if (syscall(SYS_arch_prctl, ARCH_SET_GS,
            uintptr_t(&selected)-uintptr_t(__percpu_area)-CPU_SLOT_OFFSET)) return 9;
        if (__v_scalar_driver(data)) return 10;
#else
        LIBBPF_OPTS(bpf_test_run_opts, run, .ctx_in=data, .ctx_size_in=sizeof(data));
        if (bpf_prog_test_run_opts(bpf_program__fd(program), &run) || run.retval) return 10;
#endif
        uint64_t expected=(before[1]&1) ? ~uint64_t(0) : before[0];
        if (memcmp(data, before, 5*sizeof(uint64_t)) || data[5]!=expected) return 11;
        printf("CPU,%u,%llu,%llu,%llu\n", cases, (unsigned long long)before[0],
               (unsigned long long)(before[1]&1), (unsigned long long)data[5]);
        ++cases;
    }
    if (ferror(file)) return 12;
    printf("CASES %u\n", cases);
    return 0;
}
