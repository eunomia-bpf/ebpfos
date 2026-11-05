/* SPDX-License-Identifier: GPL-2.0-only */
/* Held verified callers use the existing rule and entry interfaces. */
struct plt_gate { unsigned entered, left, expired; };
struct plt_held { pthread_t thread; _Atomic int tid, start, done; long old, next; };
static struct plt_held plt_held[4];
static void *plt_held_worker(void *opaque)
{
 unsigned i=(struct plt_held *)opaque-plt_held;struct plt_held *w=opaque;
 cpu_set_t cpu;CPU_ZERO(&cpu);CPU_SET(i,&cpu);int fd=object();
 if(pthread_setaffinity_np(pthread_self(),sizeof(cpu),&cpu)){w->old=-999;return NULL;}
 pthread_setname_np(pthread_self(),"Hplt");
 atomic_store(&w->tid,syscall(SYS_gettid));
 while(!atomic_load(&w->start))sched_yield();
 w->old=ioctl(fd,L6_PLT_HOLD,i);
 /* This is the very first target invocation after the held syscall returns. */
 w->next=ioctl(fd,L6_PLT_CALL,0);
 atomic_store(&w->done,1);close(fd);return NULL;
}
static int plt_wait_gate(int mapfd,struct plt_gate *g)
{
 uint64_t start=plt_clock();unsigned key=0;
 while(plt_clock()-start<15000000000ULL) {
  if(bpf_map_lookup_elem(mapfd,&key,g))return 0;
  unsigned found=0;for(unsigned i=0;i<4;++i)found+=g[i].entered==1;
  if(found==4)return 1;
  usleep(100);
 }
 return 0;
}
static void plt_release_held(void)
{
 for(unsigned i=0;i<4;++i) {
  char path[128];snprintf(path,sizeof(path),"/proc/self/task/%d/comm",atomic_load(&plt_held[i].tid));
  write_text(path,"Gplt");
 }
}
static int plt_body_alive(unsigned id)
{
 int fd=bpf_prog_get_fd_by_id(id);if(fd<0){check("held_id_absence_errno",errno,ENOENT);return 0;}close(fd);return 1;
}
static int plt_held_rule(int selected)
{
 struct bpf_insn insns[15];unsigned n=0;
 insns[n++]=INS(BPF_LDX|BPF_MEM|BPF_DW,2,1,offsetof(struct bpf_kernel_rule_ctx,task),0);
 for(unsigned i=0;i<4;++i) {
  insns[n++]=INS(BPF_JMP|BPF_JNE|BPF_K,2,0,2,atomic_load(&plt_held[i].tid));
  insns[n++]=INS(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,selected);
  insns[n++]=INS(BPF_JMP|BPF_EXIT,0,0,0,0);
 }
 insns[n++]=INS(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0);
 insns[n++]=INS(BPF_JMP|BPF_EXIT,0,0,0,0);
 return rt_kernel_rule_load(insns,n,NULL,0,"held_select");
}
static void plt_capture(const char *input,const char *output)
{
 FILE *src=fopen(input,"r"),*dst=fopen(output,"w");
 if(!dst){if(src)fclose(src);return;}
 if(!src){fprintf(dst,"open failed errno=%d\n",errno);fclose(dst);return;}
 char buf[4096];size_t count;
 while((count=fread(buf,1,sizeof(buf),src)))fwrite(buf,1,count,dst);
 fprintf(dst,"\nread_errno=%d\n",ferror(src)?errno:0);fclose(src);fclose(dst);
}
static void plt_probe_write(FILE *out,const char *name,const char *value)
{
 char path[160];snprintf(path,sizeof(path),"/sys/kernel/tracing/%s",name);
 int flags=O_WRONLY;if(!strcmp(name,"trace"))flags|=O_TRUNC;
 int f=open(path,flags),error=errno;ssize_t result=-1;
 if(f>=0){result=write(f,value,strlen(value));error=errno;close(f);}
 fprintf(out,"%s,%ld,%d\n",name,(long)result,result<0?error:0);
}
static void plt_kprobe_probe(int fd,const char *label)
{
 char output[160];snprintf(output,sizeof(output),"/output/kprobe-%s-status.csv",label);
 FILE *out=fopen(output,"w");check("kprobe_status_output",!!out,1);
 fputs("operation,result,errno\n",out);
 plt_probe_write(out,"tracing_on","0");plt_probe_write(out,"current_tracer","nop");
 plt_probe_write(out,"trace","");
 plt_probe_write(out,"kprobe_events","p:plt_poc l6_plt_target");
 plt_probe_write(out,"events/kprobes/plt_poc/enable","1");
 plt_probe_write(out,"tracing_on","1");
 for(unsigned i=0;i<100;++i)ioctl(fd,L6_PLT_CALL,0);
 plt_probe_write(out,"tracing_on","0");
 plt_probe_write(out,"events/kprobes/plt_poc/enable","0");
 snprintf(output,sizeof(output),"/output/kprobe-%s.txt",label);
 plt_capture("/sys/kernel/tracing/trace",output);
 snprintf(output,sizeof(output),"/output/kprobe-%s-profile.txt",label);
 plt_capture("/sys/kernel/tracing/kprobe_profile",output);
 plt_probe_write(out,"kprobe_events","-:plt_poc");fclose(out);
}
static void plt_trace_probe(int fd,const char *label)
{
 mkdir("/sys/kernel/tracing",0755);
 int mounted=mount("tracefs","/sys/kernel/tracing","tracefs",0,NULL);
 char output[128];snprintf(output,sizeof(output),"/output/ftrace-%s-status.csv",label);
 FILE *out=fopen(output,"w");
 fprintf(out,"operation,result,errno\nmount,%d,%d\n",mounted,errno);
 int clear=open("/sys/kernel/tracing/trace",O_WRONLY|O_TRUNC);if(clear>=0)close(clear);
 const char *names[]={"set_ftrace_filter","current_tracer","tracing_on"};
 const char *values[]={"l6_plt_target","function","1"};
 for(unsigned i=0;i<3;++i) {
  char path[128];snprintf(path,sizeof(path),"/sys/kernel/tracing/%s",names[i]);
  int f=open(path,O_WRONLY);int e=errno;ssize_t result=-1;
  if(f>=0){result=write(f,values[i],strlen(values[i]));e=errno;close(f);}
  fprintf(out,"%s,%ld,%d\n",names[i],(long)result,result<0?e:0);
 }
 for(unsigned i=0;i<100;++i)ioctl(fd,L6_PLT_CALL,0);
 snprintf(output,sizeof(output),"/output/ftrace-%s.txt",label);
 plt_capture("/sys/kernel/tracing/trace",output);
 for(unsigned i=1;i<3;++i) {
  char path[128];snprintf(path,sizeof(path),"/sys/kernel/tracing/%s",names[i]);
  int f=open(path,O_WRONLY);if(f>=0){const char *v=i==1?"nop":"0";write(f,v,strlen(v));close(f);}
 }
 fclose(out);
 if(getenv("L6_PLT_TRACING"))plt_kprobe_probe(fd,label);
}
static int plt_tracing_checks(struct btf *types,int btf)
{
 unsigned target=btf__find_by_name_kind(types,"l6_plt_target",BTF_KIND_FUNC);
 check("trace_target",target>0,1);int fd=object(),body=plt_body(btf,target,18);
 plt_trace_probe(fd,"native");
 pid_t pids[1];int to[1][2],from[1][2];plt_dispatch_children(fd,1,pids,to,from);
 int rule=plt_dispatch_rule(pids,1,getpid(),0);
 struct bpf_kernel_rule_function fn={.btf_obj_fd=btf,.btf_id=target,.prog_fd=body};
 struct bpf_kernel_rule_version version={.function_count=1,.function_btf_ids=(uintptr_t)&fn};
 int link=rt_kernel_rule_link(rule,&version,1,0);check("trace_rule_link",link>=0,1);
 plt_dispatch_wake(1,to,from,1);check("trace_unselected_before",ioctl(fd,L6_PLT_CALL,0),17);
 plt_trace_probe(fd,"stubbed");
 check("trace_unselected_after",ioctl(fd,L6_PLT_CALL,0),17);plt_dispatch_wake(1,to,from,1);
 check("trace_detach",bpf_link_detach(link),0);close(link);plt_dispatch_wake(1,to,from,0);
 check("trace_child_quit",write(to[0][1],"q",1),1);int status;
 check("trace_child_reaped",waitpid(pids[0],&status,0),pids[0]);check("trace_child_exit",status,0);
 close(to[0][1]);close(from[0][0]);close(rule);close(body);close(fd);return 0;
}
static int plt_retire_checks(struct btf *types,int btf)
{
 unsigned target=btf__find_by_name_kind(types,"l6_plt_target",BTF_KIND_FUNC);
 check("held_target",target>0,1);
 cpu_set_t cpu;CPU_ZERO(&cpu);CPU_SET(4,&cpu);check("held_controller_cpu",sched_setaffinity(0,sizeof(cpu),&cpu),0);
 int next=plt_body(btf,target,18),fd=object();
 plt_trace_probe(fd,"native");
 FILE *out=fopen("/output/held-retirement.csv","w");check("held_output",!!out,1);
 fputs("round,mode,operation,body_id,held_callers,alive_before_release,expired,first_return_wrong,reclaimed,retirement_ns,publish_ns\n",out);
 for(unsigned round=0;round<64;++round) {
  char log[262144]={};struct bpf_object *obj=bpf_object__open_file("/body-hold.o",NULL);
  check("held_open",libbpf_get_error(obj),0);struct bpf_program *p=bpf_object__next_program(obj,NULL);
  bpf_program__set_type(p,BPF_PROG_TYPE_TRACING);bpf_program__set_expected_attach_type(p,BPF_TRACE_REPLACE);
  bpf_program__set_flags(p,BPF_F_EBPFOS_COMPONENT);
  check("held_attach_target",bpf_program__set_attach_target(p,0,"l6_plt_target"),0);
  bpf_program__set_log_buf(p,log,sizeof(log));bpf_program__set_log_level(p,1);
  struct bpf_map *map=bpf_object__find_map_by_name(obj,".bss");
  check("held_control_map",!!map,1);
  check("held_map_no_mmap",bpf_map__set_map_flags(map,bpf_map__map_flags(map)&~BPF_F_MMAPABLE),0);
  int error=bpf_object__load(obj);FILE *verify=fopen("/output/held-verifier.log","w");fputs(log,verify);fclose(verify);
  check("held_verified",error,0);
  int mapfd=dup(bpf_map__fd(map)),body=dup(bpf_program__fd(p));
  struct plt_gate g[4]={};
  struct bpf_prog_info info={};unsigned len=sizeof(info);
  check("held_program_info",bpf_prog_get_info_by_fd(body,&info,&len),0);check("held_verified_count",info.verified_insns>0,1);
  bpf_object__close(obj);memset(plt_held,0,sizeof(plt_held));
  for(unsigned i=0;i<4;++i)check("held_pthread",pthread_create(&plt_held[i].thread,NULL,plt_held_worker,&plt_held[i]),0);
  for(unsigned i=0;i<4;++i)while(!atomic_load(&plt_held[i].tid))usleep(100);
  int selected=plt_held_rule(1);check("held_rule",selected>=0,1);
  struct bpf_kernel_rule_function choices[]={
   {.btf_obj_fd=btf,.btf_id=target,.prog_fd=body},
   {.btf_obj_fd=btf,.btf_id=target,.prog_fd=next}};
  struct bpf_kernel_rule_version versions[]={
   {.function_count=1,.function_btf_ids=(uintptr_t)&choices[0]},
   {.function_count=1,.function_btf_ids=(uintptr_t)&choices[1]}};
  int updated=plt_held_rule(round&1?0:2);check("held_updated_rule",updated>=0,1);
  int link=rt_kernel_rule_link(selected,versions,2,0);check("held_link",link>=0,1);

  for(unsigned i=0;i<4;++i)atomic_store(&plt_held[i].start,1);
  int entered=plt_wait_gate(mapfd,g);
  if(!entered)plt_release_held();
  check("held_four_entered",entered,1);
  if(!round) {
   plt_trace_probe(fd,"stubbed");plt_dispatch_dump(fd,2,"held");
   char stacks[L6_PLT_STACK_BYTES]={};
   check("held_cpu_stacks",ioctl(fd,L6_PLT_STACK,stacks),0);
   FILE *capture=fopen("/output/held-cpu-stacks.txt","w");
   for(unsigned i=0;i<L6_PLT_STACK_BYTES/4096;++i)fputs(stacks+i*4096,capture);
   fclose(capture);
  }
  int retirement=round>=32;
  uint64_t start=plt_clock();
  check("held_atomic_update",rt_kernel_rule_update(link,updated,selected),0);
  if(retirement){check("held_detach",bpf_link_detach(link),0);close(link);close(body);}
  struct bpf_kernel_rule_function newfn={.btf_obj_fd=btf,.btf_id=target,.prog_fd=next};
  struct bpf_kernel_rule_version newver={.function_count=1,.function_btf_ids=(uintptr_t)&newfn};
  int replacement=!retirement||(round&1)?-1:rt_kernel_rule_link(selected,&newver,1,0);
  uint64_t publish=plt_clock()-start;
  int alive=plt_body_alive(info.id),expired=0;
  unsigned key=0;check("held_read_gates",bpf_map_lookup_elem(mapfd,&key,g),0);
  unsigned left=0;
  for(unsigned i=0;i<4;++i){expired+=g[i].expired;left+=g[i].left;}
  /* Fail before release if a supposedly held caller has already left. */
  int all_held=!left&&!expired;
  plt_release_held();
  check("held_before_release",all_held,1);
  if(retirement&&!(round&1))check("held_replacement_link",replacement>=0,1);
  unsigned wrong=0;
  for(unsigned i=0;i<4;++i) {
   check("held_join",pthread_join(plt_held[i].thread,NULL),0);
   wrong+=plt_held[i].old!=94+(long)i || plt_held[i].next!=(round&1?17:18);
  }
  check("held_read_final_gates",bpf_map_lookup_elem(mapfd,&key,g),0);
  for(unsigned i=0;i<4;++i)expired+=g[i].expired;
  check("held_all_inflight_retained",alive,1);check("held_no_expiry",expired,0);check("held_next_return_correct",wrong,0);
  close(mapfd);
  if(!retirement){check("held_after_return_detach",bpf_link_detach(link),0);close(link);close(body);}
  start=plt_clock();while(plt_body_alive(info.id)&&plt_clock()-start<30000000000ULL)usleep(10000);
  int reclaimed=!plt_body_alive(info.id);
  fprintf(out,"%u,%s,%s,%u,4,%d,%d,%u,%d,%llu,%llu\n",round,retirement?"retirement":"in_link",round&1?"rollback":"switch",info.id,alive,expired,wrong,reclaimed,
   (unsigned long long)(plt_clock()-start),(unsigned long long)publish);fflush(out);
  check("held_body_reclaimed",reclaimed,1);
  if(replacement>=0){check("held_new_detach",bpf_link_detach(replacement),0);close(replacement);}
  close(selected);close(updated);
 }
 fclose(out);close(next);close(fd);return 0;
}
