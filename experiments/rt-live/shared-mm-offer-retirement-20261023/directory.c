// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <grp.h>
#include <limits.h>
#include <pthread.h>
#include <sched.h>
#include <signal.h>
#include <stdatomic.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/personality.h>
#include <sys/stat.h>
#include <sys/statfs.h>
#include <sys/mount.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#include "../../../runtime/link/include/cooperative_views.h"
extern char **environ;
#define REQUIRE(x) do { if(!(x)) { fprintf(stderr,"directory line=%d errno=%d\n",__LINE__,errno); _exit(2); } } while(0)
#define EXPECT(x) do { ++checks; REQUIRE(x); } while(0)
#define STAGES 7
#define ROUNDS 32
struct sample { unsigned checks,seeks,reads,queries,link_checks,link_reads,syncs,stats,idle_queries,credential_checks,credential_sets,credential_reads,credential_outputs,credential_faults,filesystem_id_queries,cpu_moves,cpu_rounds[2]; uint64_t begin,end,inode; uid_t filesystem_uid;gid_t filesystem_gid;unsigned filesystem_transitions;pid_t expected_pgrp,expected_session; unsigned session_rounds_before,session_rounds_after; };
struct worker { pid_t pid,pgrp; unsigned idle_queries; atomic_uint ready,done; struct sample stage[STAGES]; };
struct shared { pthread_barrier_t barrier; atomic_uint request,stop; struct worker worker[2]; unsigned previous[2],final; uid_t effective[2]; gid_t effective_gid[2]; int linkdir,held[2],ramdir,ramfile; };
struct argument { struct shared *s; int fd,compiled,view0,view1; unsigned group; };
struct dirent64 { uint64_t ino; int64_t offset; unsigned short reclen; unsigned char type; char name[]; };
static uint64_t now(void) { struct timespec t; REQUIRE(clock_gettime(CLOCK_MONOTONIC,&t)==0);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec; }
static void meet(struct shared *s) { int rc=pthread_barrier_wait(&s->barrier);REQUIRE(!rc||rc==PTHREAD_BARRIER_SERIAL_THREAD); }
static off_t seek(struct sample *v,int fd,off_t offset,int whence) { ++v->seeks;return syscall(SYS_lseek,fd,offset,whence); }
static long query(struct sample *v,int count,void *out) { ++v->queries;return syscall(SYS_getgroups,count,out); }
static unsigned listing(const char *buffer,long bytes) {
 unsigned mask=0;long at=0;
 while(at<bytes) { const struct dirent64 *v=(const void*)(buffer+at);size_t head=offsetof(struct dirent64,name);REQUIRE(bytes-at>=(long)head&&v->reclen>head&&at+v->reclen<=bytes&&memchr(v->name,0,v->reclen-head)&&v->ino&&v->offset>0);
  unsigned bit=0;if(!strcmp(v->name,"."))bit=1;else if(!strcmp(v->name,".."))bit=2;else { REQUIRE(strlen(v->name)==3&&v->name[0]=='a'&&v->name[1]=='0'&&v->name[2]>='0'&&v->name[2]<='7');bit=1U<<(2+v->name[2]-'0'); }REQUIRE(!(mask&bit));mask|=bit;at+=v->reclen;
 }REQUIRE(at==bytes);return mask;
}
static unsigned filesystem(struct sample *v,struct shared *s,void *protected,unsigned group,unsigned stage,unsigned round) {
 unsigned checks=0;
 const int policies[]={SCHED_OTHER,SCHED_FIFO,SCHED_RR,SCHED_BATCH,SCHED_IDLE,6,7};
 for(unsigned i=0;i<sizeof(policies)/sizeof(policies[0]);++i){int rt=policies[i]==SCHED_FIFO||policies[i]==SCHED_RR;EXPECT(syscall(SYS_sched_get_priority_max,policies[i])==(rt?99:0));EXPECT(syscall(SYS_sched_get_priority_min,policies[i])==(rt?1:0));}
 for(unsigned i=0;i<2;++i){int policy=i?INT_MAX:-1;errno=0;EXPECT(syscall(SYS_sched_get_priority_max,policy)==-1&&errno==EINVAL);errno=0;EXPECT(syscall(SYS_sched_get_priority_min,policy)==-1&&errno==EINVAL);}
 char name[32],renamed[32],target[32];snprintf(name,sizeof(name),"link-%u",group);snprintf(renamed,sizeof(renamed),"moved-%u",group);snprintf(target,sizeof(target),"payload-%u",group);
 const size_t length=strlen(target);unsigned char out[64];struct stat before,after;EXPECT(fstat(s->held[group],&before)==0&&S_ISLNK(before.st_mode)&&before.st_nlink==1&&before.st_size==(off_t)length);
 memset(out,0xa5,sizeof(out));++v->link_reads;EXPECT(readlinkat(s->linkdir,name,(char*)out,sizeof(out))==(ssize_t)length&&!memcmp(out,target,length));for(unsigned i=length;i<sizeof(out);++i)EXPECT(out[i]==0xa5);
 memset(out,0xa5,sizeof(out));++v->link_reads;EXPECT(readlinkat(s->held[group],"",(char*)out,3)==3&&!memcmp(out,target,3));for(unsigned i=3;i<sizeof(out);++i)EXPECT(out[i]==0xa5);
 ++v->link_reads;errno=0;EXPECT(readlinkat(s->held[group],"",protected,length)==-1&&errno==EFAULT);
 errno=0;EXPECT(readlinkat(s->held[group],"",(char*)out,0)==-1&&errno==EINVAL);
 EXPECT(renameat(s->linkdir,name,s->linkdir,renamed)==0);++v->link_reads;EXPECT(readlinkat(s->held[group],"",(char*)out,sizeof(out))==(ssize_t)length&&!memcmp(out,target,length));
 EXPECT(unlinkat(s->linkdir,renamed,0)==0);EXPECT(fstat(s->held[group],&after)==0&&after.st_ino==before.st_ino&&after.st_nlink==0&&after.st_size==before.st_size);
 ++v->link_reads;EXPECT(readlinkat(s->held[group],"",(char*)out,sizeof(out))==(ssize_t)length&&!memcmp(out,target,length));
 EXPECT(symlinkat(target,s->linkdir,name)==0);int next=openat(s->linkdir,name,O_PATH|O_NOFOLLOW|O_CLOEXEC);EXPECT(next>=0&&fstat(next,&after)==0&&after.st_ino!=before.st_ino&&after.st_nlink==1);EXPECT(close(s->held[group])==0);s->held[group]=next;
 const unsigned peer=1-group;snprintf(target,sizeof(target),"payload-%u",peer);++v->link_reads;EXPECT(readlinkat(s->held[peer],"",(char*)out,sizeof(out))==(ssize_t)strlen(target)&&!memcmp(out,target,strlen(target)));
 unsigned char data[17],readback[17];memset(data,(int)(group+stage+round),sizeof(data));EXPECT(pwrite(s->ramfile,data,sizeof(data),0)==sizeof(data));++v->syncs;EXPECT(fsync(s->ramfile)==0);++v->syncs;EXPECT(fdatasync(s->ramfile)==0);++v->syncs;EXPECT(fsync(s->ramdir)==0);EXPECT(pread(s->ramfile,readback,sizeof(readback),0)==sizeof(readback)&&!memcmp(data,readback,sizeof(data)));
 struct statfs info;++v->stats;EXPECT(fstatfs(s->ramfile,&info)==0&&info.f_type==0x858458f6&&info.f_bsize==4096&&info.f_namelen==255);++v->stats;EXPECT(fstatfs(s->ramdir,&info)==0&&info.f_type==0x858458f6&&info.f_bsize==4096&&info.f_namelen==255);
 v->link_checks+=checks;return checks;
}
static unsigned credential_outputs(struct sample *v,void *protected,unsigned group) {
 unsigned checks=0;const uint32_t poison=0xa5a5a5a5U;
 for(unsigned kind=0;kind<2;++kind) {
  const long number=kind?SYS_getresgid:SYS_getresuid;const uint32_t effective=(kind?4101:3101)+group;uint32_t words[5];
  memset(words,0xa5,sizeof(words));++v->credential_outputs;EXPECT(syscall(number,&words[1],&words[2],&words[3])==0);EXPECT(words[0]==poison&&words[1]==0&&words[2]==effective&&words[3]==0&&words[4]==poison);
  memset(words,0xa5,sizeof(words));++v->credential_outputs;EXPECT(syscall(number,&words[1],&words[1],&words[1])==0);EXPECT(words[0]==poison&&words[1]==0&&words[2]==poison&&words[3]==poison&&words[4]==poison);
  for(unsigned failed=0;failed<3;++failed) {
   memset(words,0xa5,sizeof(words));void *outputs[]={&words[1],&words[2],&words[3]};outputs[failed]=protected;++v->credential_outputs;++v->credential_faults;errno=0;EXPECT(syscall(number,outputs[0],outputs[1],outputs[2])==-1&&errno==EFAULT);
   for(unsigned i=0;i<5;++i) {uint32_t expected=i==1&&failed>0?0:i==2&&failed>1?effective:poison;EXPECT(words[i]==expected);}
  }
 }
 return checks;
}
static unsigned component_credential_outputs(struct sample *v,void *bad,unsigned group,unsigned unprivileged) {
 unsigned checks=0;const uint32_t poison=0xa5a5a5a5U;
 for(unsigned kind=0;kind<2;++kind) {
  long number=kind?SYS_getresgid:SYS_getresuid;uint32_t real=(unprivileged?(kind?122001:121001):(kind?2201:2101))+group,effective=(unprivileged?(kind?141001:131001):(kind?4101:3101))+group,saved=unprivileged?(kind?152001:151001)+group:0;uint32_t words[5];
  memset(words,0xa5,sizeof(words));++v->credential_outputs;EXPECT(syscall(number,&words[1],&words[2],&words[3])==0);EXPECT(words[0]==poison&&words[1]==real&&words[2]==effective&&words[3]==saved&&words[4]==poison);
  memset(words,0xa5,sizeof(words));++v->credential_outputs;EXPECT(syscall(number,&words[1],&words[1],&words[1])==0);EXPECT(words[0]==poison&&words[1]==saved&&words[2]==poison&&words[3]==poison&&words[4]==poison);
  for(unsigned failed=0;failed<3;++failed) {
   memset(words,0xa5,sizeof(words));void *outputs[]={&words[1],&words[2],&words[3]};outputs[failed]=bad;++v->credential_outputs;++v->credential_faults;errno=0;EXPECT(syscall(number,outputs[0],outputs[1],outputs[2])==-1&&errno==EFAULT);
   for(unsigned i=0;i<5;++i){uint32_t expected=i==1&&failed>0?real:i==2&&failed>1?effective:poison;EXPECT(words[i]==expected);}
  }
  for(unsigned shift=1;shift<4;++shift) {
   unsigned char bytes[24],expected[24];memset(bytes,0xa5,sizeof(bytes));memset(expected,0xa5,sizeof(expected));memcpy(expected+shift,&real,4);memcpy(expected+8+shift,&effective,4);memcpy(expected+16+shift,&saved,4);
   ++v->credential_outputs;EXPECT(syscall(number,bytes+shift,bytes+8+shift,bytes+16+shift)==0);EXPECT(!memcmp(bytes,expected,sizeof(bytes)));
  }
  uint32_t *last=(void*)((char*)bad-sizeof(uint32_t));last[-1]=last[0]=poison;++v->credential_outputs;EXPECT(syscall(number,last,last,last)==0);EXPECT(last[-1]==poison&&last[0]==saved);
  for(unsigned prefix=1;prefix<4;++prefix)for(unsigned failed=0;failed<3;++failed) {
   unsigned char *tail=(unsigned char*)bad-8;unsigned char expected_tail[8];memset(tail,0xa5,8);memset(expected_tail,0xa5,sizeof(expected_tail));memset(words,0xa5,sizeof(words));void *outputs[]={&words[1],&words[2],&words[3]};outputs[failed]=(char*)bad-prefix;
   ++v->credential_outputs;++v->credential_faults;errno=0;EXPECT(syscall(number,outputs[0],outputs[1],outputs[2])==-1&&errno==EFAULT);
   for(unsigned i=0;i<5;++i){uint32_t expected=i==1&&failed>0?real:i==2&&failed>1?effective:poison;EXPECT(words[i]==expected);}EXPECT(!memcmp(tail,expected_tail,sizeof(expected_tail)));
  }
 }
 return checks;
}
static void move_cpu(struct sample *v,unsigned cpu) {
 cpu_set_t before,next;REQUIRE(cpu<2&&sched_getaffinity(0,sizeof(before),&before)==0&&CPU_COUNT(&before)==1&&!CPU_ISSET(cpu,&before));CPU_ZERO(&next);CPU_SET(cpu,&next);REQUIRE(sched_setaffinity(0,sizeof(next),&next)==0);++v->cpu_moves;
}
static unsigned scheduler_outputs(struct sample *v) {
 unsigned checks=0;const int policies[]={SCHED_OTHER,SCHED_FIFO,SCHED_RR,SCHED_BATCH,SCHED_IDLE,6,7};
 for(unsigned i=0;i<sizeof(policies)/sizeof(policies[0]);++i){int rt=policies[i]==SCHED_FIFO||policies[i]==SCHED_RR;++v->credential_outputs;EXPECT(syscall(SYS_sched_get_priority_max,policies[i],UINTPTR_MAX,UINTPTR_MAX)==(rt?99:0));++v->credential_outputs;EXPECT(syscall(SYS_sched_get_priority_min,policies[i],UINTPTR_MAX,UINTPTR_MAX)==(rt?1:0));}
 for(unsigned i=0;i<2;++i){int policy=i?INT_MAX:-1;errno=0;++v->credential_outputs;EXPECT(syscall(SYS_sched_get_priority_max,policy,UINTPTR_MAX,UINTPTR_MAX)==-1&&errno==EINVAL);errno=0;++v->credential_outputs;EXPECT(syscall(SYS_sched_get_priority_min,policy,UINTPTR_MAX,UINTPTR_MAX)==-1&&errno==EINVAL);}
 return checks;
}
static int filesystem_trace=-1;
static void open_filesystem_trace(const char *label,unsigned group) {
 REQUIRE(filesystem_trace<0);char path[192];snprintf(path,sizeof(path),"/output/fsid-%s-%u.csv",label,group);filesystem_trace=open(path,O_WRONLY|O_CREAT|O_EXCL|O_APPEND|O_CLOEXEC,0600);const char header[]="pid,tid,old_uid,old_gid,requested_uid,requested_gid,actual_uid,actual_gid,errors\n";REQUIRE(filesystem_trace>=0&&write(filesystem_trace,header,sizeof(header)-1)==sizeof(header)-1);
}
static void select_filesystem_ids(struct sample *v,uid_t uid,gid_t gid,uid_t expected_uid,gid_t expected_gid) {
 long old_uid=syscall(SYS_setfsuid,uid),old_gid=syscall(SYS_setfsgid,gid),actual_uid=syscall(SYS_setfsuid,(uid_t)-1),actual_gid=syscall(SYS_setfsgid,(gid_t)-1);int errors=old_uid!=expected_uid||old_gid!=expected_gid||actual_uid!=uid||actual_gid!=gid;char row[256];int bytes=snprintf(row,sizeof(row),"%d,%d,%ld,%ld,%u,%u,%ld,%ld,%d\n",getpid(),(pid_t)syscall(SYS_gettid),old_uid,old_gid,uid,gid,actual_uid,actual_gid,errors);REQUIRE(filesystem_trace>=0&&bytes>0&&(size_t)bytes<sizeof(row)&&write(filesystem_trace,row,bytes)==bytes&&!errors);v->filesystem_uid=uid;v->filesystem_gid=gid;++v->filesystem_transitions;
}
static unsigned group_cpu_outputs(struct sample *v,void *bad,unsigned group,unsigned unprivileged,unsigned cpu) {
 unsigned checks=0;REQUIRE(!v->expected_pgrp||(getpgrp()==v->expected_pgrp&&getsid(0)==v->expected_session));
 for(unsigned extra=0;extra<2;++extra) { ++v->credential_outputs;EXPECT(syscall(SYS_getgid,extra?UINTPTR_MAX:0,UINTPTR_MAX,UINTPTR_MAX)==(unprivileged?122001+group:2201+group));++v->credential_outputs;EXPECT(syscall(SYS_getegid,extra?UINTPTR_MAX:0,UINTPTR_MAX,UINTPTR_MAX)==(unprivileged?141001+group:4101+group));++v->credential_outputs;EXPECT(syscall(SYS_getuid,extra?UINTPTR_MAX:0,UINTPTR_MAX,UINTPTR_MAX)==(unprivileged?121001+group:2101+group));++v->credential_outputs;EXPECT(syscall(SYS_geteuid,extra?UINTPTR_MAX:0,UINTPTR_MAX,UINTPTR_MAX)==(unprivileged?131001+group:3101+group)); }
 for(unsigned repeated=0;repeated<2;++repeated){++v->credential_outputs;++v->filesystem_id_queries;EXPECT(syscall(SYS_setfsuid,(uid_t)-1)==v->filesystem_uid);++v->credential_outputs;++v->filesystem_id_queries;EXPECT(syscall(SYS_setfsgid,(gid_t)-1)==v->filesystem_gid);}
 const uint32_t poison=0xa5a5a5a5U;unsigned count=3+group;gid_t ids[4],out[6];for(unsigned i=0;i<count;++i)ids[i]=5000+100*group+i/2;
 memset(out,0xa5,sizeof(out));++v->credential_outputs;EXPECT(syscall(SYS_getgroups,6,out)==count);for(unsigned i=0;i<6;++i)EXPECT(out[i]==(i<count?ids[i]:(gid_t)poison));
 ++v->credential_outputs;EXPECT(syscall(SYS_getgroups,0,bad)==count);
 for(unsigned invalid=0;invalid<2;++invalid){memset(out,0xa5,sizeof(out));++v->credential_outputs;errno=0;EXPECT(syscall(SYS_getgroups,invalid?-1:(int)count-1,out)==-1&&errno==EINVAL);for(unsigned i=0;i<6;++i)EXPECT(out[i]==(gid_t)poison);}
 ++v->credential_outputs;++v->credential_faults;errno=0;EXPECT(syscall(SYS_getgroups,6,bad)==-1&&errno==EFAULT);
 gid_t *tail=(gid_t*)((char*)bad-sizeof(gid_t));tail[-1]=tail[0]=poison;++v->credential_outputs;++v->credential_faults;errno=0;EXPECT(syscall(SYS_getgroups,6,tail)==-1&&errno==EFAULT);EXPECT(tail[0]==ids[0]);EXPECT(tail[-1]==poison);
 uint32_t words[4];memset(words,0xa5,sizeof(words));++v->credential_outputs;EXPECT(syscall(SYS_getcpu,&words[1],&words[2],(void*)UINTPTR_MAX)==0);EXPECT(words[0]==poison&&words[1]==cpu&&words[2]==0&&words[3]==poison);
 memset(words,0xa5,sizeof(words));++v->credential_outputs;EXPECT(syscall(SYS_getcpu,&words[1],&words[1],(void*)UINTPTR_MAX)==0);EXPECT(words[0]==poison&&words[1]==0&&words[2]==poison&&words[3]==poison);
 memset(words,0xa5,sizeof(words));++v->credential_outputs;++v->credential_faults;errno=0;EXPECT(syscall(SYS_getcpu,bad,&words[2],NULL)==-1&&errno==EFAULT);EXPECT(words[0]==poison&&words[1]==poison&&words[2]==0&&words[3]==poison);
 memset(words,0xa5,sizeof(words));++v->credential_outputs;++v->credential_faults;errno=0;EXPECT(syscall(SYS_getcpu,&words[1],bad,NULL)==-1&&errno==EFAULT);EXPECT(words[0]==poison&&words[1]==cpu&&words[2]==poison&&words[3]==poison);
 ++v->credential_outputs;++v->credential_faults;errno=0;EXPECT(syscall(SYS_getcpu,bad,bad,NULL)==-1&&errno==EFAULT);
 memset(words,0xa5,sizeof(words));++v->credential_outputs;EXPECT(syscall(SYS_getcpu,&words[1],NULL,NULL)==0);EXPECT(words[0]==poison&&words[1]==cpu&&words[2]==poison&&words[3]==poison);
 memset(words,0xa5,sizeof(words));++v->credential_outputs;EXPECT(syscall(SYS_getcpu,NULL,&words[2],NULL)==0);EXPECT(words[0]==poison&&words[1]==poison&&words[2]==0&&words[3]==poison);
 ++v->credential_outputs;EXPECT(syscall(SYS_getcpu,NULL,NULL,NULL)==0);checks+=component_credential_outputs(v,bad,group,unprivileged);checks+=scheduler_outputs(v);++v->cpu_rounds[cpu];if(v->expected_pgrp){if(v->expected_pgrp==getpid())++v->session_rounds_after;else ++v->session_rounds_before;}REQUIRE(!v->expected_pgrp||(getpgrp()==v->expected_pgrp&&getsid(0)==v->expected_session));return checks;
}
struct threaded_probe { pthread_barrier_t barrier;unsigned group;struct sample peer;pid_t tgid,tid;unsigned child_clones,child_checks;atomic_int pgrp,session;uint64_t begin[ROUNDS],end[ROUNDS]; };
static int peer_clone_trace=-1,peer_clone_state=-1;
static void open_peer_clone_trace(const char *label,unsigned group) {
 char path[192];snprintf(path,sizeof(path),"/output/peer-clone-%s-%u.csv",label,group);peer_clone_trace=open(path,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);REQUIRE(peer_clone_trace>=0);
 const char header[]="parent_pid,parent_tid,child_pid,child_tid,pgrp,session,old_uid,old_gid,filesystem_uid,filesystem_gid,parent_uid,parent_gid,child_effective_uid,child_effective_gid,clone_flags,shared_fd_flags,child_byte,parent_byte,cpu,checks,output_calls,fault_calls,filesystem_id_queries,wait_status,errors\n";REQUIRE(write(peer_clone_trace,header,sizeof(header)-1)==sizeof(header)-1);
 snprintf(path,sizeof(path),"/output/peer-clone-state-%s-%u",label,group);peer_clone_state=open(path,O_RDWR|O_CREAT|O_EXCL,0600);REQUIRE(peer_clone_state>=0&&fcntl(peer_clone_state,F_GETFD)==0&&write(peer_clone_state,"AB",2)==2&&lseek(peer_clone_state,0,SEEK_SET)==0);
}
struct peer_clone_result { pid_t parent_pid,parent_tid,child_pid,child_tid,pgrp,session;unsigned old_uid,old_gid,filesystem_uid,filesystem_gid,cpu,checks,outputs,faults,filesystem_queries,effective_uid,effective_gid;char byte; };
struct peer_clone_context { struct threaded_probe *probe;void *bad;unsigned cpu;pid_t parent,parent_tid;atomic_int done;struct peer_clone_result result; };
static int peer_clone_child(void *opaque) {
 struct peer_clone_context *c=opaque;struct threaded_probe *p=c->probe;long old_uid=syscall(SYS_setfsuid,(uid_t)(151001+p->group)),old_gid=syscall(SYS_setfsgid,(gid_t)(152001+p->group));REQUIRE(old_uid==121001+p->group&&old_gid==122001+p->group);
 struct sample state={.filesystem_uid=151001+p->group,.filesystem_gid=152001+p->group,.expected_pgrp=p->peer.expected_pgrp,.expected_session=p->peer.expected_session};unsigned checks=group_cpu_outputs(&state,c->bad,p->group,1,c->cpu);
 EXPECT(syscall(SYS_setresgid,(gid_t)-1,(gid_t)(152001+p->group),(gid_t)-1)==0);EXPECT(syscall(SYS_setresuid,(uid_t)-1,(uid_t)(151001+p->group),(uid_t)-1)==0);unsigned effective_uid=syscall(SYS_geteuid),effective_gid=syscall(SYS_getegid);EXPECT(effective_uid==151001+p->group);EXPECT(effective_gid==152001+p->group);uid_t ids[3];gid_t gids[3];EXPECT(syscall(SYS_getresuid,&ids[0],&ids[1],&ids[2])==0);EXPECT(ids[0]==121001+p->group);EXPECT(ids[1]==151001+p->group);EXPECT(ids[2]==151001+p->group);EXPECT(syscall(SYS_getresgid,&gids[0],&gids[1],&gids[2])==0);EXPECT(gids[0]==122001+p->group);EXPECT(gids[1]==152001+p->group);EXPECT(gids[2]==152001+p->group);state.credential_outputs+=4;char byte;REQUIRE(read(peer_clone_state,&byte,1)==1&&byte=='A'&&fcntl(peer_clone_state,F_SETFD,FD_CLOEXEC)==0);
 c->result=(struct peer_clone_result){.parent_pid=c->parent,.parent_tid=c->parent_tid,.child_pid=getpid(),.child_tid=syscall(SYS_gettid),.pgrp=getpgrp(),.session=getsid(0),.old_uid=old_uid,.old_gid=old_gid,.filesystem_uid=syscall(SYS_setfsuid,(uid_t)-1),.filesystem_gid=syscall(SYS_setfsgid,(gid_t)-1),.cpu=c->cpu,.checks=checks,.outputs=state.credential_outputs,.faults=state.credential_faults,.filesystem_queries=state.filesystem_id_queries,.effective_uid=effective_uid,.effective_gid=effective_gid,.byte=byte};
 REQUIRE(c->result.child_pid==c->result.child_tid&&c->result.filesystem_uid==state.filesystem_uid&&c->result.filesystem_gid==state.filesystem_gid&&state.cpu_rounds[c->cpu]==1);atomic_store_explicit(&c->done,1,memory_order_release);return 0;
}
static void peer_clone_query(struct threaded_probe *p,void *bad,unsigned cpu) {
 const size_t stack_bytes=128*1024;void *stack=mmap(NULL,stack_bytes,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);REQUIRE(stack!=MAP_FAILED);struct peer_clone_context context={.probe=p,.bad=bad,.cpu=cpu,.parent=getpid(),.parent_tid=syscall(SYS_gettid)};atomic_init(&context.done,0);REQUIRE(context.parent_tid!=context.parent);const int flags=CLONE_VM|CLONE_FS|CLONE_FILES|SIGCHLD;pid_t child=clone(peer_clone_child,(char*)stack+stack_bytes,flags,&context);REQUIRE(child>0);
 int status;pid_t waited;do{waited=waitpid(child,&status,0);}while(waited<0&&errno==EINTR);REQUIRE(waited==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0&&atomic_load_explicit(&context.done,memory_order_acquire)==1);struct peer_clone_result result=context.result;char byte;int descriptor_flags=fcntl(peer_clone_state,F_GETFD);long parent_uid=syscall(SYS_setfsuid,(uid_t)-1),parent_gid=syscall(SYS_setfsgid,(gid_t)-1);
 REQUIRE(read(peer_clone_state,&byte,1)==1&&byte=='B'&&descriptor_flags==FD_CLOEXEC&&parent_uid==121001+p->group&&parent_gid==122001+p->group&&result.parent_pid==context.parent&&result.parent_tid==context.parent_tid&&result.child_pid==child&&result.child_tid==child&&result.pgrp==p->peer.expected_pgrp&&result.session==p->peer.expected_session&&result.old_uid==121001+p->group&&result.old_gid==122001+p->group&&result.filesystem_uid==151001+p->group&&result.filesystem_gid==152001+p->group&&result.cpu==cpu&&result.checks==268&&result.outputs==84&&result.faults==29&&result.filesystem_queries==4&&result.effective_uid==151001+p->group&&result.effective_gid==152001+p->group);
 char row[512];int bytes=snprintf(row,sizeof(row),"%d,%d,%d,%d,%d,%d,%u,%u,%u,%u,%ld,%ld,%u,%u,%d,%d,%c,%c,%u,%u,%u,%u,%u,%d,0\n",result.parent_pid,result.parent_tid,result.child_pid,result.child_tid,result.pgrp,result.session,result.old_uid,result.old_gid,result.filesystem_uid,result.filesystem_gid,parent_uid,parent_gid,result.effective_uid,result.effective_gid,flags,descriptor_flags,result.byte,byte,result.cpu,result.checks,result.outputs,result.faults,result.filesystem_queries,status);REQUIRE(bytes>0&&(size_t)bytes<sizeof(row)&&write(peer_clone_trace,row,bytes)==bytes&&close(peer_clone_state)==0&&munmap(stack,stack_bytes)==0);++p->child_clones;p->child_checks+=result.checks;
}
static void thread_meet(struct threaded_probe *p) { int rc=pthread_barrier_wait(&p->barrier);REQUIRE(!rc||rc==PTHREAD_BARRIER_SERIAL_THREAD); }
static void *probe_peer(void *opaque) {
 struct threaded_probe *p=opaque;select_filesystem_ids(&p->peer,151001+p->group,152001+p->group,121001+p->group,122001+p->group);p->peer.expected_pgrp=atomic_load_explicit(&p->pgrp,memory_order_acquire);p->peer.expected_session=atomic_load_explicit(&p->session,memory_order_acquire);REQUIRE(getpgrp()==p->peer.expected_pgrp&&getsid(0)==p->peer.expected_session);cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(1-p->group,&cpus);REQUIRE(sched_setaffinity(0,sizeof(cpus),&cpus)==0);p->tgid=getpid();p->tid=syscall(SYS_gettid);
 long page=sysconf(_SC_PAGESIZE);void *area=mmap(NULL,2*page,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);REQUIRE(area!=MAP_FAILED);void *bad=(char*)area+page;REQUIRE(mprotect(bad,page,PROT_NONE)==0);unsigned checks=0;
 for(unsigned round=0;round<ROUNDS;++round){if(round==ROUNDS/2)select_filesystem_ids(&p->peer,121001+p->group,122001+p->group,151001+p->group,152001+p->group);unsigned cpu=p->group^(round&1);move_cpu(&p->peer,cpu);thread_meet(p);p->peer.expected_pgrp=atomic_load_explicit(&p->pgrp,memory_order_acquire);p->peer.expected_session=atomic_load_explicit(&p->session,memory_order_acquire);if(round==ROUNDS/2)peer_clone_query(p,bad,cpu);p->begin[round]=now();checks+=group_cpu_outputs(&p->peer,bad,p->group,1,cpu);p->end[round]=now();thread_meet(p);}
 p->peer.checks=checks;REQUIRE(munmap(area,2*page)==0);return NULL;
}
static unsigned credentials(struct sample *v,struct shared *s,unsigned g,unsigned count,gid_t *ids,gid_t *out,void *protected) {
 unsigned checks=0;++v->credential_reads;EXPECT(syscall(SYS_getuid)==0);++v->credential_reads;EXPECT(syscall(SYS_geteuid)==0);++v->credential_reads;EXPECT(syscall(SYS_getgid)==0);++v->credential_reads;EXPECT(syscall(SYS_getegid)==0);++v->credential_sets;EXPECT(syscall(SYS_setresgid,(gid_t)-1,(gid_t)(4101+g),(gid_t)-1)==0);
 ++v->credential_sets;EXPECT(syscall(SYS_setresuid,(uid_t)-1,(uid_t)(3101+g),(uid_t)-1)==0);meet(s);
 ++v->credential_reads;s->effective[g]=syscall(SYS_geteuid);++v->credential_reads;EXPECT(syscall(SYS_getuid)==0);++v->credential_reads;s->effective_gid[g]=syscall(SYS_getegid);++v->credential_reads;EXPECT(syscall(SYS_getgid)==0);meet(s);
 EXPECT(s->effective[0]==3101&&s->effective[1]==3102);EXPECT(s->effective_gid[0]==4101&&s->effective_gid[1]==4102);checks+=credential_outputs(v,protected,g);memset(out,0xa5,6*sizeof(*out));EXPECT(query(v,6,out)==count&&!memcmp(out,ids,count*sizeof(*ids)));for(unsigned i=count;i<6;++i)EXPECT(out[i]==(gid_t)0xa5a5a5a5);EXPECT(personality(0xffffffffUL)==(g?0:8));meet(s);
 ++v->credential_sets;EXPECT(syscall(SYS_setresuid,(uid_t)-1,(uid_t)0,(uid_t)-1)==0);++v->credential_reads;EXPECT(syscall(SYS_getuid)==0);++v->credential_reads;EXPECT(syscall(SYS_geteuid)==0);++v->credential_sets;EXPECT(syscall(SYS_setresgid,(gid_t)-1,(gid_t)0,(gid_t)-1)==0);++v->credential_reads;EXPECT(syscall(SYS_getgid)==0);++v->credential_reads;EXPECT(syscall(SYS_getegid)==0);meet(s);
 v->credential_checks+=checks;return checks;
}
static int caller(void *opaque) {
 struct argument *a=opaque;struct shared *s=a->s;unsigned g=a->group;struct worker *w=&s->worker[g];alarm(180);REQUIRE(setpgid(0,0)==0);cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(g,&cpus);REQUIRE(sched_setaffinity(0,sizeof(cpus),&cpus)==0);w->pid=getpid();w->pgrp=getpgrp();REQUIRE(w->pid==w->pgrp);
 struct rt_cooperative_views views={0};if(a->compiled) { char offered[80];snprintf(offered,sizeof(offered),"%d,%d",a->view0,a->view1);REQUIRE(setenv("RT_WORKLOAD_VIEW_FDS",offered,1)==0);REQUIRE(rt_cooperative_open(&views,"/task-manager.o")==0&&views.count==2);REQUIRE(rt_cooperative_begin(&views,g)==0&&rt_cooperative_finish(&views,1)==0);for(unsigned i=0;i<2;++i)REQUIRE(rt_cooperative_retire(&views,i)==0); }
 gid_t inherited[4],original[]={7001,7001,7003,7004};meet(s);REQUIRE(syscall(SYS_getgroups,4,inherited)==4&&!memcmp(inherited,original,sizeof(original)));meet(s);
 gid_t ids[4],out[6];unsigned count=3+g;for(unsigned i=0;i<count;++i)ids[i]=5000+100*g+i/2;REQUIRE(setgroups(count,ids)==0&&personality(g?0:8)!=-1);
 long page=sysconf(_SC_PAGESIZE);void *protected=mmap(NULL,page,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);REQUIRE(protected!=MAP_FAILED);atomic_store_explicit(&w->ready,1,memory_order_release);
 for(unsigned stage=1;stage<=STAGES;++stage) {
  while(atomic_load_explicit(&s->request,memory_order_acquire)<stage) {
   if(stage<STAGES){memset(out,0xa5,sizeof(out));REQUIRE(syscall(SYS_getgroups,6,out)==count&&!memcmp(out,ids,count*sizeof(*ids)));for(unsigned i=count;i<6;++i)REQUIRE(out[i]==(gid_t)0xa5a5a5a5);REQUIRE(personality(0xffffffffUL)==(g?0:8));++w->idle_queries;}usleep(100);
  }
  struct sample *v=&w->stage[stage-1];unsigned checks=0;struct stat st;EXPECT(fstat(a->fd,&st)==0&&S_ISDIR(st.st_mode));v->inode=st.st_ino;v->begin=now();EXPECT(seek(v,a->fd,0,SEEK_CUR)==(stage==1?0:LLONG_MAX));
  for(unsigned round=0;round<ROUNDS;++round) {
   unsigned initial=(stage*31+round*3)&511;meet(s);if(!g)umask(initial);meet(s);s->previous[g]=umask((initial+g+1)&511);meet(s);if(!g)s->final=umask(0077);meet(s);
   unsigned one=s->previous[0],two=s->previous[1];int zero=one==initial&&two==((initial+1)&511),first=two==initial&&one==((initial+2)&511);EXPECT(zero!=first);EXPECT(s->final==((initial+(zero?2:1))&511));
   memset(out,0xa5,sizeof(out));EXPECT(query(v,6,out)==count&&!memcmp(out,ids,count*sizeof(*ids)));for(unsigned i=count;i<6;++i)EXPECT(out[i]==(gid_t)0xa5a5a5a5);EXPECT(personality(0xffffffffUL)==(g?0:8));
   checks+=credentials(v,s,g,count,ids,out,protected);
   for(unsigned turn=0;turn<2;++turn) {
    meet(s);if(g==turn) {
     checks+=filesystem(v,s,protected,g,stage,round);
     EXPECT(seek(v,a->fd,0,SEEK_SET)==0);EXPECT(seek(v,a->fd,0,SEEK_CUR)==0);
     errno=0;EXPECT(seek(v,a->fd,-1,SEEK_SET)==-1&&errno==EINVAL);EXPECT(seek(v,a->fd,0,SEEK_CUR)==0);
     errno=0;EXPECT(syscall(SYS_lseek,a->fd,0,311)==-1&&errno==EINVAL);
     unsigned char guard[32];memset(guard,0xa5,sizeof(guard));++v->reads;errno=0;EXPECT(syscall(SYS_read,a->fd,guard,sizeof(guard))==-1&&errno==EISDIR);for(unsigned i=0;i<sizeof(guard);++i)EXPECT(guard[i]==0xa5);
     ++v->reads;errno=0;EXPECT(syscall(SYS_read,a->fd,protected,32)==-1&&errno==EISDIR);++v->reads;errno=0;EXPECT(syscall(SYS_read,a->fd,NULL,0)==-1&&errno==EISDIR);
     char buffer[4096];long bytes=syscall(SYS_getdents64,a->fd,buffer,sizeof(buffer));EXPECT(bytes>0&&listing(buffer,bytes)==1023);EXPECT(syscall(SYS_getdents64,a->fd,buffer,sizeof(buffer))==0);EXPECT(seek(v,a->fd,0,SEEK_CUR)>0);
     EXPECT(seek(v,a->fd,0,SEEK_SET)==0);bytes=syscall(SYS_getdents64,a->fd,buffer,32);EXPECT(bytes>0&&listing(buffer,bytes)==1);int64_t cookie=((struct dirent64*)(void*)buffer)->offset;
     bytes=syscall(SYS_getdents64,a->fd,buffer,sizeof(buffer));EXPECT(bytes>0&&listing(buffer,bytes)==1022);EXPECT(seek(v,a->fd,cookie,SEEK_SET)==cookie);bytes=syscall(SYS_getdents64,a->fd,buffer,sizeof(buffer));EXPECT(bytes>0&&listing(buffer,bytes)==1022);
     EXPECT(seek(v,a->fd,LLONG_MAX,SEEK_SET)==LLONG_MAX);errno=0;EXPECT(seek(v,a->fd,1,SEEK_CUR)==-1&&errno==EINVAL);EXPECT(seek(v,a->fd,0,SEEK_CUR)==LLONG_MAX);
    }
    meet(s);EXPECT(seek(v,a->fd,0,SEEK_CUR)==LLONG_MAX);meet(s);
   }
   EXPECT(sched_getcpu()==(int)g);
  }
  v->end=now();v->checks=checks;v->idle_queries=w->idle_queries;
  char path[120];snprintf(path,sizeof(path),"/output/fs-%u-%u.csv",stage,g);FILE *record=fopen(path,"w");REQUIRE(record);fprintf(record,"group,stage,link_reads,syncs,stats,link_checks,errors\n%u,%u,%u,%u,%u,%u,0\n",g,stage,v->link_reads,v->syncs,v->stats,v->link_checks);REQUIRE(fclose(record)==0);meet(s);atomic_store_explicit(&w->done,stage,memory_order_release);
 }
 while(!atomic_load_explicit(&s->stop,memory_order_acquire))usleep(100);
 REQUIRE(munmap(protected,page)==0);if(a->compiled)REQUIRE(rt_cooperative_close(&views)==0);_exit(0);
}
static struct shared *control(int create) { int fd=open("/output/directory-control",O_RDWR|O_CLOEXEC|(create?O_CREAT|O_EXCL:0),0600);REQUIRE(fd>=0);if(create)REQUIRE(ftruncate(fd,sizeof(struct shared))==0);struct shared *s=mmap(NULL,sizeof(*s),PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);REQUIRE(s!=MAP_FAILED&&close(fd)==0);return s; }
struct survivor_control { atomic_uint stop,done,fork_request,fork_done,hold_request,hold_blocked,hold_done; atomic_uint_fast64_t rounds,held_rounds; pid_t pid,child,thread; int child_status; };
static struct survivor_control *survivor_control(int create) {
 int fd=open("/output/survivor-control",O_RDWR|O_CLOEXEC|(create?O_CREAT|O_EXCL:0),0600);REQUIRE(fd>=0);if(create)REQUIRE(ftruncate(fd,sizeof(struct survivor_control))==0);struct survivor_control *c=mmap(NULL,sizeof(*c),PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);REQUIRE(c!=MAP_FAILED&&close(fd)==0);return c;
}
static char process_state(pid_t pid) {
 char path[80],buffer[4096];snprintf(path,sizeof(path),"/proc/%d/stat",pid);int fd=open(path,O_RDONLY|O_CLOEXEC);REQUIRE(fd>=0);ssize_t bytes=read(fd,buffer,sizeof(buffer)-1);REQUIRE(bytes>0&&close(fd)==0);buffer[bytes]=0;char *end=strrchr(buffer,')');REQUIRE(end&&end[1]==' '&&end[2]&&end[3]==' ');return end[2];
}
static char worker_state(pid_t pid,pid_t tid) {
 char path[96],buffer[4096];snprintf(path,sizeof(path),"/proc/%d/task/%d/stat",pid,tid);int fd=open(path,O_RDONLY|O_CLOEXEC);REQUIRE(fd>=0);ssize_t bytes=read(fd,buffer,sizeof(buffer)-1);REQUIRE(bytes>0&&close(fd)==0);buffer[bytes]=0;char *end=strrchr(buffer,')');REQUIRE(end&&end[1]==' '&&end[2]&&end[3]==' ');return end[2];
}
static long worker_syscall(pid_t pid,pid_t tid) {
 char path[96];snprintf(path,sizeof(path),"/proc/%d/task/%d/syscall",pid,tid);FILE *f=fopen(path,"r");REQUIRE(f);long number=-1;REQUIRE(fscanf(f,"%ld",&number)==1&&fclose(f)==0);return number;
}
static const char failure_effect[]="caller file effect survives view rollback\n";
static void survivor_snapshot(struct survivor_control *c,const struct sample *record,uint64_t rounds,uint64_t checks,int fd) {
  uid_t uid_state[3];gid_t gid_state[3];REQUIRE(syscall(SYS_getresuid,&uid_state[0],&uid_state[1],&uid_state[2])==0&&syscall(SYS_getresgid,&gid_state[0],&gid_state[1],&gid_state[2])==0);REQUIRE(uid_state[0]==2102&&uid_state[1]==3102&&uid_state[2]==0&&gid_state[0]==2202&&gid_state[1]==4102&&gid_state[2]==0);
  FILE *f=fdopen(fd,"w");REQUIRE(f);fprintf(f,"pid,pgrp,worker_tid,leader_state,real_uid,effective_uid,saved_uid,real_gid,effective_gid,saved_gid,cpu0_rounds,cpu1_rounds,cpu_moves,rounds,checks,output_calls,fault_calls,filesystem_id_queries,errors\n%d,%d,%d,%c,%u,%u,%u,%u,%u,%u,%u,%u,%u,%llu,%llu,%u,%u,%u,0\n",getpid(),getpgrp(),c->thread,process_state(c->pid),uid_state[0],uid_state[1],uid_state[2],gid_state[0],gid_state[1],gid_state[2],record->cpu_rounds[0],record->cpu_rounds[1],record->cpu_moves,(unsigned long long)rounds,(unsigned long long)checks,record->credential_outputs,record->credential_faults,record->filesystem_id_queries);REQUIRE(fclose(f)==0);puts("survivor,snapshot,errors\n1,1,0");REQUIRE(fflush(stdout)==0);
}
static void *survivor_thread(void *unused) {
 (void)unused;while(process_state(getpid())!='Z')usleep(50);
  struct survivor_control *c=survivor_control(1);atomic_init(&c->stop,0);atomic_init(&c->done,0);atomic_init(&c->fork_request,0);atomic_init(&c->fork_done,0);atomic_init(&c->rounds,0);atomic_init(&c->held_rounds,0);atomic_init(&c->hold_request,0);atomic_init(&c->hold_blocked,0);atomic_init(&c->hold_done,0);REQUIRE(mkfifo("/output/survivor-gate",0600)==0);int gate=open("/output/survivor-gate",O_RDWR|O_CLOEXEC),snapshot_fd=open("/output/survivor-before-kill.csv",O_CREAT|O_EXCL|O_WRONLY|O_CLOEXEC,0600);REQUIRE(gate>=0&&snapshot_fd>=0);c->pid=getpid();c->thread=syscall(SYS_gettid);REQUIRE(c->thread!=c->pid);open_filesystem_trace("survivor",1);int marker=open("/output/survivor-ready",O_CREAT|O_EXCL|O_WRONLY|O_CLOEXEC,0600);REQUIRE(marker>=0);cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(1,&cpus);REQUIRE(sched_setaffinity(0,sizeof(cpus),&cpus)==0);gid_t ids[]={5100,5100,5101,5101};REQUIRE(setgroups(4,ids)==0);long page=sysconf(_SC_PAGESIZE);void *area=mmap(NULL,2*page,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);REQUIRE(area!=MAP_FAILED);void *bad=(char*)area+page;REQUIRE(mprotect(bad,page,PROT_NONE)==0);
  REQUIRE(syscall(SYS_setresgid,(gid_t)2202,(gid_t)4102,(gid_t)0)==0&&syscall(SYS_setresuid,(uid_t)2102,(uid_t)3102,(uid_t)0)==0);struct sample record={0};select_filesystem_ids(&record,2102,2202,3102,4102);uint64_t checks=0,rounds=0;
  do { unsigned cpu=rounds&1;move_cpu(&record,cpu);checks+=group_cpu_outputs(&record,bad,1,0,cpu);atomic_store_explicit(&c->rounds,++rounds,memory_order_release);
   if(rounds==1){REQUIRE(write(marker,"1",1)==1&&close(marker)==0);const char *text=getenv("RT_WORKLOAD_READY_FD");if(text){char *end;long descriptor=strtol(text,&end,10);int64_t pid=getpid();REQUIRE(!*end&&descriptor>=0&&descriptor<=INT_MAX&&write(descriptor,&pid,sizeof(pid))==sizeof(pid)&&close(descriptor)==0);}}
   unsigned request=atomic_load_explicit(&c->fork_request,memory_order_acquire);
   if(request>atomic_load_explicit(&c->fork_done,memory_order_acquire)) {
    REQUIRE(request<=2&&syscall(SYS_setresuid,(uid_t)-1,(uid_t)0,(uid_t)-1)==0&&syscall(SYS_setresgid,(gid_t)-1,(gid_t)0,(gid_t)-1)==0);
    const char *label=request==1?"inherited-before-detach":"inherited-after-detach";pid_t child=fork();REQUIRE(child>=0);
    if(!child) { char path[160];snprintf(path,sizeof(path),"/output/probe-%s-1.csv",label);int fd=open(path,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);REQUIRE(fd>=0&&dup2(fd,STDOUT_FILENO)==STDOUT_FILENO&&close(fd)==0);execl("/directory","/directory","--thread-exec","1",label,(char*)NULL);_exit(127); }
    int status;REQUIRE(waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0);c->child=child;c->child_status=status;
    REQUIRE(syscall(SYS_setresgid,(gid_t)2202,(gid_t)4102,(gid_t)0)==0&&syscall(SYS_setresuid,(uid_t)2102,(uid_t)3102,(uid_t)0)==0);select_filesystem_ids(&record,2102,2202,3102,4102);atomic_store_explicit(&c->fork_done,request,memory_order_release);
   }
   unsigned hold=atomic_load_explicit(&c->hold_request,memory_order_acquire);
   if(hold>atomic_load_explicit(&c->hold_done,memory_order_acquire)) {
    REQUIRE(hold==atomic_load_explicit(&c->hold_done,memory_order_acquire)+1);atomic_store_explicit(&c->held_rounds,rounds,memory_order_release);if(hold==4)survivor_snapshot(c,&record,rounds,checks,snapshot_fd);atomic_store_explicit(&c->hold_blocked,hold,memory_order_release);char token=0;REQUIRE(read(gate,&token,1)==1&&token=='R');atomic_store_explicit(&c->hold_done,hold,memory_order_release);
   }
   usleep(50);
  }while(!atomic_load_explicit(&c->stop,memory_order_acquire));
  survivor_snapshot(c,&record,rounds,checks,snapshot_fd);REQUIRE(syscall(SYS_setresuid,(uid_t)-1,(uid_t)0,(uid_t)-1)==0&&syscall(SYS_setresgid,(gid_t)-1,(gid_t)0,(gid_t)-1)==0&&close(gate)==0&&munmap(area,2*page)==0);atomic_store_explicit(&c->done,1,memory_order_release);REQUIRE(munmap(c,sizeof(*c))==0);puts("survivor,errors\n1,0");REQUIRE(fflush(stdout)==0);return NULL;
}
static unsigned process_threads(pid_t only_tid) {
 int fd=open("/proc/self/task",O_RDONLY|O_DIRECTORY|O_CLOEXEC);REQUIRE(fd>=0);char buffer[4096];unsigned count=0;long bytes;
 while((bytes=syscall(SYS_getdents64,fd,buffer,sizeof(buffer)))>0)for(long at=0;at<bytes;){struct dirent64 *entry=(void*)(buffer+at);size_t head=offsetof(struct dirent64,name);REQUIRE(bytes-at>=(long)head&&entry->reclen>head&&at+entry->reclen<=bytes&&memchr(entry->name,0,entry->reclen-head));if(strcmp(entry->name,".")&&strcmp(entry->name,"..")){char *end;long tid=strtol(entry->name,&end,10);REQUIRE(!*end&&tid>0&&(!only_tid||tid==only_tid));++count;}at+=entry->reclen;}
 REQUIRE(bytes==0&&close(fd)==0);return count;
}
struct thread_exec_request { unsigned group; int failed; char label[128]; atomic_uint peer_ready; pid_t peer_tid; };
static void *exec_sibling(void *opaque) {
 struct thread_exec_request *request=opaque;request->peer_tid=syscall(SYS_gettid);REQUIRE(request->peer_tid>0&&request->peer_tid!=getpid());atomic_store_explicit(&request->peer_ready,1,memory_order_release);for(;;)pause();
}
static void refused_execs(struct thread_exec_request *request,pid_t tid) {
 char path[192];snprintf(path,sizeof(path),"/output/exec-refusal-%s-%u.csv",request->label,request->group);FILE *record=fopen(path,"w");REQUIRE(record);fputs("case,rc,errno,pid,tid,threads,leader_state,limit_before,limit_after,errors\n",record);const char *names[]={"missing","format","permission"};int expected[]={ENOENT,ENOEXEC,EACCES};pid_t pid=getpid();
 for(unsigned i=0;i<3;++i){snprintf(path,sizeof(path),"/output/exec-%s-%s-%u",names[i],request->label,request->group);if(i){mode_t mode=i==1?0700:0600;int fd=open(path,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,mode);const char payload[]="invalid executable\n";REQUIRE(fd>=0&&write(fd,payload,sizeof(payload)-1)==sizeof(payload)-1&&fchmod(fd,mode)==0&&close(fd)==0);}char *arguments[]={path,NULL};char *environment[]={NULL};long before=syscall(SYS_sched_get_priority_max,SCHED_FIFO);errno=0;long rc=syscall(SYS_execve,path,arguments,environment);int failure=errno;long after=syscall(SYS_sched_get_priority_max,SCHED_FIFO);unsigned threads=process_threads(0);pid_t current_pid=getpid(),current_tid=syscall(SYS_gettid);char leader=process_state(current_pid);int errors=rc!=-1||failure!=expected[i]||before!=99||after!=99||threads!=3||current_pid!=pid||current_tid!=tid||leader!='S';fprintf(record,"%s,%ld,%d,%d,%d,%u,%c,%ld,%ld,%d\n",names[i],rc,failure,current_pid,current_tid,threads,leader,before,after,errors);REQUIRE(fflush(record)==0&&!errors);}
 REQUIRE(fclose(record)==0);
}
static void *exec_from_thread(void *opaque) {
 struct thread_exec_request *request=opaque;while(!atomic_load_explicit(&request->peer_ready,memory_order_acquire)||process_state(getpid())!='S')usleep(50);unsigned before_threads=process_threads(0);REQUIRE(before_threads==3);pid_t tid=syscall(SYS_gettid);REQUIRE(tid>0&&tid!=getpid()&&getpgrp()==getpid());refused_execs(request,tid);int opened=open("/directory",O_PATH|O_CLOEXEC);REQUIRE(opened>=0);int exec_fd=fcntl(opened,F_DUPFD_CLOEXEC,200),descriptor_flags=request->group?0:FD_CLOEXEC;REQUIRE(exec_fd>=200&&close(opened)==0&&fcntl(exec_fd,F_SETFD,descriptor_flags)==0&&fcntl(exec_fd,F_GETFD)==descriptor_flags);struct stat executable;REQUIRE(fstat(exec_fd,&executable)==0);char path[192],group[16],descriptor[16];snprintf(path,sizeof(path),"/output/thread-exec-%s-%u.csv",request->label,request->group);FILE *f=fopen(path,"w");REQUIRE(f);fprintf(f,"pid,pgrp,exec_tid,peer_tid,before_threads,leader_state,mode,method,exec_fd,descriptor_flags,exec_device,exec_inode,errors\n%d,%d,%d,%d,%u,%c,%s,execveat,%d,%d,%llu,%llu,0\n",getpid(),getpgrp(),tid,request->peer_tid,before_threads,process_state(getpid()),request->failed?"fail":"normal",exec_fd,descriptor_flags,(unsigned long long)executable.st_dev,(unsigned long long)executable.st_ino);REQUIRE(fclose(f)==0);snprintf(group,sizeof(group),"%u",request->group);snprintf(descriptor,sizeof(descriptor),"%d",exec_fd);char *arguments[]={"/directory",request->failed?"--outputs-fail":"--outputs",group,request->label,descriptor,NULL};syscall(SYS_execveat,exec_fd,"",arguments,environ,AT_EMPTY_PATH);_exit(127);
}
int main(int argc,char **argv) {
 alarm(190);
 if(argc==2&&!strcmp(argv[1],"--survivor-kill")) {
  struct survivor_control *c=survivor_control(0);REQUIRE(c->pid>0&&c->thread>0&&c->pid!=c->thread&&atomic_load_explicit(&c->hold_request,memory_order_acquire)==4&&atomic_load_explicit(&c->hold_blocked,memory_order_acquire)==4&&atomic_load_explicit(&c->hold_done,memory_order_acquire)==3);char state=worker_state(c->pid,c->thread),leader=process_state(c->pid);long blocked_call=worker_syscall(c->pid,c->thread);uint64_t rounds=atomic_load_explicit(&c->rounds,memory_order_acquire);REQUIRE(state=='S'&&leader=='Z'&&blocked_call==SYS_read&&rounds==atomic_load_explicit(&c->held_rounds,memory_order_acquire));errno=0;long result=syscall(SYS_tgkill,c->pid,c->thread,SIGKILL);int failure=errno;REQUIRE(result==0&&failure==0);FILE *f=fopen("/output/survivor-kill-receipt.csv","w");REQUIRE(f);fprintf(f,"pid,worker_tid,leader_state,worker_state,blocked_syscall,rounds,signal,result,errno,errors\n%d,%d,%c,%c,%ld,%llu,%d,%ld,%d,0\n",c->pid,c->thread,leader,state,blocked_call,(unsigned long long)rounds,SIGKILL,result,failure);REQUIRE(fclose(f)==0&&munmap(c,sizeof(*c))==0);puts("survivor,killed,errors\n1,1,0");return 0;
 }
 if(argc==4&&!strcmp(argv[1],"--survivor-hold")) {
  struct survivor_control *c=survivor_control(0);REQUIRE(c->pid>0&&c->thread>0&&c->pid!=c->thread);uint64_t rounds=0;char state=0;long blocked_call=-1;const char *result=NULL;
  if(!strcmp(argv[2],"pause")){unsigned request=atomic_fetch_add_explicit(&c->hold_request,1,memory_order_acq_rel)+1;while(atomic_load_explicit(&c->hold_blocked,memory_order_acquire)!=request||(state=worker_state(c->pid,c->thread))!='S')usleep(50);blocked_call=worker_syscall(c->pid,c->thread);REQUIRE(blocked_call==SYS_read);rounds=atomic_load_explicit(&c->rounds,memory_order_acquire);REQUIRE(rounds==atomic_load_explicit(&c->held_rounds,memory_order_acquire)&&atomic_load_explicit(&c->hold_done,memory_order_acquire)<request);result="paused";}
  else if(!strcmp(argv[2],"check")){state=worker_state(c->pid,c->thread);blocked_call=worker_syscall(c->pid,c->thread);rounds=atomic_load_explicit(&c->rounds,memory_order_acquire);unsigned request=atomic_load_explicit(&c->hold_request,memory_order_acquire);REQUIRE(state=='S'&&blocked_call==SYS_read&&rounds==atomic_load_explicit(&c->held_rounds,memory_order_acquire)&&atomic_load_explicit(&c->hold_blocked,memory_order_acquire)==request&&atomic_load_explicit(&c->hold_done,memory_order_acquire)<request);result="held";}
  else{REQUIRE(!strcmp(argv[2],"resume"));uint64_t held=atomic_load_explicit(&c->held_rounds,memory_order_acquire);unsigned request=atomic_load_explicit(&c->hold_request,memory_order_acquire);int fd=open("/output/survivor-gate",O_WRONLY|O_NONBLOCK|O_CLOEXEC);REQUIRE(fd>=0&&write(fd,"R",1)==1&&close(fd)==0);do{rounds=atomic_load_explicit(&c->rounds,memory_order_acquire);if(rounds<held+2)usleep(50);}while(rounds<held+2);state=worker_state(c->pid,c->thread);REQUIRE(state!='T'&&state!='Z'&&atomic_load_explicit(&c->hold_done,memory_order_acquire)==request);result="resumed";}
  char path[192];snprintf(path,sizeof(path),"/output/owner-state-%s-%s.csv",argv[3],argv[2]);FILE *f=fopen(path,"w");REQUIRE(f);fprintf(f,"pid,worker_tid,leader_state,worker_state,blocked_syscall,rounds,at_ns,errors\n%d,%d,%c,%c,%ld,%llu,%llu,0\n",c->pid,c->thread,process_state(c->pid),state,blocked_call,(unsigned long long)rounds,(unsigned long long)now());REQUIRE(fclose(f)==0&&munmap(c,sizeof(*c))==0);printf("survivor,%s,errors\n1,1,0\n",result);return 0;
 }

 if(argc==4&&(!strcmp(argv[1],"--thread-exec")||!strcmp(argv[1],"--thread-exec-fail"))) {
  struct thread_exec_request *request=calloc(1,sizeof(*request));REQUIRE(request);request->group=strtoul(argv[2],NULL,10);request->failed=!strcmp(argv[1],"--thread-exec-fail");REQUIRE(request->group<2&&strlen(argv[3])<sizeof(request->label)&&setpgid(0,0)==0);strcpy(request->label,argv[3]);atomic_init(&request->peer_ready,0);pthread_t peer,worker;REQUIRE(pthread_create(&peer,NULL,exec_sibling,request)==0&&pthread_create(&worker,NULL,exec_from_thread,request)==0);REQUIRE(pthread_join(worker,NULL)==0);REQUIRE(0);
 }

 if(argc==2&&!strcmp(argv[1],"--survivor")) {
  REQUIRE(setpgid(0,0)==0);pthread_t worker;REQUIRE(pthread_create(&worker,NULL,survivor_thread,NULL)==0);pthread_exit(NULL);
 }
 if(argc==3&&!strcmp(argv[1],"--survivor-fork")) {
  unsigned request=!strcmp(argv[2],"before-detach")?1:2;REQUIRE(request==1||!strcmp(argv[2],"after-detach"));struct survivor_control *c=survivor_control(0);REQUIRE(atomic_load_explicit(&c->fork_done,memory_order_acquire)==request-1);atomic_store_explicit(&c->fork_request,request,memory_order_release);while(atomic_load_explicit(&c->fork_done,memory_order_acquire)<request)usleep(50);
  char path[160];snprintf(path,sizeof(path),"/output/fork-%s.csv",argv[2]);FILE *f=fopen(path,"w");REQUIRE(f&&c->child>0&&c->child!=c->pid&&c->child_status==0);fprintf(f,"parent,child,wait_status,errors\n%d,%d,%d,0\n",c->pid,c->child,c->child_status);REQUIRE(fclose(f)==0&&munmap(c,sizeof(*c))==0);puts("fork,errors\n1,0");return 0;
 }
 if(argc==3&&!strcmp(argv[1],"--survivor-progress")) {
  struct survivor_control *c=survivor_control(0);uint64_t before=atomic_load_explicit(&c->rounds,memory_order_acquire),rounds;do{rounds=atomic_load_explicit(&c->rounds,memory_order_acquire);if(rounds<before+2)usleep(50);}while(rounds<before+2);char path[160];snprintf(path,sizeof(path),"/output/survivor-progress-%s.csv",argv[2]);FILE *f=fopen(path,"w");REQUIRE(f);fprintf(f,"pid,worker_tid,leader_state,rounds,checks,errors\n%d,%d,%c,%llu,%llu,0\n",c->pid,c->thread,process_state(c->pid),(unsigned long long)rounds,(unsigned long long)(rounds*256));REQUIRE(fclose(f)==0&&munmap(c,sizeof(*c))==0);puts("survivor,progress,errors\n1,1,0");return 0;
 }
 if(argc==2&&!strcmp(argv[1],"--survivor-stop")) {
  struct survivor_control *c=survivor_control(0);atomic_store_explicit(&c->stop,1,memory_order_release);while(!atomic_load_explicit(&c->done,memory_order_acquire))usleep(50);REQUIRE(munmap(c,sizeof(*c))==0);puts("survivor,stopped,errors\n1,1,0");return 0;
 }

 if(argc==5&&(!strcmp(argv[1],"--outputs")||!strcmp(argv[1],"--outputs-fail"))) {
  pid_t entry_tid=syscall(SYS_gettid);REQUIRE(entry_tid==getpid());unsigned entry_threads=process_threads(entry_tid);REQUIRE(entry_threads==1);unsigned group=strtoul(argv[2],NULL,10);REQUIRE(group<2&&setpgid(0,0)==0);int exec_fd=strtol(argv[4],NULL,10);REQUIRE(exec_fd>=200);errno=0;int exec_fd_flags=fcntl(exec_fd,F_GETFD),exec_close_errno=errno;struct stat executed_file;REQUIRE(stat("/proc/self/exe",&executed_file)==0);if(!group){REQUIRE(exec_fd_flags==-1&&exec_close_errno==EBADF);}else{struct stat retained_file;REQUIRE(exec_fd_flags==0&&exec_close_errno==0&&fstat(exec_fd,&retained_file)==0&&retained_file.st_dev==executed_file.st_dev&&retained_file.st_ino==executed_file.st_ino&&close(exec_fd)==0);}struct shared *original=control(0);pid_t joined_pgrp=original->worker[1-group].pgrp,session=getsid(0),target_session=getsid(joined_pgrp);
  char entry_path[192];snprintf(entry_path,sizeof(entry_path),"/output/group-entry-%s-%u.csv",argv[3],group);FILE *entry=fopen(entry_path,"w");REQUIRE(entry);fprintf(entry,"pid,pgrp,target_pgrp,session,target_session,errors\n%d,%d,%d,%d,%d,0\n",getpid(),getpgrp(),joined_pgrp,session,target_session);REQUIRE(fclose(entry)==0);
  REQUIRE(joined_pgrp>0&&joined_pgrp!=getpid()&&joined_pgrp==original->worker[1-group].pid&&session>=0&&target_session==session);REQUIRE(munmap(original,sizeof(*original))==0);REQUIRE(setpgid(0,joined_pgrp)==0);REQUIRE(getpgrp()==joined_pgrp);struct sample record={.expected_pgrp=joined_pgrp,.expected_session=session};cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(group,&cpus);REQUIRE(sched_setaffinity(0,sizeof(cpus),&cpus)==0);gid_t ids[4];for(unsigned i=0;i<3+group;++i)ids[i]=5000+100*group+i/2;REQUIRE(setgroups(3+group,ids)==0);long page=sysconf(_SC_PAGESIZE);void *area=mmap(NULL,2*page,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);REQUIRE(area!=MAP_FAILED);void *bad=(char*)area+page;REQUIRE(mprotect(bad,page,PROT_NONE)==0);
  char path[160];snprintf(path,sizeof(path),"/output/identity-%s-%u.csv",argv[3],group);int identity_fd=open(path,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);REQUIRE(identity_fd>=0);snprintf(path,sizeof(path),"/output/session-transition-%s-%u.csv",argv[3],group);int transition_fd=open(path,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);REQUIRE(transition_fd>=0);int effect_fd=-1;if(!strcmp(argv[1],"--outputs-fail")){effect_fd=open("/output/failed-caller-effect",O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);REQUIRE(effect_fd>=0);}
  open_filesystem_trace(argv[3],group);open_peer_clone_trace(argv[3],group);
  REQUIRE(syscall(SYS_setresgid,(gid_t)(122001+group),(gid_t)(141001+group),(gid_t)(152001+group))==0&&syscall(SYS_setresuid,(uid_t)(121001+group),(uid_t)(131001+group),(uid_t)(151001+group))==0);
  uid_t effective_uid=syscall(SYS_geteuid);gid_t effective_gid=syscall(SYS_getegid);REQUIRE(effective_uid==131001+group&&effective_gid==141001+group);
  uid_t uid_state[3];gid_t gid_state[3];REQUIRE(syscall(SYS_getresuid,&uid_state[0],&uid_state[1],&uid_state[2])==0&&syscall(SYS_getresgid,&gid_state[0],&gid_state[1],&gid_state[2])==0);REQUIRE(uid_state[0]==121001+group&&uid_state[1]==effective_uid&&uid_state[2]==151001+group&&gid_state[0]==122001+group&&gid_state[1]==effective_gid&&gid_state[2]==152001+group);
  select_filesystem_ids(&record,121001+group,122001+group,131001+group,141001+group);
  struct threaded_probe threads={.group=group};atomic_init(&threads.pgrp,joined_pgrp);atomic_init(&threads.session,session);pid_t new_session=-1;unsigned transition_threads=0;REQUIRE(pthread_barrier_init(&threads.barrier,NULL,2)==0);pthread_t peer;REQUIRE(pthread_create(&peer,NULL,probe_peer,&threads)==0);uint64_t begin[ROUNDS],end[ROUNDS];unsigned checks=0;
  for(unsigned round=0;round<ROUNDS;++round){
   if(round==ROUNDS/2){select_filesystem_ids(&record,151001+group,152001+group,121001+group,122001+group);pid_t old_pgrp=getpgrp(),old_session=getsid(0);errno=0;pid_t result=setsid();int failure=errno;new_session=getsid(0);pid_t new_pgrp=getpgrp();transition_threads=process_threads(0);int errors=old_pgrp!=joined_pgrp||old_session!=session||result!=getpid()||failure||new_pgrp!=getpid()||new_session!=getpid()||transition_threads!=2;FILE *transition=fdopen(transition_fd,"w");REQUIRE(transition);fprintf(transition,"pid,tid,old_pgrp,old_session,result,errno,new_pgrp,new_session,threads,errors\n%d,%d,%d,%d,%d,%d,%d,%d,%u,%d\n",getpid(),(pid_t)syscall(SYS_gettid),old_pgrp,old_session,result,failure,new_pgrp,new_session,transition_threads,errors);REQUIRE(fclose(transition)==0&&!errors);atomic_store_explicit(&threads.pgrp,new_pgrp,memory_order_release);atomic_store_explicit(&threads.session,new_session,memory_order_release);}
   unsigned cpu=group^((round+1)&1);move_cpu(&record,cpu);thread_meet(&threads);record.expected_pgrp=atomic_load_explicit(&threads.pgrp,memory_order_acquire);record.expected_session=atomic_load_explicit(&threads.session,memory_order_acquire);begin[round]=now();checks+=group_cpu_outputs(&record,bad,group,1,cpu);end[round]=now();thread_meet(&threads);}
  void *returned;REQUIRE(pthread_join(peer,&returned)==0&&!returned&&pthread_barrier_destroy(&threads.barrier)==0&&threads.tgid==getpid()&&threads.tid>0&&threads.tid!=getpid());REQUIRE(threads.child_clones==1&&threads.child_checks==268);REQUIRE(record.filesystem_transitions==2&&threads.peer.filesystem_transitions==2&&record.filesystem_uid==151001+group&&record.filesystem_gid==152001+group&&threads.peer.filesystem_uid==121001+group&&threads.peer.filesystem_gid==122001+group);unsigned overlapped=0;
  for(unsigned round=0;round<ROUNDS;++round){REQUIRE(begin[round]<end[round]&&threads.begin[round]<threads.end[round]);overlapped+=begin[round]<threads.end[round]&&threads.begin[round]<end[round];}
  checks+=threads.peer.checks;record.session_rounds_before+=threads.peer.session_rounds_before;record.session_rounds_after+=threads.peer.session_rounds_after;record.credential_outputs+=threads.peer.credential_outputs;record.credential_faults+=threads.peer.credential_faults;record.filesystem_id_queries+=threads.peer.filesystem_id_queries;record.cpu_moves+=threads.peer.cpu_moves;for(unsigned cpu=0;cpu<2;++cpu)record.cpu_rounds[cpu]+=threads.peer.cpu_rounds[cpu];
  checks+=group_cpu_outputs(&record,bad,group,1,group);
  pid_t queries_pgrp=getpgrp();REQUIRE(queries_pgrp==getpid()&&getsid(0)==new_session&&new_session==getpid()&&record.session_rounds_before==32&&record.session_rounds_after==33);

  errno=0;REQUIRE(syscall(SYS_setresuid,(uid_t)-1,(uid_t)0,(uid_t)-1)==-1&&errno==EPERM);int uid_restore_errno=errno;errno=0;REQUIRE(syscall(SYS_setresgid,(gid_t)-1,(gid_t)0,(gid_t)-1)==-1&&errno==EPERM);int gid_restore_errno=errno;REQUIRE(munmap(area,2*page)==0);
  FILE *f=fdopen(identity_fd,"w");REQUIRE(f);fprintf(f,"group,pid,pgrp,joined_pgrp,queries_pgrp,session,new_session,transition_threads,session_rounds_before,session_rounds_after,entry_tid,entry_threads,exec_fd,exec_fd_flags,exec_close_errno,exec_device,exec_inode,real_uid,effective_uid,saved_uid,real_gid,effective_gid,saved_gid,uid_restore_errno,gid_restore_errno,worker_tid,overlapped_rounds,cpu0_rounds,cpu1_rounds,cpu_moves,checks,output_calls,fault_calls,filesystem_id_queries,errors\n%u,%d,%d,%d,%d,%d,%d,%u,%u,%u,%d,%u,%d,%d,%d,%llu,%llu,%u,%u,%u,%u,%u,%u,%d,%d,%d,%u,%u,%u,%u,%u,%u,%u,%u,0\n",group,getpid(),getpgrp(),joined_pgrp,queries_pgrp,session,new_session,transition_threads,record.session_rounds_before,record.session_rounds_after,entry_tid,entry_threads,exec_fd,exec_fd_flags,exec_close_errno,(unsigned long long)executed_file.st_dev,(unsigned long long)executed_file.st_ino,uid_state[0],effective_uid,uid_state[2],gid_state[0],effective_gid,gid_state[2],uid_restore_errno,gid_restore_errno,threads.tid,overlapped,record.cpu_rounds[0],record.cpu_rounds[1],record.cpu_moves,checks,record.credential_outputs,record.credential_faults,record.filesystem_id_queries);REQUIRE(fclose(f)==0);
  printf("group,rounds,cpu0_rounds,cpu1_rounds,cpu_moves,checks,output_calls,fault_calls,filesystem_id_queries,peer_clones,peer_clone_checks,errors\n%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,0\n",group,2*ROUNDS+1,record.cpu_rounds[0],record.cpu_rounds[1],record.cpu_moves,checks,record.credential_outputs,record.credential_faults,record.filesystem_id_queries,threads.child_clones,threads.child_checks);if(!strcmp(argv[1],"--outputs-fail")){REQUIRE(effect_fd>=0&&write(effect_fd,failure_effect,sizeof(failure_effect)-1)==sizeof(failure_effect)-1&&fsync(effect_fd)==0&&close(effect_fd)==0);return 7;}return 0;
 }

 if(argc==2&&!strcmp(argv[1],"--check-failure-effect")) {
  char bytes[sizeof(failure_effect)];int fd=open("/output/failed-caller-effect",O_RDONLY|O_CLOEXEC);REQUIRE(fd>=0&&read(fd,bytes,sizeof(bytes))==sizeof(failure_effect)-1&&!memcmp(bytes,failure_effect,sizeof(failure_effect)-1)&&read(fd,bytes,1)==0&&close(fd)==0);printf("caller_effect,bytes,errors\n1,%zu,0\n",sizeof(failure_effect)-1);return 0;
 }
 if(argc==4&&!strcmp(argv[1],"--stage")) {
  unsigned stage=strtoul(argv[2],NULL,10);REQUIRE(stage>0&&stage<=STAGES);struct shared *s=control(0);REQUIRE(atomic_load_explicit(&s->request,memory_order_acquire)==stage-1);atomic_store_explicit(&s->request,stage,memory_order_release);for(unsigned g=0;g<2;++g)while(atomic_load_explicit(&s->worker[g].done,memory_order_acquire)<stage)usleep(100);
  char path[120];snprintf(path,sizeof(path),"/output/directory-%u.csv",stage);FILE *f=fopen(path,"w");REQUIRE(f);fputs("group,pid,pgrp,version,checks,seeks,reads,queries,begin_ns,end_ns,inode,idle_queries,credential_checks,credential_sets,credential_reads,credential_outputs,credential_faults,errors\n",f);
  for(unsigned g=0;g<2;++g) { struct worker *w=&s->worker[g];struct sample *v=&w->stage[stage-1];fprintf(f,"%u,%d,%d,%u,%u,%u,%u,%u,%llu,%llu,%llu,%u,%u,%u,%u,%u,%u,0\n",g,w->pid,w->pgrp,g+1,v->checks,v->seeks,v->reads,v->queries,(unsigned long long)v->begin,(unsigned long long)v->end,(unsigned long long)v->inode,v->idle_queries,v->credential_checks,v->credential_sets,v->credential_reads,v->credential_outputs,v->credential_faults); }REQUIRE(fclose(f)==0);printf("stage,groups,rounds,shared_directory,shared_fs,private_groups,errors\n%s,2,%u,1,1,1,0\n",argv[3],ROUNDS);REQUIRE(munmap(s,sizeof(*s))==0);return 0;
 }
 if(argc==2&&!strcmp(argv[1],"--stop")) {struct shared *s=control(0);REQUIRE(atomic_load_explicit(&s->worker[0].done,memory_order_acquire)==STAGES&&atomic_load_explicit(&s->worker[1].done,memory_order_acquire)==STAGES);atomic_store_explicit(&s->stop,1,memory_order_release);REQUIRE(munmap(s,sizeof(*s))==0);puts("stopped,errors\n1,0");return 0;}
 REQUIRE(argc==2&&!strcmp(argv[1],"--serve"));struct shared *s=control(1);memset(s,0,sizeof(*s));pthread_barrierattr_t attr;REQUIRE(pthread_barrierattr_init(&attr)==0&&pthread_barrierattr_setpshared(&attr,PTHREAD_PROCESS_SHARED)==0&&pthread_barrier_init(&s->barrier,&attr,2)==0&&pthread_barrierattr_destroy(&attr)==0);
 REQUIRE(mkdir("/output/linkfs",0700)==0&&mount("tmpfs","/output/linkfs","tmpfs",0,"mode=0700")==0);s->linkdir=open("/output/linkfs",O_RDONLY|O_DIRECTORY|O_CLOEXEC);REQUIRE(s->linkdir>=0);
 for(unsigned g=0;g<2;++g) {char name[32],target[32];snprintf(name,sizeof(name),"link-%u",g);snprintf(target,sizeof(target),"payload-%u",g);REQUIRE(symlinkat(target,s->linkdir,name)==0);s->held[g]=openat(s->linkdir,name,O_PATH|O_NOFOLLOW|O_CLOEXEC);REQUIRE(s->held[g]>=0);}
 REQUIRE(umount2("/output/linkfs",MNT_DETACH)==0);REQUIRE(mount("tmpfs","/output/linkfs","tmpfs",0,"mode=0700")==0);
 REQUIRE(mkdir("/output/ramfs",0700)==0&&mount("ramfs","/output/ramfs","ramfs",0,NULL)==0);s->ramdir=open("/output/ramfs",O_RDONLY|O_DIRECTORY|O_CLOEXEC);REQUIRE(s->ramdir>=0);s->ramfile=openat(s->ramdir,"data",O_CREAT|O_RDWR|O_CLOEXEC,0600);REQUIRE(s->ramfile>=0);
 REQUIRE(mkdir("/output/directory-data",0700)==0);for(unsigned i=0;i<8;++i) {char path[100];snprintf(path,sizeof(path),"/output/directory-data/a0%u",i);int f=open(path,O_CREAT|O_EXCL|O_WRONLY|O_CLOEXEC,0600);REQUIRE(f>=0&&close(f)==0);}
 int fd=open("/output/directory-data",O_RDONLY|O_DIRECTORY|O_CLOEXEC);REQUIRE(fd>=0);const gid_t original[]={7001,7001,7003,7004};REQUIRE(setgroups(4,original)==0);struct argument a[2];void *stack[2];pid_t child[2];int copies[2][2]={{-1,-1},{-1,-1}};const char *source=getenv("RT_WORKLOAD_VIEW_FDS");if(source) {char *end;long first=strtol(source,&end,10);REQUIRE(*end==','&&first>=0&&first<=INT_MAX);long second=strtol(end+1,&end,10);REQUIRE(!*end&&second>=0&&second<=INT_MAX);for(unsigned g=0;g<2;++g) {copies[g][0]=fcntl(first,F_DUPFD_CLOEXEC,3);copies[g][1]=fcntl(second,F_DUPFD_CLOEXEC,3);REQUIRE(copies[g][0]>=0&&copies[g][1]>=0);}}
 for(unsigned g=0;g<2;++g) {stack[g]=mmap(NULL,1<<20,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_STACK,-1,0);REQUIRE(stack[g]!=MAP_FAILED);a[g]=(struct argument){s,fd,getenv("RT_WORKLOAD_VIEW_FDS")!=NULL,copies[g][0],copies[g][1],g};child[g]=clone(caller,(char*)stack[g]+(1<<20),CLONE_FS|CLONE_FILES|SIGCHLD,&a[g]);REQUIRE(child[g]>0);}
 for(unsigned g=0;g<2;++g)while(!atomic_load_explicit(&s->worker[g].ready,memory_order_acquire))usleep(100);
 const char *offered=getenv("RT_WORKLOAD_VIEW_FDS");if(offered) {const char *v=offered;do {char *end;long number=strtol(v,&end,10);REQUIRE(number>=0&&number<=INT_MAX&&(*end==0||*end==',')&&close(number)==0);if(!*end)break;v=end+1;}while(1);}
 int marker=open("/output/directory-ready",O_CREAT|O_EXCL|O_WRONLY|O_CLOEXEC,0600);REQUIRE(marker>=0&&close(marker)==0);const char *text=getenv("RT_WORKLOAD_READY_FD");if(text) {char *end;long descriptor=strtol(text,&end,10);int64_t pid=getpid();REQUIRE(!*end&&descriptor>=0&&descriptor<=INT_MAX&&write(descriptor,&pid,sizeof(pid))==sizeof(pid)&&close(descriptor)==0);}
 for(unsigned g=0;g<2;++g) {int status;REQUIRE(waitpid(child[g],&status,0)==child[g]&&WIFEXITED(status)&&WEXITSTATUS(status)==0);REQUIRE(munmap(stack[g],1<<20)==0);}REQUIRE(close(fd)==0&&pthread_barrier_destroy(&s->barrier)==0&&munmap(s,sizeof(*s))==0);puts("groups,stages,errors\n2,7,0");return 0;
}
