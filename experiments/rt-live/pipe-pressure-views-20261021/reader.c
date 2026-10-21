// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
static int pipe_pressure(unsigned,unsigned,int,int,int*,int*,int);
#define RT_PIPE_REFUSAL_AFTER pipe_pressure
#define RT_PIPE_REFUSAL_MAIN retained_pipe_refusal_main
#include "../pipe-refusal-views-20261021/reader.c"
#undef RT_PIPE_REFUSAL_MAIN
#define PRESSURE_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"pipe pressure seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
#ifndef RT_PIPE_PRESSURE_AFTER
#define RT_PIPE_PRESSURE_AFTER(sequence,slot,parent,child,fds,copies,file) 0
#endif
static int pipe_pressure(unsigned sequence,unsigned slot,int parent,int child,int*fds,int*copies,int file)
{
 unsigned checks=0,errors=0;int capacity=fcntl(copies[0],F_GETPIPE_SZ),source=-1,destination=-1;uint64_t value=wanted(sequence,slot)+530000,pattern[512],page[512],words[4]={0},zero[4]={0},guard[2]={0};
 PRESSURE_CHECK("destination capacity is page aligned",capacity>=4096&&capacity%4096==0);if(errors)return 1;
 PRESSURE_CHECK("source payload and empty destination",ioctl(fds[0],FIONREAD,&source)==0&&source==32&&ioctl(copies[0],FIONREAD,&destination)==0&&destination==0);
 PRESSURE_CHECK("destination remains nonblocking",(fcntl(copies[1],F_GETFL)&O_NONBLOCK));for(unsigned i=0;i<512;i++)pattern[i]=value+710000+i;
 for(int n=0;n<capacity/4096;n++)PRESSURE_CHECK("fill complete destination page",write(copies[1],pattern,sizeof(pattern))==sizeof(pattern));
 PRESSURE_CHECK("destination fills to capacity",ioctl(copies[0],FIONREAD,&destination)==0&&destination==capacity);
 errno=0;ssize_t result=write(copies[1],pattern,1);int write_error=errno;PRESSURE_CHECK("full destination refuses write",result==-1&&write_error==EAGAIN);
 errno=0;result=tee(fds[0],copies[1],32,SPLICE_F_NONBLOCK);int tee_error=errno;PRESSURE_CHECK("full destination refuses tee",result==-1&&tee_error==EAGAIN);
 PRESSURE_CHECK("failed tee preserves both queues",ioctl(fds[0],FIONREAD,&source)==0&&source==32&&ioctl(copies[0],FIONREAD,&destination)==0&&destination==capacity);
 errno=0;result=splice(fds[0],0,copies[1],0,32,SPLICE_F_NONBLOCK);int splice_error=errno;PRESSURE_CHECK("full destination refuses splice",result==-1&&splice_error==EAGAIN);
 PRESSURE_CHECK("failed splice preserves both queues",ioctl(fds[0],FIONREAD,&source)==0&&source==32&&ioctl(copies[0],FIONREAD,&destination)==0&&destination==capacity);
 PRESSURE_CHECK("drain one full destination page",read(copies[0],page,sizeof(page))==sizeof(page)&&!memcmp(page,pattern,sizeof(page)));
 PRESSURE_CHECK("one free slot permits partial payload duplication",tee(fds[0],copies[1],16,SPLICE_F_NONBLOCK)==16);
 PRESSURE_CHECK("partial tee preserves source and appends to tail",ioctl(fds[0],FIONREAD,&source)==0&&source==32&&ioctl(copies[0],FIONREAD,&destination)==0&&destination==capacity-4096+16);
 for(int n=1;n<capacity/4096;n++)PRESSURE_CHECK("queued fill pages retain order and contents",read(copies[0],page,sizeof(page))==sizeof(page)&&!memcmp(page,pattern,sizeof(page)));
 PRESSURE_CHECK("read appended partial payload",read(copies[0],words,16)==16);for(unsigned i=0;i<2;i++)PRESSURE_CHECK("partial payload words retain order",words[i]==value+i);
 PRESSURE_CHECK("drained destination leaves source intact",ioctl(copies[0],FIONREAD,&destination)==0&&destination==0&&ioctl(fds[0],FIONREAD,&source)==0&&source==32);
 PRESSURE_CHECK("tee returns short count at source end",tee(fds[0],copies[1],64,SPLICE_F_NONBLOCK)==32);
 PRESSURE_CHECK("short tee preserves original payload",ioctl(copies[0],FIONREAD,&destination)==0&&destination==32&&ioctl(fds[0],FIONREAD,&source)==0&&source==32);
 off_t position=64;PRESSURE_CHECK("splice returns short count at source end",splice(copies[0],0,file,&position,64,SPLICE_F_MOVE|SPLICE_F_NONBLOCK)==32&&position==96);
 struct stat info;PRESSURE_CHECK("short splice preserves file position and size",ioctl(copies[0],FIONREAD,&destination)==0&&destination==0&&ioctl(fds[0],FIONREAD,&source)==0&&source==32&&lseek(file,0,SEEK_CUR)==256&&fstat(file,&info)==0&&info.st_size==4096);
 PRESSURE_CHECK("read short transfer from explicit offset",pread(file,words,sizeof(words),64)==sizeof(words));for(unsigned i=0;i<4;i++)PRESSURE_CHECK("short transfer words retain order",words[i]==value+i);
 PRESSURE_CHECK("leading and trailing guards survive",pread(file,guard,sizeof(guard),0)==sizeof(guard)&&guard[0]==value+101&&guard[1]==value+102&&pread(file,guard,sizeof(guard),128)==sizeof(guard)&&guard[0]==value+101&&guard[1]==value+102);
 PRESSURE_CHECK("restore untouched destination bytes",pwrite(file,zero,sizeof(zero),64)==sizeof(zero)&&pread(file,words,sizeof(words),64)==sizeof(words)&&!memcmp(words,zero,sizeof(words))&&lseek(file,0,SEEK_CUR)==256);
 PRESSURE_CHECK("final queues and descriptor flags match input",ioctl(copies[0],FIONREAD,&destination)==0&&destination==0&&ioctl(fds[0],FIONREAD,&source)==0&&source==32&&fcntl(fds[0],F_GETFD)==0&&fcntl(fds[1],F_GETFD)==0&&fcntl(copies[0],F_GETFD)==FD_CLOEXEC&&fcntl(copies[1],F_GETFD)==FD_CLOEXEC);
 if(RT_PIPE_PRESSURE_AFTER(sequence,slot,parent,child,fds,copies,file))return 1;
 char row[384];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%d,%u,%u,%d,%d,%d,%d,32,32,%llu\n",sequence,slot,getpid(),parent,getpgrp(),getuid(),child,checks,errors,capacity,write_error,tee_error,splice_error,(unsigned long long)value);return lazy_log("/output/pipe-pressure.csv",row,n,sizeof(row))||errors?1:0;
}
#undef PRESSURE_CHECK
#ifndef RT_PIPE_PRESSURE_MAIN
#define RT_PIPE_PRESSURE_MAIN __wrap_main
#endif
int RT_PIPE_PRESSURE_MAIN(int argc,char**argv)
{if(argc==2&&!strcmp(argv[1],"--surviving-init"))return retained_pipe_refusal_main(argc,argv)||lazy_init_file("/output/pipe-pressure.csv",0,"sequence,slot,pid,parent,pgrp,uid,child,checks,errors,capacity,write_errno,tee_errno,splice_errno,short_tee_bytes,short_splice_bytes,value\n",0620);return retained_pipe_refusal_main(argc,argv);}
