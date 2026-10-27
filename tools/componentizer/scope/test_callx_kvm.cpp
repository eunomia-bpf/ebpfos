// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <linux/bpf.h>
#include "callx_test_types.h"
#include <cstdio>
#include <cstring>
#include <cstdint>
#include <string>
#include <vector>
#include <utility>
#include <filesystem>
#include <cerrno>
struct Loaded { bpf_object *object=nullptr; bpf_program *program=nullptr; int map=-1; };
static bool write(const std::string &path,const void *data,size_t size) {
 FILE *out=std::fopen(path.c_str(),"wb");if(!out)return false;
 bool ok=std::fwrite(data,1,size,out)==size;std::fclose(out);return ok;
}
static bool run(Loaded &program,unsigned long input,unsigned long &result) {
 unsigned key=0;callx_test_state state{input,0};unsigned long ctx=0;
 if(bpf_map_update_elem(program.map,&key,&state,BPF_ANY))return false;
 bpf_test_run_opts options{};options.sz=sizeof(options);
 options.ctx_in=&ctx;options.ctx_size_in=sizeof(ctx);
 if(bpf_prog_test_run_opts(bpf_program__fd(program.program),&options) || options.retval)return false;
 if(bpf_map_lookup_elem(program.map,&key,&state))return false;
 result=state.result;return true;
}
int main(int argc,char **argv) {
 if(argc!=3 && argc!=4)return 2;
 const bool baseline=argc==4 && !std::strcmp(argv[3],"--baseline");
 std::filesystem::create_directories(argv[2]);std::vector<char> log(8*1024*1024);
 const char *names[]={"scalar_ok","native_oracle","pointer_argument","pointer_result",
                      "small_arguments","native_small_oracle","small_result","native_byte_oracle",
                      "callback_argument","missing_null_test","scalar_target","wrong_argument",
                      "changed_target","mismatched_callback"};
 Loaded loaded[14];unsigned errors=0;
 std::puts("program,load_rc,expected_admission,passed,callx_instructions,jit_bytes");
 for(unsigned i=0;i<14;i++) {
  std::fill(log.begin(),log.end(),0);bpf_object_open_opts options{};options.sz=sizeof(options);
  options.kernel_log_buf=log.data();options.kernel_log_size=log.size();options.kernel_log_level=2;
  auto *object=bpf_object__open_file(argv[1],&options);
  if(libbpf_get_error(object))return 3;
  bpf_program *program;
  bpf_object__for_each_program(program,object)
   bpf_program__set_autoload(program,!std::strcmp(bpf_program__name(program),names[i]));
  program=bpf_object__find_program_by_name(object,names[i]);if(!program)return 4;
  bpf_program__set_log_buf(program,log.data(),log.size());bpf_program__set_log_level(program,2);
  bool oracle=i==1 || i==5 || i==7;
  int rc=bpf_object__load(object);bool expected=oracle || (!baseline && i<9);
  bool passed=(rc==0)==expected;errors+=!passed;
  std::string prefix=std::string(argv[2])+"/"+names[i];
  if(!write(prefix+".verifier",log.data(),strnlen(log.data(),log.size())))return 5;
  unsigned calls=0,bytes=0;
  if(!rc) {
   bpf_prog_info info{};unsigned size=sizeof(info);
   if(bpf_prog_get_info_by_fd(bpf_program__fd(program),&info,&size)) {
    std::fprintf(stderr,"info sizes %s: %s\n",names[i],std::strerror(errno));return 6;
   }
   std::vector<unsigned char> jit(info.jited_prog_len),bpf(info.xlated_prog_len);
   // A second query requests only these two arrays. Counts returned for
   // unrelated arrays must not request copies through their NULL pointers.
   info={};info.jited_prog_len=jit.size();info.xlated_prog_len=bpf.size();
   info.jited_prog_insns=reinterpret_cast<uintptr_t>(jit.data());
   info.xlated_prog_insns=reinterpret_cast<uintptr_t>(bpf.data());
   if(bpf_prog_get_info_by_fd(bpf_program__fd(program),&info,&size)) {
    std::fprintf(stderr,"info bytes %s: %s\n",names[i],std::strerror(errno));return 6;
   }
   for(unsigned n=0;n+sizeof(bpf_insn)<=bpf.size();n+=sizeof(bpf_insn))calls+=bpf[n]==0x8d;
   bytes=jit.size();if(!write(prefix+".jit",jit.data(),jit.size()) ||
                     !write(prefix+".bpf",bpf.data(),bpf.size()))return 7;
   bpf_map *map;bpf_object__for_each_map(map,object)
    if(bpf_map__value_size(map)==sizeof(callx_test_state) && std::strstr(bpf_map__name(map),".bss"))
     loaded[i].map=bpf_map__fd(map);
   if(loaded[i].map<0)return 8;
   loaded[i].object=object;loaded[i].program=program;
   if(!oracle && !calls){++errors;passed=false;}
  } else bpf_object__close(object);
  std::printf("%s,%d,%d,%d,%u,%u\n",names[i],rc,expected,passed,calls,bytes);std::fflush(stdout);
 }
 unsigned pairs=0,pointer_runs=0;unsigned long actual,expected;
 for(auto pair:{std::pair<unsigned,unsigned>{0,1},{4,5},{6,7},{8,1}})
  if(loaded[pair.first].object && loaded[pair.second].object)
  for(unsigned i=0;i<1024;i++) {
   unsigned long seed=i*0x9e3779b97f4a7c15UL ^ (static_cast<unsigned long>(i)<<47);
   if(!run(loaded[pair.second],seed,expected) || !run(loaded[pair.first],seed,actual) || actual!=expected)return 9;
   ++pairs;
  }
 for(unsigned i=2;i<4;i++)if(loaded[i].object)
  for(unsigned n=0;n<32;n++) {
   if(!run(loaded[i],n,actual) || actual!=(i==3 && !n?0:0x12345678UL))return 10;
   ++pointer_runs;
  }
 std::fprintf(stderr,"native_BPF_pairs=%u pointer_runs=%u errors=%u\n",pairs,pointer_runs,errors);
 for(auto &program:loaded)if(program.object)bpf_object__close(program.object);
 return errors?11:0;
}
