// SPDX-License-Identifier: GPL-2.0-only
// Read stock JIT output for a separately loaded measurement caller.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <fstream>
#include <cstdio>
#include <cerrno>
#include <string>
#include <vector>
int main(int argc,char **argv){
 if(argc!=2)return 2;auto *object=bpf_object__open_file("/source.o",nullptr);if(libbpf_get_error(object)||bpf_object__load(object))return 3;
 auto *program=bpf_object__find_program_by_name(object,argv[1]);if(!program)return 4;int fd=bpf_program__fd(program);bpf_prog_info info={};unsigned bytes=sizeof(info);if(bpf_prog_get_info_by_fd(fd,&info,&bytes))return 5;
 std::vector<unsigned char> code(info.jited_prog_len);std::vector<unsigned long long> addresses(info.nr_jited_ksyms);std::vector<unsigned> lengths(info.nr_jited_func_lens);std::vector<bpf_func_info> functions(info.nr_func_info);
 info={};info.jited_prog_len=code.size();info.nr_jited_ksyms=addresses.size();info.nr_jited_func_lens=lengths.size();info.nr_func_info=functions.size();
 info.jited_prog_insns=(unsigned long long)code.data();info.jited_ksyms=(unsigned long long)addresses.data();info.jited_func_lens=(unsigned long long)lengths.data();info.func_info=(unsigned long long)functions.data();info.func_info_rec_size=sizeof(bpf_func_info);
 bytes=sizeof(info);int rc=bpf_prog_get_info_by_fd(fd,&info,&bytes);fprintf(stderr,"info rc=%d errno=%d function_info=%zu jit_lengths=%zu jit_addresses=%zu code_bytes=%zu\n",rc,errno,functions.size(),lengths.size(),addresses.size(),code.size());
 if(rc||functions.size()>lengths.size()||addresses.size()!=lengths.size())return 6;
 std::ofstream table("/output/functions.csv");table<<"index,function,insn_off,address,jit_bytes\n";unsigned offset=0;
 for(unsigned i=0;i<lengths.size();++i){auto *type=i<functions.size()?btf__type_by_id(bpf_object__btf(object),functions[i].type_id):nullptr;if((i<functions.size()&&!type)||offset+lengths[i]>code.size())return 7;const char *name=type?btf__name_by_offset(bpf_object__btf(object),type->name_off):"<kernel-generated>";table<<i<<','<<name<<','<<(i<functions.size()?functions[i].insn_off:0)<<','<<addresses[i]<<','<<lengths[i]<<'\n';std::ofstream output("/output/"+std::to_string(i)+".jit",std::ios::binary);output.write((char *)code.data()+offset,lengths[i]);offset+=lengths[i];}
 if(offset!=code.size())return 8;struct{unsigned count,seed;unsigned long long result,elapsed;}request={1,42,0,0};bpf_test_run_opts options={};options.sz=sizeof(options);options.ctx_in=&request;options.ctx_size_in=sizeof(request);if(bpf_prog_test_run_opts(fd,&options)||options.retval)return 9;
 std::ofstream("/output/request.csv")<<"count,seed,result\n1,42,"<<request.result<<'\n';bpf_object__close(object);return 0;
}
