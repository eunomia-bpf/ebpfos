// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/btf.h>
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <linux/bpf.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <poll.h>
#include <unistd.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <stdint.h>
#include <limits.h>
#include "../link/entry_bpf.h"
static FILE *table;
static unsigned assertions;
static long original_pgid, original_sid;
static void check(const char *name, long actual, long expected)
{
 fprintf(table,"%s,%ld,%ld,%u\n",name,expected,actual,actual==expected);fflush(table);
 if(actual!=expected){fprintf(stderr,"%s: expected %ld got %ld errno %d\n",name,expected,actual,errno);exit(1);}++assertions;
}
static long result(int rc){return rc<0?-errno:rc;}
static void write_file(const char *path,const char *value)
{
 int fd=open(path,O_WRONLY);check("write_open",fd>=0,1);check("write_value",write(fd,value,strlen(value)),strlen(value));close(fd);
}
static void move(pid_t pid,const char *group)
{
 char path[256],value[32];snprintf(path,sizeof(path),"%s/cgroup.procs",group);snprintf(value,sizeof(value),"%d",pid);write_file(path,value);
}
struct response {long first,second;};
struct worker {pid_t pid;int request,response;};
static void sample(struct response *r)
{r->first=syscall(__NR_getpgid,0);r->second=syscall(__NR_getsid,0);}
static struct worker worker(void)
{
 int a[2],b[2];check("pipe_request",pipe(a),0);check("pipe_response",pipe(b),0);
 pid_t pid=fork();
 if(!pid){
  close_range(3, a[0] - 1, 0);
  close_range(a[0] + 1, b[1] - 1, 0);
  close_range(b[1] + 1, UINT_MAX, 0);
  char c;
  while(read(a[0],&c,1)==1){
   if(c=='x')_exit(0);
   struct response r;
   if(c=='f'||c=='e'){
    int next[2];if(pipe(next))_exit(7);pid_t child=fork();
    if(!child){close(next[0]);if(c=='e'){char fd[24];snprintf(fd,sizeof(fd),"%d",next[1]);execl("/controller","controller","--exec-worker",fd,NULL);_exit(12);}sample(&r);if(write(next[1],&r,sizeof(r))!=(ssize_t)sizeof(r))_exit(8);_exit(0);}
    close(next[1]);if(read(next[0],&r,sizeof(r))!=(ssize_t)sizeof(r))_exit(9);close(next[0]);int status;if(waitpid(child,&status,0)!=child||status)_exit(10);
   }else sample(&r);
   if(write(b[1],&r,sizeof(r))!=(ssize_t)sizeof(r))_exit(11);
  }
  _exit(0);
 }
 check("fork_worker",pid>0,1);close(a[0]);close(b[1]);return(struct worker){pid,a[1],b[0]};
}
static void send(struct worker w,char c){check("send",write(w.request,&c,1),1);}
static struct response receive(struct worker w)
{
 struct pollfd p={.fd=w.response,.events=POLLIN};check("receive_ready",poll(&p,1,10000)>0,1);
 struct response r;check("receive",read(w.response,&r,sizeof(r)),sizeof(r));return r;
}
static void expect(struct worker w,long a,long b)
{send(w,'p');struct response r=receive(w);check("selected_pgid",r.first,a);check("selected_sid",r.second,b);}
static void peer(void)
{check("peer_pgid",syscall(__NR_getpgid,0),original_pgid);check("peer_sid",syscall(__NR_getsid,0),original_sid);}
static int module_btf(void)
{
 uint32_t id=0;while(!bpf_btf_get_next_id(id,&id)){
  struct bpf_btf_info info={};char name[128];uint32_t len=sizeof(info);int fd=bpf_btf_get_fd_by_id(id);if(fd<0)continue;
  info.name=(uintptr_t)name;info.name_len=sizeof(name);
  if(!bpf_btf_get_info_by_fd(fd,&info,&len)&&!strcmp(name,"cgroup_entry_fixture"))return fd;
  close(fd);
 }return -1;
}
static int ready(void)
{char text[16]={};int fd=open("/sys/module/cgroup_entry_fixture/parameters/ready",O_RDONLY);if(fd<0)return -1;int n=read(fd,text,sizeof(text));close(fd);return n>0?atoi(text):-1;}
static void hold(const char *value){write_file("/sys/module/cgroup_entry_fixture/parameters/hold",value);}
static struct bpf_link_info info(int link)
{
 struct bpf_link_info r={};uint32_t size=sizeof(r);check("link_info",result(bpf_link_get_info_by_fd(link,&r,&size)),0);check("entry_type",r.type,BPF_LINK_TYPE_ENTRY);check("two_targets",r.entry.count,2);check("cgroup_id",r.entry.cgroup_id>0,1);return r;
}
int main(int argc, char **argv)
{
 if(argc==3&&!strcmp(argv[1],"--exec-worker")){struct response r;sample(&r);return write(atoi(argv[2]),&r,sizeof(r))==(ssize_t)sizeof(r)?0:13;}
 table=fopen("/output/cgroup-entry.csv","w");if(!table)return 2;fprintf(table,"check,expected,actual,passed\n");
 original_pgid=syscall(__NR_getpgid,0);original_sid=syscall(__NR_getsid,0);
 struct btf *base=btf__parse("/sys/kernel/btf/vmlinux",NULL);check("base_btf",libbpf_get_error(base),0);
 struct btf *types=btf__parse_split("/sys/kernel/btf/cgroup_entry_fixture",base);check("module_btf",libbpf_get_error(types),0);
 int btf=module_btf();check("module_fd",btf>=0,1);
 uint32_t targets[2]={btf__find_by_name_kind(base,"__x64_sys_getpgid",BTF_KIND_FUNC),btf__find_by_name_kind(base,"__x64_sys_getsid",BTF_KIND_FUNC)};
 check("pgid_target",(int)targets[0]>0,1);check("sid_target",(int)targets[1]>0,1);
 const char *names[]={"cgroup_pid_v1","cgroup_ppid_v1","cgroup_pid_v2","cgroup_ppid_v2","cgroup_bad"};int programs[5];
 for(int i=0;i<5;++i){programs[i]=rt_native_program_load(btf,btf__find_by_name_kind(types,names[i],BTF_KIND_FUNC),names[i]+7);check("native_load",programs[i]>=0,1);}
 int first[]={programs[0],programs[1]},second[]={programs[2],programs[3]},bad[]={programs[2],programs[4]};
 check("cgroup_mount",result(mount("none","/sys/fs/cgroup","cgroup2",0,NULL)),0);
 const char *group="/sys/fs/cgroup/version",*child="/sys/fs/cgroup/version/child";
 check("mkdir_group",mkdir(group,0755),0);check("mkdir_child",mkdir(child,0755),0);
 int cg=open(group,O_DIRECTORY|O_RDONLY),sub=open(child,O_DIRECTORY|O_RDONLY);check("group_fd",cg>=0,1);check("child_fd",sub>=0,1);
 struct worker a=worker(),b=worker();expect(a,original_pgid,original_sid);expect(b,original_pgid,original_sid);
 move(a.pid,group);move(b.pid,child);
 check("bad_final_create",result(rt_entry_link_create_cgroup(cg,targets,bad,2)),-EPROTOTYPE);expect(a,original_pgid,original_sid);expect(b,original_pgid,original_sid);
 int link=rt_entry_link_create_cgroup(cg,targets,first,2);check("create",link>=0,1);expect(a,61001,61002);expect(b,61001,61002);peer();
 struct bpf_link_info state=info(link);check("revision_one",state.entry.revision,1);
 check("owner_conflict",result(rt_entry_link_create_cgroup(cg,targets,second,2)),-EBUSY);
 check("partial_update",result(rt_entry_link_update(link,second,first,1)),-EINVAL);
 check("bad_final_update",result(rt_entry_link_update(link,bad,first,2)),-EPROTOTYPE);
 check("stale_update",result(rt_entry_link_update(link,second,second,2)),-EPERM);expect(a,61001,61002);
 send(a,'f');struct response forked=receive(a);check("fork_pgid_binding",forked.first,61001);check("fork_sid_binding",forked.second,61002);
 send(a,'e');struct response executed=receive(a);check("exec_pgid_binding",executed.first,61001);check("exec_sid_binding",executed.second,61002);
 check("update",result(rt_entry_link_update(link,second,first,2)),0);expect(a,62001,62002);expect(b,62001,62002);peer();
 static char verifier_log[2][65536];
 struct bpf_object *object=bpf_object__open_file("/versions.o",NULL);check("bpf_open",libbpf_get_error(object),0);
 struct bpf_program *verified_programs[]={bpf_object__find_program_by_name(object,"load_pgid"),bpf_object__find_program_by_name(object,"load_sid")};
 const char *attach[]={"__x64_sys_getpgid","__x64_sys_getsid"};
 for(int i=0;i<2;++i){
  check("bpf_program_present",verified_programs[i]!=NULL,1);
  bpf_program__set_type(verified_programs[i],BPF_PROG_TYPE_TRACING);
  bpf_program__set_expected_attach_type(verified_programs[i],BPF_TRACE_REPLACE);
  bpf_program__set_flags(verified_programs[i],BPF_F_EBPFOS_COMPONENT);
  bpf_program__set_log_buf(verified_programs[i],verifier_log[i],sizeof(verifier_log[i]));
  bpf_program__set_log_level(verified_programs[i],2);
  check("bpf_attach_target",bpf_program__set_attach_target(verified_programs[i],0,attach[i]),0);
 }
 int loaded=bpf_object__load(object);
 for(int i=0;i<2;++i){char path[64];snprintf(path,sizeof(path),"/output/verifier-%d.log",i);FILE *log=fopen(path,"w");if(log){fwrite(verifier_log[i],1,strnlen(verifier_log[i],sizeof(verifier_log[i])),log);fclose(log);}}
 check("bpf_verify_and_jit",loaded,0);
 int verified[]={bpf_program__fd(verified_programs[0]),bpf_program__fd(verified_programs[1])},mixed[]={second[0],verified[1]};
 FILE *compiled=fopen("/output/bpf-info.csv","w");if(compiled)fprintf(compiled,"member,id,type,verified_insns,jited_prog_len\n");
 for(int i=0;i<2;++i){struct bpf_prog_info pi={};uint32_t size=sizeof(pi);check("bpf_info",result(bpf_prog_get_info_by_fd(verified[i],&pi,&size)),0);check("verified_instructions",pi.verified_insns>0,1);check("jited_instructions",pi.jited_prog_len>0,1);if(compiled)fprintf(compiled,"%d,%u,%u,%u,%u\n",i,pi.id,pi.type,pi.verified_insns,pi.jited_prog_len);}
 if(compiled)fclose(compiled);
 check("mixed_update",result(rt_entry_link_update(link,mixed,second,2)),0);expect(a,62001,63002);expect(b,62001,63002);peer();
 check("bpf_update",result(rt_entry_link_update(link,verified,mixed,2)),0);expect(a,63001,63002);expect(b,63001,63002);peer();
 check("native_update",result(rt_entry_link_update(link,second,verified,2)),0);expect(a,62001,62002);expect(b,62001,62002);
 int override=rt_entry_link_create_cgroup(sub,targets,first,2);check("child_override",override>=0,1);expect(b,61001,61002);
 check("parent_rollback",result(rt_entry_link_update(link,first,second,2)),0);expect(a,61001,61002);expect(b,61001,61002);
 check("parent_update",result(rt_entry_link_update(link,second,first,2)),0);expect(a,62001,62002);expect(b,61001,61002);
 check("child_detach",result(bpf_link_detach(override)),0);close(override);expect(b,62001,62002);
 move(a.pid,"/sys/fs/cgroup");expect(a,original_pgid,original_sid);expect(b,62001,62002);move(a.pid,group);expect(a,62001,62002);
 check("bpffs_mount",result(mount("bpf","/sys/fs/bpf","bpf",0,NULL)),0);
 check("pin",result(bpf_obj_pin(link,"/sys/fs/bpf/cgroup-entry")),0);close(link);expect(a,62001,62002);
 link=bpf_obj_get("/sys/fs/bpf/cgroup-entry");check("reopen",link>=0,1);
 check("bpftool",system("/bpftool -j link show > /output/cgroup-links.json 2>/output/bpftool.err"),0);
 check("rollback_held_setup",result(rt_entry_link_update(link,first,second,2)),0);expect(a,61001,61002);
 hold("1");send(a,'p');for(int i=0;i<1000&&ready()!=1;++i)usleep(10000);check("old_frame_ready",ready(),1);
 check("update_while_held",result(rt_entry_link_update(link,second,first,2)),0);expect(b,62001,62002);peer();
 hold("0");struct response old=receive(a);check("old_pgid_return",old.first,61001);check("next_sid_return",old.second,62002);expect(a,62001,62002);
 check("restore_before_close",result(rt_entry_link_update(link,first,second,2)),0);expect(a,61001,61002);
 hold("1");send(a,'p');for(int i=0;i<1000&&ready()!=1;++i)usleep(10000);check("last_close_old_ready",ready(),1);
 check("unpin",result(unlink("/sys/fs/bpf/cgroup-entry")),0);close(link);expect(b,original_pgid,original_sid);peer();
 hold("0");old=receive(a);check("last_close_old_return",old.first,61001);check("last_close_next_original",old.second,original_sid);expect(a,original_pgid,original_sid);
 /* Cgroup removal detaches a surviving pinned/link reference. */
 move(a.pid,"/sys/fs/cgroup");move(b.pid,"/sys/fs/cgroup");check("rmdir_child",rmdir(child),0);
 link=rt_entry_link_create_cgroup(cg,targets,first,2);check("empty_create",link>=0,1);check("rmdir_group",rmdir(group),0);
 state=info(link);check("offline_detached",state.entry.detached,1);check("offline_update",result(rt_entry_link_update(link,second,NULL,2)),-ENOLINK);close(link);
 for(int i=0;i<5;++i)close(programs[i]);
 close(cg);close(sub);close(btf);
 send(a,'x');send(b,'x');int status;check("wait_a",waitpid(a.pid,&status,0),a.pid);check("exit_a",status,0);check("wait_b",waitpid(b.pid,&status,0),b.pid);check("exit_b",status,0);
 close(a.request);close(a.response);close(b.request);close(b.response);bpf_object__close(object);btf__free(types);btf__free(base);
 fprintf(stderr,"cgroup-entry-passed,%u\n",assertions);fclose(table);return 0;
}
