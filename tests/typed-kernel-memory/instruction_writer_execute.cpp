// SPDX-License-Identifier: GPL-2.0-only
// Separate native Linux and L1 guests execute the same source function.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <sched.h>
struct instruction_io { unsigned long seed;unsigned before,inside,restored,errors;unsigned long reserved[5]; };
static_assert(sizeof(instruction_io)==64);
#ifdef NATIVE_ORACLE
#include <sys/syscall.h>
#include <unistd.h>
#include <asm/prctl.h>
extern "C" unsigned store_test(instruction_io *);
extern "C" { void *current_task; }
#else
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <fstream>
#include <vector>
#include "../../tools/componentizer/idioms/field_authority.h"
struct Fields { const btf *types=nullptr;ebpfos_field_authority *table=nullptr; };
static int prepare(bpf_program *,bpf_prog_load_opts *opts,long cookie) {
    auto *f=reinterpret_cast<Fields *>(cookie);opts->prog_flags|=BPF_F_SLEEPABLE;
    return ebpfos_field_authority_prepare(f->types,opts,f->table);
}
#endif
int main(int argc,char **argv) {
#ifdef NATIVE_ORACLE
    // A private Linux userspace GS area, with the same pointer-slot instruction.
    // This is an instruction-family oracle, not native kernel fault handling.
    alignas(8) unsigned char task[TASK_FIELD_OFFSET+4]={};
    void *slot=task;
    uintptr_t base=uintptr_t(&slot)-uintptr_t(&current_task);
    if(syscall(SYS_arch_prctl,ARCH_SET_GS,base))return 2;
#else
    if(argc!=3)return 2;
    Fields fields;if(ebpfos_field_authority_open(argv[2],&fields.table))return 3;
    LIBBPF_OPTS(libbpf_prog_handler_opts,h,.cookie=reinterpret_cast<long>(&fields),.prog_prepare_load_fn=prepare);
    int handler=libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&h);
    if(handler<0)return 3;
    std::vector<char> log(8<<20);
    LIBBPF_OPTS(bpf_object_open_opts,opts,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=2);
    auto *object=bpf_object__open_file(argv[1],&opts);
    if(!object||libbpf_get_error(object))return 4;
    #ifdef SOURCE_BINDING_CONTROL
    bpf_map *map;
    bpf_object__for_each_map(map,object) {
        if(bpf_map__is_internal(map) &&
           bpf_map__set_map_flags(map,bpf_map__map_flags(map)&~BPF_F_MMAPABLE))return 4;
    }
#endif
    fields.types=bpf_object__btf(object);int rc=bpf_object__load(object);
    std::ofstream("/output/instruction.verifier")<<log.data();
    if(rc)return 5;
    auto *program=bpf_object__find_program_by_name(object,"__wk_load_test");
    if(!program)return 6;
#ifndef SOURCE_BINDING_CONTROL
    if(bpf_object__next_map(object,nullptr))return 6;
#endif
    bpf_prog_info info={};unsigned size=sizeof(info);
    if(bpf_obj_get_info_by_fd(bpf_program__fd(program),&info,&size)||!info.jited_prog_len)return 7;
    std::vector<bpf_func_info> functions(info.nr_func_info);
    std::vector<char> machine(info.jited_prog_len);
    info={};info.nr_func_info=functions.size();info.func_info=(uintptr_t)functions.data();
    info.func_info_rec_size=sizeof(bpf_func_info);info.jited_prog_len=machine.size();info.jited_prog_insns=(uintptr_t)machine.data();
    if(bpf_obj_get_info_by_fd(bpf_program__fd(program),&info,&size))return 7;
    bool independent=false;
    for(auto f:functions) {
        auto *t=btf__type_by_id(fields.types,f.type_id);
        if(t&&btf_is_func(t)&&btf_vlen(t)==BTF_FUNC_GLOBAL) {
            const char *name=btf__name_by_offset(fields.types,t->name_off);
            independent|=!strcmp(name,"store_test")||!strcmp(name,"__wk_btf_73746f72655f74657374");
        }
    }
    if(!independent)return 8;
    std::ofstream jit("/output/instruction.jit",std::ios::binary);jit.write(machine.data(),machine.size());
#endif
    puts("cpu,case,return,before,inside,restored,errors,reserved");
    for(unsigned cpu=0;cpu<4;++cpu) {
        cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(cpu,&mask);
        if(sched_setaffinity(0,sizeof(mask),&mask))return 9;
        for(unsigned n=0;n<256;++n) {
            instruction_io io={};io.seed=(uint64_t(cpu)<<40)|(uint64_t(n)*0x102030405ULL);
            for(unsigned j=0;j<5;++j)io.reserved[j]=io.seed^(0xfedcba9876543210ULL+j);
            auto input=io;unsigned answer;
#ifdef NATIVE_ORACLE
            answer=store_test(&io);
#else
            alignas(8) unsigned char frame[304]={};memcpy(frame+40,&io,64);
            LIBBPF_OPTS(bpf_test_run_opts,run,.ctx_in=frame,.ctx_size_in=sizeof(frame));
            if(bpf_prog_test_run_opts(bpf_program__fd(program),&run))return 10;
            answer=run.retval;memcpy(&io,frame+176,64);
#endif
            unsigned errors=io.errors+(io.seed!=input.seed)+(memcmp(io.reserved,input.reserved,sizeof(io.reserved))!=0);
            errors+=(io.before!=0)+(io.inside!=1)+(io.restored!=0)+(answer!=(unsigned(io.seed)^1));
            printf("%u,%u,%u,%u,%u,%u,%u,%lu\n",cpu,n,answer,io.before,io.inside,io.restored,errors,io.reserved[0]);
            if(errors)return 11;
        }
    }
    return 0;
}
