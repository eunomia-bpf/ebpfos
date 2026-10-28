/* SPDX-License-Identifier: GPL-2.0-only */
/* Shared setup/check helpers are in operations_composition_check.c. */
#include <sys/syscall.h>
#include <poll.h>
#include <limits.h>
struct cg_sample { long pgid, sid, seek, tag, step, other; };
static struct cg_sample cg_sample(int fd)
{
 struct cg_sample s={.pgid=syscall(__NR_getpgid,0),.sid=syscall(__NR_getsid,0)};
 int owned=fd<0;if(owned)fd=open("/dev/v-operations",O_RDWR);
 s.seek=lseek(fd,7,SEEK_SET);s.tag=ioctl(fd,3,0);s.step=ioctl(fd,0x400,0);s.other=ioctl(fd,0x401,0);
 if(owned)close(fd);return s;
}
struct cg_worker { pid_t pid;int command,reply; };
static void cg_worker_loop(int command,int reply)
{
 int retained=-1;char c;
 while(read(command,&c,1)==1){
  if(c=='x')_exit(0);
  if(c=='k'){if(retained>=0)close(retained);retained=open("/dev/v-operations",O_RDWR);}
  struct cg_sample s;
  if(c=='f'||c=='e'){
   int p[2];if(pipe(p))_exit(10);pid_t pid=fork();
   if(!pid){close(p[0]);if(c=='e'){char fd[24];snprintf(fd,sizeof(fd),"%d",p[1]);execl("/controller","controller","--cgroup-exec",fd,NULL);_exit(11);}s=cg_sample(-1);if(write(p[1],&s,sizeof(s))!=sizeof(s))_exit(12);_exit(0);}
   close(p[1]);if(read(p[0],&s,sizeof(s))!=sizeof(s))_exit(13);close(p[0]);int status;if(waitpid(pid,&status,0)!=pid||status)_exit(14);
  }else s=cg_sample(c=='r'||c=='k'?retained:-1);
  if(write(reply,&s,sizeof(s))!=sizeof(s))_exit(15);
 }
 _exit(0);
}
static struct cg_worker cg_worker(void)
{
 int a[2],b[2];check("worker_commands",pipe(a),0);check("worker_replies",pipe(b),0);pid_t pid=fork();
 if(!pid){
  close_range(3,a[0]-1,0);close_range(a[0]+1,b[1]-1,0);close_range(b[1]+1,UINT_MAX,0);cg_worker_loop(a[0],b[1]);
 }
 check("worker_fork",pid>0,1);close(a[0]);close(b[1]);return(struct cg_worker){pid,a[1],b[0]};
}
static void cg_move(pid_t pid,const char *group)
{
 char path[192],value[32];snprintf(path,sizeof(path),"%s/cgroup.procs",group);snprintf(value,sizeof(value),"%d",pid);
 int fd=open(path,O_WRONLY);check("worker_move_open",fd>=0,1);check("worker_move",write(fd,value,strlen(value)),strlen(value));close(fd);
}
static void cg_expect(struct cg_worker w,char command,const char *phase,long pgid,long sid,long seek,long tag,long step,long other)
{
 check("worker_send",write(w.command,&command,1),1);struct pollfd p={.fd=w.reply,.events=POLLIN};check("worker_reply_ready",poll(&p,1,10000)>0,1);
 struct cg_sample s;check("worker_reply",read(w.reply,&s,sizeof(s)),sizeof(s));
 fprintf(observations,"%s,%ld,%ld,%ld,%ld\n",phase,s.seek,s.tag,s.step,s.other);fflush(observations);
 check("selected_pgid",s.pgid,pgid);check("selected_sid",s.sid,sid);check("selected_seek",s.seek,seek+7);check("selected_ioctl",s.tag,tag+3);check("selected_step",s.step,step+7);check("selected_other",s.other,other+9);
}
static void cg_finish(struct cg_worker w)
{char c='x';check("worker_stop",write(w.command,&c,1),1);int status;check("worker_wait",waitpid(w.pid,&status,0),w.pid);check("worker_exit",status,0);close(w.command);close(w.reply);}
static void cg_reader(int stop,int ack)
{
 unsigned long count=0,errors=0;char c;
 while(read(stop,&c,1)!=1){
  struct cg_sample s=cg_sample(-1);
  if((s.pgid!=61001&&s.pgid!=62001)||(s.sid!=61002&&s.sid!=62002)||
     !((s.seek==117&&s.tag==223)||(s.seek==1117&&s.tag==2223))||
     !((s.step==337&&s.other==449)||(s.step==3337&&s.other==4449)))++errors;
  if(++count==1)write(ack,"1",1);
 }
 FILE *f=fopen("/output/cgroup-composition-stress.csv","w");if(f){fprintf(f,"iterations,errors\n%lu,%lu\n",count,errors);fclose(f);}_exit(!count||errors?16:0);
}
static void cgroup_composition(struct btf *base,int operations_btf,struct layout files,
 struct rt_entry_objects a1,struct rt_entry_objects b1,struct rt_entry_objects a2,struct rt_entry_objects b2,int native_ioctl,int baseline,int epoch)
{
 long pgid=syscall(__NR_getpgid,0),sid=syscall(__NR_getsid,0);
 struct btf *types=btf__parse_split("/sys/kernel/btf/cgroup_entry_fixture",base);check("cgroup_module_btf",libbpf_get_error(types),0);int fd=module_fd("cgroup_entry_fixture");check("cgroup_module_fd",fd>=0,1);
 const char *names[]={"cgroup_pid_v1","cgroup_ppid_v1","cgroup_pid_v2","cgroup_ppid_v2"};int programs[4];
 for(int j=0;j<4;++j){int id=btf__find_by_name_kind(types,names[j],BTF_KIND_FUNC);check("syscall_version",id>0,1);programs[j]=rt_native_program_load(fd,id,names[j]);check("syscall_program",programs[j]>=0,1);}
 uint32_t targets[]={btf__find_by_name_kind(base,"__x64_sys_getpgid",BTF_KIND_FUNC),btf__find_by_name_kind(base,"__x64_sys_getsid",BTF_KIND_FUNC)};check("pgid_btf",(int)targets[0]>0,1);check("sid_btf",(int)targets[1]>0,1);
 check("cgroup_mount",result(mount("none","/sys/fs/cgroup","cgroup2",0,NULL)),0);const char *root="/sys/fs/cgroup/compose",*child="/sys/fs/cgroup/compose/child";
 check("cgroup_parent",mkdir(root,0755),0);check("cgroup_child",mkdir(child,0755),0);int group=open(root,O_DIRECTORY|O_RDONLY),sub=open(child,O_DIRECTORY|O_RDONLY);check("cgroup_fd",group>=0,1);check("child_fd",sub>=0,1);
 struct cg_worker w=cg_worker(),descendant=cg_worker();cg_move(w.pid,root);cg_move(descendant.pid,child);
 int global_a=rt_entry_objects_link(&a2),global_b=rt_entry_objects_link(&b2);check("global_first",global_a>=0,1);check("global_second",global_b>=0,1);fresh("outside_global",1110,2220,3330,4440);
 a1.cgroup=b1.cgroup=a2.cgroup=b2.cgroup=1;a1.target_fd=b1.target_fd=a2.target_fd=b2.target_fd=group;
 a1.targets=a2.targets=&targets[0];a1.programs=&programs[0];a2.programs=&programs[2];a1.count=a2.count=1;
 b1.targets=b2.targets=&targets[1];b1.programs=&programs[1];b2.programs=&programs[3];b1.count=b2.count=1;
 int a=rt_entry_objects_link(&a1);check("cgroup_first",a>=0,1);cg_expect(w,'p',"first_only",61001,sid,110,220,3330,4440);
 int b=rt_entry_objects_link(&b1);
 if(baseline){check("baseline_cgroup_disjoint_refused",result(b),-EBUSY);cg_expect(w,'p',"baseline_unchanged",61001,sid,110,220,3330,4440);check("baseline_cgroup_detach",result(bpf_link_detach(a)),0);close(a);goto finish;}
 check("cgroup_second",b>=0,1);cg_expect(w,'k',"combined",61001,61002,110,220,330,440);cg_expect(descendant,'p',"inherited_parent",61001,61002,110,220,330,440);
 check("syscall_conflict",result(rt_entry_objects_link(&a2)),-EBUSY);struct rt_entry_objects table_only=a2;table_only.count=0;table_only.targets=NULL;table_only.programs=NULL;check("table_conflict",result(rt_entry_objects_link(&table_only)),-EBUSY);
 struct rt_entry_objects entry_only=b2;entry_only.operations_count=0;entry_only.operations=NULL;check("entry_conflict",result(rt_entry_objects_link(&entry_only)),-EBUSY);
 cg_expect(w,'f',"fork_combined",61001,61002,110,220,330,440);cg_expect(w,'e',"exec_combined",61001,61002,110,220,330,440);
 check("bpffs_mount",result(mount("bpf","/sys/fs/bpf","bpf",0,NULL)),0);check("pin_cgroup_a",result(bpf_obj_pin(a,"/sys/fs/bpf/cgroup-a")),0);check("pin_cgroup_b",result(bpf_obj_pin(b,"/sys/fs/bpf/cgroup-b")),0);close(a);close(b);a=bpf_obj_get("/sys/fs/bpf/cgroup-a");b=bpf_obj_get("/sys/fs/bpf/cgroup-b");check("reopen_cgroup_a",a>=0,1);check("reopen_cgroup_b",b>=0,1);
 check("cgroup_stale",result(rt_entry_objects_update(a,&a2,&a2)),-EPERM);check("cgroup_update_a",result(rt_entry_objects_update(a,&a2,&a1)),0);cg_expect(w,'p',"updated_a",62001,61002,1110,2220,330,440);cg_expect(w,'r',"retained_old_object",62001,61002,110,220,330,440);
 check("cgroup_update_b",result(rt_entry_objects_update(b,&b2,&b1)),0);cg_expect(descendant,'p',"updated_both",62001,62002,1110,2220,3330,4440);
 struct rt_entry_objects override=a1;override.target_fd=sub;int inner=rt_entry_objects_link(&override);check("child_component",inner>=0,1);cg_expect(descendant,'p',"child_complete_view",61001,sid,110,220,3330,4440);cg_expect(w,'p',"parent_stays_combined",62001,62002,1110,2220,3330,4440);check("child_detach",result(bpf_link_detach(inner)),0);close(inner);cg_expect(descendant,'p',"child_parent_restored",62001,62002,1110,2220,3330,4440);
 check("restore_a",result(rt_entry_objects_update(a,&a1,&a2)),0);check("restore_b",result(rt_entry_objects_update(b,&b1,&b2)),0);
 int stop[2],ack[2];check("reader_stop_pipe",pipe2(stop,O_NONBLOCK),0);check("reader_ack_pipe",pipe(ack),0);pid_t reader=fork();
 if(!reader){close(stop[1]);close(ack[0]);move(root);cg_reader(stop[0],ack[1]);}
 check("reader_fork",reader>0,1);close(stop[0]);close(ack[1]);char ready;check("reader_ready",read(ack[0],&ready,1),1);close(ack[0]);
 for(int j=0;j<32;++j){check("cycle_a_two",result(rt_entry_objects_update(a,&a2,&a1)),0);check("cycle_b_two",result(rt_entry_objects_update(b,&b2,&b1)),0);check("cycle_a_one",result(rt_entry_objects_update(a,&a1,&a2)),0);check("cycle_b_one",result(rt_entry_objects_update(b,&b1,&b2)),0);}
 check("reader_stop",write(stop[1],"1",1),1);close(stop[1]);int status;check("reader_wait",waitpid(reader,&status,0),reader);check("reader_clean",status,0);
 struct bpf_object *sys=bpf_object__open_file("/syscalls.o",NULL),*ops=bpf_object__open_file("/versions.o",NULL);check("syscall_bpf_open",libbpf_get_error(sys),0);check("operations_bpf_open",libbpf_get_error(ops),0);
 struct bpf_program *sp[]={bpf_object__find_program_by_name(sys,"load_pgid"),bpf_object__find_program_by_name(sys,"load_sid")},*op[]={bpf_object__find_program_by_name(ops,"load_seek"),bpf_object__find_program_by_name(ops,"load_ioctl")};const char *sn[]={"__x64_sys_getpgid","__x64_sys_getsid"},*on[]={"v_ops_seek","v_ops_ioctl"};static char logs[4][65536];
 for(int j=0;j<4;++j){struct bpf_program *p=j<2?sp[j]:op[j-2];check("bpf_program",p!=NULL,1);bpf_program__set_type(p,BPF_PROG_TYPE_TRACING);bpf_program__set_expected_attach_type(p,BPF_TRACE_REPLACE);bpf_program__set_flags(p,BPF_F_EBPFOS_COMPONENT);bpf_program__set_log_buf(p,logs[j],sizeof(logs[j]));bpf_program__set_log_level(p,2);check("bpf_target",bpf_program__set_attach_target(p,0,j<2?sn[j]:on[j-2]),0);}
 int sl=bpf_object__load(sys),ol=bpf_object__load(ops);for(int j=0;j<4;++j){char path[96];snprintf(path,sizeof(path),"/output/cgroup-composition-verifier-%d.log",j);FILE *f=fopen(path,"w");if(f){fwrite(logs[j],1,strnlen(logs[j],sizeof(logs[j])),f);fclose(f);}}check("syscall_verify_and_jit",sl,0);check("operations_verify_and_jit",ol,0);
 int jit_programs[]={bpf_program__fd(sp[0]),bpf_program__fd(sp[1])};int mixed_map=populated(operations_btf,files,bpf_program__fd(op[0]),native_ioctl,"files_mixed");
 int jit_map=populated(operations_btf,files,bpf_program__fd(op[0]),bpf_program__fd(op[1]),"files_jit");
 struct rt_entry_objects aj=a1,bj=b1,am=a1;aj.programs=&jit_programs[0];bj.programs=&jit_programs[1];aj.operations=&jit_map;am.programs=&jit_programs[0];am.operations=&mixed_map;
 check("mixed_jit_update",result(rt_entry_objects_update(a,&am,&a1)),0);cg_expect(w,'k',"mixed_jit",63001,61002,3110,220,330,440);
 check("all_jit_table_update",result(rt_entry_objects_update(a,&aj,&am)),0);check("jit_second_entry",result(rt_entry_objects_update(b,&bj,&b1)),0);cg_expect(w,'p',"jit_entries_and_table",63001,63002,3110,3220,4237,4236);
 cg_expect(w,'r',"retained_mixed_jit",63001,63002,3110,220,330,440);
 check("native_restore_a",result(rt_entry_objects_update(a,&a1,&aj)),0);check("native_restore_b",result(rt_entry_objects_update(b,&b1,&bj)),0);
 if(epoch){check("migration_commands",system("/usr/bin/python3.12 /repo/runtime/tests/component_epoch_guest.py cli > /output/migration.stdout 2>/output/migration.stderr"),0);cg_expect(w,'p',"after_unrelated_epoch",61001,61002,110,220,330,440);}
 check("list_cgroup_links",system("/bpftool -j link show > /output/cgroup-composition-links.json"),0);check("list_cgroup_programs",system("/bpftool -j prog show > /output/cgroup-composition-programs.json"),0);check("list_cgroup_maps",system("/bpftool -j map show > /output/cgroup-composition-maps.json"),0);
 check("detach_non_head",result(bpf_link_detach(a)),0);cg_expect(w,'p',"remaining_b",pgid,61002,1110,2220,330,440);cg_expect(w,'r',"retained_jit_after_detach",pgid,61002,3110,220,330,440);
 check("unpin_cgroup_a",unlink("/sys/fs/bpf/cgroup-a"),0);close(a);check("detach_head",result(bpf_link_detach(b)),0);check("unpin_cgroup_b",unlink("/sys/fs/bpf/cgroup-b"),0);close(b);cg_expect(w,'p',"global_restored",pgid,sid,1110,2220,3330,4440);
 a=rt_entry_objects_link(&a1);b=rt_entry_objects_link(&b1);check("close_a_created",a>=0,1);check("close_b_created",b>=0,1);close(b);cg_expect(w,'p',"last_close_head_keeps_a",61001,sid,110,220,3330,4440);close(a);cg_expect(w,'p',"last_close_all_restored",pgid,sid,1110,2220,3330,4440);
 a=rt_entry_objects_link(&a1);b=rt_entry_objects_link(&b1);check("offline_a_created",a>=0,1);check("offline_b_created",b>=0,1);cg_move(w.pid,"/sys/fs/cgroup");cg_move(descendant.pid,"/sys/fs/cgroup");check("offline_child",rmdir(child),0);check("offline_group",rmdir(root),0);
 for(int j=0;j<2;++j){struct bpf_link_info info={};uint32_t size=sizeof(info);check("offline_link_info",result(bpf_link_get_info_by_fd(j?b:a,&info,&size)),0);check("offline_detached",info.entry.detached,1);check("offline_update",result(rt_entry_objects_update(j?b:a,j?&b2:&a2,NULL)),-ENOLINK);}
 close(a);close(b);close(mixed_map);close(jit_map);bpf_object__close(ops);bpf_object__close(sys);
 finish:
 cg_move(w.pid,"/sys/fs/cgroup");cg_move(descendant.pid,"/sys/fs/cgroup");cg_finish(w);cg_finish(descendant);
 check("global_detach_a",result(bpf_link_detach(global_a)),0);check("global_detach_b",result(bpf_link_detach(global_b)),0);close(global_a);close(global_b);fresh("final_original",10,20,30,40);
 if(baseline){check("baseline_child_remove",rmdir(child),0);check("baseline_group_remove",rmdir(root),0);}
 close(sub);close(group);for(int j=0;j<4;++j)close(programs[j]);close(fd);btf__free(types);
}
