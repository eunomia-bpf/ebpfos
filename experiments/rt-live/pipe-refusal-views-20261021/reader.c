// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
static int pipe_refusal(unsigned,unsigned,int,int,int*,int*,int);
#define RT_PIPE_TRANSFER_BEFORE_MOVE pipe_refusal
#define RT_PIPE_TRANSFER_MAIN retained_pipe_transfer_main
#include "../pipe-transfer-views-20261021/reader.c"
#undef RT_PIPE_TRANSFER_MAIN
struct refusal_checks {unsigned checks,errors,sequence,slot;uint64_t value;};
#define REFUSAL_CHECK(label,expression) do{t->checks++;if(!(expression)){t->errors++;fprintf(stderr,"pipe refusal seq %u slot %u pid %d %s errno %d\n",t->sequence,t->slot,getpid(),label,errno);}}while(0)
static void refusal_snapshot(struct refusal_checks*t,int*fds,int*copies,int file)
{
 int original=-1,duplicate=-1;uint64_t guard[2]={0},middle[4]={1,1,1,1},zero[4]={0};struct stat info;
 REFUSAL_CHECK("failure preserves both pipe lengths",ioctl(fds[0],FIONREAD,&original)==0&&original==32&&ioctl(copies[0],FIONREAD,&duplicate)==0&&duplicate==0);
 REFUSAL_CHECK("failure preserves file size and current offset",fstat(file,&info)==0&&info.st_size==4096&&lseek(file,0,SEEK_CUR)==256);
 REFUSAL_CHECK("failure preserves leading guard",pread(file,guard,sizeof(guard),0)==sizeof(guard)&&guard[0]==t->value+101&&guard[1]==t->value+102);
 REFUSAL_CHECK("failure preserves trailing guard",pread(file,guard,sizeof(guard),128)==sizeof(guard)&&guard[0]==t->value+101&&guard[1]==t->value+102);
 REFUSAL_CHECK("failure leaves destination bytes untouched",pread(file,middle,sizeof(middle),64)==sizeof(middle)&&!memcmp(middle,zero,sizeof(middle)));
 REFUSAL_CHECK("failure preserves descriptor flags and status",fcntl(fds[0],F_GETFD)==0&&fcntl(fds[1],F_GETFD)==0&&(fcntl(fds[0],F_GETFL)&O_NONBLOCK)==0&&fcntl(copies[0],F_GETFD)==FD_CLOEXEC&&fcntl(copies[1],F_GETFD)==FD_CLOEXEC&&(fcntl(copies[0],F_GETFL)&O_NONBLOCK));
}
#ifndef RT_PIPE_REFUSAL_AFTER
#define RT_PIPE_REFUSAL_AFTER(sequence,slot,parent,child,fds,copies,file) 0
#endif
static int pipe_refusal(unsigned sequence,unsigned slot,int parent,int child,int*fds,int*copies,int file)
{
 struct refusal_checks state={.sequence=sequence,.slot=slot,.value=wanted(sequence,slot)+530000},*t=&state;int failures[7];ssize_t result;off_t position=64,negative=-1,output=0;
 errno=0;result=splice(fds[0],&position,file,0,16,SPLICE_F_NONBLOCK);failures[0]=errno;REFUSAL_CHECK("pipe source rejects explicit offset",result==-1&&failures[0]==ESPIPE&&position==64);refusal_snapshot(t,fds,copies,file);
 errno=0;result=splice(fds[0],0,file,&negative,16,SPLICE_F_NONBLOCK);failures[1]=errno;REFUSAL_CHECK("negative file offset is rejected",result==-1&&failures[1]==EINVAL&&negative==-1);refusal_snapshot(t,fds,copies,file);
 errno=0;result=splice(file,&position,fds[1],&output,16,SPLICE_F_NONBLOCK);failures[2]=errno;REFUSAL_CHECK("pipe destination rejects explicit offset",result==-1&&failures[2]==ESPIPE&&position==64&&output==0);refusal_snapshot(t,fds,copies,file);
 errno=0;result=tee(fds[0],fds[1],16,SPLICE_F_NONBLOCK);failures[3]=errno;REFUSAL_CHECK("tee rejects same pipe",result==-1&&failures[3]==EINVAL);refusal_snapshot(t,fds,copies,file);
 errno=0;result=tee(fds[0],file,16,SPLICE_F_NONBLOCK);failures[4]=errno;REFUSAL_CHECK("tee rejects file destination",result==-1&&failures[4]==EINVAL);refusal_snapshot(t,fds,copies,file);
 errno=0;result=splice(fds[0],0,copies[0],0,16,SPLICE_F_NONBLOCK);failures[5]=errno;REFUSAL_CHECK("splice rejects read-only destination",result==-1&&failures[5]==EBADF);refusal_snapshot(t,fds,copies,file);
 errno=0;result=splice(fds[0],0,file,&position,16,0x80000000U);failures[6]=errno;REFUSAL_CHECK("splice rejects unsupported flags",result==-1&&failures[6]==EINVAL&&position==64);refusal_snapshot(t,fds,copies,file);
 REFUSAL_CHECK("zero-length splice preserves explicit offset",splice(fds[0],0,file,&position,0,SPLICE_F_NONBLOCK)==0&&position==64);REFUSAL_CHECK("zero-length tee succeeds without copying",tee(fds[0],copies[1],0,SPLICE_F_NONBLOCK)==0);refusal_snapshot(t,fds,copies,file);
 if(RT_PIPE_REFUSAL_AFTER(sequence,slot,parent,child,fds,copies,file))return 1;
 char row[384];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%d,%u,%u,%llu,%d,%d,%d,%d,%d,%d,%d\n",sequence,slot,getpid(),parent,getpgrp(),getuid(),child,t->checks,t->errors,(unsigned long long)t->value,failures[0],failures[1],failures[2],failures[3],failures[4],failures[5],failures[6]);return lazy_log("/output/pipe-refusal.csv",row,n,sizeof(row))||t->errors?1:0;
}
#undef REFUSAL_CHECK
#ifndef RT_PIPE_REFUSAL_MAIN
#define RT_PIPE_REFUSAL_MAIN __wrap_main
#endif
int RT_PIPE_REFUSAL_MAIN(int argc,char**argv)
{if(argc==2&&!strcmp(argv[1],"--surviving-init"))return retained_pipe_transfer_main(argc,argv)||lazy_init_file("/output/pipe-refusal.csv",0,"sequence,slot,pid,parent,pgrp,uid,child,checks,errors,value,source_offset_errno,negative_offset_errno,destination_offset_errno,self_tee_errno,file_tee_errno,read_only_errno,flags_errno\n",0620);return retained_pipe_transfer_main(argc,argv);}
