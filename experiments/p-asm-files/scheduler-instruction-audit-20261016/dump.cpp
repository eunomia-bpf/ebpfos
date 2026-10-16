// SPDX-License-Identifier: GPL-2.0-only
// Load once and read code. No invocation, publication, observer or clock.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <fstream>
#include <string>
#include <vector>
#include "tools/componentizer/idioms/field_authority.h"
#include "tools/componentizer/native_set/jit_readback.h"
static bpf_object *loading;
static ebpfos_field_authority *authority;
static int prepare(bpf_program *,bpf_prog_load_opts *opts,long) {
  opts->prog_flags |= BPF_F_EBPFOS_COMPONENT | BPF_F_SLEEPABLE;
  return ebpfos_field_authority_prepare(bpf_object__btf(loading),opts,authority);
}
int main(int argc,char **argv) {
  if(argc!=4)return 2;
  if(ebpfos_field_authority_open(argv[2],&authority))return 3;
  libbpf_prog_handler_opts handler={};handler.sz=sizeof(handler);handler.prog_prepare_load_fn=prepare;
  if(libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler)<0)return 4;
  std::vector<char> log(16<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);
  opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=4;
  loading=bpf_object__open_file(argv[1],&opts);if(libbpf_get_error(loading))return 5;
  int rc=bpf_object__load(loading);std::ofstream(std::string(argv[3])+".verifier")<<log.data();
  if(rc){fprintf(stderr,"load=%d\n",rc);return 6;}
  auto *program=bpf_object__next_program(loading,nullptr);if(!program)return 7;
  int fd=bpf_program__fd(program);rc=ebpfos::native_set::readbackJit(fd,argv[3]);if(rc)return 8;
  bpf_prog_info info={};unsigned size=sizeof(info);
  if(bpf_obj_get_info_by_fd(fd,&info,&size))return 9;
  std::vector<bpf_func_info> functions(info.nr_func_info);
  std::vector<unsigned char> instructions(info.xlated_prog_len);
  unsigned verified=info.verified_insns;info={};info.nr_func_info=functions.size();
  info.func_info_rec_size=sizeof(bpf_func_info);info.func_info=(unsigned long)functions.data();
  info.xlated_prog_len=instructions.size();info.xlated_prog_insns=(unsigned long)instructions.data();
  if(bpf_obj_get_info_by_fd(fd,&info,&size))return 10;
  std::ofstream(std::string(argv[3])+".xlated",std::ios::binary).write((char*)instructions.data(),instructions.size());
  std::ofstream names(std::string(argv[3])+".names.csv");names<<"index,source,btf_type,bpf_offset\n";
  for(unsigned i=0;i<functions.size();++i) {
    auto *type=btf__type_by_id(bpf_object__btf(loading),functions[i].type_id);
    if(!type||!btf_is_func(type))return 11;
    names<<i<<','<<btf__name_by_offset(bpf_object__btf(loading),type->name_off)<<','<<functions[i].type_id<<','<<functions[i].insn_off<<'\n';
  }
  printf("functions=%zu verified=%u execution=0 timing=0\n",functions.size(),verified);
  bpf_object__close(loading);ebpfos_field_authority_close(authority);return 0;
}
