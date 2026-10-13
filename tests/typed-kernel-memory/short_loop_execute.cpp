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
struct Input { int64_t inactive,active;uint32_t index,result;uint64_t prefix,left,right; };
#ifdef NATIVE
extern "C" void compare_complete(Input *);
#endif
static uint64_t random_word(uint64_t &s) { s^=s<<13;s^=s>>7;s^=s<<17;return s; }
static uint64_t root(uint64_t x) {
 uint64_t bit=1ULL<<62,answer=0;
 while(bit>x)bit>>=2;
 while(bit){if(x>=answer+bit){x-=answer+bit;answer=(answer>>1)+bit;}else answer>>=1;bit>>=2;}
 return answer;
}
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
    auto *program=bpf_object__find_program_by_name(object,"short_loop_entry");
    if (!program) return 4;
    int fd=bpf_program__fd(program),mapfd=-1,offset=-1;
    printf("PROGRAM,fd,%d,type,%d\n",fd,bpf_program__type(program));
    unsigned bytes=0;bpf_map *map;
    bpf_object__for_each_map(map,object)if(strstr(bpf_map__name(map),".bss")){
        mapfd=bpf_map__fd(map);bytes=bpf_map__value_size(map);
    }
    const btf *types=bpf_object__btf(object);
    int var=btf__find_by_name_kind(types,"short_loop_input",BTF_KIND_VAR);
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
    const int64_t values[]={0,1,2,262143,262144,262145,524288,1048576,112589990789120LL,0x7fffffffffffffffLL,-1,-2,(-0x7fffffffffffffffLL-1)};
    for(unsigned i=0;i<2048;++i) {
        Input input={};input.index=i%60;input.prefix=i*17;
        input.inactive=i<169?values[i/13]:int64_t(random_word(state));
        input.active=i<169?values[i%13]:int64_t(random_word(state));
        input.left=0x123456789abcdef0ULL;input.right=0xfedcba9876543210ULL;
        Input expected=input;expected.prefix++;
        uint64_t inactive=input.inactive<0?0:uint64_t(input.inactive),active=input.active<0?0:uint64_t(input.active);
        uint64_t sum=inactive+active,ratio=sum<262144?1:root(10*(sum>>18));
        expected.result=uint64_t(inactive*ratio)<active;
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
        printf("RESULT,%u,%lld,%lld,%u,%u,%llu,%llu,%llu\n",i,
            (long long)input.inactive,(long long)input.active,input.index,input.result,
            (unsigned long long)input.prefix,(unsigned long long)input.left,(unsigned long long)input.right);
    }
    puts("COMPLETED,2048,errors,0");
#ifndef NATIVE
    bpf_object__close(object);
#endif
    return 0;
}
