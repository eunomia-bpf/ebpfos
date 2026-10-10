// SPDX-License-Identifier: GPL-2.0
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <cstdio>
#include <fstream>
#include <vector>
int main(){
 static char log[1<<20];LIBBPF_OPTS(bpf_object_open_opts,opts,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2);
 auto *obj=bpf_object__open_file("/component.o",&opts);if(libbpf_get_error(obj))return 2;
 int err=bpf_object__load(obj);std::ofstream("/verifier.log")<<log;if(err)return 2;
 int fd=bpf_program__fd(bpf_object__next_program(obj,nullptr));
 bpf_prog_info info={};unsigned size=sizeof(info);if(bpf_obj_get_info_by_fd(fd,&info,&size)||!info.jited_prog_len){perror("jit length");return 2;}
 std::vector<unsigned char> bytes(info.jited_prog_len);info={};info.jited_prog_len=bytes.size();info.jited_prog_insns=(unsigned long)bytes.data();
 if(bpf_obj_get_info_by_fd(fd,&info,&size)){perror("jit bytes");return 2;}
 printf("PX3_BOOT_EXPORT insns=%u jit_bytes=%u bytes=",info.xlated_prog_len/8,info.jited_prog_len);for(auto b:bytes)printf("%02x",b);puts("");
 bpf_object__close(obj);return 0;
}
