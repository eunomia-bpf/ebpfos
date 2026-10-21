// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
static int pipe_packet(unsigned,unsigned,int,int,int*,int*,int);
#define RT_PIPE_FAULT_AFTER pipe_packet
#define RT_PIPE_FAULT_MAIN retained_pipe_fault_main
#include "../pipe-fault-views-20261021/reader.c"
#undef RT_PIPE_FAULT_MAIN
#define PACKET_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"pipe packet seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
#ifndef RT_PIPE_PACKET_AFTER
#define RT_PIPE_PACKET_AFTER(sequence,slot,parent,child,fds,copies,file) 0
#endif
static int pipe_packet(unsigned sequence,unsigned slot,int parent,int child,int*fds,int*copies,int file)
{
 unsigned checks=0,errors=0;uint64_t value=wanted(sequence,slot)+530000,payload[516],target[8],guard[2],zero[4]={0};int queued=-1,source=-1,flags=fcntl(copies[1],F_GETFL),alias=fcntl(copies[1],F_DUPFD_CLOEXEC,3);
 for(unsigned i=0;i<516;i++)payload[i]=value+880000+i;
 PACKET_CHECK("writer alias shares original status",alias>=0&&fcntl(alias,F_GETFL)==flags&&fcntl(alias,F_GETFD)==FD_CLOEXEC);
 PACKET_CHECK("enable packet mode through writer alias",fcntl(alias,F_SETFL,flags|O_DIRECT)==0&&(fcntl(copies[1],F_GETFL)&O_DIRECT)&&!(fcntl(copies[0],F_GETFL)&O_DIRECT));if(errors)return 1;
 PACKET_CHECK("queue two distinct packets",write(copies[1],payload,16)==16&&write(alias,payload+2,24)==24);
 PACKET_CHECK("packet queue contains forty bytes",ioctl(copies[0],FIONREAD,&queued)==0&&queued==40);
 memset(target,0x5a,sizeof(target));PACKET_CHECK("short packet read returns first word",read(copies[0],target,8)==8&&target[0]==payload[0]&&target[1]==UINT64_C(0x5a5a5a5a5a5a5a5a));
 PACKET_CHECK("short packet read discards remainder only",ioctl(copies[0],FIONREAD,&queued)==0&&queued==24);
 memset(target,0x5a,sizeof(target));PACKET_CHECK("large read returns only next packet",read(copies[0],target,sizeof(target))==24&&!memcmp(target,payload+2,24)&&target[3]==UINT64_C(0x5a5a5a5a5a5a5a5a));
 PACKET_CHECK("packet truncation drains duplicate queue",ioctl(copies[0],FIONREAD,&queued)==0&&queued==0);
 PACKET_CHECK("queue packet before changing mode",write(alias,payload,16)==16);
 PACKET_CHECK("disable packet mode through original writer",fcntl(copies[1],F_SETFL,flags)==0&&fcntl(alias,F_GETFL)==flags);
 PACKET_CHECK("append stream bytes behind existing packet",write(alias,payload+2,24)==24);
 memset(target,0x5a,sizeof(target));struct iovec scatter[2]={{target,3},{(unsigned char*)target+3,5}};
 PACKET_CHECK("scatter prefix truncates old packet after mode change",readv(copies[0],scatter,2)==8&&target[0]==payload[0]&&target[1]==UINT64_C(0x5a5a5a5a5a5a5a5a));
 PACKET_CHECK("mode change preserves following stream bytes",ioctl(copies[0],FIONREAD,&queued)==0&&queued==24);
 memset(target,0x5a,sizeof(target));PACKET_CHECK("stream prefix consumes only requested bytes",read(copies[0],target,8)==8&&target[0]==payload[2]);
 PACKET_CHECK("stream suffix remains queued",ioctl(copies[0],FIONREAD,&queued)==0&&queued==16);
 memset(target,0x5a,sizeof(target));PACKET_CHECK("stream suffix retains both remaining words",read(copies[0],target,sizeof(target))==16&&!memcmp(target,payload+3,16)&&target[2]==UINT64_C(0x5a5a5a5a5a5a5a5a));
 PACKET_CHECK("reenable packet mode for multi-page write",fcntl(alias,F_SETFL,flags|O_DIRECT)==0);
 PACKET_CHECK("large packet write splits at PIPE_BUF",write(alias,payload,sizeof(payload))==sizeof(payload));
 PACKET_CHECK("large packet queue contains complete write",ioctl(copies[0],FIONREAD,&queued)==0&&queued==4128);
 memset(target,0x5a,sizeof(target));PACKET_CHECK("short read returns seventeen byte packet prefix",read(copies[0],target,17)==17&&!memcmp(target,payload,17)&&((unsigned char*)target)[17]==0x5a);
 PACKET_CHECK("large packet truncation leaves final packet",ioctl(copies[0],FIONREAD,&queued)==0&&queued==32);
 memset(target,0x5a,sizeof(target));PACKET_CHECK("final packet preserves last four words",read(copies[0],target,sizeof(target))==32&&!memcmp(target,payload+512,32)&&target[4]==UINT64_C(0x5a5a5a5a5a5a5a5a));
 PACKET_CHECK("restore writer mode and close only alias",fcntl(alias,F_SETFL,flags)==0&&close(alias)==0&&fcntl(copies[1],F_GETFL)==flags);
 memset(target,0x5a,sizeof(target));errno=0;ssize_t empty=read(copies[0],target,sizeof(target));int empty_error=errno;PACKET_CHECK("empty read refuses without changing target",empty==-1&&empty_error==EAGAIN&&target[0]==UINT64_C(0x5a5a5a5a5a5a5a5a));
 PACKET_CHECK("both queues retain original final state",ioctl(copies[0],FIONREAD,&queued)==0&&queued==0&&ioctl(fds[0],FIONREAD,&source)==0&&source==32);
 PACKET_CHECK("file guards remain unchanged",pread(file,guard,sizeof(guard),0)==sizeof(guard)&&guard[0]==value+101&&guard[1]==value+102&&pread(file,guard,sizeof(guard),128)==sizeof(guard)&&guard[0]==value+101&&guard[1]==value+102);
 struct stat info;PACKET_CHECK("file bytes offset and size remain unchanged",pread(file,target,32,64)==32&&!memcmp(target,zero,32)&&lseek(file,0,SEEK_CUR)==256&&fstat(file,&info)==0&&info.st_size==4096);
 PACKET_CHECK("descriptor flags remain unchanged",fcntl(fds[0],F_GETFD)==0&&fcntl(fds[1],F_GETFD)==0&&fcntl(copies[0],F_GETFD)==FD_CLOEXEC&&fcntl(copies[1],F_GETFD)==FD_CLOEXEC);
 if(RT_PIPE_PACKET_AFTER(sequence,slot,parent,child,fds,copies,file))return 1;
 char row[320];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%d,%u,%u,8,24,8,16,17,32,4095,%d,%llu\n",sequence,slot,getpid(),parent,getpgrp(),getuid(),child,checks,errors,empty_error,(unsigned long long)value);return lazy_log("/output/pipe-packet.csv",row,n,sizeof(row))||errors?1:0;
}
#undef PACKET_CHECK
#ifndef RT_PIPE_PACKET_MAIN
#define RT_PIPE_PACKET_MAIN __wrap_main
#endif
int RT_PIPE_PACKET_MAIN(int argc,char**argv)
{if(argc==2&&!strcmp(argv[1],"--surviving-init"))return retained_pipe_fault_main(argc,argv)||lazy_init_file("/output/pipe-packet.csv",0,"sequence,slot,pid,parent,pgrp,uid,child,checks,errors,packet_prefix,packet_next,stream_prefix,stream_tail,large_prefix,large_tail,discarded_bytes,empty_errno,value\n",0620);return retained_pipe_fault_main(argc,argv);}
