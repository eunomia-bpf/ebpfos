// SPDX-License-Identifier: GPL-2.0-only
// Guest correctness and code readback; intentionally collects no timings.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <vector>
struct Values { uint64_t a,b,low,high; };
static void need(bool ok,const char *what) { if(!ok){perror(what);exit(2);} }
int main(int argc,char **argv) {
    need(argc==3,"object and output prefix");
    need(libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,
         static_cast<bpf_attach_type>(0),nullptr)>=0,"syscall section");
    std::vector<char> log(4<<20);
    LIBBPF_OPTS(bpf_object_open_opts,opts,.kernel_log_buf=log.data(),
                .kernel_log_size=log.size(),.kernel_log_level=2);
    auto *object=bpf_object__open_file(argv[1],&opts);
    need(!libbpf_get_error(object),"open");
    bpf_map *entry;
    bpf_object__for_each_map(entry,object)
        if(bpf_map__is_internal(entry))
            bpf_map__set_map_flags(entry,bpf_map__map_flags(entry)&~BPF_F_MMAPABLE);
    bpf_program *program;
    bpf_object__for_each_program(program,object)bpf_program__set_flags(program,BPF_F_SLEEPABLE);
    int rc=bpf_object__load(object);
    std::ofstream(std::string(argv[2])+".verifier")<<log.data();
    need(rc==0,"ordinary admission");
    auto *map=bpf_object__find_map_by_name(object,".data");
    need(map,"data map");
    int fd=bpf_program__fd(bpf_object__next_program(object,nullptr));
    bpf_prog_info counts{};unsigned size=sizeof(counts);
    need(!bpf_obj_get_info_by_fd(fd,&counts,&size),"counts");
    std::vector<char> jit(counts.jited_prog_len);
    std::vector<bpf_func_info> funcs(counts.nr_func_info);
    std::vector<unsigned> lengths(counts.nr_jited_func_lens);
    std::vector<__u64> addresses(counts.nr_jited_ksyms);
    bpf_prog_info info{};info.jited_prog_len=jit.size();info.jited_prog_insns=(__u64)jit.data();
    info.nr_func_info=funcs.size();info.func_info=(__u64)funcs.data();info.func_info_rec_size=sizeof(bpf_func_info);
    info.nr_jited_func_lens=lengths.size();info.jited_func_lens=(__u64)lengths.data();
    info.nr_jited_ksyms=addresses.size();info.jited_ksyms=(__u64)addresses.data();size=sizeof(info);
    need(!bpf_obj_get_info_by_fd(fd,&info,&size),"JIT");
    std::ofstream(std::string(argv[2])+".jit",std::ios::binary).write(jit.data(),jit.size());
    std::ofstream functions(std::string(argv[2])+".functions.csv");
    functions<<"function,address,offset,bytes\n";
    unsigned offset=0;
    for(unsigned i=0;i<funcs.size();i++) {
        auto *type=btf__type_by_id(bpf_object__btf(object),funcs[i].type_id);
        functions<<btf__name_by_offset(bpf_object__btf(object),type->name_off)<<','<<addresses[i]<<','<<offset<<','<<lengths[i]<<'\n';
        offset+=lengths[i];
    }
    need(offset==jit.size(),"complete JIT");
    std::vector<uint64_t> edges{0,1,2,0xfffffffe,0xffffffff,0x100000000ULL,
        0x100000001ULL,0x7fffffffffffffffULL,0x8000000000000000ULL,~0ULL};
    std::vector<Values> cases;
    for(auto a:edges)for(auto b:edges)cases.push_back({a,b,0,0});
    uint64_t seed=0x12864;
    auto random=[&](){seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;return seed;};
    for(unsigned i=0;i<2000;i++) {
        uint64_t a=random(),b=random();if(i&1){a&=0xffffffff;b&=0xffffffff;}
        cases.push_back({a,b,0,0});
    }
    unsigned key=0;
    std::ofstream results(std::string(argv[2])+".cases.csv");
    results<<"a,b,low,high,expected_low,expected_high,match\n";
    for(auto value:cases) {
        need(!bpf_map_update_elem(bpf_map__fd(map),&key,&value,BPF_ANY),"input");
        LIBBPF_OPTS(bpf_test_run_opts,run);
        need(!bpf_prog_test_run_opts(fd,&run),"execute");
        need(!bpf_map_lookup_elem(bpf_map__fd(map),&key,&value),"output");
        unsigned __int128 exact=(unsigned __int128)value.a*value.b;
        uint64_t low=exact,high=exact>>64;
        bool match=value.low==low&&value.high==high;
        results<<value.a<<','<<value.b<<','<<value.low<<','<<value.high<<','<<low<<','<<high<<','<<match<<'\n';
        need(match,"product mismatch");
    }
    printf("cases=%zu differences=0 JIT_bytes=%u verified=%u; no timings collected\n",
           cases.size(),counts.jited_prog_len,counts.verified_insns);
    bpf_object__close(object);
}
