/* SPDX-License-Identifier: GPL-2.0-only */
/* Both Linux callback prototypes share the admitted table/member cache rule. */
static void callback_checks(struct btf *types, int btf, int operations_map,
                           int cgroup_program, int sampling_program)
{
 int type = btf__find_by_name_kind(types,"l6_callbacks",BTF_KIND_STRUCT);
 int original = btf__find_by_name_kind(types,"l6_callbacks_original",BTF_KIND_VAR);
 check("callback_type",type>0,1);check("callback_original",original>0,1);
 const char *names[]={"l6_work_canary","l6_timer_canary"};int programs[2];uint64_t value[2];
 for(int i=0;i<2;++i){int id=btf__find_by_name_kind(types,names[i],BTF_KIND_FUNC);check("callback_function",id>0,1);programs[i]=rt_native_program_load(btf,id,names[i]);check("callback_program",programs[i]>=0,1);value[i]=programs[i];}
 int map=rt_operations_map_create(btf,type,original,16,"l6_callbacks");
 check("callback_map",map>=0,1);uint32_t key=0;
 check("callback_populate",bpf_map_update_elem(map,&key,value,BPF_ANY),0);
 int maps[]={operations_map,map};
 struct bpf_kernel_rule_version version={.operations_count=2,.operations_fds=(uintptr_t)maps};
 char pid[32];snprintf(pid,sizeof(pid),"%d",getpid());
 write_text("/sys/fs/cgroup/canary/cgroup.procs",pid);
 int link=rt_kernel_rule_link(cgroup_program,&version,1, 0);check("callback_cgroup_rule",link>=0,1);
 int fd=object();check("callback_cgroup_canary",ioctl(fd,L6_STEP,0),117);
 check("shared_slot_boundary",ioctl(fd,L6_SHARED_QUIESCENT,0),0);
 check("shared_slot_canary",ioctl(fd,L6_SHARED_STEP,0),117);
 check("callback_work_capture",ioctl(fd,L6_WORK_PREPARE,0),0);
 check("callback_timer_capture",ioctl(fd,L6_TIMER_PREPARE,0),0);
 check("callback_busy_boundary",ioctl(fd,L6_QUIESCENT,0),-1);check("callback_busy_errno",errno,EBUSY);
 check("callback_remove_rule",bpf_link_detach(link),0);close(link);
 check("shared_slot_retains_old",ioctl(fd,L6_SHARED_STEP,0),117);
 check("shared_slot_removed_boundary",ioctl(fd,L6_SHARED_QUIESCENT,0),0);
 check("shared_slot_rollback",ioctl(fd,L6_SHARED_STEP,0),17);
 write_text("/sys/fs/cgroup/cgroup.procs",pid);
 check("callback_work_after_remove",ioctl(fd,L6_WORK_RUN,0),110);
 check("callback_timer_after_remove",ioctl(fd,L6_TIMER_RUN,0),110);
 check("callback_quiescent",ioctl(fd,L6_QUIESCENT,0),0);
 check("callback_work_rollback_capture",ioctl(fd,L6_WORK_PREPARE,0),0);
 check("callback_timer_rollback_capture",ioctl(fd,L6_TIMER_PREPARE,0),0);
 check("callback_work_rollback",ioctl(fd,L6_WORK_RUN,0),10);
 check("callback_timer_rollback",ioctl(fd,L6_TIMER_RUN,0),10);close(fd);
 link=rt_kernel_rule_link(sampling_program,&version,1, 0);check("callback_sampling_rule",link>=0,1);
 int selected=-1;
 for(int i=0;i<1000;++i){fd=object();if(sampling_hash(ioctl(fd,L6_ID,0))%100==0){selected=fd;break;}close(fd);}
 check("callback_sample_found",selected>=0,1);
 check("callback_sample_outer",ioctl(selected,L6_STEP,0),117);
 check("callback_sample_work_capture",ioctl(selected,L6_WORK_PREPARE,0),0);
 check("callback_sample_timer_capture",ioctl(selected,L6_TIMER_PREPARE,0),0);
 check("callback_sampling_remove",bpf_link_detach(link),0);close(link);
 check("callback_sample_work",ioctl(selected,L6_WORK_RUN,0),110);
 check("callback_sample_timer",ioctl(selected,L6_TIMER_RUN,0),110);close(selected);
 for(int sampled=0;sampled<2;++sampled) {
  int source=sampled?sampling_program:cgroup_program;
  if(!sampled)write_text("/sys/fs/cgroup/canary/cgroup.procs",pid);
  link=rt_kernel_rule_link(source,&version,1, 0);check("cascade_rule",link>=0,1);
  fd=-1;
  for(int attempt=0;attempt<1000;++attempt) {
   int candidate=object();
   if(!sampled || sampling_hash(ioctl(candidate,L6_ID,0))%100==0){fd=candidate;break;}
   close(candidate);
  }
  check("cascade_object",fd>=0,1);
  check(sampled?"cascade_sample_orphan":"cascade_cgroup_orphan",
        ioctl(fd,L6_CASCADE_ORPHAN,0),sampled?330:30);
  check("cascade_prepare",ioctl(fd,L6_CASCADE_PREPARE,0),0);
  check("cascade_inflight_boundary",ioctl(fd,L6_QUIESCENT,0),-1);check("cascade_busy_errno",errno,EBUSY);
  if(!sampled)write_text("/sys/fs/cgroup/cgroup.procs",pid);
  check("cascade_rule_remove",bpf_link_detach(link),0);close(link);
  check(sampled?"cascade_sample_inherits":"cascade_cgroup_inherits",ioctl(fd,L6_ASYNC,0),330);
  check("cascade_rollback_boundary",ioctl(fd,L6_QUIESCENT,0),0);
  check("cascade_rollback_prepare",ioctl(fd,L6_CASCADE_PREPARE,0),0);
  check(sampled?"cascade_sample_rollback":"cascade_cgroup_rollback",ioctl(fd,L6_ASYNC,0),30);
  close(fd);
 }
 close(map);for(int i=0;i<2;++i)close(programs[i]);
}
