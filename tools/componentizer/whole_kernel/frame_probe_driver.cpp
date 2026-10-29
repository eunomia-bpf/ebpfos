// SPDX-License-Identifier: GPL-2.0-only
#include "frame_probe.h"
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <algorithm>
#include <cerrno>
#include <cstdio>
#include <string>
#include <vector>
int main(int argc,char **argv)
{
 if(argc!=4)return 2;
 auto *object=bpf_object__open_file(argv[1],nullptr);
 if(libbpf_get_error(object))return 3;
 auto *program=bpf_object__find_program_by_name(object,"frame_probe");
 if(!program)return 4;
 std::vector<char> log(8<<20);
 bpf_program__set_log_buf(program,log.data(),log.size());bpf_program__set_log_level(program,2);
 int rc=bpf_object__load(object);
 auto *file=fopen((std::string(argv[3])+"/frame.verifier").c_str(),"w");if(!file)return 5;
 fputs(log.data(),file);fclose(file);if(rc)return 6;
 bpf_prog_info info{};__u32 bytes=sizeof(info);
 if(bpf_prog_get_info_by_fd(bpf_program__fd(program),&info,&bytes))return 13;
 std::vector<unsigned char> jit(info.jited_prog_len);
 std::vector<__u32> lengths(info.nr_jited_func_lens);
 std::vector<bpf_func_info> functions(info.nr_func_info);
 info={};info.jited_prog_len=jit.size();info.nr_jited_func_lens=lengths.size();
 info.nr_func_info=functions.size();
 info.jited_prog_insns=(unsigned long)jit.data();info.jited_func_lens=(unsigned long)lengths.data();
 info.func_info=(unsigned long)functions.data();info.func_info_rec_size=sizeof(bpf_func_info);
 if(bpf_prog_get_info_by_fd(bpf_program__fd(program),&info,&bytes)||lengths.size()!=functions.size()) {
  fprintf(stderr,"JIT info errno=%d bytes=%u code=%zu funcs=%zu lengths=%zu actual_funcs=%u actual_lengths=%u\n",
      errno,bytes,jit.size(),functions.size(),lengths.size(),info.nr_func_info,info.nr_jited_func_lens);
  return 14;
 }
 auto *btf=bpf_object__btf(object);unsigned offset=0;
 for(unsigned i=0;i<lengths.size();++i) {
  auto *type=btf__type_by_id(btf,functions[i].type_id);if(!type)return 15;
  auto *name=btf__name_by_offset(btf,type->name_off);
  if(offset>jit.size()||lengths[i]>jit.size()-offset)return 16;
  file=fopen((std::string(argv[3])+"/"+name+".jit").c_str(),"wb");if(!file)return 17;
  if(fwrite(jit.data()+offset,1,lengths[i],file)!=lengths[i])return 18;
  fclose(file);offset+=lengths[i];
 }
 unsigned errors=0;
 for(unsigned i=0;i<4096;++i) {
  frame_context native{},compiled{};native.seed=compiled.seed=i*0xd1b54a32d192ed03UL;
  if(frame_probe(&native))return 7;
  bpf_test_run_opts opts{};opts.sz=sizeof(opts);opts.ctx_in=&compiled;opts.ctx_size_in=sizeof(compiled);
  if(bpf_prog_test_run_opts(bpf_program__fd(program),&opts)||opts.retval)return 8;
  for(unsigned j=0;j<5;++j)errors+=native.observations[j]!=compiled.observations[j];
 }
 auto *negative=bpf_object__open_file(argv[2],nullptr);
 if(libbpf_get_error(negative))return 9;
 auto *reader=bpf_object__find_program_by_name(negative,"frame_dereference");
 if(!reader)return 10;
 std::fill(log.begin(),log.end(),0);bpf_program__set_log_buf(reader,log.data(),log.size());
 bpf_program__set_log_level(reader,2);int refusal=bpf_object__load(negative);
 file=fopen((std::string(argv[3])+"/negative.verifier").c_str(),"w");if(!file)return 11;
 fputs(log.data(),file);fclose(file);
 printf("program,comparisons,errors,raw_address_dereference_refused,tier,static_fallbacks\nframe_probe,4096,%u,%u,ordinary,0\n",errors,refusal!=0);
 bpf_object__close(negative);bpf_object__close(object);return errors||!refusal?12:0;
}
