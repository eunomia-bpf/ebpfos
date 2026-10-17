// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <linux/btf.h>
#include <sys/ioctl.h>
#include <sched.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <vector>
#include <string>
#include "abi.h"
static bool save_machine(int fd,bpf_prog_info initial){
 std::vector<unsigned char> translated(initial.xlated_prog_len),jit(initial.jited_prog_len);
 std::vector<__u32> lengths(initial.nr_jited_func_lens);
 bpf_prog_info info={};info.xlated_prog_len=translated.size();info.xlated_prog_insns=(unsigned long)translated.data();
 info.jited_prog_len=jit.size();info.jited_prog_insns=(unsigned long)jit.data();
 info.nr_jited_func_lens=lengths.size();info.jited_func_lens=(unsigned long)lengths.data();
 __u32 size=sizeof(info);if(bpf_prog_get_info_by_fd(fd,&info,&size))return false;
 std::ofstream x("/output/translated.bin",std::ios::binary),j("/output/jit.bin",std::ios::binary),l("/output/function-lengths.csv");
 x.write((char *)translated.data(),translated.size());j.write((char *)jit.data(),jit.size());
 l<<"function,bytes\n";for(unsigned i=0;i<lengths.size();i++)l<<i<<','<<lengths[i]<<'\n';return x&&j&&l;
}
int main(int argc,char **argv){
 if(argc==3&&!strcmp(argv[1],"--type-id")){
  auto *btf=btf__parse(argv[2],nullptr);if(libbpf_get_error(btf))return 2;
  int id=btf__find_by_name_kind(btf,"timespec64",BTF_KIND_STRUCT);if(id<=0)return 2;
  const btf_type *type=btf__type_by_id(btf,id);const btf_member *first=btf_members(type);
  if(type->size!=16||btf_vlen(type)!=2||first->offset||strcmp(btf__name_by_offset(btf,first->name_off),"tv_sec"))return 2;
  printf("%d\n",id);btf__free(btf);return 0;
 }
 if(argc!=2)return 2;const char *mode=argv[1];bool compiled=strcmp(mode,"native")!=0;
 if(compiled&&strcmp(mode,"typed")&&strcmp(mode,"helper"))return 2;
 bpf_object *object=nullptr;int program=-1,map=-1,link=-1;
 if(compiled){
  static char log[4<<20];bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log;opts.kernel_log_size=sizeof(log);opts.kernel_log_level=2;
  object=bpf_object__open_file("/component.o",&opts);if(libbpf_get_error(object))return 3;
  int error=bpf_object__load(object);std::ofstream("/output/verifier.log")<<log;
  std::ofstream("/output/admission.csv")<<"error\n"<<error<<'\n';if(error)return 4;
  auto *p=bpf_object__next_program(object,nullptr);program=bpf_program__fd(p);
  bpf_map *m=nullptr;
  while((m=bpf_object__next_map(object,m)))if(bpf_map__value_size(m)==sizeof(read_counts)){
   if(map>=0)return 5;map=bpf_map__fd(m);
  }
  if(map<0)return 5;
  bpf_prog_info info={};__u32 size=sizeof(info);if(bpf_prog_get_info_by_fd(program,&info,&size)||!save_machine(program,info))return 6;
  std::ofstream("/output/program.csv")<<"instructions,jit_bytes\n"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<'\n';
  link=bpf_raw_tracepoint_open("nmi_fault_read_tp",program);if(link<0)return 7;
 }
 int dev=open("/dev/nmi-fault-read",O_RDWR);if(dev<0)return 8;
 printf("mode,cpu,index,mapped,guard_unmapped,fires,delivered,calls,value,status,value_errors,local_errors,timeouts,not_nmi,irq_enabled,missing_regs,changed_state,cr2_changes,cr2_restore_errors,errors\n");
 unsigned failures=0;
 for(unsigned cpu=0;cpu<4;cpu++)for(unsigned i=0;i<READ_CASES;i++){
  cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(cpu,&cpus);if(sched_setaffinity(0,sizeof(cpus),&cpus))return 9;
  unsigned key=0;read_counts before={},after={};if(compiled&&bpf_map_lookup_elem(map,&key,&before))return 10;
  read_request r={};r.compiled=compiled;r.index=i;if(ioctl(dev,READ_RUN,&r))return 11;
  if(compiled&&bpf_map_lookup_elem(map,&key,&after))return 12;
  read_cell cell=r.native;
  if(compiled){cell=after.cell[i];cell.calls-=before.cell[i].calls;cell.errors-=before.cell[i].errors;cell.local_errors-=before.cell[i].local_errors;}
  __u64 value=i>=2?(compiled?0:READ_INITIAL):i==0?0xa5a5a5a5a5a5a5a5ULL:0;
  __s64 status=i>=2?(!compiled?1:!strcmp(mode,"helper")?-14:0):0;
  bool bad=r.cpu!=cpu||!r.mapped||!r.guard_unmapped||r.fires!=READ_CALLS||r.delivered!=READ_CALLS||cell.calls!=READ_CALLS||cell.errors||cell.local_errors||cell.value!=value||cell.status!=status||r.timeouts||r.not_nmi||r.irq_enabled||r.missing_regs||r.changed_state||r.cr2_restore_errors;
  for(unsigned other=0;compiled&&other<READ_CASES;other++)if(other!=i)bad|=memcmp(&before.cell[other],&after.cell[other],sizeof(read_cell))!=0;
  failures+=bad;
  printf("%s,%u,%u,%u,%u,%llu,%llu,%llu,%llx,%lld,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%u\n",mode,cpu,i,r.mapped,r.guard_unmapped,r.fires,r.delivered,cell.calls,cell.value,cell.status,cell.errors,cell.local_errors,r.timeouts,r.not_nmi,r.irq_enabled,r.missing_regs,r.changed_state,r.cr2_changes,r.cr2_restore_errors,bad);
 }
 __u64 misses=0;if(compiled){bpf_prog_info info={};__u32 size=sizeof(info);if(bpf_prog_get_info_by_fd(program,&info,&size))return 13;misses=info.recursion_misses;failures+=misses!=0;}
 std::ofstream("/output/completion.csv")<<"calls,recursion_misses,failures\n"<<4*READ_CASES*READ_CALLS<<','<<misses<<','<<failures<<'\n';
 if(link>=0)close(link);close(dev);if(object)bpf_object__close(object);return failures?14:0;
}
