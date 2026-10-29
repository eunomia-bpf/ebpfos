// SPDX-License-Identifier: GPL-2.0-only
#include "native_varargs_fixture.h"
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <fstream>
#include <map>
#include <string>
#include <vector>
static std::map<std::string,__u32> frames;
static std::vector<__u32> sizes;
static bpf_object *current_object;
static int prepare(struct bpf_program *program,struct bpf_prog_load_opts *opts,long) {
 if(!(bpf_program__flags(program)&BPF_F_TRUSTED_KERNEL))return 0;
 auto *btf=bpf_object__btf(current_object);
 sizes.clear();
 for(unsigned i=0;i<opts->func_info_cnt;++i) {
  auto *info=reinterpret_cast<const bpf_func_info *>(static_cast<const char *>(opts->func_info)+i*opts->func_info_rec_size);
  auto *type=btf__type_by_id(btf,info->type_id);
  if(!type||btf_kind(type)!=BTF_KIND_FUNC)return -1;
  auto name=btf__name_by_offset(btf,type->name_off);auto found=frames.find(name?name:"");
  if(found==frames.end())return -1;sizes.push_back(found->second);
 }
 opts->trusted_stack_sizes=sizes.data();opts->trusted_stack_size_cnt=sizes.size();return 0;
}
int main(int argc,char **argv) {
 if(argc!=4)return 2;
 std::ifstream input(argv[3]);std::string name;__u32 size;
 while(input>>name>>size)frames[name]=size;
 libbpf_prog_handler_opts handler{};handler.sz=sizeof(handler);handler.prog_prepare_load_fn=prepare;
 if(libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler)<0)return 3;
 bpf_object *object=nullptr;bpf_program *program=nullptr;
 std::vector<char> log(8<<20);
 for(unsigned trusted=0;trusted<2;++trusted) {
  object=bpf_object__open_file(argv[1],nullptr);if(libbpf_get_error(object))return 4;
  current_object=object;
  program=bpf_object__find_program_by_name(object,"native_varargs");if(!program)return 5;
  bpf_program__set_flags(program,BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT|(trusted?BPF_F_TRUSTED_KERNEL:0));
  log.assign(log.size(),0);bpf_program__set_log_buf(program,log.data(),log.size());bpf_program__set_log_level(program,2);
  int rc=bpf_object__load(object);
  auto *out=fopen((std::string(argv[2])+(trusted?".trusted":".normal")).c_str(),"w");
  if(!out)return 6;fputs(log.data(),out);fclose(out);
  if(!rc)break;
  bpf_object__close(object);object=nullptr;if(trusted)return 7;
 }
 unsigned errors=0;unsigned long random=0xd1b54a32d192ed03UL;
 for(unsigned i=0;i<4096;++i) {
  native_varargs_context actual{};actual.count=i%9;
  for(auto &value:actual.values){random^=random<<13;random^=random>>7;random^=random<<17;value=random;}
  auto *v=actual.values;unsigned n=actual.count;
  unsigned long expected[]={
   native_va_sum(n,v[0],v[1],v[2],v[3],v[4],v[5],v[6],v[7],v[8],v[9]),
   native_va_six(v[0],v[1],v[2],v[3],v[4],v[5],v[6],v[7],v[8]),
   native_va_eight(v[0],v[1],v[2],v[3],v[4],v[5],v[6],v[7],v[8],v[9],v[0]),
   native_va_unused(n,v[0],v[1],v[2]),native_va_mixed(&actual,(int)v[0],v[1],&actual,(unsigned)v[2])};
  bpf_test_run_opts options{};options.sz=sizeof(options);options.ctx_in=&actual;options.ctx_size_in=sizeof(actual);
  if(bpf_prog_test_run_opts(bpf_program__fd(program),&options)||options.retval)return 8;
  for(unsigned j=0;j<5;++j)errors+=actual.results[j]!=expected[j];
 }
 bpf_prog_info info{};size=sizeof(info);if(bpf_prog_get_info_by_fd(bpf_program__fd(program),&info,&size))return 9;
 puts("comparisons,fields,errors,tier,jit_bytes");printf("4096,5,%u,%u,%u\n",errors,info.tier,info.jited_prog_len);
 bpf_object__close(object);return errors?10:0;
}
