// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
static int pipe_endpoint(unsigned,unsigned,int,int,int*,int*,int);
#define RT_PIPE_PACKET_AFTER pipe_endpoint
#define RT_PIPE_PACKET_MAIN retained_pipe_packet_main
#include "../pipe-packet-views-20261021/reader.c"
#undef RT_PIPE_PACKET_MAIN
#include <poll.h>
static int endpoint_events(int fd,short events)
{struct pollfd p={.fd=fd,.events=events};return poll(&p,1,0)<0?-1:p.revents;}
#define END_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"pipe endpoint seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
#ifndef RT_PIPE_ENDPOINT_AFTER
#define RT_PIPE_ENDPOINT_AFTER(sequence,slot,parent,child,fds,copies,file) 0
#endif
static int pipe_endpoint(unsigned sequence,unsigned slot,int parent,int child,int*fds,int*copies,int file)
{
 unsigned checks=0,errors=0;uint64_t value=wanted(sequence,slot)+530000,payload[4],target[4],guard[2],zero[4]={0};int pair[2],queued=-1,source=-1;
 for(unsigned i=0;i<4;i++)payload[i]=value+990000+i;
 END_CHECK("create independent EOF pipe",pipe2(pair,O_NONBLOCK|O_CLOEXEC)==0);if(errors)return 1;
 int writer=fcntl(pair[1],F_DUPFD_CLOEXEC,3);END_CHECK("duplicate writer before close",writer>=0);if(errors)return 1;
 END_CHECK("empty pipe is not readable while writer lives",endpoint_events(pair[0],POLLIN)==0);
 END_CHECK("queue complete EOF payload",write(pair[1],payload,sizeof(payload))==sizeof(payload));END_CHECK("close only original writer",close(pair[1])==0);
 int retained=endpoint_events(pair[0],POLLIN);END_CHECK("retained writer prevents hangup",retained==POLLIN);
 memset(target,0x5a,sizeof(target));END_CHECK("read prefix while writer alias lives",read(pair[0],target,16)==16&&!memcmp(target,payload,16)&&target[2]==UINT64_C(0x5a5a5a5a5a5a5a5a));
 END_CHECK("close last writer",close(writer)==0);int buffered=endpoint_events(pair[0],POLLIN);END_CHECK("hangup reports remaining buffered data",buffered==(POLLIN|POLLHUP));END_CHECK("hangup preserves remaining byte count",ioctl(pair[0],FIONREAD,&queued)==0&&queued==16);
 memset(target,0x5a,sizeof(target));END_CHECK("drain bytes after writer hangup",read(pair[0],target,sizeof(target))==16&&!memcmp(target,payload+2,16)&&target[2]==UINT64_C(0x5a5a5a5a5a5a5a5a));
 int drained=endpoint_events(pair[0],POLLIN);END_CHECK("drained pipe retains only hangup",drained==POLLHUP);memset(target,0x5a,sizeof(target));END_CHECK("EOF returns zero without target writes",read(pair[0],target,sizeof(target))==0&&target[0]==UINT64_C(0x5a5a5a5a5a5a5a5a));END_CHECK("close drained reader",close(pair[0])==0);
 END_CHECK("create independent broken pipe",pipe2(pair,O_NONBLOCK|O_CLOEXEC)==0);if(errors)return 1;
 int reader=fcntl(pair[0],F_DUPFD_CLOEXEC,3);END_CHECK("duplicate reader before close",reader>=0);if(errors)return 1;
 sigset_t one,before,pending;sigemptyset(&one);sigaddset(&one,SIGPIPE);END_CHECK("no preexisting pending broken-pipe signal",sigpending(&pending)==0&&sigismember(&pending,SIGPIPE)==0);
 END_CHECK("block broken-pipe signal while checking returns",sigprocmask(SIG_BLOCK,&one,&before)==0);struct sigaction saved,action={.sa_handler=SIG_DFL};sigemptyset(&action.sa_mask);END_CHECK("save and install default broken-pipe disposition",sigaction(SIGPIPE,0,&saved)==0&&sigaction(SIGPIPE,&action,0)==0);if(errors)return 1;
 END_CHECK("close only original reader",close(pair[0])==0);END_CHECK("reader alias keeps writer ready",endpoint_events(pair[1],POLLOUT)==POLLOUT);
 END_CHECK("reader alias receives full write",write(pair[1],payload,16)==16&&read(reader,target,sizeof(target))==16&&!memcmp(target,payload,16));END_CHECK("close last reader",close(reader)==0);
 int broken=endpoint_events(pair[1],POLLOUT);END_CHECK("last reader close reports writer error",broken==(POLLOUT|POLLERR));errno=0;ssize_t result=write(pair[1],payload,16);int write_error=errno;END_CHECK("write without readers returns EPIPE",result==-1&&write_error==EPIPE);END_CHECK("failed write queues blocked SIGPIPE",sigpending(&pending)==0&&sigismember(&pending,SIGPIPE)==1);
 struct timespec timeout={0,0};siginfo_t info;END_CHECK("consume exactly the first broken-pipe signal",sigtimedwait(&one,&info,&timeout)==SIGPIPE&&info.si_signo==SIGPIPE);
 struct iovec none[2]={{0,0},{0,0}};END_CHECK("zero length gather succeeds without readers",writev(pair[1],none,2)==0);END_CHECK("zero length gather queues no signal",sigpending(&pending)==0&&sigismember(&pending,SIGPIPE)==0);
 struct iovec gather[2]={{payload,8},{payload+1,8}};errno=0;result=writev(pair[1],gather,2);int vector_error=errno;END_CHECK("nonempty gather without readers returns EPIPE",result==-1&&vector_error==EPIPE);END_CHECK("consume exactly the second broken-pipe signal",sigtimedwait(&one,&info,&timeout)==SIGPIPE&&info.si_signo==SIGPIPE);END_CHECK("both generated signals are drained",sigpending(&pending)==0&&sigismember(&pending,SIGPIPE)==0);
 END_CHECK("restore signal disposition and original mask",sigaction(SIGPIPE,&saved,0)==0&&sigprocmask(SIG_SETMASK,&before,0)==0);END_CHECK("close broken writer",close(pair[1])==0);
 END_CHECK("original queues retain final state",ioctl(copies[0],FIONREAD,&queued)==0&&queued==0&&ioctl(fds[0],FIONREAD,&source)==0&&source==32);
 END_CHECK("file guards remain unchanged",pread(file,guard,sizeof(guard),0)==sizeof(guard)&&guard[0]==value+101&&guard[1]==value+102&&pread(file,guard,sizeof(guard),128)==sizeof(guard)&&guard[0]==value+101&&guard[1]==value+102);
 struct stat stat;END_CHECK("file bytes offset and size remain unchanged",pread(file,target,32,64)==32&&!memcmp(target,zero,32)&&lseek(file,0,SEEK_CUR)==256&&fstat(file,&stat)==0&&stat.st_size==4096);
 END_CHECK("original descriptor flags remain unchanged",fcntl(fds[0],F_GETFD)==0&&fcntl(fds[1],F_GETFD)==0&&fcntl(copies[0],F_GETFD)==FD_CLOEXEC&&fcntl(copies[1],F_GETFD)==FD_CLOEXEC);
 if(RT_PIPE_ENDPOINT_AFTER(sequence,slot,parent,child,fds,copies,file))return 1;
 char row[320];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%d,%u,%u,%d,%d,%d,%d,%d,%d,2,32,%llu\n",sequence,slot,getpid(),parent,getpgrp(),getuid(),child,checks,errors,retained,buffered,drained,broken,write_error,vector_error,(unsigned long long)value);return lazy_log("/output/pipe-endpoint.csv",row,n,sizeof(row))||errors?1:0;
}
#undef END_CHECK
#ifndef RT_PIPE_ENDPOINT_MAIN
#define RT_PIPE_ENDPOINT_MAIN __wrap_main
#endif
int RT_PIPE_ENDPOINT_MAIN(int argc,char**argv)
{if(argc==2&&!strcmp(argv[1],"--surviving-init"))return retained_pipe_packet_main(argc,argv)||lazy_init_file("/output/pipe-endpoint.csv",0,"sequence,slot,pid,parent,pgrp,uid,child,checks,errors,retained_events,buffered_hangup,drained_hangup,broken_events,write_errno,vector_errno,signals,read_bytes,value\n",0620);return retained_pipe_packet_main(argc,argv);}
