// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <errno.h>
#include <bpf/bpf.h>
#include <sys/mount.h>
#include <fcntl.h>
#include <grp.h>
#include <limits.h>
#include <pthread.h>
#include <poll.h>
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
#define STAGES 5
#define ROUNDS 32
struct sample { unsigned checks,seeks,reads,queries,pinned_opens,queue_checks,limit_reads,limit_writes,pipe_pairs; uint32_t map_id; uint64_t begin,end,inode,pinned_inode; };
struct worker { pid_t pid,pgrp; atomic_uint ready,done; struct sample stage[STAGES]; };
struct shared { pid_t server; pthread_barrier_t barrier; atomic_uint request,stop; struct worker worker[2]; unsigned previous[2],final,original_limit; };
struct argument { struct shared *s; int fd,compiled,queue; unsigned group; };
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
static const char *pin="/rt-pinned-fs/queue";
static unsigned pinned_queue(struct sample *v,int queue,unsigned sequence) {
 unsigned checks=0;uint64_t expected=1000+sequence,value=0,guard[3]={0x1122334455667788ULL,0,0x8877665544332211ULL};
 ++v->queue_checks;EXPECT(bpf_map_lookup_elem(queue,NULL,&guard[1])==0&&guard[1]==expected);EXPECT(guard[0]==0x1122334455667788ULL&&guard[2]==0x8877665544332211ULL);
 int reopened=bpf_obj_get(pin);EXPECT(reopened>=0);struct bpf_map_info info={0};unsigned size=sizeof(info);EXPECT(bpf_obj_get_info_by_fd(reopened,&info,&size)==0&&info.type==BPF_MAP_TYPE_QUEUE&&info.key_size==0&&info.value_size==8&&info.max_entries==16&&info.id>0);
 if(v->map_id)EXPECT(v->map_id==info.id);else v->map_id=info.id;
 for(unsigned mode=0;mode<3;++mode) {++v->pinned_opens;errno=0;EXPECT(open(pin,(mode==0?O_RDONLY:mode==1?O_WRONLY:O_RDWR)|O_CLOEXEC)==-1&&errno==EIO);}
 int pathfd=open(pin,O_PATH|O_CLOEXEC);EXPECT(pathfd>=0);struct stat st;EXPECT(fstat(pathfd,&st)==0&&S_ISREG(st.st_mode));if(v->pinned_inode)EXPECT(v->pinned_inode==st.st_ino);else v->pinned_inode=st.st_ino;
 errno=0;EXPECT(read(pathfd,&value,sizeof(value))==-1&&errno==EBADF);char path[100];snprintf(path,sizeof(path),"/proc/self/fd/%d",pathfd);++v->pinned_opens;errno=0;EXPECT(open(path,O_RDONLY|O_CLOEXEC)==-1&&errno==EIO);EXPECT(close(pathfd)==0);
 errno=0;EXPECT(open(pin,O_RDONLY|O_DIRECTORY|O_CLOEXEC)==-1&&errno==ENOTDIR);
 ++v->queue_checks;EXPECT(bpf_map_lookup_elem(reopened,NULL,&value)==0&&value==expected);EXPECT(close(reopened)==0);
 ++v->queue_checks;EXPECT(bpf_map_lookup_and_delete_elem(queue,NULL,&guard[1])==0&&guard[1]==expected);EXPECT(guard[0]==0x1122334455667788ULL&&guard[2]==0x8877665544332211ULL);
 value=1004+sequence;++v->queue_checks;EXPECT(bpf_map_update_elem(queue,NULL,&value,BPF_ANY)==0);++v->queue_checks;EXPECT(bpf_map_lookup_elem(queue,NULL,&value)==0&&value==expected+1);
 return checks;
}
static unsigned read_limit(struct sample *v) {
 if(v)++v->limit_reads;int fd=open("/proc/sys/fs/pipe-max-size",O_RDONLY|O_CLOEXEC);REQUIRE(fd>=0);unsigned char buffer[64];memset(buffer,0xa5,sizeof(buffer));ssize_t size=read(fd,buffer,sizeof(buffer)-1);REQUIRE(size>0&&size<(ssize_t)sizeof(buffer)-1&&close(fd)==0);buffer[size]=0;char *end;unsigned long value=strtoul((char*)buffer,&end,10);REQUIRE(value>0&&value<=UINT_MAX&&end==(char*)buffer+size-1&&*end=='\n');for(unsigned i=size+1;i<sizeof(buffer);++i)REQUIRE(buffer[i]==0xa5);return value;
}
static ssize_t write_limit(struct sample *v,const char *text) {
 if(v)++v->limit_writes;int fd=open("/proc/sys/fs/pipe-max-size",O_WRONLY|O_CLOEXEC);REQUIRE(fd>=0);ssize_t rc=write(fd,text,strlen(text));int error=errno;REQUIRE(close(fd)==0);errno=error;return rc;
}
static unsigned pipe_limit(struct sample *v,struct shared *s,unsigned group,unsigned stage,unsigned round,unsigned turn) {
 unsigned checks=0;unsigned request=4097+8192*((stage+round+turn)&1),expected=request<8192?8192:16384;char text[40];snprintf(text,sizeof(text),"%u\n",request);
 if(group==turn)EXPECT(write_limit(v,text)==(ssize_t)strlen(text));meet(s);EXPECT(read_limit(v)==expected);
 if(group==turn) {
  errno=0;EXPECT(write_limit(v,"-1\n")==-1&&errno==EINVAL);EXPECT(read_limit(v)==expected);
  #ifdef RT_REPLAY_PIPE_LIMIT_ERROR
  /* Replay the recorded wrong expectation to check stage failure reporting. */
  errno=0;EXPECT(write_limit(v,"4294967296\n")==-1&&errno==ERANGE);
#else
  EXPECT(write_limit(v,"4294967296\n")==11);EXPECT(read_limit(v)==4096);
  EXPECT(write_limit(v,text)==(ssize_t)strlen(text));EXPECT(read_limit(v)==expected);
#endif
  EXPECT(seteuid(3001+group)==0);int fds[2];EXPECT(pipe2(fds,O_CLOEXEC)==0);++v->pipe_pairs;
  EXPECT(fcntl(fds[0],F_GETPIPE_SZ)==(int)expected);errno=0;EXPECT(fcntl(fds[0],F_SETPIPE_SZ,expected+1)==-1&&errno==EPERM);EXPECT(fcntl(fds[0],F_GETPIPE_SZ)==(int)expected);
  unsigned char payload[17],out[17];memset(payload,0x61+group,sizeof(payload));memset(out,0,sizeof(out));EXPECT(write(fds[1],payload,sizeof(payload))==sizeof(payload));EXPECT(read(fds[0],out,sizeof(out))==sizeof(out)&&!memcmp(out,payload,sizeof(out)));EXPECT(close(fds[0])==0&&close(fds[1])==0);EXPECT(seteuid(0)==0);
 }
 meet(s);if(group==turn) {snprintf(text,sizeof(text),"%u\n",s->original_limit);EXPECT(write_limit(v,text)==(ssize_t)strlen(text));}meet(s);EXPECT(read_limit(v)==s->original_limit);meet(s);return checks;
}
static int caller(void *opaque) {
 struct argument *a=opaque;struct shared *s=a->s;unsigned g=a->group;struct worker *w=&s->worker[g];alarm(180);REQUIRE(setpgid(0,0)==0);cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(g,&cpus);REQUIRE(sched_setaffinity(0,sizeof(cpus),&cpus)==0);w->pid=getpid();w->pgrp=getpgrp();REQUIRE(w->pid==w->pgrp);
 struct rt_cooperative_views views={0};if(a->compiled) { REQUIRE(rt_cooperative_open(&views,"/task-manager.o")==0&&views.count==2);REQUIRE(rt_cooperative_begin(&views,g)==0&&rt_cooperative_finish(&views,1)==0);for(unsigned i=0;i<2;++i)REQUIRE(rt_cooperative_retire(&views,i)==0); }
 gid_t inherited[4],original[]={7001,7001,7003,7004};meet(s);REQUIRE(syscall(SYS_getgroups,4,inherited)==4&&!memcmp(inherited,original,sizeof(original)));meet(s);
 gid_t ids[4],out[6];unsigned count=3+g;for(unsigned i=0;i<count;++i)ids[i]=5000+100*g+i/2;REQUIRE(setgroups(count,ids)==0&&personality(g?0:8)!=-1);
 long page=sysconf(_SC_PAGESIZE);void *protected=mmap(NULL,page,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);REQUIRE(protected!=MAP_FAILED);atomic_store_explicit(&w->ready,1,memory_order_release);
 for(unsigned stage=1;stage<=STAGES;++stage) {
  while(atomic_load_explicit(&s->request,memory_order_acquire)<stage)usleep(100);
  struct sample *v=&w->stage[stage-1];unsigned checks=0;struct stat st;EXPECT(fstat(a->fd,&st)==0&&S_ISDIR(st.st_mode));v->inode=st.st_ino;v->begin=now();EXPECT(read_limit(v)==s->original_limit);EXPECT(seek(v,a->fd,0,SEEK_CUR)==(stage==1?0:LLONG_MAX));
  for(unsigned round=0;round<ROUNDS;++round) {
   unsigned initial=(stage*31+round*3)&511;meet(s);if(!g)umask(initial);meet(s);s->previous[g]=umask((initial+g+1)&511);meet(s);if(!g)s->final=umask(0077);meet(s);
   unsigned one=s->previous[0],two=s->previous[1];int zero=one==initial&&two==((initial+1)&511),first=two==initial&&one==((initial+2)&511);EXPECT(zero!=first);EXPECT(s->final==((initial+(zero?2:1))&511));
   memset(out,0xa5,sizeof(out));EXPECT(query(v,6,out)==count&&!memcmp(out,ids,count*sizeof(*ids)));for(unsigned i=count;i<6;++i)EXPECT(out[i]==(gid_t)0xa5a5a5a5);EXPECT(personality(0xffffffffUL)==(g?0:8));
   for(unsigned turn=0;turn<2;++turn) {
    checks+=pipe_limit(v,s,g,stage,round,turn);
    meet(s);if(g==turn) {
     checks+=pinned_queue(v,a->queue,(stage-1)*ROUNDS*2+round*2+turn);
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
  v->end=now();v->checks=checks;meet(s);atomic_store_explicit(&w->done,stage,memory_order_release);
 }
 while(!atomic_load_explicit(&s->stop,memory_order_acquire))usleep(100);
 REQUIRE(munmap(protected,page)==0);if(a->compiled)REQUIRE(rt_cooperative_close(&views)==0);_exit(0);
}
static struct shared *control(int create) { int fd=open("/output/directory-control",O_RDWR|O_CLOEXEC|(create?O_CREAT|O_EXCL:0),0600);REQUIRE(fd>=0);if(create)REQUIRE(ftruncate(fd,sizeof(struct shared))==0);struct shared *s=mmap(NULL,sizeof(*s),PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);REQUIRE(s!=MAP_FAILED&&close(fd)==0);return s; }
int main(int argc,char **argv) {
 alarm(190);
 if(argc==4&&!strcmp(argv[1],"--stage")) {
  unsigned stage=strtoul(argv[2],NULL,10);REQUIRE(stage>0&&stage<=STAGES);struct shared *s=control(0);REQUIRE(atomic_load_explicit(&s->request,memory_order_acquire)==stage-1);atomic_store_explicit(&s->request,stage,memory_order_release);int server=syscall(SYS_pidfd_open,s->server,0);REQUIRE(server>=0);while(atomic_load_explicit(&s->worker[0].done,memory_order_acquire)<stage||atomic_load_explicit(&s->worker[1].done,memory_order_acquire)<stage) {struct pollfd owner={server,POLLIN,0};REQUIRE(poll(&owner,1,1)==0);}REQUIRE(close(server)==0);
  char path[120];snprintf(path,sizeof(path),"/output/directory-%u.csv",stage);FILE *f=fopen(path,"w");REQUIRE(f);fputs("group,pid,pgrp,version,checks,seeks,reads,queries,begin_ns,end_ns,inode,pinned_opens,queue_checks,map_id,pinned_inode,limit_reads,limit_writes,pipe_pairs,original_limit,errors\n",f);
  for(unsigned g=0;g<2;++g) { struct worker *w=&s->worker[g];struct sample *v=&w->stage[stage-1];fprintf(f,"%u,%d,%d,%u,%u,%u,%u,%u,%llu,%llu,%llu,%u,%u,%u,%llu,%u,%u,%u,%u,0\n",g,w->pid,w->pgrp,g+1,v->checks,v->seeks,v->reads,v->queries,(unsigned long long)v->begin,(unsigned long long)v->end,(unsigned long long)v->inode,v->pinned_opens,v->queue_checks,v->map_id,(unsigned long long)v->pinned_inode,v->limit_reads,v->limit_writes,v->pipe_pairs,s->original_limit); }REQUIRE(fclose(f)==0);printf("stage,groups,rounds,shared_directory,shared_fs,private_groups,shared_queue,shared_pipe_limit,errors\n%s,2,%u,1,1,1,1,1,0\n",argv[3],ROUNDS);REQUIRE(munmap(s,sizeof(*s))==0);return 0;
 }
 if(argc==2&&!strcmp(argv[1],"--stop")) {struct shared *s=control(0);REQUIRE(atomic_load_explicit(&s->worker[0].done,memory_order_acquire)==STAGES&&atomic_load_explicit(&s->worker[1].done,memory_order_acquire)==STAGES);atomic_store_explicit(&s->stop,1,memory_order_release);REQUIRE(munmap(s,sizeof(*s))==0);puts("stopped,errors\n1,0");return 0;}
 REQUIRE(argc==2&&!strcmp(argv[1],"--serve"));struct shared *s=control(1);memset(s,0,sizeof(*s));s->server=getpid();s->original_limit=read_limit(NULL);REQUIRE(s->original_limit>=4096);pthread_barrierattr_t attr;REQUIRE(pthread_barrierattr_init(&attr)==0&&pthread_barrierattr_setpshared(&attr,PTHREAD_PROCESS_SHARED)==0&&pthread_barrier_init(&s->barrier,&attr,2)==0&&pthread_barrierattr_destroy(&attr)==0);
 REQUIRE(mkdir("/output/directory-data",0700)==0);for(unsigned i=0;i<8;++i) {char path[100];snprintf(path,sizeof(path),"/output/directory-data/a0%u",i);int f=open(path,O_CREAT|O_EXCL|O_WRONLY|O_CLOEXEC,0600);REQUIRE(f>=0&&close(f)==0);}
 REQUIRE(mkdir("/rt-pinned-fs",0700)==0&&mount("bpf","/rt-pinned-fs","bpf",0,NULL)==0);int queue=bpf_map_create(BPF_MAP_TYPE_QUEUE,"rt_queue",0,sizeof(uint64_t),16,NULL);REQUIRE(queue>=0&&bpf_obj_pin(queue,pin)==0);for(uint64_t value=1000;value<1004;++value)REQUIRE(bpf_map_update_elem(queue,NULL,&value,BPF_ANY)==0);
 int fd=open("/output/directory-data",O_RDONLY|O_DIRECTORY|O_CLOEXEC);REQUIRE(fd>=0);const gid_t original[]={7001,7001,7003,7004};REQUIRE(setgroups(4,original)==0);struct argument a[2];void *stack[2];pid_t child[2];
 for(unsigned g=0;g<2;++g) {stack[g]=mmap(NULL,1<<20,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_STACK,-1,0);REQUIRE(stack[g]!=MAP_FAILED);a[g]=(struct argument){s,fd,getenv("RT_WORKLOAD_VIEW_FDS")!=NULL,queue,g};child[g]=clone(caller,(char*)stack[g]+(1<<20),CLONE_FS|SIGCHLD,&a[g]);REQUIRE(child[g]>0);}
 for(unsigned g=0;g<2;++g)while(!atomic_load_explicit(&s->worker[g].ready,memory_order_acquire))usleep(100);
 const char *offered=getenv("RT_WORKLOAD_VIEW_FDS");if(offered) {const char *v=offered;do {char *end;long number=strtol(v,&end,10);REQUIRE(number>=0&&number<=INT_MAX&&(*end==0||*end==',')&&close(number)==0);if(!*end)break;v=end+1;}while(1);}
 int marker=open("/output/directory-ready",O_CREAT|O_EXCL|O_WRONLY|O_CLOEXEC,0600);REQUIRE(marker>=0&&close(marker)==0);const char *text=getenv("RT_WORKLOAD_READY_FD");if(text) {char *end;long descriptor=strtol(text,&end,10);int64_t pid=getpid();REQUIRE(!*end&&descriptor>=0&&descriptor<=INT_MAX&&write(descriptor,&pid,sizeof(pid))==sizeof(pid)&&close(descriptor)==0);}
 for(unsigned g=0;g<2;++g) {int status;REQUIRE(waitpid(child[g],&status,0)==child[g]&&WIFEXITED(status)&&WEXITSTATUS(status)==0);REQUIRE(munmap(stack[g],1<<20)==0);}uint64_t value=0;for(unsigned i=0;i<4;++i)REQUIRE(bpf_map_lookup_and_delete_elem(queue,NULL,&value)==0&&value==1000+STAGES*ROUNDS*2+i);errno=0;REQUIRE(bpf_map_lookup_elem(queue,NULL,&value)==-ENOENT&&errno==ENOENT);REQUIRE(unlink(pin)==0);errno=0;REQUIRE(bpf_obj_get(pin)==-ENOENT&&errno==ENOENT);value=0x123456789abcdef0ULL;REQUIRE(bpf_map_update_elem(queue,NULL,&value,BPF_ANY)==0);value=0;REQUIRE(bpf_map_lookup_and_delete_elem(queue,NULL,&value)==0&&value==0x123456789abcdef0ULL);REQUIRE(close(queue)==0&&umount("/rt-pinned-fs")==0);
 REQUIRE(read_limit(NULL)==s->original_limit);REQUIRE(close(fd)==0&&pthread_barrier_destroy(&s->barrier)==0&&munmap(s,sizeof(*s))==0);printf("groups,stages,errors\n2,%u,0\n",STAGES);return 0;
}
