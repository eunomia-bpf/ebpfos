// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
#include <fcntl.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include "types.h"
static bool save(const std::string &path, const void *data, size_t size)
{
 FILE *file=std::fopen(path.c_str(),"wb");
 if(!file)return false;
 bool ok=std::fwrite(data,1,size,file)==size;std::fclose(file);return ok;
}
int main(int argc,char **argv)
{
 if(argc!=3 && argc!=4)return 2;
 bool baseline=argc==4;
 unsigned errors=0;
 int native=open("/dev/p_native_abi",O_RDWR);
 if(native<0)return 3;
 std::puts("program,load_rc,expected_admission,passed,comparisons,native_entry_comparisons,failures");
 for(const char *name:{"direct6","native6","indirect6","pointer6","indirect_pointer6","uninitialized6","direct_pair","native_pair","indirect_pair","pointer_pair","wrong_pair","direct_padded","indirect_padded","wrong_padding_pair"}) {
  auto *object=bpf_object__open_file(argv[1],nullptr);
  if(libbpf_get_error(object))return 4;
  bpf_program *program,*selected=nullptr;
  bpf_object__for_each_program(program,object) {
   bool match=!std::strcmp(name,bpf_program__name(program));
   bpf_program__set_autoload(program,match);if(match)selected=program;
  }
  if(!selected)return 5;
  if(!std::strcmp(name,"uninitialized6")) {
   // A deliberately uninitialized sixth register must not become readable.
   bpf_insn instructions[2]{};
   instructions[0].code=0xbf;instructions[0].src_reg=12;instructions[0].dst_reg=0;
   instructions[1].code=0x95;
   if(bpf_program__set_insns(selected,instructions,2))return 6;
  }
  std::vector<char> log(4<<20);
  bpf_program__set_log_buf(selected,log.data(),log.size());bpf_program__set_log_level(selected,2);
  int rc=bpf_object__load(object);
  std::string prefix=std::string(argv[2])+"/"+name;
  if(!save(prefix+".verifier",log.data(),strnlen(log.data(),log.size())))return 7;
  bool expected=!baseline && (!std::strcmp(name,"direct6") || !std::strcmp(name,"native6") || !std::strcmp(name,"indirect6") || !std::strcmp(name,"direct_pair") ||
      !std::strcmp(name,"native_pair") || !std::strcmp(name,"indirect_pair") || !std::strcmp(name,"direct_padded") ||
      !std::strcmp(name,"indirect_padded"));
  unsigned comparisons=0,entry_comparisons=0,failures=0;
  if(!rc && expected) {
   bpf_prog_info info{};std::vector<unsigned char> jit(65536);unsigned size=sizeof(info);
   info.jited_prog_insns=reinterpret_cast<unsigned long>(jit.data());info.jited_prog_len=jit.size();
   if(bpf_prog_get_info_by_fd(bpf_program__fd(selected),&info,&size) || !info.jited_prog_len ||
      info.jited_prog_len>jit.size() || !save(prefix+".jit",jit.data(),info.jited_prog_len))return 8;
   int map=-1;bpf_map *candidate;
   bpf_object__for_each_map(candidate,object)
    if(bpf_map__value_size(candidate)==sizeof(abi_state) && std::strstr(bpf_map__name(candidate),".bss"))map=bpf_map__fd(candidate);
   if(map<0)return 9;
   unsigned key=0;
   for(unsigned i=0;i<512;i++) {
    word x=i*0x9e3779b97f4a7c15UL ^ ((i+1UL)<<47);
    abi_state state{x,0};word context=0;
    if(bpf_map_update_elem(map,&key,&state,BPF_ANY))return 10;
    bpf_test_run_opts run{};run.sz=sizeof(run);run.ctx_in=&context;run.ctx_size_in=sizeof(context);
    if(bpf_prog_test_run_opts(bpf_program__fd(selected),&run) || run.retval || bpf_map_lookup_elem(map,&key,&state))return 11;
    auto pair=abi_pair_expected(x);
    bool pair_case=std::strstr(name,"pair")!=nullptr;
    bool padded=std::strstr(name,"padded")!=nullptr;
    failures+=state.result!=(padded ? (x*31 ^ 0x47d9a206bf351c8eUL) :
                            pair_case ? pair.lo*3+pair.hi*7 : abi_expected(x));comparisons++;
    if(!std::strcmp(name,"direct6") || !std::strcmp(name,"direct_pair")) {
     abi_request request{static_cast<unsigned>(bpf_program__fd(selected)),0,x,0};
     if(ioctl(native,ABI_REQUEST,&request))return 12;
     failures+=pair_case ? request.result!=pair.lo || request.result2!=pair.hi :
                         request.result!=abi_expected(x);entry_comparisons++;
    }
   }
  }
  bool passed=(rc==0)==expected && !failures;errors+=!passed;
  std::printf("%s,%d,%d,%d,%u,%u,%u\n",name,rc,expected,passed,comparisons,entry_comparisons,failures);
  std::fflush(stdout);bpf_object__close(object);
 }
 close(native);return errors?13:0;
}
