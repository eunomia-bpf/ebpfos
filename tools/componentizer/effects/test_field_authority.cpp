// SPDX-License-Identifier: GPL-2.0-only
// Metadata consumer controls; the shared effects reader owns the source facts.
#include "field_authority.h"
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <fstream>
#include <iostream>
#include <sstream>

static llvm::json::Value read(const char *path){std::ifstream f(path);std::string s((std::istreambuf_iterator<char>(f)),{});auto p=llvm::json::parse(s);if(!p)throw std::runtime_error("effects JSON");return std::move(*p);}
int main(int argc,char **argv){
 if(argc!=3)return 2;
 auto source=read(argv[2]);auto *native=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(native))return 3;
 int function=btf__find_by_name_kind(native,"null_lseek",BTF_KIND_FUNC);if(function<0)return 4;
 puts("control,expected_errno,errno,fields");
 for(const char *mode:{"missing","other-function","other-offset","other-type","short","sleepable","exact"}){
  std::vector<char> log(1<<20);LIBBPF_OPTS(bpf_object_open_opts,open,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=1);
  auto *object=bpf_object__open_file(argv[1],&open);if(libbpf_get_error(object))return 5;
  auto *program=bpf_object__find_program_by_name(object,"__wk_load_test");if(!program)return 6;
  auto rows=ebpfos::effects::originalFieldAuthority(source,native,function,"null_lseek");
  if(rows.size()!=1)return 7;
  if(bpf_object__prepare(object))return 8;
  std::vector<bpf_ebpfos_field_access> fields(rows.size());unsigned count=0;
  if(ebpfos_bind_field_authority(bpf_object__btf(object),bpf_program__func_info(program),bpf_program__func_info_cnt(program),sizeof(bpf_func_info),rows.data(),rows.size(),fields.data(),fields.size(),&count)||count!=1)return 9;
  fields.resize(count);int expected=-EACCES;
  if(!strcmp(mode,"missing"))fields.clear();
  if(!strcmp(mode,"other-function"))fields[0].func_info_idx=0;
  if(!strcmp(mode,"other-offset"))fields[0].offset+=fields[0].size;
  if(!strcmp(mode,"other-type")){int id=btf__find_by_name_kind(native,"task_struct",BTF_KIND_STRUCT);if(id<0)return 10;fields[0].btf_id=id;}
  if(!strcmp(mode,"short"))fields[0].size/=2;
  unsigned flags=BPF_F_EBPFOS_COMPONENT;
  if(!strcmp(mode,"sleepable")){flags|=BPF_F_SLEEPABLE;expected=-EINVAL;}
  if(!strcmp(mode,"exact"))expected=0;
  if(bpf_program__set_flags(program,flags)||bpf_program__set_ebpfos_field_accesses(program,fields.empty()?nullptr:fields.data(),fields.size()))return 11;
  int error=bpf_object__load(object);std::ofstream(std::string("/output/fields-control-")+mode+".log")<<log.data();
  printf("%s,%d,%d,%zu\n",mode,expected,error,fields.size());fflush(stdout);bpf_object__close(object);
  if(error!=expected)return 12;
  if(expected==-EACCES && !strstr(log.data(),"field authority missing for func#1"))return 13;
  if(!expected && !strstr(log.data(),"is safe for any args that match its prototype"))return 14;
 }
 btf__free(native);return 0;
}
