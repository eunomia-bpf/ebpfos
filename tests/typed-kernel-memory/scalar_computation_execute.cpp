// SPDX-License-Identifier: GPL-2.0-only
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>
#ifndef NATIVE
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <linux/btf.h>
#include <fstream>
#else
extern "C" uint64_t scalar_wide(uint64_t),scalar_loaded(uint64_t),scalar_opaque(uint64_t);
extern "C" uint32_t scalar_narrow(uint32_t);
extern "C" uint64_t scalar_two_roots(uint64_t,uint64_t);
extern "C" volatile uint64_t scalar_observed,scalar_seen;
#endif
struct Input { uint64_t word,other,observed,seen,wide,narrow,loaded,two,opaque,left,right; };
static unsigned highest(uint64_t value) { unsigned n=0;while(value>1){++n;value>>=1;}return n; }
static uint64_t random_word(uint64_t &state) {state^=state<<13;state^=state>>7;state^=state<<17;return state;}
int main(int argc,char **argv)
{
    if(argc!=2)return 2;
#ifndef NATIVE
    std::vector<char> log(8<<20);
    bpf_object_open_opts options={};options.sz=sizeof(options);options.kernel_log_buf=log.data();
    options.kernel_log_size=log.size();options.kernel_log_level=2;
    auto *object=bpf_object__open_file(argv[1],&options);int error=libbpf_get_error(object);
    if(!error)error=bpf_object__load(object);
    std::ofstream("/output/verifier.log")<<log.data();
    if(error){printf("LOAD_FAILED %d\n",error);return 3;}
    int fd=bpf_program__fd(bpf_object__next_program(object,nullptr)),mapfd=-1,offset=-1;
    unsigned bytes=0;bpf_map *map;
    bpf_object__for_each_map(map,object)if(strstr(bpf_map__name(map),".bss")){
        mapfd=bpf_map__fd(map);bytes=bpf_map__value_size(map);
    }
    const btf *types=bpf_object__btf(object);
    int var=btf__find_by_name_kind(types,"scalar_input",BTF_KIND_VAR);
    int section=btf__find_by_name_kind(types,".bss",BTF_KIND_DATASEC);
    if(var>=0 && section>=0){auto *type=btf__type_by_id(types,section);auto *items=btf_var_secinfos(type);
        for(unsigned i=0;i<btf_vlen(type);++i)if(items[i].type==unsigned(var))offset=items[i].offset;
    }
    if(mapfd<0 || offset<0 || unsigned(offset+sizeof(Input))>bytes)return 4;
    std::vector<unsigned char> image(bytes);unsigned key=0;
#else
    (void)argv;
#endif
    uint64_t state=0x7127345abcdef191ULL;
    for(unsigned i=0;i<1219;++i){
        Input input={};input.word=i==0?0:i==1?1:i==2?~0ULL:
            i<195?(1ULL<<((i-3)/3))+((i-3)%3)-1:random_word(state);
        input.other=random_word(state);input.observed=random_word(state);
        input.seen=~0ULL-i*37;input.left=0x123456789abcdef0ULL;input.right=0xfedcba9876543210ULL;
        Input expected=input;expected.seen+=5;
        unsigned wide=highest(input.word),narrow=highest(uint32_t(input.word));
        unsigned loaded=highest(input.observed),two=highest(input.word^input.other);
        expected.wide=wide^(input.word>>wide);
        expected.narrow=uint32_t(narrow^(uint32_t(input.word)>>narrow));
        expected.loaded=loaded^(input.word>>loaded);expected.two=two^(input.word>>two);
        expected.opaque=input.word>>(input.word&63);
#ifdef NATIVE
        scalar_observed=input.observed;scalar_seen=input.seen;
        input.wide=scalar_wide(input.word);input.narrow=scalar_narrow(input.word);
        input.loaded=scalar_loaded(input.word);input.two=scalar_two_roots(input.word,input.other);
        input.opaque=scalar_opaque(input.word);input.seen=scalar_seen;
#else
        memcpy(image.data()+offset,&input,sizeof(input));
        if(bpf_map_update_elem(mapfd,&key,image.data(),BPF_ANY))return 5;
        unsigned char context[64]={};bpf_test_run_opts test={};test.sz=sizeof(test);
        test.ctx_in=context;test.ctx_size_in=sizeof(context);
        if(bpf_prog_test_run_opts(fd,&test) || test.retval || bpf_map_lookup_elem(mapfd,&key,image.data()))return 6;
        memcpy(&input,image.data()+offset,sizeof(input));
#endif
        if(memcmp(&input,&expected,sizeof(input))){printf("MISMATCH,%u\n",i);return 7;}
        printf("RESULT,%u,%llu,%llu,%llu,%llu,%llu,%llu\n",i,(unsigned long long)input.wide,
            (unsigned long long)input.narrow,(unsigned long long)input.loaded,(unsigned long long)input.two,
            (unsigned long long)input.opaque,(unsigned long long)input.seen);
    }
    printf("COMPLETED,1219,errors,0\n");
#ifndef NATIVE
    bpf_object__close(object);
#endif
    return 0;
}
