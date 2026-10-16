// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <linux/capability.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
static int prepare(bpf_program *,bpf_prog_load_opts *opts,long) {
 opts->prog_flags|=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT;return 0;
}
static unsigned long long address(const char *name) {
 std::ifstream file("/proc/kallsyms");unsigned long long value;std::string kind,symbol;
 while(file>>std::hex>>value>>kind>>symbol) {std::string rest;std::getline(file,rest);if(symbol==name)return value;}
 return 0;
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;bool denied=std::string(argv[4])=="no-boot";
 if(denied) {
  __user_cap_header_struct h={_LINUX_CAPABILITY_VERSION_3,0};__user_cap_data_struct data[2]={};
  if(syscall(SYS_capget,&h,data))return 3;
  unsigned word=CAP_SYS_BOOT/32,bit=1U<<(CAP_SYS_BOOT%32);
  data[word].effective&=~bit;data[word].permitted&=~bit;data[word].inheritable&=~bit;
  if(syscall(SYS_capset,&h,data))return 4;
 }
 LIBBPF_OPTS(libbpf_prog_handler_opts,handler,.prog_prepare_load_fn=prepare);
 if(libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,(bpf_attach_type)0,&handler)<0)return 5;
 std::vector<char> log(8<<20);
 LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=2);
 auto *object=bpf_object__open_file(argv[1],&options);if(libbpf_get_error(object))return 6;
 int error=bpf_object__load(object);std::ofstream(std::string(argv[3])+".verifier")<<log.data();
 printf("load,%d\n",error);
 if(denied) {bool expected=error && strstr(log.data(),"destructive kfunc calls require CAP_SYS_BOOT capability");bpf_object__close(object);return expected?0:7;}
 if(error){bpf_object__close(object);return 8;}
 int fd=bpf_program__fd(bpf_object__next_program(object,nullptr));
 auto valid=address(argv[2]),wrong=address("native_sched_clock"),data=address("init_task");if(!valid || !wrong || !data)return 11;
 unsigned long context[38]={};unsigned failures=0;
 struct Case {const char *name;unsigned long long target;unsigned expected;} cases[]={
  {"valid_noop_witness",valid,0},{"null",0,2},{"interior",valid+1,2},{"wrong_prototype",wrong,2},{"data",data,2}};
 for(auto item:cases) {
  context[0]=item.target;
  LIBBPF_OPTS(bpf_test_run_opts,run,.ctx_in=context,.ctx_size_in=sizeof(context));
  error=bpf_prog_test_run_opts(fd,&run);printf("case,%s,%d,%u,%u\n",item.name,error,run.retval,item.expected);
  failures+=error || run.retval!=item.expected;
 }
 bpf_object__close(object);return failures?13:0;
}
