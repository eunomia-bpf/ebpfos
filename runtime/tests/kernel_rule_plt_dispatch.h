/* SPDX-License-Identifier: GPL-2.0-only */
/* Dispatch-only controls reuse the rule loader, entry linker and probe. */
static int plt_task_choices(const pid_t *pids,const unsigned *choices,unsigned count)
{
 struct bpf_insn insns[64];unsigned used=0;
 insns[used++]=INS(BPF_LDX|BPF_MEM|BPF_DW,2,1,offsetof(struct bpf_kernel_rule_ctx,task),0);
 for(unsigned i=0;i<count;++i) {
  insns[used++]=INS(BPF_JMP|BPF_JNE|BPF_K,2,0,2,pids[i]);
  insns[used++]=INS(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,choices[i]);
  insns[used++]=INS(BPF_JMP|BPF_EXIT,0,0,0,0);
 }
 insns[used++]=INS(BPF_ALU64|BPF_MOV|BPF_K,0,0,0,0);
 insns[used++]=INS(BPF_JMP|BPF_EXIT,0,0,0,0);
 char log[65536]={};int fd=rt_kernel_rule_load(insns,used,log,sizeof(log),"dispatch_select");
 if(fd<0)fprintf(stderr,"%s",log);
 check("dispatch_rule_verified",fd>=0,1);return fd;
}
static int plt_dispatch_rule(const pid_t *pids,unsigned n,int parent,unsigned selection)
{
 pid_t ids[16];unsigned choices[16];
 for(unsigned i=0;i<n;++i){ids[i]=pids[i];choices[i]=i+1;}
 ids[n]=parent;choices[n]=selection;return plt_task_choices(ids,choices,n+1);
}
static void plt_dispatch_dump(int fd,unsigned versions,const char *mode)
{
 struct l6_plt_code code={};check("dispatch_code_read",ioctl(fd,L6_PLT_CODE,&code),0);
 check("dispatch_code_fault",code.error,0);
 char path[128];snprintf(path,sizeof(path),"/output/code-v%u-%s.bin",versions,mode);
 FILE *out=fopen(path,"wb");check("dispatch_code_output",!!out,1);
 check("dispatch_code_bytes",fwrite(&code,1,sizeof(code),out),sizeof(code));fclose(out);
}
static void plt_dispatch_stage(FILE *out,int fd,unsigned versions,const char *mode,int expected)
{
 char label[128];snprintf(label,sizeof(label),"v%u_%s",versions,mode);
 check("dispatch_stage_value",ioctl(fd,L6_PLT_CALL,0),expected);
 plt_dispatch_dump(fd,versions,mode);plt_memory_snapshot(fd,label);
 plt_function_cost(out,fd,mode,versions,0,expected);
 plt_function_cost(out,fd,mode,versions,1,17);
}
static void plt_dispatch_children(int fd,unsigned n,pid_t *pids,int to[][2],int from[][2])
{
 for(unsigned i=0;i<n;++i){check("dispatch_pipe",pipe(to[i]),0);check("dispatch_reply_pipe",pipe(from[i]),0);}
 for(unsigned i=0;i<n;++i) {
  pids[i]=fork();check("dispatch_fork",pids[i]>=0,1);
  if(!pids[i]) {
   for(unsigned j=0;j<n;++j){close(to[j][1]);close(from[j][0]);if(j!=i){close(to[j][0]);close(from[j][1]);}}
   long value=getpid();if(write(from[i][1],&value,sizeof(value))!=sizeof(value))_exit(2);
   for(;;) {
    char command;if(read(to[i][0],&command,1)!=1)_exit(3);if(command=='q')_exit(0);
    value=ioctl(fd,L6_PLT_CALL,0);
    if(write(from[i][1],&value,sizeof(value))!=sizeof(value))_exit(4);
   }
  }
 }
 for(unsigned i=0;i<n;++i) {
  close(to[i][0]);close(from[i][1]);long value;
  check("dispatch_child_ready",read(from[i][0],&value,sizeof(value)),sizeof(value));
  check("dispatch_child_pid",value,pids[i]);
 }
}
static void plt_dispatch_wake(unsigned n,int to[][2],int from[][2],int selected)
{
 /* Serial first resolution fixes compare order; children stay blocked in timing. */
 for(unsigned i=0;i<n;++i) {
  long value;check("dispatch_child_wake",write(to[i][1],"t",1),1);
  check("dispatch_child_reply",read(from[i][0],&value,sizeof(value)),sizeof(value));
  check("dispatch_child_value",value,selected?18+i:17);
 }
}
static void plt_dispatch_update(FILE *updates,int link,int next,int old,int fd,
 unsigned versions,unsigned round,const char *operation,int expected,unsigned n,int to[][2],int from[][2])
{
 uint64_t start=plt_clock();int error=rt_kernel_rule_update(link,next,old);
 uint64_t elapsed=plt_clock()-start;check("dispatch_update",error,0);
 check("dispatch_update_parent",ioctl(fd,L6_PLT_CALL,0),expected);
 plt_dispatch_wake(n,to,from,1);
 fprintf(updates,"%u,%u,%s,%llu,%llu\n",versions,round,operation,
  (unsigned long long)elapsed,(unsigned long long)(plt_clock()-start));fflush(updates);
}
static int plt_dispatch_global(int btf,unsigned target,int program)
{
 uint64_t start=plt_clock();int link;
 do {
  link=rt_entry_link_create(btf,&target,&program,1);
  if(link>=0)break;
  if(errno!=EBUSY&&errno!=EAGAIN)break;
  usleep(10000);
 }while(plt_clock()-start<30000000000ULL);
 check("dispatch_global_link",link>=0,1);return link;
}
static int plt_dispatch_checks(struct btf *types,int btf,int stock)
{
 cpu_set_t allowed,pinned;check("dispatch_affinity",sched_getaffinity(0,sizeof(allowed),&allowed),0);
 int cpu=-1;for(int i=0;i<CPU_SETSIZE;++i)if(CPU_ISSET(i,&allowed))cpu=i;
 check("dispatch_cpu",cpu>=0,1);CPU_ZERO(&pinned);CPU_SET(cpu,&pinned);
 check("dispatch_pin",sched_setaffinity(0,sizeof(pinned),&pinned),0);
 int fd=object();FILE *out=fopen("/output/cost.csv","w"),*updates=fopen("/output/updates.csv","w");
 check("dispatch_outputs",out&&updates,1);
 fputs("case,mode,versions,trial,iterations,nanoseconds,retired_instructions,perf_error,enabled,running,checksum,counter_scope\n",out);
 fputs("versions,round,operation,nanoseconds,settled_nanoseconds\n",updates);
 FILE *memory=fopen("/output/memory.csv","w");check("dispatch_memory_output",!!memory,1);
 fputs("mode,task_bytes,mm_bytes,private_task_binding_bytes,private_root,text_bytes,text_4k,text_2m,text_1g,direct_4k,direct_2m,direct_1g,target_4k,target_2m,target_1g,target_pfn\n",memory);fclose(memory);
 FILE *metadata=fopen("/output/body-programs.csv","w");check("dispatch_body_header",!!metadata,1);
 fputs("versions,index,id,jited_bytes,verified_insns",metadata);fputc(10,metadata);fclose(metadata);
 unsigned counts[]={2,4,16};
 for(unsigned k=0;k<3;++k) {
  unsigned versions=counts[k],n=versions-1,target=0;
  plt_dispatch_stage(out,fd,versions,"native",17);
  if(stock)continue;
  target=btf__find_by_name_kind(types,"l6_plt_target",BTF_KIND_FUNC);check("dispatch_target",target>0,1);
  pid_t pids[15];int to[15][2],from[15][2],programs[15];
  plt_dispatch_children(fd,n,pids,to,from);
  struct bpf_kernel_rule_function targets[15]={};
  struct bpf_kernel_rule_version choices[15]={};
  for(unsigned i=0;i<n;++i) {
   programs[i]=plt_body(btf,target,18+i);
   struct bpf_prog_info info={};unsigned size=sizeof(info);
   check("dispatch_body_info",bpf_prog_get_info_by_fd(programs[i],&info,&size),0);
   check("dispatch_body_jited",info.jited_prog_len>0,1);
   check("dispatch_body_admitted",info.verified_insns>0,1);
   FILE *metadata=fopen("/output/body-programs.csv","a");check("dispatch_body_metadata",!!metadata,1);
   fprintf(metadata,"%u,%u,%u,%u,%u",versions,i,info.id,info.jited_prog_len,info.verified_insns);fputc(10,metadata);fclose(metadata);
   targets[i]=(struct bpf_kernel_rule_function){.btf_obj_fd=btf,.btf_id=target,.prog_fd=programs[i]};
   choices[i]=(struct bpf_kernel_rule_version){.function_count=1,.function_btf_ids=(uintptr_t)&targets[i]};
  }
  int rules[]={plt_dispatch_rule(pids,n,getpid(),0),plt_dispatch_rule(pids,n,getpid(),1),plt_dispatch_rule(pids,n,getpid(),n)};
  int link=rt_kernel_rule_link(rules[0],choices,n,0);check("dispatch_link",link>=0,1);
  plt_dispatch_wake(n,to,from,1);
  plt_dispatch_stage(out,fd,versions,"unselected",17);
  plt_dispatch_update(updates,link,rules[1],rules[0],fd,versions,0,"first_setup",18,n,to,from);
  plt_dispatch_stage(out,fd,versions,"selected_first",18);
  int active=1;
  if(n>1) {
   plt_dispatch_update(updates,link,rules[2],rules[1],fd,versions,0,"last_setup",17+n,n,to,from);
   active=2;plt_dispatch_stage(out,fd,versions,"selected_last",17+n);
  }
  plt_dispatch_update(updates,link,rules[0],rules[active],fd,versions,0,"unselect_setup",17,n,to,from);
  for(unsigned round=0;round<32;++round) {
   plt_dispatch_update(updates,link,rules[1],rules[0],fd,versions,round,"switch",18,n,to,from);
   plt_dispatch_update(updates,link,rules[0],rules[1],fd,versions,round,"rollback",17,n,to,from);
  }
  check("dispatch_detach",bpf_link_detach(link),0);close(link);
  check("dispatch_parent_default",ioctl(fd,L6_PLT_CALL,0),17);
  plt_dispatch_wake(n,to,from,0);
  for(unsigned i=0;i<n;++i) {
   check("dispatch_child_quit",write(to[i][1],"q",1),1);int status;
   check("dispatch_child_reaped",waitpid(pids[i],&status,0),pids[i]);check("dispatch_child_exit",status,0);
   close(to[i][1]);close(from[i][0]);
  }
  for(unsigned i=0;i<3;++i)close(rules[i]);
  plt_dispatch_stage(out,fd,versions,"restored",17);
  for(unsigned which=0;which<(n>1?2U:1U);++which) {
   unsigned index=which?n-1:0;int global=plt_dispatch_global(btf,target,programs[index]);
   plt_dispatch_stage(out,fd,versions,which?"direct_last":"direct_first",18+index);
   check("dispatch_global_detach",bpf_link_detach(global),0);close(global);
   check("dispatch_global_default",ioctl(fd,L6_PLT_CALL,0),17);
  }
  for(unsigned i=0;i<n;++i)close(programs[i]);
 }
 fclose(out);fclose(updates);close(fd);return 0;
}

/* A composite changes the binding tuple while both physical bodies stay live. */
struct plt_composite_worker {
 pthread_t thread;_Atomic int tid,ack,strict_done;
 unsigned index;_Atomic unsigned token;
 uint64_t strict_pairs,load_pairs,wrong;
};
static struct plt_composite_worker plt_composite_workers[4];
static _Atomic int plt_composite_mode,plt_composite_generation;
static void plt_composite_pair(struct plt_composite_worker *w,int fd)
{
 long first=ioctl(fd,L6_PLT_CALL,0),second=ioctl(fd,L6_PLT_OTHER_CALL,0);
 w->wrong+=first!=(w->index&1?17:101);w->wrong+=second!=(w->index&1?301:17);
}
static void *plt_composite_worker(void *opaque)
{
 struct plt_composite_worker *w=opaque;int fd=object(),seen=0;
 atomic_store(&w->tid,syscall(SYS_gettid));
 while(atomic_load(&plt_composite_mode)!=4) {
  int generation=atomic_load(&plt_composite_generation),mode=atomic_load(&plt_composite_mode);
  if(generation!=seen) {
   syscall(SYS_gettid);plt_composite_pair(w,fd);
   struct l6_plt_code code={};check("composite_worker_token",ioctl(fd,L6_PLT_CODE,&code),0);
   atomic_store(&w->token,code.token);seen=generation;atomic_store(&w->ack,generation);
   if(mode==2) {
    for(unsigned i=0;i<1000000;++i){plt_composite_pair(w,fd);++w->strict_pairs;}
    atomic_store(&w->strict_done,1);
   }
  } else if(mode==3) {plt_composite_pair(w,fd);++w->load_pairs;}
  else sched_yield();
 }
 close(fd);return NULL;
}
static void plt_composite_stage(int mode)
{
 atomic_store(&plt_composite_mode,mode);
 int generation=atomic_fetch_add(&plt_composite_generation,1)+1;
 for(unsigned i=0;i<4;++i)while(atomic_load(&plt_composite_workers[i].ack)!=generation)usleep(100);
}
static int plt_composite_rule(unsigned function,unsigned parent)
{
 pid_t pids[5];unsigned choices[5];
 for(unsigned i=0;i<4;++i) {
  pids[i]=atomic_load(&plt_composite_workers[i].tid);choices[i]=(i&1)==function;
 }
 pids[4]=getpid();choices[4]=parent;return plt_task_choices(pids,choices,5);
}
static struct l6_plt_code plt_composite_code(int fd,unsigned which,const char *phase)
{
 struct l6_plt_code code={};check("composite_code",ioctl(fd,which?L6_PLT_OTHER_CODE:L6_PLT_CODE,&code),0);
 check("composite_code_read",code.error,0);
 if(phase) {
  char path[160];snprintf(path,sizeof(path),"/output/composite-%s-%u.bin",phase,which);
  FILE *out=fopen(path,"wb");check("composite_code_file",!!out,1);
  check("composite_code_write",fwrite(&code,1,sizeof(code),out),sizeof(code));fclose(out);
 }
 return code;
}
static void plt_composite_apply(FILE *out,int fd,int *links,int rules[2][3],unsigned *active,
 unsigned first,unsigned second,unsigned round,const char *operation,
 struct l6_plt_code *anchor,int data_only,int expect_reuse,const char *snapshot)
{
 unsigned wanted[]={first,second},updates=0;uint64_t start=plt_clock();
 for(unsigned i=0;i<2;++i)if(active[i]!=wanted[i]) {
  check("composite_update",rt_kernel_rule_update(links[i],rules[i][wanted[i]],rules[i][active[i]]),0);
  active[i]=wanted[i];++updates;
 }
 uint64_t elapsed=plt_clock()-start;
 check("composite_parent_first",ioctl(fd,L6_PLT_CALL,0),first==2?201:first?101:17);
 check("composite_parent_second",ioctl(fd,L6_PLT_OTHER_CALL,0),second?301:17);
 struct l6_plt_code a=plt_composite_code(fd,0,snapshot),b=plt_composite_code(fd,1,snapshot);
 unsigned reuse_a=a.jump_address==anchor[0].jump_address,reuse_b=b.jump_address==anchor[1].jump_address;
 if(data_only&&expect_reuse){check("composite_first_reuses_code",reuse_a,1);check("composite_second_reuses_code",reuse_b,1);}
 fprintf(out,"%u,%s,%u,%llu,%u,%llu,%llu,%u,%u\n",round,operation,updates,
  (unsigned long long)elapsed,a.token,(unsigned long long)a.jump_address,
  (unsigned long long)b.jump_address,reuse_a,reuse_b);fflush(out);
}

static int plt_composite_checks(struct btf *types,int btf)
{
 int data_only=!getenv("L6_PLT_DATA_BASELINE"),fd=object();
 unsigned targets[]={btf__find_by_name_kind(types,"l6_plt_target",BTF_KIND_FUNC),
  btf__find_by_name_kind(types,"l6_plt_unrelated",BTF_KIND_FUNC)};
 check("composite_targets",targets[0]>0&&targets[1]>0,1);
 int programs[]={plt_body(btf,targets[0],101),plt_body(btf,targets[0],201),
  plt_body_export("/body-other.o","l6_plt_unrelated","/output/body-other.log")};
 for(unsigned i=0;i<4;++i) {
  plt_composite_workers[i].index=i;
  check("composite_thread_create",pthread_create(&plt_composite_workers[i].thread,NULL,
   plt_composite_worker,&plt_composite_workers[i]),0);
 }
 for(unsigned i=0;i<4;++i)while(!atomic_load(&plt_composite_workers[i].tid))usleep(100);
 struct bpf_kernel_rule_function functions[]={
  {.btf_obj_fd=btf,.btf_id=targets[0],.prog_fd=programs[0]},
  {.btf_obj_fd=btf,.btf_id=targets[0],.prog_fd=programs[1]},
  {.btf_obj_fd=btf,.btf_id=targets[1],.prog_fd=programs[2]}};
 struct bpf_kernel_rule_version versions[3]={};
 for(unsigned i=0;i<3;++i)versions[i]=(struct bpf_kernel_rule_version){
  .function_count=1,.function_btf_ids=(uintptr_t)&functions[i]};
 int rules[2][3]={{plt_composite_rule(0,0),plt_composite_rule(0,1),plt_composite_rule(0,2)},
  {plt_composite_rule(1,0),plt_composite_rule(1,1),-1}};
 int links[]={rt_kernel_rule_link(rules[0][0],versions,2,0),
  rt_kernel_rule_link(rules[1][0],versions+2,1,0)};
 check("composite_first_link",links[0]>=0,1);check("composite_second_link",links[1]>=0,1);
 plt_composite_stage(1);
 struct l6_plt_code anchor[]={plt_composite_code(fd,0,"initial"),plt_composite_code(fd,1,"initial")};
 check("composite_stubs_live",anchor[0].jump_address&&anchor[1].jump_address,1);
 FILE *out=fopen("/output/composites.csv","w");check("composite_output",!!out,1);
 fputs("round,operation,updates,nanoseconds,token,first_stub,second_stub,first_reused,second_reused\n",out);
 unsigned active[]={0,0};
 plt_composite_apply(out,fd,links,rules,active,1,1,0,"first_composite",anchor,data_only,1,"bound");
 struct l6_plt_code combined=plt_composite_code(fd,0,NULL);
 check("composite_new_tuple",combined.token!=atomic_load(&plt_composite_workers[0].token)&&
  combined.token!=atomic_load(&plt_composite_workers[1].token)&&combined.token,1);
 plt_composite_stage(2);
 for(unsigned i=0;i<4;++i)while(!atomic_load(&plt_composite_workers[i].strict_done))usleep(100);
 plt_composite_stage(3);
 for(unsigned round=0;round<128;++round) {
  plt_composite_apply(out,fd,links,rules,active,0,0,round,"rollback_composite",anchor,data_only,1,NULL);
  plt_composite_apply(out,fd,links,rules,active,1,1,round,"select_composite",anchor,data_only,1,NULL);
 }
 plt_composite_code(fd,0,"after-stress");plt_composite_code(fd,1,"after-stress");
 plt_composite_apply(out,fd,links,rules,active,2,1,0,"new_body",anchor,data_only,0,"new-body");
 struct l6_plt_code changed=plt_composite_code(fd,0,NULL),unchanged=plt_composite_code(fd,1,NULL);
 if(data_only){check("composite_new_body_changes_code",changed.jump_address!=anchor[0].jump_address,1);
  check("composite_other_body_keeps_code",unchanged.jump_address,anchor[1].jump_address);}
 plt_composite_apply(out,fd,links,rules,active,1,1,0,"restore_composite",anchor,0,0,"restored");
 atomic_store(&plt_composite_mode,4);
 FILE *workers=fopen("/output/composite-threads.csv","w");check("composite_workers_output",!!workers,1);
 fputs("thread,tid,strict_pairs,load_pairs,wrong,token\n",workers);
 for(unsigned i=0;i<4;++i) {
  struct plt_composite_worker *w=&plt_composite_workers[i];
  check("composite_thread_join",pthread_join(w->thread,NULL),0);
  check("composite_strict_million",w->strict_pairs,1000000);check("composite_thread_results",w->wrong,0);
  check("composite_load_active",w->load_pairs>0,1);
  fprintf(workers,"%u,%d,%llu,%llu,%llu,%u\n",i,atomic_load(&w->tid),
   (unsigned long long)w->strict_pairs,(unsigned long long)w->load_pairs,(unsigned long long)w->wrong,atomic_load(&w->token));
 }
 fclose(workers);fclose(out);
 for(unsigned i=0;i<2;++i){check("composite_detach",bpf_link_detach(links[i]),0);close(links[i]);}
 check("composite_final_first",ioctl(fd,L6_PLT_CALL,0),17);check("composite_final_second",ioctl(fd,L6_PLT_OTHER_CALL,0),17);
 for(unsigned i=0;i<3;++i)close(programs[i]);
 for(unsigned i=0;i<2;++i)for(unsigned j=0;j<3;++j)if(rules[i][j]>=0)close(rules[i][j]);
 close(fd);return 0;
}
