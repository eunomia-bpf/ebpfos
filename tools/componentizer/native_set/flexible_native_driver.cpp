// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <fcntl.h>
#include <string>
#include <fstream>
#include <map>
#include <sys/ioctl.h>
#include <unistd.h>
#include <vector>
struct observation { unsigned long address, input, result; };
static std::map<std::string,__u32> frames;
static std::vector<__u32> sizes;
static bpf_object *current_object;
static int prepare(struct bpf_program *program,struct bpf_prog_load_opts *opts,long) {
 if(!(bpf_program__flags(program)&BPF_F_TRUSTED_KERNEL))return 0;
 auto *btf=bpf_object__btf(current_object);sizes.clear();
 for(unsigned i=0;i<opts->func_info_cnt;++i) {
  auto *info=reinterpret_cast<const bpf_func_info *>(static_cast<const char *>(opts->func_info)+i*opts->func_info_rec_size);
  auto *type=btf__type_by_id(btf,info->type_id);if(!type||btf_kind(type)!=BTF_KIND_FUNC)return -1;
  auto *name=btf__name_by_offset(btf,type->name_off);auto found=frames.find(name?name:"");
  if(found==frames.end())return -1;sizes.push_back(found->second);
 }
 opts->trusted_stack_sizes=sizes.data();opts->trusted_stack_size_cnt=sizes.size();return 0;
}
int main(int argc,char **argv)
{
 if(argc<3 || argc>5)return 2;
 if(argc==5) {
  std::ifstream input(argv[4]);std::string name;__u32 size;
  while(input>>name>>size)frames[name]=size;
  libbpf_prog_handler_opts handler{};handler.sz=sizeof(handler);handler.prog_prepare_load_fn=prepare;
  if(libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler)<0)return 13;
 }
 const char *symbol=argc>=4?argv[3]:"init_mm";
 auto *symbols=fopen("/proc/kallsyms","r");if(!symbols)return 3;
 unsigned long address=0,value;char kind,name[256];
 while(fscanf(symbols,"%lx %c %255s\n",&value,&kind,name)==3)
  if(!strcmp(name,symbol)){address=value;break;}
 fclose(symbols);if(!address)return 4;
 int oracle=open("/dev/flexible_oracle",O_RDONLY);if(oracle<0)return 5;
 bpf_object *object=nullptr;bpf_program *program=nullptr;
 std::vector<char> log(4<<20);bool trusted=false;
 for(unsigned attempt=0;attempt<(argc==5?2U:1U);++attempt) {
  trusted=attempt;
  object=bpf_object__open_file(argv[1],nullptr);if(libbpf_get_error(object))return 6;
  current_object=object;
  program=bpf_object__find_program_by_name(object,"flexible_storage");if(!program)return 7;
  if(argc==5)bpf_program__set_flags(program,BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT|
      (trusted?BPF_F_TRUSTED_KERNEL:0));
  log.assign(log.size(),0);bpf_program__set_log_buf(program,log.data(),log.size());
  bpf_program__set_log_level(program,2);int rc=bpf_object__load(object);
  auto *file=fopen((std::string(argv[2])+(trusted?"/flexible.trusted":"/flexible.verifier")).c_str(),"w");if(!file)return 8;
  fputs(log.data(),file);fclose(file);if(!rc)break;
  bpf_object__close(object);object=nullptr;
 }
 if(!object)return 9;
 unsigned errors=0,nonzero=0;
 unsigned static_fallbacks=trusted || strstr(log.data(),"Validating flexible_read()")?0:1;
 for(unsigned i=0;i<4096;++i){
  unsigned long context[38]{};context[0]=i;
  observation expected{address,i,0};if(ioctl(oracle,1,&expected))return 10;
  bpf_test_run_opts run{};run.sz=sizeof(run);run.ctx_in=context;run.ctx_size_in=sizeof(context);
  if(bpf_prog_test_run_opts(bpf_program__fd(program),&run)||run.retval)return 11;
  errors+=context[22]!=expected.result;nonzero+=expected.result!=0;
 }
 bpf_prog_info info{};unsigned info_size=sizeof(info);
 if(bpf_prog_get_info_by_fd(bpf_program__fd(program),&info,&info_size))return 14;
 if(info.tier!=(trusted?BPF_PROG_TIER_TRUSTED:BPF_PROG_TIER_VERIFIED))return 15;
 printf("program,comparisons,errors,nonzero,tier,static_fallbacks\nflexible_storage,4096,%u,%u,%s,%u\n",errors,nonzero,trusted?"trusted":"ordinary",static_fallbacks);
 bpf_object__close(object);close(oracle);return errors||!nonzero?12:0;
}
