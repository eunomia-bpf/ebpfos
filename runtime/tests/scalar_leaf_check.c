// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <sys/stat.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include "../link/entry_bpf.h"

static void fail(const char *message) {perror(message);exit(1);}
static void need(int condition,const char *message) {if(!condition)fail(message);}
struct answer {long pgid,sid;};
struct worker {pid_t pid;int command,result;};
static struct answer sample(void)
{return (struct answer){syscall(SYS_getpgid,0),syscall(SYS_getsid,0)};}
static struct worker start(const char *group)
{
 int command[2],result[2];need(!pipe(command)&&!pipe(result),"pipes");
 pid_t pid=fork();need(pid>=0,"fork");
 if(!pid){
  close(command[1]);close(result[0]);
  char path[256];snprintf(path,sizeof(path),"%s/cgroup.procs",group);
  int fd=open(path,O_WRONLY);need(fd>=0&&write(fd,"0",1)==1,"join");close(fd);
  char c;
  while(read(command[0],&c,1)==1&&c!='q'){
   struct answer a=sample();need(write(result[1],&a,sizeof(a))==sizeof(a),"answer");
  }
  _exit(0);
 }
 close(command[0]);close(result[1]);return (struct worker){pid,command[1],result[0]};
}
static void observe(const char *phase,struct worker a,struct worker b,long first,long second,
                    struct answer native)
{
 /* Both workers run before either response is collected. Boundary handoff
  * takes place in the controller, never inside the BPF leaf's call path. */
 need(write(a.command,"s",1)==1&&write(b.command,"s",1)==1,"request");
 struct answer x,y,peer=sample();
 need(read(a.result,&x,sizeof(x))==sizeof(x)&&read(b.result,&y,sizeof(y))==sizeof(y),"receive");
 printf("%s,%ld,%ld,%ld,%ld,%ld,%ld\n",phase,x.pgid,x.sid,y.pgid,y.sid,peer.pgid,peer.sid);
 need(x.pgid==first&&x.sid==first+1&&y.pgid==second&&y.sid==second+1,"scope results");
 need(peer.pgid==native.pgid&&peer.sid==native.sid,"native peer");
}
static struct bpf_object *load(const char *path,const char *label,int *fds)
{
 struct bpf_object *object=bpf_object__open_file(path,NULL);
 need(!libbpf_get_error(object),"object");
 const char *names[]={"load_pgid","load_sid"},*targets[]={"__x64_sys_getpgid","__x64_sys_getsid"};
 static char logs[2][65536];
 for(int i=0;i<2;++i){
  struct bpf_program *program=bpf_object__find_program_by_name(object,names[i]);need(program!=NULL,"program");
  bpf_program__set_type(program,BPF_PROG_TYPE_TRACING);
  bpf_program__set_expected_attach_type(program,BPF_TRACE_REPLACE);
  bpf_program__set_flags(program,BPF_F_EBPFOS_COMPONENT);
  need(!bpf_program__set_attach_target(program,0,targets[i]),"target");
  logs[i][0]=0;bpf_program__set_log_buf(program,logs[i],sizeof(logs[i]));bpf_program__set_log_level(program,2);
 }
 int rc=bpf_object__load(object);
 for(int i=0;i<2;++i){char path[256];snprintf(path,sizeof(path),"/output/%s-%s.log",label,names[i]);FILE *f=fopen(path,"w");if(f){fputs(logs[i],f);fclose(f);}}
 need(!rc,"verified load");
 for(int i=0;i<2;++i){
  fds[i]=bpf_program__fd(bpf_object__find_program_by_name(object,names[i]));
  struct bpf_prog_info info={};uint32_t size=sizeof(info);
  need(!bpf_prog_get_info_by_fd(fds[i],&info,&size)&&info.tier==BPF_PROG_TIER_VERIFIED&&info.jited_prog_len,"verified JIT");
  printf("program,%s,%s,verified,%u\n",label,names[i],info.jited_prog_len);
 }
 return object;
}
int main(void)
{
 setvbuf(stdout,NULL,_IOLBF,0);
 struct answer native=sample();
 struct btf *types=btf__load_vmlinux_btf();need(!libbpf_get_error(types),"BTF");
 uint32_t targets[]={btf__find_by_name_kind(types,"__x64_sys_getpgid",BTF_KIND_FUNC),btf__find_by_name_kind(types,"__x64_sys_getsid",BTF_KIND_FUNC)};
 need((int)targets[0]>0&&(int)targets[1]>0,"entries");
 int old[2],next[2];struct bpf_object *one=load("/old.o","old",old),*two=load("/new.o","new",next);
 const char *a="/sys/fs/cgroup/first",*b="/sys/fs/cgroup/second";
 need(!mkdir(a,0755)&&!mkdir(b,0755),"groups");
 int af=open(a,O_RDONLY|O_DIRECTORY),bf=open(b,O_RDONLY|O_DIRECTORY);need(af>=0&&bf>=0,"group fd");
 struct worker wa=start(a),wb=start(b);
 int la=rt_entry_link_create_cgroup(af,targets,old,2),lb=rt_entry_link_create_cgroup(bf,targets,next,2);
 need(la>=0&&lb>=0,"entry links");
 observe("coexist",wa,wb,63001,64001,native);
 need(!rt_entry_link_update(la,next,old,2),"upgrade");
 observe("upgraded",wa,wb,64001,64001,native);
 /* The old objects are still loaded: returning uses retained executable code. */
 need(!rt_entry_link_update(la,old,next,2),"rollback");
 observe("returned",wa,wb,63001,64001,native);
 need(!bpf_link_detach(la)&&!bpf_link_detach(lb),"detach");
 need(write(wa.command,"q",1)==1&&write(wb.command,"q",1)==1,"quit");
 int status;need(waitpid(wa.pid,&status,0)==wa.pid&&status==0,"first exit");
 need(waitpid(wb.pid,&status,0)==wb.pid&&status==0,"second exit");
 close(la);close(lb);close(af);close(bf);
 bpf_object__close(two);bpf_object__close(one);btf__free(types);
 puts("certified scalar leaves: scoped coexistence, upgrade and retained return passed");return 0;
}
