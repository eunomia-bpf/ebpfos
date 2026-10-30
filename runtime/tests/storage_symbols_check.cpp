// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <map>
#include <string>
#include <vector>
#include <fcntl.h>
#include <sys/ioctl.h>
#include <sched.h>
#include <unistd.h>
#include "../aot/export.h"
struct sample { unsigned long input, offset, result, address; };
static std::map<std::string,__u32> frames;
static std::vector<__u32> sizes;
static bpf_object *object;
static int prepare(bpf_program *program,bpf_prog_load_opts *opts,long)
{
 if(!(bpf_program__flags(program)&BPF_F_TRUSTED_KERNEL))return 0;
 auto *types=bpf_object__btf(object);sizes.clear();
 for(unsigned i=0;i<opts->func_info_cnt;++i) {
  auto *info=(const bpf_func_info *)((const char *)opts->func_info+i*opts->func_info_rec_size);
  auto *type=btf__type_by_id(types,info->type_id);
  if(!type||btf_kind(type)!=BTF_KIND_FUNC)return -EINVAL;
  auto found=frames.find(btf__name_by_offset(types,type->name_off));
  if(found==frames.end())return -ENOENT;sizes.push_back(found->second);
 }
 opts->trusted_stack_sizes=sizes.data();opts->trusted_stack_size_cnt=sizes.size();return 0;
}
int main(int argc,char **argv)
{
 if(argc!=2 && argc!=5)return 2;
 libbpf_set_print([](libbpf_print_level, const char *format, va_list args) {
  return vfprintf(stderr,format,args);
 });
 cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(0,&cpus);
 if(sched_setaffinity(0,sizeof(cpus),&cpus))return 3;
 int oracle=open("/dev/storage_symbols",O_RDONLY);if(oracle<0)return 4;
 bpf_program *program=nullptr;
 bool address_only=argc==5 && !strcmp(argv[4],"address");
 if(argc==5) {
  std::ifstream input(argv[2]);std::string name;__u32 size;
  while(input>>name>>size)frames[name]=size;
  libbpf_prog_handler_opts handler{};handler.sz=sizeof(handler);handler.prog_prepare_load_fn=prepare;
  if(libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,(bpf_attach_type)0,&handler)<0)return 5;
  std::vector<char> log(4<<20);
  for(unsigned attempt=0;attempt<(address_only?1U:2U);++attempt) {
   object=bpf_object__open_file(argv[1],nullptr);if(libbpf_get_error(object))return 6;
   program=bpf_object__find_program_by_name(object,address_only?"storage_address":"storage_program");if(!program)return 7;
   bpf_program *other;
   bpf_object__for_each_program(other,object)if(other!=program)bpf_program__set_autoload(other,false);
   bpf_program__set_flags(program,BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT|(attempt?BPF_F_TRUSTED_KERNEL:0));
   log.assign(log.size(),0);bpf_program__set_log_buf(program,log.data(),log.size());bpf_program__set_log_level(program,2);
   int rc=bpf_object__load(object);
   auto *out=fopen((std::string(argv[3])+(attempt?"/trusted.log":"/verifier.log")).c_str(),"w");
   if(!out)return 8;fputs(log.data(),out);fclose(out);
   if(!rc)break;bpf_object__close(object);object=nullptr;
  }
  if(!object)return 9;
 }
 unsigned long checksum=0;
 const char *address_text=getenv("EBPFOS_STORAGE_EXPECTED_ADDRESS");
 unsigned long address=address_text?strtoul(address_text,nullptr,16):0;
 for(unsigned long i=0;i<4096;++i) {
  sample value{i,0,0,0};if(ioctl(oracle,1,&value))return 10;
  static const unsigned long pool[]={43,47,53,59};
  unsigned long expected=(i+17)^((i*3+23)*3)^(i*7+31)^(41*5)^(i*11+37)^pool[i&3]^
      (unsigned char)"original storage"[i&7]^i;
  if(value.result!=expected) {
   fprintf(stderr,"native/AOT mismatch input=%lu expected=%lu actual=%lu\n",i,expected,value.result);return 11;
  }
  if(program) {
   unsigned long expected_result=address_only?(address_text?address:value.address):value.result;
   unsigned long context[38]{};context[0]=i;context[1]=value.offset;
   bpf_test_run_opts opts{};opts.sz=sizeof(opts);opts.ctx_in=context;opts.ctx_size_in=sizeof(context);
   if(bpf_prog_test_run_opts(bpf_program__fd(program),&opts)||opts.retval||
      context[22]!=expected_result) {
    fprintf(stderr,"runtime mismatch input=%lu expected=%lu actual=%lu errno=%d\n",
            i,expected_result,context[22],errno);return 12;
   }
  }
  checksum^=value.result+i;
 }
 printf("storage comparison passed checksum=%lu\n",checksum);
 fflush(stdout);
 if(program) {
  bpf_prog_info info{};unsigned length=sizeof(info);
  if(bpf_prog_get_info_by_fd(bpf_program__fd(program),&info,&length))return 15;
  if(info.tier!=(address_only?BPF_PROG_TIER_VERIFIED:BPF_PROG_TIER_TRUSTED)) {
   fprintf(stderr,"unexpected tier=%u address_only=%d\n",info.tier,address_only);return 16;
  }
  auto *out=fopen((std::string(argv[3])+"/objects.csv").c_str(),"w");if(!out)return 13;
  fputs("program,index,function,tier,error,file,bytes\n",out);
  int rc=aot_export_fd(bpf_program__fd(program),"storage",argv[3],out);fclose(out);if(rc)return 14;
 }
 bpf_object__close(object);close(oracle);return 0;
}
