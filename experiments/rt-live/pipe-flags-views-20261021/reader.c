// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
static int pipe_flags_after(unsigned,unsigned,int,int,unsigned);
#define RT_SIGHAND_EXEC_AFTER pipe_flags_after
#define RT_SIGHAND_EXEC_MAIN retained_sighand_exec_main
#include "../sighand-exec-views-20261021/reader.c"
#undef RT_SIGHAND_EXEC_MAIN
#include <poll.h>
struct pipe_flags_context {atomic_uint stage;pid_t child;uint64_t value;};
#define PIPE_FLAGS_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"pipe flags seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int pipe_flags_wait(struct pipe_flags_context*c,unsigned mask)
{struct timespec start,now;if(clock_gettime(CLOCK_MONOTONIC,&start))return 1;for(;;){if((atomic_load_explicit(&c->stage,memory_order_acquire)&mask)==mask)return 0;if(clock_gettime(CLOCK_MONOTONIC,&now)||now.tv_sec-start.tv_sec>5)return 1;syscall(SYS_sched_yield);}}
static int pipe_flags_log(const char*phase,unsigned sequence,unsigned slot,pid_t parent,pid_t child,unsigned checks,unsigned errors,uint64_t value)
{char row[320];int n=snprintf(row,sizeof(row),"%s,%u,%u,%d,%d,%d,%u,%d,%u,%u,%llu\n",phase,sequence,slot,getpid(),parent,getpgrp(),getuid(),child,checks,errors,(unsigned long long)value);return lazy_log("/output/pipe-flags.csv",row,n,sizeof(row))||errors?1:0;}
#ifndef RT_PIPE_FLAGS_CHILD_PREPARE
#define RT_PIPE_FLAGS_CHILD_PREPARE(sequence,slot,parent,fds) 0
#endif
#ifndef RT_PIPE_FLAGS_CHILD_AFTER
#define RT_PIPE_FLAGS_CHILD_AFTER(sequence,slot,parent,uid) 0
#endif
#ifndef RT_PIPE_FLAGS_PARENT_AFTER
#define RT_PIPE_FLAGS_PARENT_AFTER(sequence,slot,parent,child,fds,context) 0
#endif
static int pipe_flags_child(unsigned sequence,unsigned slot,pid_t parent,uid_t uid,int*fds,struct pipe_flags_context*c)
{
 unsigned checks=0,errors=0;c->child=getpid();
 PIPE_FLAGS_CHECK("child identity and original credentials",getppid()==parent&&getuid()==uid&&getpid()!=parent);
 PIPE_FLAGS_CHECK("child creates independent process group",setpgid(0,0)==0&&getpgrp()==getpid());
 PIPE_FLAGS_CHECK("child inherits both descriptor flags and status",fcntl(fds[0],F_GETFD)==0&&fcntl(fds[1],F_GETFD)==0&&(fcntl(fds[0],F_GETFL)&O_NONBLOCK)==0);
 PIPE_FLAGS_CHECK("child changes shared read status",fcntl(fds[0],F_SETFL,O_NONBLOCK)==0);
 PIPE_FLAGS_CHECK("child changes its own close-on-exec flag",fcntl(fds[0],F_SETFD,FD_CLOEXEC)==0);
 PIPE_FLAGS_CHECK("status is shared but descriptor flag is local",(fcntl(fds[0],F_GETFL)&O_NONBLOCK)&&fcntl(fds[0],F_GETFD)==FD_CLOEXEC&&(fcntl(fds[1],F_GETFL)&O_NONBLOCK)==0);
 void*page=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);PIPE_FLAGS_CHECK("map child private page",page!=MAP_FAILED);
 if(page!=MAP_FAILED){volatile uint64_t*p=page;p[0]=wanted(sequence,slot)+523000;p[511]=p[0]+31;c->value=p[0];PIPE_FLAGS_CHECK("child private data reaches shared state",p[511]==wanted(sequence,slot)+523031&&c->value==wanted(sequence,slot)+523000);PIPE_FLAGS_CHECK("remove child private page",munmap(page,4096)==0);}
 uint64_t words[4];for(unsigned i=0;i<4;i++)words[i]=wanted(sequence,slot)+520000+i;PIPE_FLAGS_CHECK("write atomic child message",write(fds[1],words,sizeof(words))==sizeof(words));atomic_fetch_or_explicit(&c->stage,1,memory_order_release);
 PIPE_FLAGS_CHECK("parent observes and updates read status",pipe_flags_wait(c,2)==0);
 PIPE_FLAGS_CHECK("parent restores status without changing child descriptor flag",(fcntl(fds[0],F_GETFL)&O_NONBLOCK)==0&&fcntl(fds[0],F_GETFD)==FD_CLOEXEC);
 PIPE_FLAGS_CHECK("read available parent reply",read(fds[0],words,sizeof(words))==sizeof(words));for(unsigned i=0;i<4;i++)PIPE_FLAGS_CHECK("parent reply preserves ordered payload",words[i]==wanted(sequence,slot)+521000+i);
 if(RT_PIPE_FLAGS_CHILD_PREPARE(sequence,slot,parent,fds))return 1;
 PIPE_FLAGS_CHECK("close only child descriptor table entries",close(fds[0])==0&&close(fds[1])==0);atomic_fetch_or_explicit(&c->stage,4,memory_order_release);int logged=pipe_flags_log("child",sequence,slot,parent,0,checks,errors,c->value);return logged?1:RT_PIPE_FLAGS_CHILD_AFTER(sequence,slot,parent,uid);
}
static int pipe_flags_after(unsigned sequence,unsigned slot,int unused_parent,int pid,unsigned uid)
{
 (void)unused_parent;(void)pid;unsigned checks=0,errors=0;int fds[2];pid_t parent=getpid();PIPE_FLAGS_CHECK("create pipe without close-on-exec flags",pipe(fds)==0);if(errors)return 1;
 PIPE_FLAGS_CHECK("parent starts with blocking descriptors",fcntl(fds[0],F_GETFD)==0&&fcntl(fds[1],F_GETFD)==0&&(fcntl(fds[0],F_GETFL)&O_NONBLOCK)==0);
 struct pipe_flags_context*c=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0);PIPE_FLAGS_CHECK("map shared handshake page",c!=MAP_FAILED);if(c==MAP_FAILED){close(fds[0]);close(fds[1]);return 1;}*c=(struct pipe_flags_context){0};
 pid_t child=syscall(SYS_fork);if(child==0)syscall(SYS_exit,pipe_flags_child(sequence,slot,parent,uid,fds,c)?122:0);
 PIPE_FLAGS_CHECK("fork child retaining assigned version",child>0);if(child<0){close(fds[0]);close(fds[1]);munmap(c,4096);return 1;}
 PIPE_FLAGS_CHECK("child publishes read status and message",pipe_flags_wait(c,1)==0);
 PIPE_FLAGS_CHECK("parent sees shared status but keeps local descriptor flag",(fcntl(fds[0],F_GETFL)&O_NONBLOCK)&&fcntl(fds[0],F_GETFD)==0);
 struct pollfd ready={.fd=fds[0],.events=POLLIN};PIPE_FLAGS_CHECK("parent sees readable child message",poll(&ready,1,0)==1&&(ready.revents&POLLIN));uint64_t words[4];PIPE_FLAGS_CHECK("read child message",read(fds[0],words,sizeof(words))==sizeof(words));for(unsigned i=0;i<4;i++)PIPE_FLAGS_CHECK("child message preserves ordered payload",words[i]==wanted(sequence,slot)+520000+i);
 errno=0;ssize_t got=read(fds[0],words,sizeof(words));int saved=errno;PIPE_FLAGS_CHECK("shared nonblocking status rejects empty read",got==-1&&saved==EAGAIN);ready.revents=0;PIPE_FLAGS_CHECK("drained pipe is not readable",poll(&ready,1,0)==0);
 PIPE_FLAGS_CHECK("parent restores shared blocking status",fcntl(fds[0],F_SETFL,0)==0);for(unsigned i=0;i<4;i++)words[i]=wanted(sequence,slot)+521000+i;PIPE_FLAGS_CHECK("write atomic parent reply",write(fds[1],words,sizeof(words))==sizeof(words));atomic_fetch_or_explicit(&c->stage,2,memory_order_release);
 PIPE_FLAGS_CHECK("child finishes independent descriptor closes",pipe_flags_wait(c,4)==0);int status=0;PIPE_FLAGS_CHECK("drain child",waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0);
 PIPE_FLAGS_CHECK("child closes leave parent descriptors usable",fcntl(fds[0],F_GETFD)==0&&fcntl(fds[1],F_GETFD)==0);
 if(RT_PIPE_FLAGS_PARENT_AFTER(sequence,slot,parent,child,fds,c))return 1;
 PIPE_FLAGS_CHECK("shared read status remains restored",(fcntl(fds[0],F_GETFL)&O_NONBLOCK)==0);ready.revents=0;PIPE_FLAGS_CHECK("parent retains drained pipe",poll(&ready,1,0)==0);
 uint64_t value=c->value;PIPE_FLAGS_CHECK("shared child value and identity survive",value==wanted(sequence,slot)+523000&&c->child==child);PIPE_FLAGS_CHECK("close parent descriptors",close(fds[0])==0&&close(fds[1])==0);PIPE_FLAGS_CHECK("remove shared handshake after child drain",munmap(c,4096)==0);
 return pipe_flags_log("parent",sequence,slot,parent,child,checks,errors,value);
}
#undef PIPE_FLAGS_CHECK
#ifndef RT_PIPE_FLAGS_MAIN
#define RT_PIPE_FLAGS_MAIN __wrap_main
#endif
int RT_PIPE_FLAGS_MAIN(int argc,char**argv)
{if(argc==2&&!strcmp(argv[1],"--surviving-init"))return retained_sighand_exec_main(argc,argv)||lazy_init_file("/output/pipe-flags.csv",0,"phase,sequence,slot,pid,parent,pgrp,uid,child,checks,errors,value\n",0620);return retained_sighand_exec_main(argc,argv);}
