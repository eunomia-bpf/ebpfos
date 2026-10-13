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
struct Input { unsigned char a[512],b[512]; uint64_t length,a_offset,b_offset,nulls,prefix; int32_t result; uint32_t padding; uint64_t left,right; };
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
    auto *program=bpf_object__find_program_by_name(object,"multiple_loop_entry");
    if (!program) return 4;
    int fd=bpf_program__fd(program),mapfd=-1,offset=-1;
    printf("PROGRAM,fd,%d,type,%d\n",fd,bpf_program__type(program));
    unsigned bytes=0;bpf_map *map;
    bpf_object__for_each_map(map,object)if(strstr(bpf_map__name(map),".bss")){
        mapfd=bpf_map__fd(map);bytes=bpf_map__value_size(map);
    }
    const btf *types=bpf_object__btf(object);
    int var=btf__find_by_name_kind(types,"multiple_loop_input",BTF_KIND_VAR);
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
    const uint64_t lengths[]={0,1,2,7,8,9,15,16,17,31,32,63,64,65,127,128,129,255,256};
    for (unsigned i=0;i<2048;++i) {
        Input input={};input.length=lengths[i%19];input.a_offset=i%8;input.b_offset=(i/8)%8;
        input.prefix=i*17;input.left=0x123456789abcdef0ULL;input.right=0xfedcba9876543210ULL;
        for(unsigned j=0;j<512;++j)input.a[j]=input.b[j]=random_word(state);
        for(unsigned j=0;j<256;++j)input.b[input.b_offset+j]=input.a[input.a_offset+j];
        if(i%5 && input.length){unsigned at=i%5==1?0:i%5==2?input.length-1:random_word(state)%input.length;input.b[input.b_offset+at]^=0xff;}
        if(i>=2000){input.length=~0ULL;input.a[input.a_offset]=1;input.b[input.b_offset]=255;}
        if(!input.length)input.nulls=(i/19)%4;
        Input expected=input;expected.prefix++;
        expected.result=0;
        // A finite local oracle checks only the bytes the canonical call will
        // examine; huge counts all have an immediate difference.
        for(unsigned j=0;j<256 && j<input.length;++j){
            int d=int(input.a[input.a_offset+j])-int(input.b[input.b_offset+j]);
            if(d){expected.result=d;break;}
        }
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
        printf("RESULT,%u,%llu,%llu,%llu,%llu,%d,%llu,%llu,%llu\n",i,
            (unsigned long long)input.length,(unsigned long long)input.a_offset,
            (unsigned long long)input.b_offset,(unsigned long long)input.nulls,input.result,
            (unsigned long long)input.prefix,(unsigned long long)input.left,(unsigned long long)input.right);
    }
    puts("COMPLETED,2048,errors,0");
#ifndef NATIVE
    bpf_object__close(object);
#endif
    return 0;
}
