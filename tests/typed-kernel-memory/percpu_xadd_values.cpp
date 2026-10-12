// SPDX-License-Identifier: GPL-2.0-only
// Exact old-value extension and proof scratch for the GS instruction family.
// Native Linux uses private GS storage. The BPF guest uses the private CPU
// carrier outside the kernel gitlink. No rejected program is executed.
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <initializer_list>
#include <sched.h>
#include <sys/syscall.h>
#include <unistd.h>
#ifdef NATIVE_ORACLE
#include <asm/prctl.h>
#else
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <fstream>
#include <vector>
static bpf_insn I(unsigned c,unsigned d=0,unsigned s=0,short o=0,int v=0) {
    bpf_insn i={};i.code=c;i.dst_reg=d;i.src_reg=s;i.off=o;i.imm=v;return i;
}
static unsigned member(const btf *b,unsigned id,const char *name) {
    auto *t=btf__type_by_id(b,id);
    for(unsigned j=0;j<btf_vlen(t);++j)
        if(!strcmp(btf__name_by_offset(b,btf_members(t)[j].name_off),name))
            return btf_member_bit_offset(t,j)/8;
    return ~0u;
}
static void root(std::vector<bpf_insn> &code,unsigned id) {
    code.push_back(I(BPF_LD|BPF_DW|BPF_IMM,1,BPF_PSEUDO_BTF_ID,0,id));code.push_back(I(0));
}
static void select(std::vector<bpf_insn> &code,unsigned id,unsigned offset) {
    root(code,id);code.push_back(I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_this_cpu_ptr));
    code.push_back(I(BPF_ALU64|BPF_ADD|BPF_K,0,0,0,offset));
}
static int load(unsigned width,btf *image,btf *types,unsigned function) {
    int area=btf__find_by_name_kind(image,"__percpu_area",BTF_KIND_VAR);
    if(area<1)return -1;
    unsigned type=btf__resolve_type(image,btf__type_by_id(image,area)->type);
    unsigned base=member(image,type,"ebpfos_percpu_store_sample");
    const unsigned offsets[]={0,8,9,10,12,16,24};
    const unsigned sizes[]={BPF_DW,BPF_B,BPF_B,BPF_H,BPF_W,BPF_DW,BPF_DW};
    const unsigned bytes[]={8,1,1,2,4,8,8};
    unsigned index=width==8?1:width==16?3:width==32?4:5;
    char name[80];snprintf(name,sizeof(name),"bpf_ebpfos_kop_percpu_area_xadd%u",width);
    int descriptor=btf__find_by_name_kind(image,name,BTF_KIND_FUNC);
    if(descriptor<1||base==~0u)return -1;
    std::vector<bpf_insn> code={I(BPF_ALU64|BPF_MOV|BPF_X,9,1),
        I(BPF_LDX|BPF_DW|BPF_MEM,7,9,40),I(BPF_LDX|BPF_DW|BPF_MEM,8,9,48)};
    select(code,area,base);
    for(unsigned n=0;n<7;++n) {
        unsigned reg=7;
        if(n==0||n==2||n==6) {
            reg=3;code.push_back(I(BPF_LDX|BPF_DW|BPF_MEM,3,9,n==0?56:n==6?64:72));
        }
        code.push_back(I(BPF_STX|sizes[n]|BPF_MEM,0,reg,offsets[n]));
    }
    root(code,area);code.push_back(I(BPF_ALU64|BPF_MOV|BPF_X,2,8));
    unsigned payload=base+offsets[index];
    code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,payload&15,3,(payload>>4)&65535,payload>>20));
    code.push_back(I(BPF_JMP|BPF_CALL,0,4,0,descriptor));
    code.push_back(I(BPF_STX|BPF_DW|BPF_MEM,9,0,176));
    code.push_back(I(BPF_STX|BPF_DW|BPF_MEM,9,6,184));
    code.push_back(I(BPF_STX|BPF_DW|BPF_MEM,9,3,192));
    select(code,area,base);
    for(unsigned n=0;n<7;++n) {
        code.push_back(I(BPF_LDX|sizes[n]|BPF_MEM,3,0,offsets[n]));
        code.push_back(I(BPF_STX|BPF_DW|BPF_MEM,9,3,200+8*n));
    }
    code.push_back(I(BPF_ALU64|BPF_MOV|BPF_K,0));code.push_back(I(BPF_JMP|BPF_EXIT));
    std::vector<bpf_ebpfos_field_access> fields;
    for(unsigned n=0;n<7;++n)fields.push_back({type,base+offsets[n],bytes[n],0});
    std::vector<char> log(4<<20);bpf_func_info info={0,function};bpf_attr attr={};
    attr.prog_type=BPF_PROG_TYPE_SYSCALL;attr.prog_flags=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT;
    attr.prog_btf_fd=btf__fd(types);attr.func_info=(uintptr_t)&info;
    attr.func_info_cnt=1;attr.func_info_rec_size=sizeof(info);
    attr.ebpfos_field_accesses=(uintptr_t)fields.data();attr.ebpfos_field_access_cnt=fields.size();
    attr.insns=(uintptr_t)code.data();attr.insn_cnt=code.size();attr.license=(uintptr_t)"GPL";
    attr.log_buf=(uintptr_t)log.data();attr.log_size=log.size();attr.log_level=2;
    int fd=syscall(__NR_bpf,BPF_PROG_LOAD,&attr,sizeof(attr));
    std::ofstream("/output/raw-xadd"+std::to_string(width)+".verifier")<<log.data();
    return fd;
}
#endif
struct Sample { uint64_t before;uint8_t byte,neighbor;uint16_t half;uint32_t word;uint64_t full,after; };
static_assert(sizeof(Sample)==32);
int main() {
    alignas(8) Sample sample={};
#ifdef NATIVE_ORACLE
    if(syscall(SYS_arch_prctl,ARCH_SET_GS,uintptr_t(&sample)))return 2;
#else
    auto *image=btf__load_vmlinux_btf();auto *types=btf__new_empty();
    if(!image||libbpf_get_error(image)||!types)return 2;
    unsigned integer=btf__add_int(types,"int",4,BTF_INT_SIGNED),ptr=btf__add_ptr(types,0);
    unsigned proto=btf__add_func_proto(types,integer);btf__add_func_param(types,"ctx",ptr);
    unsigned function=btf__add_func(types,"control",BTF_FUNC_GLOBAL,proto);
    if(btf__load_into_kernel(types)<0)return 3;
    int fds[4];unsigned j=0;
    for(unsigned width:{8u,16u,32u,64u})if((fds[j++]=load(width,image,types,function))<0)return 4;
#endif
    unsigned errors=0,cases=0;
    const uint64_t edges[]={0,1,127,128,255,256,32767,32768,65535,65536,0x7fffffff,0x80000000,0xffffffff,0x100000000,~0ULL};
    for(unsigned cpu=0;cpu<4;++cpu) {
        cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(cpu,&mask);if(sched_setaffinity(0,sizeof(mask),&mask))return 5;
        for(unsigned n=0;n<256;++n)for(unsigned index=0;index<4;++index) {
            unsigned width=8u<<index;uint64_t limit=width==64?~0ULL:(1ULL<<width)-1;
            uint64_t initial=n<90?edges[n%15]:0x9e3779b97f4a7c15ULL*(n+cpu*257);
            uint64_t delta=n<90?edges[(n/15+cpu)%15]:0xd6e8feb86659fd93ULL*(n*19+cpu);
            uint64_t before=0x123456789abcdef0ULL^n,after=0xfedcba9876543210ULL^cpu,neighbor=(n^cpu^0xa5)&255;
            sample={before,uint8_t(initial),uint8_t(neighbor),uint16_t(initial),uint32_t(initial),initial,after};
            uint64_t old=initial&limit,sum=old+delta,zero=0;
#ifdef NATIVE_ORACLE
            switch(width) {
            case 8: {uint8_t v=delta;asm volatile("xaddb %0,%%gs:8":"+q"(v)::"memory","cc");old=v;break;}
            case 16:{uint16_t v=delta;asm volatile("xaddw %0,%%gs:10":"+r"(v)::"memory","cc");old=v;break;}
            case 32:{uint32_t v=delta;asm volatile("xaddl %0,%%gs:12":"+r"(v)::"memory","cc");old=v;break;}
            case 64:{uint64_t v=delta;asm volatile("xaddq %0,%%gs:16":"+r"(v)::"memory","cc");old=v;break;}
            }
            sum=old+delta;
#else
            alignas(8) unsigned char frame[304]={};uint64_t input[]={initial,delta,before,after,neighbor};memcpy(frame+40,input,sizeof(input));
            LIBBPF_OPTS(bpf_test_run_opts,run,.ctx_in=frame,.ctx_size_in=sizeof(frame));
            if(bpf_prog_test_run_opts(fds[index],&run)||run.retval)return 6;
            if(memcmp(frame+40,input,sizeof(input)))return 7;
            uint64_t output[10];memcpy(output,frame+176,sizeof(output));
            old=output[0];sum=output[1];zero=output[2];
            sample={output[3],uint8_t(output[4]),uint8_t(output[5]),uint16_t(output[6]),uint32_t(output[7]),output[8],output[9]};
#endif
            Sample expected={before,uint8_t(initial),uint8_t(neighbor),uint16_t(initial),uint32_t(initial),initial,after};
            uint64_t value=(initial+delta)&limit;
            if(width==8)expected.byte=value;else if(width==16)expected.half=value;
            else if(width==32)expected.word=value;else expected.full=value;
            errors+=old!=(initial&limit)||sum!=(initial&limit)+delta||zero||memcmp(&sample,&expected,sizeof(sample));
            printf("RAW,%u,%u,%u,%llu,%llu,%llu,%llu,%u,%u,%u,%u,%llu,%llu\n",cpu,n,width,
                (unsigned long long)old,(unsigned long long)sum,(unsigned long long)zero,(unsigned long long)sample.before,
                sample.byte,sample.neighbor,sample.half,sample.word,(unsigned long long)sample.full,(unsigned long long)sample.after);
            ++cases;
        }
    }
    printf("RAW_COMPLETE cases=%u errors=%u\n",cases,errors);
#ifndef NATIVE_ORACLE
    for(auto fd:fds)close(fd);btf__free(types);btf__free(image);
#endif
    return errors?8:0;
}
