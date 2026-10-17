// SPDX-License-Identifier: GPL-2.0
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <cstdio>
#include <fstream>
#include <vector>
#include <sstream>
#include <string>
int main(){
 static char log[1<<20];LIBBPF_OPTS(bpf_object_open_opts,opts,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2);
 auto *obj=bpf_object__open_file("/component.o",&opts);if(libbpf_get_error(obj))return 2;
 int err=bpf_object__load(obj);std::ofstream("/verifier.log")<<log;if(err)return 2;
 int fd=bpf_program__fd(bpf_object__next_program(obj,nullptr));
 bpf_prog_info info={};unsigned size=sizeof(info);if(bpf_obj_get_info_by_fd(fd,&info,&size)||!info.jited_prog_len){perror("jit length");return 2;}
 std::vector<unsigned char> bytes(info.jited_prog_len);unsigned long long base=0;info={};info.nr_jited_ksyms=1;info.jited_ksyms=(unsigned long)&base;info.jited_prog_len=bytes.size();info.jited_prog_insns=(unsigned long)bytes.data();
 if(bpf_obj_get_info_by_fd(fd,&info,&size)){perror("jit bytes");return 2;}
 printf("PX3_BOOT_EXPORT insns=%u jit_bytes=%u bytes=",info.xlated_prog_len/8,info.jited_prog_len);for(auto b:bytes)printf("%02x",b);printf(" address=%llx\n",base);
 if(base&&bytes.size()>=5&&bytes[bytes.size()-5]==0xe9){
  unsigned encoded=0;for(unsigned i=0;i<4;++i)encoded|=unsigned(bytes[bytes.size()-4+i])<<(8*i);
  auto destination=base+bytes.size()+(long long)(int)encoded;
  std::ifstream symbols("/proc/kallsyms");std::string line,name;char kind;unsigned long long address;
  while(std::getline(symbols,line)){std::istringstream parser(line);if(parser>>std::hex>>address>>kind>>name)if(address==destination){printf("PX3_JIT_RETURN destination=%llx symbol=%s\n",destination,name.c_str());break;}}
 }
 bpf_object__close(obj);return 0;
}
