// SPDX-License-Identifier: GPL-2.0-only
#include <cstdint>
#include <cstddef>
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
extern "C" uint64_t original_find(const uint64_t *,uint64_t,uint64_t) __asm__("__u_original_find");
#endif
struct Input {uint64_t n,start,left,data[8192],right,record[32];};
int main(int argc,char **argv) {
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
    bpf_object__for_each_map(map,object)if(strstr(bpf_map__name(map),".bss")) {
        mapfd=bpf_map__fd(map);bytes=bpf_map__value_size(map);
    }
    const btf *types=bpf_object__btf(object);
    int var=btf__find_by_name_kind(types,"bitmap_input",BTF_KIND_VAR);
    int section=btf__find_by_name_kind(types,".bss",BTF_KIND_DATASEC);
    if(var>=0 && section>=0){auto *type=btf__type_by_id(types,section);auto *items=btf_var_secinfos(type);
        for(unsigned i=0;i<btf_vlen(type);++i)if(items[i].type==unsigned(var))offset=items[i].offset;}
    if(mapfd<0 || offset<0 || unsigned(offset+sizeof(Input))>bytes)return 4;
    std::vector<unsigned char> image(bytes);unsigned key=0,pending=0,entries=0;
    auto run=[&](){
        if(bpf_map_update_elem(mapfd,&key,image.data(),BPF_ANY))return 3u;
        unsigned char context[64]={};bpf_test_run_opts test={};test.sz=sizeof(test);
        test.ctx_in=context;test.ctx_size_in=sizeof(context);
        int rc=bpf_prog_test_run_opts(fd,&test);
        if(rc || bpf_map_lookup_elem(mapfd,&key,image.data()))return 3u;
        ++entries;return test.retval;
    };
#else
    (void)argv;
#endif
    const uint64_t sizes[]={0,1,63,64,65,4095,4096,4097,65535,65536,524287,524288};
    for(unsigned i=0;i<512;++i){
        Input input={};input.n=sizes[i%12];unsigned mode=(i/12)%8;
        input.left=0x13579bdf2468ace0ULL;input.right=0xfedcba9876543210ULL;
        if(mode==1)for(auto &word:input.data)word=~0ULL;
        if(mode==2 && input.n)input.data[(input.n-1)/64]|=1ULL<<((input.n-1)%64);
        if(mode==3 && input.n)input.data[(input.n/2)/64]|=1ULL<<((input.n/2)%64);
        if(mode==4 || mode==5)for(unsigned j=0;j<8192;++j)
            input.data[j]=mode==4?0x5555555555555555ULL:0x8000000000000000ULL;
        if(mode==6)for(unsigned j=0;j<8192;++j)
            input.data[j]=uint64_t(j*37+i*17)*0x9e3779b97f4a7c15ULL;
        const uint64_t starts[]={0,1,63,64,input.n?input.n-1:0,input.n,input.n+1,~0ULL};
        input.start=starts[(i/3)%8];Input original=input;
        uint64_t expected=input.n;
        for(uint64_t bit=input.start;bit<input.n;++bit)
            if(input.data[bit/64]&(1ULL<<(bit%64))){expected=bit;break;}
        uint64_t result;
#ifdef NATIVE
        result=original_find(input.data,input.n,input.start);
#else
        memcpy(image.data()+offset,&input,sizeof(input));unsigned calls=0,status=0;
        while(!status && ++calls<4096){status=run();pending+=!status;}
        if(status!=1)return 5;
        memcpy(&input,image.data()+offset,sizeof(input));result=input.record[1];
        auto saved=image;if(run()!=1 || image!=saved)return 6;
        uint64_t invalid=9999;
        memcpy(image.data()+offset+offsetof(Input,record),&invalid,sizeof(invalid));
        saved=image;if(run()!=2 || image!=saved)return 7;
#endif
        if(result!=expected || input.n!=original.n || input.start!=original.start ||
           input.left!=original.left || input.right!=original.right ||
           memcmp(input.data,original.data,sizeof(input.data)))return 8;
        printf("RESULT,%u,%llu,%llu,%llu,%llu,%llu\n",i,(unsigned long long)input.n,
            (unsigned long long)input.start,(unsigned long long)result,
            (unsigned long long)input.left,(unsigned long long)input.right);
    }
#ifndef NATIVE
    printf("COMPLETED,512,pending,%u,entries,%u,idempotence,512,invalid_phases,512,errors,0\n",pending,entries);
    bpf_object__close(object);
#else
    printf("COMPLETED,512,errors,0\n");
#endif
    return 0;
}
