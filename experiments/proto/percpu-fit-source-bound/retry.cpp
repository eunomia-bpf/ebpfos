// SPDX-License-Identifier: GPL-2.0-only
// Collect named verification for the seven exact already executed objects.
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cerrno>
#include <cstdio>
#include <fstream>
#include <string>
#include <vector>
int main() {
 std::ofstream verdict("/output/admission.csv");verdict<<"variant,rc,errno,instructions,jit_bytes\n";
 for(unsigned v:{512u,2512u,1512u,1032u,1008u,1u,16u}) {
  std::vector<char> log(128<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);
  opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=6;
  std::string path="/"+std::to_string(v)+".o";auto *object=bpf_object__open_file(path.c_str(),&opts);
  int rc=libbpf_get_error(object);if(!rc)rc=bpf_object__load(object);int saved=errno;
  std::ofstream("/output/"+std::to_string(v)+"-verifier.log")<<log.data();
  if(rc){verdict<<v<<','<<rc<<','<<saved<<",0,0\n";return 1;}
  auto *prog=bpf_object__next_program(object,nullptr);bpf_prog_info info={};unsigned size=sizeof(info);
  if(bpf_prog_get_info_by_fd(bpf_program__fd(prog),&info,&size))return 2;
  verdict<<v<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<'\n';verdict.flush();
  bpf_object__close(object);
 }
 return 0;
}
