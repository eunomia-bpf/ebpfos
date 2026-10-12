// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/libbpf.h>
#include <cerrno>
#include <cstdio>
#include <fstream>
#include <string>
#include <vector>
int main() {
 std::ofstream verdict("/output/admission.csv");verdict<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 for(unsigned q:{0u,512u}) {
  std::vector<char> log(1<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);
  opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=4;
  std::string path="/"+std::to_string(q)+".o";auto *object=bpf_object__open_file(path.c_str(),&opts);
  int rc=libbpf_get_error(object);if(!rc)rc=bpf_object__load(object);int saved=errno;
  std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  verdict<<q<<','<<rc<<','<<saved<<",0,0,0\n";verdict.flush();
  if(!libbpf_get_error(object))bpf_object__close(object);
  if(!rc)return 1;
 }
 return 0;
}
