// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <grp.h>
#include <limits.h>
#include <pthread.h>
#include <poll.h>
#include <sys/xattr.h>
#include <sys/mount.h>
#include <linux/close_range.h>
#include <sched.h>
#include <stdatomic.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/personality.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#include "../../../runtime/include/cooperative_views.h"
#define REQUIRE(x) do { if(!(x)) { fprintf(stderr,"directory line=%d errno=%d\n",__LINE__,errno); _exit(2); } } while(0)
#define EXPECT(x) do { ++checks; REQUIRE(x); } while(0)
#define STAGES 6
#define ROUNDS 32
struct sample { unsigned checks,seeks,reads,queries,empty_sets,empty_lists,empty_reads,empty_checks,covered_checks,covered_opens,table_checks,table_rebinds,table_reads,child_checks,child_execs; uint64_t begin,end,inode,empty_inode,covered_inode; };
struct worker { pid_t pid,pgrp; atomic_uint ready,done; struct sample stage[STAGES]; };
struct shared { int slot; pid_t server; pthread_barrier_t barrier; atomic_uint request,stop; struct worker worker[2]; unsigned previous[2],final; };
struct argument { struct shared *s; int fd,compiled,empty,view0,view1; unsigned group; };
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
static unsigned empty_directory(struct sample *v,int fd,void *protected,unsigned group) {
 unsigned checks=0;char held[64];snprintf(held,sizeof(held),"/proc/self/fd/%d",fd);struct stat before,after;EXPECT(fstat(fd,&before)==0&&S_ISDIR(before.st_mode)&&before.st_nlink==2&&(before.st_mode&07777)==0555&&before.st_uid==0&&before.st_gid==0);if(v->empty_inode)EXPECT(v->empty_inode==before.st_ino);else v->empty_inode=before.st_ino;
 ++v->empty_sets;errno=0;EXPECT(fchmod(fd,0700)==-1&&errno==EPERM);
 ++v->empty_sets;errno=0;EXPECT(fchown(fd,3001+group,4001+group)==-1&&errno==EPERM);
 struct timespec times[2]={{123,456},{789,123}};++v->empty_sets;errno=0;EXPECT(futimens(fd,times)==-1&&errno==EPERM);
 ++v->empty_sets;errno=0;EXPECT(chmod(held,0555)==-1&&errno==EPERM);
 EXPECT(fstat(fd,&after)==0&&after.st_ino==before.st_ino&&after.st_mode==before.st_mode&&after.st_uid==before.st_uid&&after.st_gid==before.st_gid&&after.st_nlink==before.st_nlink&&after.st_size==before.st_size&&after.st_atim.tv_sec==before.st_atim.tv_sec&&after.st_atim.tv_nsec==before.st_atim.tv_nsec&&after.st_mtim.tv_sec==before.st_mtim.tv_sec&&after.st_mtim.tv_nsec==before.st_mtim.tv_nsec&&after.st_ctim.tv_sec==before.st_ctim.tv_sec&&after.st_ctim.tv_nsec==before.st_ctim.tv_nsec);
 unsigned char guard[64];memset(guard,0xa5,sizeof(guard));++v->empty_lists;errno=0;EXPECT(flistxattr(fd,(char*)guard,sizeof(guard))==-1&&errno==EOPNOTSUPP);for(unsigned i=0;i<sizeof(guard);++i)EXPECT(guard[i]==0xa5);
 ++v->empty_lists;errno=0;EXPECT(flistxattr(fd,NULL,0)==-1&&errno==EOPNOTSUPP);
 ++v->empty_lists;errno=0;EXPECT(flistxattr(fd,protected,sizeof(guard))==-1&&errno==EOPNOTSUPP);
 ++v->empty_lists;errno=0;EXPECT(listxattr(held,(char*)guard,sizeof(guard))==-1&&errno==EOPNOTSUPP);
 errno=0;EXPECT(flistxattr(-1,(char*)guard,sizeof(guard))==-1&&errno==EBADF);errno=0;EXPECT(fchmod(-1,0700)==-1&&errno==EBADF);
 ++v->empty_reads;errno=0;EXPECT(read(fd,guard,sizeof(guard))==-1&&errno==EISDIR);++v->empty_reads;errno=0;EXPECT(read(fd,protected,sizeof(guard))==-1&&errno==EISDIR);for(unsigned i=0;i<sizeof(guard);++i)EXPECT(guard[i]==0xa5);
 EXPECT(lseek(fd,0,SEEK_SET)==0);char buffer[128];long bytes=syscall(SYS_getdents64,fd,buffer,sizeof(buffer));EXPECT(bytes>0&&listing(buffer,bytes)==3);EXPECT(syscall(SYS_getdents64,fd,buffer,sizeof(buffer))==0);EXPECT(lseek(fd,0,SEEK_CUR)==2);errno=0;EXPECT(lseek(fd,3,SEEK_SET)==-1&&errno==EINVAL);EXPECT(lseek(fd,0,SEEK_CUR)==2);
 int missing=openat(fd,"rt-missing",O_RDONLY|O_CLOEXEC);EXPECT(missing==-1&&errno==ENOENT);v->empty_checks+=checks;return checks;
}
static unsigned covered_directory(struct sample *v,int fd,int empty,unsigned group,unsigned stage,unsigned round) {
 unsigned checks=0;struct stat held,original,path;EXPECT(fstat(fd,&held)==0&&S_ISDIR(held.st_mode)&&(held.st_mode&07777)==0750);if(v->covered_inode)EXPECT(v->covered_inode==held.st_ino);else v->covered_inode=held.st_ino;
 EXPECT(fstat(empty,&original)==0&&original.st_ino!=held.st_ino&&original.st_dev!=held.st_dev);
 char name[40],renamed[40];snprintf(name,sizeof(name),"g%u-live",group);snprintf(renamed,sizeof(renamed),"g%u-renamed",group);unsigned char payload[19],out[19];memset(payload,0x41+group+stage+round,sizeof(payload));int file=openat(fd,name,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600);++v->covered_opens;EXPECT(file>=0);EXPECT(write(file,payload,sizeof(payload))==sizeof(payload));EXPECT(pread(file,out,sizeof(out),0)==sizeof(out)&&!memcmp(out,payload,sizeof(out)));EXPECT(renameat(fd,name,fd,renamed)==0);EXPECT(unlinkat(fd,renamed,0)==0);struct stat st;EXPECT(fstat(file,&st)==0&&st.st_nlink==0&&st.st_size==sizeof(payload));EXPECT(pread(file,out,sizeof(out),0)==sizeof(out)&&!memcmp(out,payload,sizeof(out)));EXPECT(close(file)==0);
 int current=open("/proc/fs/nfsd",O_RDONLY|O_DIRECTORY|O_CLOEXEC);EXPECT(current>=0&&fstat(current,&path)==0);
 if(stage==1||stage==3) {
  EXPECT((path.st_mode&07777)==0750&&path.st_dev!=original.st_dev);EXPECT(stage==1?(path.st_ino==held.st_ino&&path.st_dev==held.st_dev):(path.st_dev!=held.st_dev));
  int seed=openat(current,"seed",O_RDONLY|O_CLOEXEC);EXPECT(seed>=0);unsigned char byte=0;EXPECT(read(seed,&byte,1)==1&&byte==0x71&&close(seed)==0);
  EXPECT(fchmod(current,0750)==0);char attributes[32];EXPECT(flistxattr(current,attributes,sizeof(attributes))==0);
 }else {
  EXPECT(path.st_ino==original.st_ino&&path.st_dev==original.st_dev&&(path.st_mode&07777)==0555);++v->empty_sets;errno=0;EXPECT(fchmod(current,0700)==-1&&errno==EPERM);++v->empty_lists;errno=0;EXPECT(flistxattr(current,NULL,0)==-1&&errno==EOPNOTSUPP);
 }
 EXPECT(close(current)==0);v->covered_checks+=checks;return checks;
}
static unsigned shared_table(struct sample *v,struct shared *s,int empty,int covered,unsigned group,unsigned turn) {
 unsigned checks=0;struct stat original,held,current;EXPECT(fstat(empty,&original)==0&&fstat(covered,&held)==0&&original.st_dev!=held.st_dev);
 if(group==turn) {EXPECT(dup3(empty,s->slot,O_CLOEXEC)==s->slot);++v->table_rebinds;}meet(s);
 EXPECT(fstat(s->slot,&current)==0&&current.st_ino==original.st_ino&&current.st_dev==original.st_dev);EXPECT(fcntl(s->slot,F_GETFD)==FD_CLOEXEC);unsigned char guard=0xa5;++v->table_reads;errno=0;EXPECT(read(s->slot,&guard,1)==-1&&errno==EISDIR&&guard==0xa5);++v->empty_sets;errno=0;EXPECT(fchmod(s->slot,0700)==-1&&errno==EPERM);meet(s);
 if(group==turn) {EXPECT(dup3(covered,s->slot,O_CLOEXEC)==s->slot);++v->table_rebinds;}meet(s);
 EXPECT(fstat(s->slot,&current)==0&&current.st_ino==held.st_ino&&current.st_dev==held.st_dev);EXPECT(fchmod(s->slot,0750)==0);EXPECT(flistxattr(s->slot,NULL,0)==0);++v->table_reads;errno=0;EXPECT(read(s->slot,&guard,1)==-1&&errno==EISDIR&&guard==0xa5);meet(s);
 if(group==turn)EXPECT(close(s->slot)==0);meet(s);errno=0;EXPECT(fstat(s->slot,&current)==-1&&errno==EBADF);errno=0;EXPECT(fcntl(s->slot,F_GETFD)==-1&&errno==EBADF);meet(s);
 if(group==turn) {EXPECT(dup3(empty,s->slot,O_CLOEXEC)==s->slot);++v->table_rebinds;}meet(s);EXPECT(fstat(s->slot,&current)==0&&current.st_ino==original.st_ino&&current.st_dev==original.st_dev);meet(s);v->table_checks+=checks;return checks;
}
static unsigned child_credentials(unsigned group) {
 unsigned checks=0;gid_t ids[6],expected[4];for(unsigned i=0;i<3+group;++i)expected[i]=5000+100*group+i/2;memset(ids,0xa5,sizeof(ids));EXPECT(syscall(SYS_getgroups,6,ids)==3+group&&!memcmp(ids,expected,(3+group)*sizeof(*ids)));for(unsigned i=3+group;i<6;++i)EXPECT(ids[i]==(gid_t)0xa5a5a5a5);EXPECT(personality(0xffffffffUL)==(group?0:8));return checks;
}
static int executed_child(int argc,char **argv) {
 REQUIRE(argc==8);long values[6];for(unsigned i=0;i<6;++i) {char *end;errno=0;values[i]=strtol(argv[i+2],&end,10);REQUIRE(!errno&&!*end);}unsigned group=values[0];int empty=values[1],covered=values[2],slot=values[3],directory=values[4];REQUIRE(group<2&&empty>=3&&covered>=3&&slot>=3&&directory>=3);unsigned checks=child_credentials(group);struct stat original,held,current;EXPECT(fstat(empty,&original)==0&&fstat(covered,&held)==0&&original.st_dev!=held.st_dev);EXPECT(fstat(slot,&current)==0&&current.st_ino==held.st_ino&&current.st_dev==held.st_dev);EXPECT(lseek(directory,0,SEEK_CUR)==values[5]);
 unsigned char guard=0xa5;errno=0;EXPECT(read(empty,&guard,1)==-1&&errno==EISDIR&&guard==0xa5);errno=0;EXPECT(read(covered,&guard,1)==-1&&errno==EISDIR&&guard==0xa5);errno=0;EXPECT(fchmod(empty,0700)==-1&&errno==EPERM);errno=0;EXPECT(flistxattr(empty,NULL,0)==-1&&errno==EOPNOTSUPP);
 int scan=open("/proc/self/fd",O_RDONLY|O_DIRECTORY|O_CLOEXEC);EXPECT(scan>=0);unsigned found=0;char buffer[4096];for(;;) {long size=syscall(SYS_getdents64,scan,buffer,sizeof(buffer));EXPECT(size>=0);if(!size)break;for(long at=0;at<size;) {struct dirent64 *entry=(void*)(buffer+at);REQUIRE(entry->reclen>offsetof(struct dirent64,name)&&at+entry->reclen<=size);if(entry->name[0]!='.') {char *end;long fd=strtol(entry->name,&end,10);EXPECT(!*end&&fd>=0&&(fd<3||fd==empty||fd==covered||fd==slot||fd==directory||fd==scan));if(fd>=3)++found;}at+=entry->reclen;}}EXPECT(found==5&&close(scan)==0);printf("group,version,executed,private_table,control_handles,checks,errors\n%u,%u,1,1,0,%u,0\n",group,group+1,checks);return 0;
}
static unsigned fork_exec_child(struct sample *v,struct argument *a,struct rt_cooperative_views *views,int covered,unsigned stage,unsigned round,int journal) {
 unsigned checks=0;off_t position=seek(v,a->fd,0,SEEK_CUR);EXPECT(position>=0);char path[160];snprintf(path,sizeof(path),"/output/child-%u-%u-%u.csv",a->group,stage,round);pid_t child=fork();EXPECT(child>=0);
 if(!child) {
  unsigned before=child_credentials(a->group);REQUIRE(before>0);if(a->compiled)REQUIRE(rt_task_view_owner_check(&views->owner)==-EXDEV);REQUIRE(dup3(covered,a->s->slot,O_CLOEXEC)==a->s->slot);int output=open(path,O_CREAT|O_EXCL|O_WRONLY|O_CLOEXEC,0600);REQUIRE(output>=0&&dup2(output,STDOUT_FILENO)==STDOUT_FILENO&&close(output)==0);REQUIRE(syscall(SYS_close_range,3u,~0u,CLOSE_RANGE_CLOEXEC)==0);int keep[]={a->empty,covered,a->s->slot,a->fd};for(unsigned i=0;i<4;++i)REQUIRE(fcntl(keep[i],F_SETFD,0)==0);
  char text[6][32];long values[]={a->group,a->empty,covered,a->s->slot,a->fd,position};for(unsigned i=0;i<6;++i)snprintf(text[i],sizeof(text[i]),"%ld",values[i]);char *args[]={"directory","--child",text[0],text[1],text[2],text[3],text[4],text[5],NULL};execv("/directory",args);_exit(2);
 }
 int status;EXPECT(waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0);struct stat original,current;EXPECT(fstat(a->empty,&original)==0&&fstat(a->s->slot,&current)==0&&current.st_ino==original.st_ino&&current.st_dev==original.st_dev);EXPECT(seek(v,a->fd,0,SEEK_CUR)==position);EXPECT(dprintf(journal,"%u,%u,%u,%d,%u,1,0\n",stage,round,a->group,child,a->group+1)>0);++v->child_execs;v->child_checks+=checks;return checks;
}
static int caller(void *opaque) {
 struct argument *a=opaque;struct shared *s=a->s;unsigned g=a->group;struct worker *w=&s->worker[g];alarm(180);REQUIRE(setpgid(0,0)==0);cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(g,&cpus);REQUIRE(sched_setaffinity(0,sizeof(cpus),&cpus)==0);w->pid=getpid();w->pgrp=getpgrp();REQUIRE(w->pid==w->pgrp);
 struct rt_cooperative_views views={0};if(a->compiled) { char offered[80];snprintf(offered,sizeof(offered),"%d,%d",a->view0,a->view1);REQUIRE(setenv("RT_WORKLOAD_VIEW_FDS",offered,1)==0);REQUIRE(rt_cooperative_open(&views,"/task-manager.o")==0&&views.count==2);REQUIRE(rt_cooperative_begin(&views,g)==0&&rt_cooperative_finish(&views,1)==0);for(unsigned i=0;i<2;++i)REQUIRE(rt_cooperative_retire(&views,i)==0); }
 gid_t inherited[4],original[]={7001,7001,7003,7004};meet(s);REQUIRE(syscall(SYS_getgroups,4,inherited)==4&&!memcmp(inherited,original,sizeof(original)));meet(s);
 gid_t ids[4],out[6];unsigned count=3+g;for(unsigned i=0;i<count;++i)ids[i]=5000+100*g+i/2;REQUIRE(setgroups(count,ids)==0&&personality(g?0:8)!=-1);
 long page=sysconf(_SC_PAGESIZE);void *protected=mmap(NULL,page,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);REQUIRE(protected!=MAP_FAILED);atomic_store_explicit(&w->ready,1,memory_order_release);
 int covered=-1;for(unsigned stage=1;stage<=STAGES;++stage) {
  while(atomic_load_explicit(&s->request,memory_order_acquire)<stage)usleep(100);
  if(stage==1) {covered=open("/proc/fs/nfsd",O_RDONLY|O_DIRECTORY|O_CLOEXEC);REQUIRE(covered>=0);}
  char journal_path[120];snprintf(journal_path,sizeof(journal_path),"/output/children-%u-%u.csv",g,stage);int journal=open(journal_path,O_CREAT|O_EXCL|O_WRONLY|O_CLOEXEC,0600);REQUIRE(journal>=0&&dprintf(journal,"stage,round,group,pid,version,executed,errors\n")>0);
  struct sample *v=&w->stage[stage-1];unsigned checks=0;struct stat st;EXPECT(fstat(a->fd,&st)==0&&S_ISDIR(st.st_mode));v->inode=st.st_ino;v->begin=now();EXPECT(lseek(a->empty,0,SEEK_CUR)==(stage==1?0:2));EXPECT(seek(v,a->fd,0,SEEK_CUR)==(stage==1?0:LLONG_MAX));
  for(unsigned round=0;round<ROUNDS;++round) {
   unsigned initial=(stage*31+round*3)&511;meet(s);if(!g)umask(initial);meet(s);s->previous[g]=umask((initial+g+1)&511);meet(s);if(!g)s->final=umask(0077);meet(s);
   unsigned one=s->previous[0],two=s->previous[1];int zero=one==initial&&two==((initial+1)&511),first=two==initial&&one==((initial+2)&511);EXPECT(zero!=first);EXPECT(s->final==((initial+(zero?2:1))&511));
   memset(out,0xa5,sizeof(out));EXPECT(query(v,6,out)==count&&!memcmp(out,ids,count*sizeof(*ids)));for(unsigned i=count;i<6;++i)EXPECT(out[i]==(gid_t)0xa5a5a5a5);EXPECT(personality(0xffffffffUL)==(g?0:8));
   for(unsigned turn=0;turn<2;++turn) {
    checks+=shared_table(v,s,a->empty,covered,g,turn);
    meet(s);if(g==turn) {
     checks+=empty_directory(v,a->empty,protected,g);checks+=covered_directory(v,covered,a->empty,g,stage,round);checks+=fork_exec_child(v,a,&views,covered,stage,round,journal);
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
  REQUIRE(close(journal)==0);v->end=now();v->checks=checks;meet(s);atomic_store_explicit(&w->done,stage,memory_order_release);
 }
 while(!atomic_load_explicit(&s->stop,memory_order_acquire))usleep(100);
 REQUIRE(close(covered)==0&&munmap(protected,page)==0);if(a->compiled)REQUIRE(rt_cooperative_close(&views)==0);_exit(0);
}
static struct shared *control(int create) { int fd=open("/output/directory-control",O_RDWR|O_CLOEXEC|(create?O_CREAT|O_EXCL:0),0600);REQUIRE(fd>=0);if(create)REQUIRE(ftruncate(fd,sizeof(struct shared))==0);struct shared *s=mmap(NULL,sizeof(*s),PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);REQUIRE(s!=MAP_FAILED&&close(fd)==0);return s; }
int main(int argc,char **argv) {
 alarm(190);if(argc>1&&!strcmp(argv[1],"--child"))return executed_child(argc,argv);
 if(argc==2&&!strcmp(argv[1],"--cover")) {REQUIRE(mount("tmpfs","/proc/fs/nfsd","tmpfs",0,"mode=0750")==0);int fd=open("/proc/fs/nfsd/seed",O_CREAT|O_EXCL|O_WRONLY|O_CLOEXEC,0600);unsigned char byte=0x71;REQUIRE(fd>=0&&write(fd,&byte,1)==1&&close(fd)==0);return 0;}
 if(argc==2&&!strcmp(argv[1],"--detach")) {REQUIRE(umount2("/proc/fs/nfsd",MNT_DETACH)==0);return 0;}
 if(argc==2&&!strcmp(argv[1],"--uncover")) {REQUIRE(umount("/proc/fs/nfsd")==0);return 0;}
 if(argc==4&&!strcmp(argv[1],"--stage")) {
  unsigned stage=strtoul(argv[2],NULL,10);REQUIRE(stage>0&&stage<=STAGES);struct shared *s=control(0);int watch=syscall(SYS_pidfd_open,s->server,0);REQUIRE(watch>=0);REQUIRE(atomic_load_explicit(&s->request,memory_order_acquire)==stage-1);atomic_store_explicit(&s->request,stage,memory_order_release);while(atomic_load_explicit(&s->worker[0].done,memory_order_acquire)<stage||atomic_load_explicit(&s->worker[1].done,memory_order_acquire)<stage) {struct pollfd event={watch,POLLIN,0};REQUIRE(poll(&event,1,1)==0);}REQUIRE(close(watch)==0);
  char path[120];snprintf(path,sizeof(path),"/output/directory-%u.csv",stage);FILE *f=fopen(path,"w");REQUIRE(f);fputs("group,pid,pgrp,version,checks,seeks,reads,queries,begin_ns,end_ns,inode,empty_sets,empty_lists,empty_reads,empty_checks,empty_inode,covered_checks,covered_opens,covered_inode,table_checks,table_rebinds,table_reads,child_checks,child_execs,errors\n",f);
  for(unsigned g=0;g<2;++g) { struct worker *w=&s->worker[g];struct sample *v=&w->stage[stage-1];fprintf(f,"%u,%d,%d,%u,%u,%u,%u,%u,%llu,%llu,%llu,%u,%u,%u,%u,%llu,%u,%u,%llu,%u,%u,%u,%u,%u,0\n",g,w->pid,w->pgrp,g+1,v->checks,v->seeks,v->reads,v->queries,(unsigned long long)v->begin,(unsigned long long)v->end,(unsigned long long)v->inode,v->empty_sets,v->empty_lists,v->empty_reads,v->empty_checks,(unsigned long long)v->empty_inode,v->covered_checks,v->covered_opens,(unsigned long long)v->covered_inode,v->table_checks,v->table_rebinds,v->table_reads,v->child_checks,v->child_execs); }REQUIRE(fclose(f)==0);printf("stage,groups,rounds,shared_directory,shared_fs,private_groups,shared_empty_inode,detached_mount,shared_files,child_exec,errors\n%s,2,%u,1,1,1,1,1,1,1,0\n",argv[3],ROUNDS);REQUIRE(munmap(s,sizeof(*s))==0);return 0;
 }
 if(argc==2&&!strcmp(argv[1],"--stop")) {struct shared *s=control(0);REQUIRE(atomic_load_explicit(&s->worker[0].done,memory_order_acquire)==STAGES&&atomic_load_explicit(&s->worker[1].done,memory_order_acquire)==STAGES);atomic_store_explicit(&s->stop,1,memory_order_release);REQUIRE(munmap(s,sizeof(*s))==0);puts("stopped,errors\n1,0");return 0;}
 REQUIRE(argc==2&&!strcmp(argv[1],"--serve"));struct shared *s=control(1);memset(s,0,sizeof(*s));s->server=getpid();pthread_barrierattr_t attr;REQUIRE(pthread_barrierattr_init(&attr)==0&&pthread_barrierattr_setpshared(&attr,PTHREAD_PROCESS_SHARED)==0&&pthread_barrier_init(&s->barrier,&attr,2)==0&&pthread_barrierattr_destroy(&attr)==0);
 REQUIRE(mkdir("/output/directory-data",0700)==0);for(unsigned i=0;i<8;++i) {char path[100];snprintf(path,sizeof(path),"/output/directory-data/a0%u",i);int f=open(path,O_CREAT|O_EXCL|O_WRONLY|O_CLOEXEC,0600);REQUIRE(f>=0&&close(f)==0);}
 int empty=open("/proc/fs/nfsd",O_RDONLY|O_DIRECTORY|O_CLOEXEC);REQUIRE(empty>=0);int fd=open("/output/directory-data",O_RDONLY|O_DIRECTORY|O_CLOEXEC);REQUIRE(fd>=0);const gid_t original[]={7001,7001,7003,7004};REQUIRE(setgroups(4,original)==0);struct argument a[2];void *stack[2];pid_t child[2];s->slot=fcntl(empty,F_DUPFD_CLOEXEC,200);REQUIRE(s->slot>=200);int copies[2][2]={{-1,-1},{-1,-1}};const char *source=getenv("RT_WORKLOAD_VIEW_FDS");if(source) {char *end;long first=strtol(source,&end,10);REQUIRE(*end==','&&first>=0&&first<=INT_MAX);long second=strtol(end+1,&end,10);REQUIRE(!*end&&second>=0&&second<=INT_MAX);for(unsigned g=0;g<2;++g) {copies[g][0]=fcntl(first,F_DUPFD_CLOEXEC,3);copies[g][1]=fcntl(second,F_DUPFD_CLOEXEC,3);REQUIRE(copies[g][0]>=0&&copies[g][1]>=0);}}

 for(unsigned g=0;g<2;++g) {stack[g]=mmap(NULL,1<<20,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_STACK,-1,0);REQUIRE(stack[g]!=MAP_FAILED);a[g]=(struct argument){s,fd,getenv("RT_WORKLOAD_VIEW_FDS")!=NULL,empty,copies[g][0],copies[g][1],g};child[g]=clone(caller,(char*)stack[g]+(1<<20),CLONE_FS|CLONE_FILES|SIGCHLD,&a[g]);REQUIRE(child[g]>0);}
 for(unsigned g=0;g<2;++g)while(!atomic_load_explicit(&s->worker[g].ready,memory_order_acquire))usleep(100);
 const char *offered=getenv("RT_WORKLOAD_VIEW_FDS");if(offered) {const char *v=offered;do {char *end;long number=strtol(v,&end,10);REQUIRE(number>=0&&number<=INT_MAX&&(*end==0||*end==',')&&close(number)==0);if(!*end)break;v=end+1;}while(1);}
 int marker=open("/output/directory-ready",O_CREAT|O_EXCL|O_WRONLY|O_CLOEXEC,0600);REQUIRE(marker>=0&&close(marker)==0);const char *text=getenv("RT_WORKLOAD_READY_FD");if(text) {char *end;long descriptor=strtol(text,&end,10);int64_t pid=getpid();REQUIRE(!*end&&descriptor>=0&&descriptor<=INT_MAX&&write(descriptor,&pid,sizeof(pid))==sizeof(pid)&&close(descriptor)==0);}
 for(unsigned g=0;g<2;++g) {int status;REQUIRE(waitpid(child[g],&status,0)==child[g]&&WIFEXITED(status)&&WEXITSTATUS(status)==0);REQUIRE(munmap(stack[g],1<<20)==0);}REQUIRE(close(s->slot)==0&&close(empty)==0&&close(fd)==0&&pthread_barrier_destroy(&s->barrier)==0&&munmap(s,sizeof(*s))==0);printf("groups,stages,errors\n2,%u,0\n",STAGES);return 0;
}
