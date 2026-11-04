/* SPDX-License-Identifier: GPL-2.0-only */
/* Process-at-open plus file-object selection uses the existing operations map. */
#include "../link/btf_slots.h"
static int plt_file_rule(int process,unsigned type)
{
 struct bpf_insn i[]={
  INS(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0),
  INS(BPF_LDX|BPF_MEM|BPF_DW,2,1,offsetof(struct bpf_kernel_rule_ctx,task),0),
  INS(BPF_JMP|BPF_JNE|BPF_K,2,0,6,process),
  INS(BPF_LDX|BPF_MEM|BPF_DW,2,1,offsetof(struct bpf_kernel_rule_ctx,binding),0),
  INS(BPF_JMP|BPF_JNE|BPF_K,2,0,4,type),
  INS(BPF_LDX|BPF_MEM|BPF_DW,2,1,offsetof(struct bpf_kernel_rule_ctx,sample_hash),0),
  INS(BPF_ALU64|BPF_AND|BPF_K,2,0,0,1),
  INS(BPF_JMP|BPF_JNE|BPF_K,2,0,1,0),
  INS(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,1),
  INS(BPF_JMP|BPF_EXIT,0,0,0,0)};
 char log[65536]={};int fd=rt_kernel_rule_load(i,sizeof(i)/sizeof(i[0]),log,sizeof(log),"process_file");
 FILE *out=fopen("/output/file-rule-verifier.log","w");if(out){fputs(log,out);fclose(out);}
 check("file_rule_verified",fd>=0,1);return fd;
}
static struct l6_plt_file plt_file_info(int probe,int file,unsigned offset)
{
 struct l6_plt_file info={.fd=file,.method_offset=offset};
 check("file_metadata",ioctl(probe,L6_PLT_FILE,&info),0);
 check("file_task_number_zero",info.token,0);return info;
}
static void plt_file_cost(FILE *out,int file,const char *mode,int expected)
{
 for(unsigned trial=0;trial<3;++trial) {
  struct plt_cpu_counter counter=plt_counter_open(3);unsigned wrong=0;
  plt_counter_start(&counter);uint64_t start=plt_clock();
  for(unsigned i=0;i<1000000;++i) {
   int result=fsync(file);wrong+=(result?errno:0)!=expected;
  }
  uint64_t elapsed=plt_clock()-start;struct plt_cpu_read count=plt_counter_stop(&counter);
  if(counter.fd>=0)close(counter.fd);
  check("file_million_errno",wrong,0);
  fprintf(out,"%s,%u,1000000,%llu,%llu,%d,%llu,%llu,%u\n",mode,trial,
   (unsigned long long)elapsed,(unsigned long long)count.value,counter.error,
   (unsigned long long)count.enabled,(unsigned long long)count.running,wrong);fflush(out);
 }
}
static void plt_file_id_gone(unsigned id,int map)
{
 uint64_t start=plt_clock();int gone=0;
 while(plt_clock()-start<30000000000ULL) {
  int fd=map?bpf_map_get_fd_by_id(id):bpf_prog_get_fd_by_id(id);
  if(fd<0){check("file_retired_errno",errno,ENOENT);gone=1;break;}
  close(fd);usleep(10000);
 }
 check("file_retired_identity",gone,1);
 FILE *out=fopen("/output/file-retirement.csv","a");
 fprintf(out,"%s,%u,%d,%llu\n",map?"map":"program",id,gone,(unsigned long long)(plt_clock()-start));fclose(out);
}
static int plt_file_checks(struct btf *types)
{
 cpu_set_t cpu;CPU_ZERO(&cpu);CPU_SET(3,&cpu);check("file_affinity",sched_setaffinity(0,sizeof(cpu),&cpu),0);
 int type=btf__find_by_name_kind(types,"file_operations",BTF_KIND_STRUCT);
 int variable=btf__find_by_name_kind(types,"ovl_file_operations",BTF_KIND_VAR);
 check("file_table_type",type>0,1);check("file_table_variable",variable>0,1);
 unsigned offset=0;check("file_fsync_offset",rt_btf_method_slot(types,type,"fsync",&offset,NULL),0);
 unsigned size=btf__resolve_size(types,type);
 int body=plt_body_export("/ovl-fsync.o","ovl_fsync","/output/file-body-verifier.log");
 struct bpf_prog_info pi={};unsigned length=sizeof(pi);
 check("file_body_info",bpf_prog_get_info_by_fd(body,&pi,&length),0);check("file_body_verified",pi.verified_insns>0,1);
 int map=rt_operations_map_create(0,type,variable,size,"plt_file");check("file_map_create",map>=0,1);
 struct rt_btf_method method={.offset=offset,.fd=body};
 check("file_map_populate",rt_btf_operations_populate(map,size,&method,1),0);
 struct bpf_map_info mi={};length=sizeof(mi);check("file_map_info",bpf_map_get_info_by_fd(map,&mi,&length),0);
 int probe=object(),before=open("/merged/shared",O_RDONLY);check("file_open_native",before>=0,1);
 struct l6_plt_file baseline=plt_file_info(probe,before,offset);
 FILE *cost=fopen("/output/file-cost.csv","w");check("file_cost_output",!!cost,1);
 fputs("mode,trial,iterations,nanoseconds,retired_instructions,perf_error,enabled,running,wrong\n",cost);
 plt_file_cost(cost,before,"no_rule",0);
 int rule=plt_file_rule(getpid(),type);
 struct bpf_kernel_rule_version version={.operations_count=1,.operations_fds=(uintptr_t)&map};
 int link=rt_kernel_rule_link(rule,&version,1,0);check("file_rule_link",link>=0,1);
 int files[128],count=0,selected=-1,unselected=-1;
 FILE *objects=fopen("/output/file-objects.csv","w");
 fputs("fd,identity,sample_hash,selected,table,method,binding,inode,device,task_number\n",objects);
 while(count<128&&(selected<0||unselected<0)) {
  int fd=open("/merged/shared",O_RDONLY);check("file_open_under_rule",fd>=0,1);files[count++]=fd;
  struct l6_plt_file info=plt_file_info(probe,fd,offset);unsigned hash=sampling_hash(info.identity),chosen=!(hash&1);
  int result=fsync(fd);check("file_hash_predicted_errno",result?errno:0,chosen?EAGAIN:0);
  check("file_object_binding",!!info.binding,chosen);
  check("file_same_inode",info.inode,baseline.inode);check("file_same_device",info.device,baseline.device);
  check("file_table_changed",info.table!=baseline.table,chosen);check("file_method_changed",info.method!=baseline.method,chosen);
  fprintf(objects,"%d,%llu,%u,%u,%llu,%llu,%llu,%llu,%llu,%u\n",fd,
   (unsigned long long)info.identity,hash,chosen,(unsigned long long)info.table,
   (unsigned long long)info.method,(unsigned long long)info.binding,
   (unsigned long long)info.inode,(unsigned long long)info.device,info.token);
  if(chosen)selected=fd;else unselected=fd;
 }
 fclose(objects);check("file_both_choices",selected>=0&&unselected>=0,1);
 plt_file_cost(cost,unselected,"rule_file_unselected",0);plt_file_cost(cost,selected,"rule_file_selected",EAGAIN);
 fflush(NULL);pid_t child=fork();check("file_process_fork",child>=0,1);
 if(!child) {
  int opened=-1,childfiles[128],childcount=0;
  FILE *negative=fopen("/output/file-other-process.csv","w");
  check("file_negative_output",!!negative,1);
  fputs("pid,parent_pid,identity,sample_hash,would_select_parent,binding,table,method,task_number\n",negative);
  while(childcount<128&&opened<0) {
   int candidate=open("/merged/shared",O_RDONLY);check("file_other_process_open",candidate>=0,1);
   childfiles[childcount++]=candidate;
   struct l6_plt_file info=plt_file_info(probe,candidate,offset);
   unsigned hash=sampling_hash(info.identity),would_select=!(hash&1);
   check("file_other_process_default",info.binding,0);
   check("file_other_process_native_table",info.table,baseline.table);
   check("file_other_process_native_method",info.method,baseline.method);
   fprintf(negative,"%d,%d,%llu,%u,%u,%llu,%llu,%llu,%u\n",getpid(),getppid(),
    (unsigned long long)info.identity,hash,would_select,(unsigned long long)info.binding,
    (unsigned long long)info.table,(unsigned long long)info.method,info.token);
   if(would_select)opened=candidate;
  }
  fclose(negative);check("file_process_conjunction_control",opened>=0,1);
  plt_file_cost(cost,opened,"other_process_fresh",0);
  plt_file_cost(cost,selected,"other_process_inherited_selected",EAGAIN);
  fclose(cost);for(int i=0;i<childcount;++i)close(childfiles[i]);_exit(0);
 }
 int status;check("file_child_reaped",waitpid(child,&status,0),child);check("file_child_status",status,0);
 check("file_rule_detach",bpf_link_detach(link),0);close(link);close(rule);close(body);close(map);
 int reference=bpf_prog_get_fd_by_id(pi.id);check("file_retained_body_alive",reference>=0,1);close(reference);
 plt_file_cost(cost,selected,"retained_after_detach",EAGAIN);
 int fresh=open("/merged/shared",O_RDONLY);check("file_fresh_after_detach",fresh>=0,1);
 check("file_fresh_default",plt_file_info(probe,fresh,offset).binding,0);
 plt_file_cost(cost,fresh,"fresh_after_detach",0);close(fresh);
 FILE *memory=fopen("/output/file-memory.csv","w");
 int ops=btf__find_by_name_kind(types,"ebpfos_operations",BTF_KIND_STRUCT);
 fprintf(memory,"file_bytes,file_binding_pointer_bytes,operations_struct_bytes,table_bytes,program_reported_jited_bytes\n%llu,8,%lld,%u,%u\n",
  (unsigned long long)baseline.file_bytes,ops>0?(long long)btf__resolve_size(types,ops):-1LL,size,pi.jited_prog_len);fclose(memory);
 for(int i=0;i<count;++i)close(files[i]);close(before);close(probe);fclose(cost);
 FILE *retired=fopen("/output/file-retirement.csv","w");fputs("kind,id,reclaimed,observed_ns\n",retired);fclose(retired);
 plt_file_id_gone(mi.id,1);plt_file_id_gone(pi.id,0);return 0;
}
