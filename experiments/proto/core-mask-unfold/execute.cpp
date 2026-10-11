// SPDX-License-Identifier: GPL-2.0-only
// Native canonical body versus admitted BPF on private clock-base records.
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <array>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>
#include "layout.h"
extern "C" void native_timer(void*,uint32_t,int64_t*,void**);
template<class T>static void put(std::vector<unsigned char>&b,size_t off,T v){memcpy(b.data()+off,&v,sizeof(v));}
int main(int argc,char**argv){
 if(argc!=2)return 2;
 auto*obj=bpf_object__open_file(argv[1],nullptr);
 if(libbpf_get_error(obj)||bpf_object__load(obj))return 3;
 auto*prog=bpf_object__next_program(obj,nullptr);int pfd=bpf_program__fd(prog),mfd=-1;unsigned size=0;
 bpf_map*map; bpf_object__for_each_map(map,obj) if(strstr(bpf_map__name(map),".bss")){
  mfd=bpf_map__fd(map);size=bpf_map__value_size(map);
 }
 if(mfd<0||size!=664||cpu_bytes!=640)return 4;
 std::array<std::array<uint64_t,8>,8> timers{};
 unsigned errors=0,run_errors=0,cases=0,mask;uint32_t key=0;
 printf("pattern,cases,mismatches,test_run_errors\n");
 for(unsigned pattern=0;pattern<16;++pattern){unsigned pe=0,pre=0;
  for(mask=0;mask<256;++mask){
   std::vector<unsigned char> input(size),native(cpu_bytes),output(size);
   for(unsigned j=0;j<8;++j){
    int64_t expiry=static_cast<int64_t>((j*97+pattern*1231)%2003)-1000;
    int64_t offset=static_cast<int64_t>((j*13+pattern*137)%199)-100;
    if(pattern==0){expiry=100;offset=0;} // Equal expiry: lowest set bit wins.
    if(pattern==1){expiry=-100;offset=0;}
    void*next=(pattern==2&&j%2)?nullptr:static_cast<void*>(timers[j].data());
    auto start=clock_start+j*clock_stride;
    put(input,start+expires_next,expiry);put(input,start+clock_offset,offset);put(input,start+next_timer,next);
   }
   memcpy(native.data(),input.data(),cpu_bytes);
   int64_t initial=pattern==3?-2000:pattern==4?0:2000;void*initial_next=timers[0].data();
   int64_t expected=initial;void*expected_next=initial_next;
   native_timer(native.data(),mask,&expected,&expected_next);
   put(input,640,mask);put(input,648,initial);put(input,656,initial_next);
   if(bpf_map_update_elem(mfd,&key,input.data(),BPF_ANY))return 5;
   LIBBPF_OPTS(bpf_test_run_opts,opts);
   int rc=bpf_prog_test_run_opts(pfd,&opts);
   if(rc){if(!run_errors)fprintf(stderr,"first test_run failure rc=%d errno=%d\n",rc,errno);++pre;++run_errors;continue;}
   if(bpf_map_lookup_elem(mfd,&key,output.data()))return 6;
   int64_t actual;void*actual_next;memcpy(&actual,output.data()+648,8);memcpy(&actual_next,output.data()+656,8);
   bool bad=opts.retval||actual!=expected||actual_next!=expected_next||memcmp(output.data(),input.data(),640)||memcmp(native.data(),input.data(),640);
   if(bad){++pe;++errors;}
   ++cases;
  }
  printf("%u,256,%u,%u\n",pattern,pe,pre);
 }
 printf("TOTAL,%u,%u,%u\n",cases,errors,run_errors);bpf_object__close(obj);return errors||run_errors?7:0;
}
