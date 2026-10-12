// SPDX-License-Identifier: GPL-2.0-only
// Each record selects one CPU. Native Linux executes the identical GS read
// against a private template whose selected value is that CPU's number.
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
extern "C" int cpu_number;
#else
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#endif
int main(int argc,char **argv) {
    if(argc!=3)return 2;
#ifndef NATIVE
    std::vector<char> log(8<<20);
    LIBBPF_OPTS(bpf_object_open_opts,opts,.kernel_log_buf=log.data(),
                .kernel_log_size=log.size(),.kernel_log_level=4);
    auto *obj=bpf_object__open_file(argv[1],&opts);
    if(libbpf_get_error(obj))return 3;
    int rc=bpf_object__load(obj);
    std::ofstream("/output/execute.verifier")<<log.data();
    if(rc)return 4;
    auto *prog=bpf_object__find_program_by_name(obj,"__v_scalar_driver");
    if(!prog)return 5;
#endif
    FILE *file=fopen(argv[2],"rb");if(!file)return 6;
    unsigned cases=0;uint64_t data[6],before[6];
    while(fread(data,sizeof(data),1,file)==1) {
        memcpy(before,data,sizeof(data));
        if(data[0]>=4)return 7;
        cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(data[0],&cpus);
        if(sched_setaffinity(0,sizeof(cpus),&cpus))return 8;
#ifdef NATIVE
        int selected=int(data[0]);
        // This is test storage, not a kernel pointer or compiler assertion.
        if(syscall(SYS_arch_prctl,ARCH_SET_GS,
                   uintptr_t(&selected)-uintptr_t(&cpu_number)))return 9;
        if(__v_scalar_driver(data))return 10;
#else
        LIBBPF_OPTS(bpf_test_run_opts,run,.ctx_in=data,.ctx_size_in=sizeof(data));
        rc=bpf_prog_test_run_opts(bpf_program__fd(prog),&run);
        if(rc||run.retval)return 10;
#endif
        if(memcmp(data,before,5*sizeof(uint64_t))||data[5]!=before[0])return 11;
        printf("CPU,%u,%llu,%llu\n",cases,(unsigned long long)before[0],
               (unsigned long long)data[5]);++cases;
    }
    if(ferror(file))return 12;
    printf("CASES %u\n",cases);return 0;
}
