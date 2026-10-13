// SPDX-License-Identifier: GPL-2.0-only
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <cerrno>
#include <vector>
#ifndef NATIVE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <linux/btf.h>
#include <fstream>
#endif
struct Input { uint64_t words[1024],n,start,clump,result[2],prefix,left,right; };
#ifdef NATIVE
extern "C" void compare_complete(Input *);
#endif
static uint64_t random_word(uint64_t &s) { s^=s<<13;s^=s>>7;s^=s<<17;return s; }
int main(int argc,char **argv) {
    if (argc!=2) return 2;
#ifndef NATIVE
    std::vector<char> log(8<<20);
    bpf_object_open_opts options={};options.sz=sizeof(options);options.kernel_log_buf=log.data();
    options.kernel_log_size=log.size();options.kernel_log_level=1;
    auto *object=bpf_object__open_file(argv[1],&options);int error=libbpf_get_error(object);
    if (!error) error=bpf_object__load(object);
    std::ofstream("/output/verifier.log")<<log.data();
    if (error) {printf("LOAD_FAILED %d\n",error);return 3;}
    auto *program=bpf_object__find_program_by_name(object,"periodic_bitmap_entry");
    if (!program) return 4;
    int fd=bpf_program__fd(program),mapfd=-1,offset=-1;
    printf("PROGRAM,fd,%d,type,%d\n",fd,bpf_program__type(program));
    unsigned bytes=0;bpf_map *map;
    bpf_object__for_each_map(map,object)if(strstr(bpf_map__name(map),".bss")){
        mapfd=bpf_map__fd(map);bytes=bpf_map__value_size(map);
    }
    const btf *types=bpf_object__btf(object);
    int var=btf__find_by_name_kind(types,"periodic_bitmap_input",BTF_KIND_VAR);
    int section=btf__find_by_name_kind(types,".bss",BTF_KIND_DATASEC);
    if (var>=0 && section>=0) {auto *type=btf__type_by_id(types,section);auto *items=btf_var_secinfos(type);
        for (unsigned i=0;i<btf_vlen(type);++i)if(items[i].type==unsigned(var))offset=items[i].offset;
    }
    if (mapfd<0 || offset<0 || unsigned(offset+sizeof(Input))>bytes)return 4;
    std::vector<unsigned char> image(bytes);unsigned key=0;
#else
    (void)argv;
#endif
    uint64_t state=0x456123abcd761234ULL;
    const uint64_t limits[]={0,1,63,64,65,235,1024,65536,~0ULL};
    for(unsigned i=0;i<2048;++i) {
        Input input={};input.n=limits[i%9];
        input.start=i%11==0?~0ULL:random_word(state)%1100;
        input.clump=0xa5a5a5a5a5a5a5a5ULL;input.prefix=i*17;
        input.left=0x123456789abcdef0ULL;input.right=0xfedcba9876543210ULL;
        for(unsigned j=0;j<1024;++j)input.words[j]=i%4==0?0:i%4==1?~0ULL:random_word(state);
        if(i%4==2 || (input.n==~0ULL && input.start!=~0ULL)) {
            memset(input.words,0,sizeof(input.words));
            uint64_t bit=input.start+(random_word(state)%1024);
            if(bit<65536)input.words[bit/64]=1ULL<<(bit%64);
        }
        Input expected=input;expected.prefix++;
        uint64_t bit=input.start;
        while(bit<input.n && bit<65536 && !(input.words[bit/64]&(1ULL<<(bit%64))))++bit;
        if(bit==65536 && bit<input.n)return 8; // Invalid unbacked test input.
        if(bit>=input.n)bit=input.n;
        expected.result[0]=bit;
        expected.result[1]=bit<input.n?bit&~7ULL:input.n;
        if(bit<input.n)expected.clump=(input.words[bit/64]>>(bit%64&~7ULL))&255;
#ifdef NATIVE
        compare_complete(&input);
#else
        memcpy(image.data()+offset,&input,sizeof(input));
        if (bpf_map_update_elem(mapfd,&key,image.data(),BPF_ANY))return 5;
        unsigned char context[64]={};bpf_test_run_opts test={};test.sz=sizeof(test);
        test.ctx_in=context;test.ctx_size_in=sizeof(context);
        int run=bpf_prog_test_run_opts(fd,&test);
        if (run || test.retval) {
            printf("EXECUTION_FAILED,%u,rc,%d,errno,%d,retval,%u\n",i,run,errno,test.retval);return 6;
        }
        if (bpf_map_lookup_elem(mapfd,&key,image.data())) {
            printf("LOOKUP_FAILED,%u,errno,%d\n",i,errno);return 6;
        }
        memcpy(&input,image.data()+offset,sizeof(input));
#endif
        if (memcmp(&input,&expected,sizeof(input))) {printf("MISMATCH,%u\n",i);return 7;}
        printf("RESULT,%u,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu\n",i,
            (unsigned long long)input.n,(unsigned long long)input.start,
            (unsigned long long)input.result[0],(unsigned long long)input.result[1],
            (unsigned long long)input.clump,(unsigned long long)input.prefix,
            (unsigned long long)input.left,(unsigned long long)input.right);
    }
    puts("COMPLETED,2048,errors,0");
#ifndef NATIVE
    bpf_object__close(object);
#endif
    return 0;
}
