// SPDX-License-Identifier: GPL-2.0-only
// Sequential, separate native/original-IR and JIT calls on identical inputs.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <cstdint>
#include <vector>
#include <atomic>
#include <thread>
#include <pthread.h>
#include <sched.h>
#include <cerrno>
extern "C" unsigned native_irq_work_claim(void *);
extern "C" unsigned native_ring_buffer_record_off(void *);
int main(int argc,char **argv) {
 if(argc!=3)return 2;
 bool claim=strcmp(argv[2],"irq_work_claim")==0;
 bpf_object *obj=bpf_object__open_file(argv[1],nullptr);
 if(!obj || libbpf_get_error(obj))return 3;
 if(bpf_object__load(obj))return 4;
 bpf_map *data=nullptr;
 bpf_map *map;bpf_object__for_each_map(map,obj)if(strstr(bpf_map__name(map),".bss"))data=map;
 if(!data)return 5;
 // This driver has one .bss allocation: __wk_arg_0. It has no debug-global
 // metadata, so no BTF DATASEC is emitted. Use the actual map allocation.
 unsigned offset=0,extent=bpf_map__value_size(data);
 if(extent<12 || offset+extent>bpf_map__value_size(data))return 7;
 auto *prog=bpf_object__find_program_by_name(obj,"__wk_load_test");if(!prog)return 8;
 unsigned key=0,bad=0;
 std::vector<unsigned char> input(bpf_map__value_size(data)),got(input.size()),native(extent);
 std::puts("case,initial,native_return,bpf_return,native_word,bpf_word,changed_outside_word,bad");
 for(unsigned i=0;i<4096;++i) {
  static const uint32_t seeds[]={0,1,2,3,0xffffffff,0x80000000,0x7fffffff,0x100000};
  uint32_t value=i<8?seeds[i]:uint32_t(i*2654435761U);
  for(unsigned j=0;j<input.size();++j)input[j]=uint8_t(j*17+i*13);
  std::memcpy(input.data()+offset+8,&value,4);std::memcpy(native.data(),input.data()+offset,extent);
  unsigned answer=claim?native_irq_work_claim(native.data()):native_ring_buffer_record_off(native.data());
  if(bpf_map_update_elem(bpf_map__fd(data),&key,input.data(),BPF_ANY))return 9;
  LIBBPF_OPTS(bpf_test_run_opts,opts);
  if(bpf_prog_test_run_opts(bpf_program__fd(prog),&opts)) {
   std::fprintf(stderr,"test_run errno=%d\n",errno);return 10;
  }
  if(bpf_map_lookup_elem(bpf_map__fd(data),&key,got.data()))return 11;
  uint32_t nw,bw;std::memcpy(&nw,native.data()+8,4);std::memcpy(&bw,got.data()+offset+8,4);
  unsigned outside=0;
  for(unsigned j=0;j<input.size();++j)if((j<offset+8 || j>=offset+12) && got[j]!=input[j])++outside;
  unsigned failure=opts.retval!=answer || std::memcmp(native.data(),got.data()+offset,extent)!=0 || outside;
  bad+=failure;
  std::printf("%u,%u,%u,%u,%u,%u,%u,%u\n",i,value,answer,opts.retval,nw,bw,outside,failure);
 }
 for(unsigned round=0;round<32;++round) {
  uint32_t value=(round*2654435761U)&~1U;
  for(unsigned j=0;j<input.size();++j)input[j]=uint8_t(j*17+round*13);
  std::memcpy(input.data()+offset+8,&value,4);std::memcpy(native.data(),input.data()+offset,extent);
  if(bpf_map_update_elem(bpf_map__fd(data),&key,input.data(),BPF_ANY))return 9;
  std::atomic<unsigned> native_true{0},bpf_true{0},errors{0},cpu_mask{0};
  auto run=[&](bool bpf){
   pthread_barrier_t barrier;pthread_barrier_init(&barrier,nullptr,4);
   std::vector<std::thread> workers;
   for(unsigned worker=0;worker<4;++worker)workers.emplace_back([&,worker]{
    cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(worker,&cpus);
    if(pthread_setaffinity_np(pthread_self(),sizeof(cpus),&cpus))++errors;
    cpu_mask.fetch_or(1U<<sched_getcpu());
    pthread_barrier_wait(&barrier);
    for(unsigned j=0;j<64;++j) {
     if(bpf) {
      LIBBPF_OPTS(bpf_test_run_opts,opts);
      if(bpf_prog_test_run_opts(bpf_program__fd(prog),&opts))++errors;
      bpf_true.fetch_add(opts.retval);
     } else native_true.fetch_add(claim?native_irq_work_claim(native.data()):native_ring_buffer_record_off(native.data()));
    }
   });
   for(auto &worker:workers)worker.join();pthread_barrier_destroy(&barrier);
  };
  run(false);run(true);
  if(bpf_map_lookup_elem(bpf_map__fd(data),&key,got.data()))return 11;
  uint32_t nw,bw;std::memcpy(&nw,native.data()+8,4);std::memcpy(&bw,got.data()+offset+8,4);
  unsigned outside=0;
  for(unsigned j=0;j<input.size();++j)if((j<offset+8 || j>=offset+12) && got[j]!=input[j])++outside;
  unsigned failure=native_true!=bpf_true || native_true!=(claim?1U:0U) ||
       std::memcmp(native.data(),got.data()+offset,extent)!=0 || outside || errors || cpu_mask!=15;
  bad+=failure;
  std::printf("PX_CONCURRENT,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u\n",round,value,
       native_true.load(),bpf_true.load(),nw,bw,outside,errors.load(),cpu_mask.load(),failure);
 }
 bpf_object__close(obj);return bad?12:0;
}
