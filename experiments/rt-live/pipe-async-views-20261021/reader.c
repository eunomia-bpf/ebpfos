// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
static int pipe_async(unsigned,unsigned,int,int,int*,int*,int);
#define RT_PIPE_ENDPOINT_AFTER pipe_async
#define RT_PIPE_ENDPOINT_MAIN retained_pipe_endpoint_main
#include "../pipe-endpoint-views-20261021/reader.c"
#undef RT_PIPE_ENDPOINT_MAIN
static int async_take(const sigset_t*set,int signal,int fd,siginfo_t*info)
{struct timespec timeout={0,0};return sigtimedwait(set,info,&timeout)==signal&&info->si_code==POLL_IN&&(info->si_band&POLLIN)&&!(info->si_band&POLLOUT)&&info->si_fd==fd;}
#define ASYNC_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"pipe async seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
#ifndef RT_PIPE_ASYNC_AFTER
#define RT_PIPE_ASYNC_AFTER(sequence,slot,parent,child,fds,copies,file) 0
#endif
static int pipe_async(unsigned sequence,unsigned slot,int parent,int child,int*fds,int*copies,int file)
{
 unsigned checks=0,errors=0;uint64_t value=wanted(sequence,slot)+530000,payload[2]={value+1100000,value+1100001},target[4],guard[2],zero[4]={0};int pair[2],queued=-1,source=-1,signal=SIGRTMIN+6;
 sigset_t one,before,pending;sigemptyset(&one);sigaddset(&one,signal);ASYNC_CHECK("selected real-time signal is not pending",sigpending(&pending)==0&&sigismember(&pending,signal)==0);ASYNC_CHECK("block selected notification signal",sigprocmask(SIG_BLOCK,&one,&before)==0);struct sigaction saved,action={.sa_handler=SIG_DFL};sigemptyset(&action.sa_mask);ASYNC_CHECK("save notification disposition and install default",sigaction(signal,0,&saved)==0&&sigaction(signal,&action,0)==0);if(errors)return 1;
 ASYNC_CHECK("create independent asynchronous pipe",pipe2(pair,O_NONBLOCK|O_CLOEXEC)==0);if(errors)return 1;int original=pair[0],alias=fcntl(original,F_DUPFD_CLOEXEC,3),flags=fcntl(original,F_GETFL);ASYNC_CHECK("duplicate notification reader",alias>=0&&flags>=0);if(errors)return 1;
 struct f_owner_ex owner={.type=F_OWNER_PID,.pid=getpid()},observed;ASYNC_CHECK("set notification process owner",fcntl(original,F_SETOWN_EX,&owner)==0&&fcntl(original,F_GETOWN_EX,&observed)==0&&observed.type==owner.type&&observed.pid==owner.pid);
 ASYNC_CHECK("select queued real-time notification signal",fcntl(original,F_SETSIG,signal)==0&&fcntl(alias,F_GETSIG)==signal);ASYNC_CHECK("enable asynchronous notification through original descriptor",fcntl(original,F_SETFL,flags|O_ASYNC)==0&&(fcntl(alias,F_GETFL)&O_ASYNC));
 errno=0;int result=fcntl(alias,F_SETSIG,NSIG),signal_error=errno;ASYNC_CHECK("invalid signal preserves selected signal",result==-1&&signal_error==EINVAL&&fcntl(original,F_GETSIG)==signal);struct f_owner_ex invalid={.type=99,.pid=getpid()};errno=0;result=fcntl(alias,F_SETOWN_EX,&invalid);int owner_error=errno;ASYNC_CHECK("invalid owner type preserves process owner",result==-1&&owner_error==EINVAL&&fcntl(alias,F_GETOWN_EX,&observed)==0&&observed.type==owner.type&&observed.pid==owner.pid);
 ASYNC_CHECK("first write queues complete payload",write(pair[1],payload,sizeof(payload))==sizeof(payload));siginfo_t info={0};ASYNC_CHECK("first notification reports original registration descriptor",async_take(&one,signal,original,&info));long band=info.si_band;ASYNC_CHECK("notification does not consume pipe data",ioctl(alias,FIONREAD,&queued)==0&&queued==16);memset(target,0x5a,sizeof(target));ASYNC_CHECK("alias drains first payload with guards",read(alias,target,sizeof(target))==16&&!memcmp(target,payload,16)&&target[2]==UINT64_C(0x5a5a5a5a5a5a5a5a));
 ASYNC_CHECK("disable notification through alias",fcntl(alias,F_SETFL,flags)==0&&fcntl(original,F_GETFL)==flags);ASYNC_CHECK("write while notification disabled",write(pair[1],payload,sizeof(payload))==sizeof(payload));struct timespec timeout={0,0};errno=0;result=sigtimedwait(&one,&info,&timeout);int quiet_error=errno;ASYNC_CHECK("disabled notification generates no signal",result==-1&&quiet_error==EAGAIN);ASYNC_CHECK("disabled notification preserves complete data",read(original,target,sizeof(target))==16&&!memcmp(target,payload,16));
 ASYNC_CHECK("reenable notification through alias",fcntl(alias,F_SETFL,flags|O_ASYNC)==0&&(fcntl(original,F_GETFL)&O_ASYNC));ASYNC_CHECK("second write retains data and reports alias descriptor",write(pair[1],payload,sizeof(payload))==sizeof(payload)&&async_take(&one,signal,alias,&info)&&read(original,target,sizeof(target))==16&&!memcmp(target,payload,16));
 ASYNC_CHECK("close original while alias retains registration",close(original)==0);ASYNC_CHECK("notification and data survive original descriptor close",write(pair[1],payload,sizeof(payload))==sizeof(payload)&&async_take(&one,signal,alias,&info)&&read(alias,target,sizeof(target))==16&&!memcmp(target,payload,16));
 ASYNC_CHECK("clear notification owner without changing asynchronous flag",fcntl(alias,F_SETOWN,0)==0&&fcntl(alias,F_GETOWN)==0&&(fcntl(alias,F_GETFL)&O_ASYNC));ASYNC_CHECK("ownerless pipe still accepts complete write",write(pair[1],payload,sizeof(payload))==sizeof(payload));errno=0;result=sigtimedwait(&one,&info,&timeout);ASYNC_CHECK("ownerless write generates no notification",result==-1&&errno==EAGAIN);ASYNC_CHECK("ownerless data remains readable",read(alias,target,sizeof(target))==16&&!memcmp(target,payload,16));
 ASYNC_CHECK("restore process owner through alias",fcntl(alias,F_SETOWN_EX,&owner)==0);ASYNC_CHECK("restored owner receives fourth notification with data",write(pair[1],payload,sizeof(payload))==sizeof(payload)&&async_take(&one,signal,alias,&info)&&read(alias,target,sizeof(target))==16&&!memcmp(target,payload,16));
 ASYNC_CHECK("disable registration before closing writer",fcntl(alias,F_SETFL,flags)==0&&close(pair[1])==0&&close(alias)==0);ASYNC_CHECK("all generated notifications are consumed",sigpending(&pending)==0&&sigismember(&pending,signal)==0);ASYNC_CHECK("restore original signal disposition and mask",sigaction(signal,&saved,0)==0&&sigprocmask(SIG_SETMASK,&before,0)==0);
 ASYNC_CHECK("original queues retain final state",ioctl(copies[0],FIONREAD,&queued)==0&&queued==0&&ioctl(fds[0],FIONREAD,&source)==0&&source==32);ASYNC_CHECK("file guards remain unchanged",pread(file,guard,sizeof(guard),0)==sizeof(guard)&&guard[0]==value+101&&guard[1]==value+102&&pread(file,guard,sizeof(guard),128)==sizeof(guard)&&guard[0]==value+101&&guard[1]==value+102);
 struct stat stat;ASYNC_CHECK("file bytes offset and size remain unchanged",pread(file,target,32,64)==32&&!memcmp(target,zero,32)&&lseek(file,0,SEEK_CUR)==256&&fstat(file,&stat)==0&&stat.st_size==4096);ASYNC_CHECK("original descriptor flags remain unchanged",fcntl(fds[0],F_GETFD)==0&&fcntl(fds[1],F_GETFD)==0&&fcntl(copies[0],F_GETFD)==FD_CLOEXEC&&fcntl(copies[1],F_GETFD)==FD_CLOEXEC);
 if(RT_PIPE_ASYNC_AFTER(sequence,slot,parent,child,fds,copies,file))return 1;
 char row[320];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%d,%u,%u,%d,%d,%d,%ld,4,96,%d,%d,%d,%llu\n",sequence,slot,getpid(),parent,getpgrp(),getuid(),child,checks,errors,original,alias,signal,band,signal_error,owner_error,quiet_error,(unsigned long long)value);return lazy_log("/output/pipe-async.csv",row,n,sizeof(row))||errors?1:0;
}
#undef ASYNC_CHECK
#ifndef RT_PIPE_ASYNC_MAIN
#define RT_PIPE_ASYNC_MAIN __wrap_main
#endif
int RT_PIPE_ASYNC_MAIN(int argc,char**argv)
{if(argc==2&&!strcmp(argv[1],"--surviving-init"))return retained_pipe_endpoint_main(argc,argv)||lazy_init_file("/output/pipe-async.csv",0,"sequence,slot,pid,parent,pgrp,uid,child,checks,errors,original_fd,alias_fd,signal,band,notifications,read_bytes,signal_errno,owner_errno,quiet_errno,value\n",0620);return retained_pipe_endpoint_main(argc,argv);}
