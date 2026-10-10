// SPDX-License-Identifier: GPL-2.0
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <sys/ioctl.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <fstream>
int main(int argc,char**argv){
 if(argc!=2)return 2;bool compiled=argv[1][0]=='b';
 static char log[1<<20];LIBBPF_OPTS(bpf_object_open_opts,opts,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2);
 auto*obj=bpf_object__open_file("/component.o",&opts);if(libbpf_get_error(obj))return 2;
 int err=bpf_object__load(obj);std::ofstream("/verifier.log")<<log;if(err)return 2;
 int prog=bpf_program__fd(bpf_object__next_program(obj,nullptr));
 bpf_prog_info info={};unsigned size=sizeof(info);if(bpf_obj_get_info_by_fd(prog,&info,&size))return 2;
 printf("PX3_ORDER_COMPONENT insns=%u jit_bytes=%u mode=%s\n",info.xlated_prog_len/8,info.jited_prog_len,compiled?"bpf":"native");fflush(stdout);
 int fd=open("/dev/px3-ordering",O_RDWR);if(fd<0||ioctl(fd,_IO(0xf7,1),prog))return 2;
 if(ioctl(fd,_IO(0xf7,compiled?3:2),0)){perror("ordering");return 2;}
 puts("PX3_ORDER_DONE");close(fd);bpf_object__close(obj);return 0;
}
