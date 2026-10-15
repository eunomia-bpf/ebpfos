// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// Diagnostic readback only. Call once after admission, outside the call path.
#include <bpf/bpf.h>
#include <cerrno>
#include <cstdio>
#include <string>
#include <vector>
namespace ebpfos::native_set {
inline int readbackJit(int fd,const std::string &prefix) {
  bpf_prog_info info={};unsigned size=sizeof(info);
  if(bpf_obj_get_info_by_fd(fd,&info,&size))return -errno;
  std::vector<unsigned char> code(info.jited_prog_len);
  std::vector<unsigned long long> addresses(info.nr_jited_ksyms);
  std::vector<unsigned> lengths(info.nr_jited_func_lens);
  // Info is an in/out request. The first response also contains unrelated
  // nonzero counts whose buffers were not requested (e.g. line information).
  info={};info.jited_prog_len=code.size();info.nr_jited_ksyms=addresses.size();
  info.nr_jited_func_lens=lengths.size();
  info.jited_prog_insns=(unsigned long long)code.data();
  info.jited_ksyms=(unsigned long long)addresses.data();
  info.jited_func_lens=(unsigned long long)lengths.data();
  if(bpf_obj_get_info_by_fd(fd,&info,&size))return -errno;
  if(!info.jited_prog_len || !info.nr_jited_ksyms ||
      info.nr_jited_ksyms!=info.nr_jited_func_lens ||
      info.jited_prog_len>code.size() || info.nr_jited_ksyms>addresses.size() ||
      info.nr_jited_func_lens>lengths.size())return -ENODATA;
  unsigned long long total=0;for(unsigned i=0;i<info.nr_jited_func_lens;++i)total+=lengths[i];
  if(total!=info.jited_prog_len)return -ENODATA;
  FILE *out=fopen((prefix+".jit").c_str(),"wb");if(!out)return -errno;
  bool okay=fwrite(code.data(),1,info.jited_prog_len,out)==info.jited_prog_len;
  if(fclose(out))okay=false;if(!okay)return -EIO;
  out=fopen((prefix+".functions.csv").c_str(),"w");if(!out)return -errno;
  fprintf(out,"program,offset,address,length\n");unsigned offset=0;
  for(unsigned i=0;i<info.nr_jited_func_lens;++i){
    fprintf(out,"%u,%u,%llu,%u\n",info.id,offset,addresses[i],lengths[i]);offset+=lengths[i];
  }
  return fclose(out)?-EIO:0;
}
}
