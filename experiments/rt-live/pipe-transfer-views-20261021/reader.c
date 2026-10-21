// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
static int pipe_transfer(unsigned,unsigned,int,int,int*);
#define RT_PIPE_EXEC_TRANSFER pipe_transfer
#define RT_PIPE_EXEC_MAIN retained_pipe_exec_main
#include "../pipe-exec-views-20261021/reader.c"
#undef RT_PIPE_EXEC_MAIN
#include <sys/ioctl.h>
#define TRANSFER_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"pipe transfer seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
#ifndef RT_PIPE_TRANSFER_BEFORE_MOVE
#define RT_PIPE_TRANSFER_BEFORE_MOVE(sequence,slot,parent,child,fds,copies,file) 0
#endif
static int pipe_transfer(unsigned sequence,unsigned slot,int parent,int child,int*fds)
{
 unsigned checks=0,errors=0;uint64_t value=wanted(sequence,slot)+530000,words[4]={0},sentinel[2]={value+101,value+102},guard[2]={0};int copies[2]={-1,-1},available=-1;
 TRANSFER_CHECK("source contains complete descendant payload",ioctl(fds[0],FIONREAD,&available)==0&&available==32);
 TRANSFER_CHECK("create separate nonblocking close-on-exec pipe",pipe2(copies,O_CLOEXEC|O_NONBLOCK)==0);if(copies[0]<0)return 1;
 TRANSFER_CHECK("new pipe descriptor flags",fcntl(copies[0],F_GETFD)==FD_CLOEXEC&&fcntl(copies[1],F_GETFD)==FD_CLOEXEC);
 TRANSFER_CHECK("new pipe status leaves original blocking",(fcntl(copies[0],F_GETFL)&O_NONBLOCK)&&(fcntl(copies[1],F_GETFL)&O_NONBLOCK)&&(fcntl(fds[0],F_GETFL)&O_NONBLOCK)==0);
 TRANSFER_CHECK("tee duplicates complete payload",tee(fds[0],copies[1],32,SPLICE_F_NONBLOCK)==32);
 TRANSFER_CHECK("tee leaves original bytes available",ioctl(fds[0],FIONREAD,&available)==0&&available==32);
 TRANSFER_CHECK("copy pipe contains complete duplicate",ioctl(copies[0],FIONREAD,&available)==0&&available==32);
 TRANSFER_CHECK("read duplicated bytes",read(copies[0],words,sizeof(words))==sizeof(words));for(unsigned i=0;i<4;i++)TRANSFER_CHECK("duplicated word order and value",words[i]==value+i);
 errno=0;ssize_t empty=read(copies[0],words,sizeof(words));int saved=errno;TRANSFER_CHECK("duplicate pipe drains independently",empty==-1&&saved==EAGAIN&&ioctl(fds[0],FIONREAD,&available)==0&&available==32);
 int file=memfd_create("pipe-transfer",MFD_CLOEXEC);TRANSFER_CHECK("create destination memory file",file>=0);if(file<0)return 1;
 TRANSFER_CHECK("size destination and establish untouched guards",ftruncate(file,4096)==0&&pwrite(file,sentinel,sizeof(sentinel),0)==sizeof(sentinel)&&pwrite(file,sentinel,sizeof(sentinel),128)==sizeof(sentinel));
 TRANSFER_CHECK("establish independent current file offset",lseek(file,256,SEEK_SET)==256);
 if(RT_PIPE_TRANSFER_BEFORE_MOVE(sequence,slot,parent,child,fds,copies,file))return 1;
 off_t position=64;TRANSFER_CHECK("splice first half into explicit offset",splice(fds[0],0,file,&position,16,SPLICE_F_MOVE|SPLICE_F_NONBLOCK)==16&&position==80);
 TRANSFER_CHECK("first splice consumes only half the source",ioctl(fds[0],FIONREAD,&available)==0&&available==16);
 TRANSFER_CHECK("splice remaining half",splice(fds[0],0,file,&position,16,SPLICE_F_MOVE|SPLICE_F_NONBLOCK)==16&&position==96);
 TRANSFER_CHECK("source is drained",ioctl(fds[0],FIONREAD,&available)==0&&available==0);
 TRANSFER_CHECK("read transferred bytes at explicit offset",pread(file,words,sizeof(words),64)==sizeof(words));for(unsigned i=0;i<4;i++)TRANSFER_CHECK("transferred word order and value",words[i]==value+i);
 TRANSFER_CHECK("leading file guard is unchanged",pread(file,guard,sizeof(guard),0)==sizeof(guard)&&!memcmp(guard,sentinel,sizeof(guard)));
 TRANSFER_CHECK("trailing file guard is unchanged",pread(file,guard,sizeof(guard),128)==sizeof(guard)&&!memcmp(guard,sentinel,sizeof(guard)));
 struct stat info;TRANSFER_CHECK("splice preserves destination size and current offset",fstat(file,&info)==0&&info.st_size==4096&&lseek(file,0,SEEK_CUR)==256);
 position=64;TRANSFER_CHECK("restore original stream from explicit file offset",splice(file,&position,fds[1],0,32,SPLICE_F_MOVE|SPLICE_F_NONBLOCK)==32&&position==96);
 TRANSFER_CHECK("restored stream retains full payload and current file offset",ioctl(fds[0],FIONREAD,&available)==0&&available==32&&lseek(file,0,SEEK_CUR)==256);
 TRANSFER_CHECK("original descriptor flags and status remain unchanged",fcntl(fds[0],F_GETFD)==0&&fcntl(fds[1],F_GETFD)==0&&(fcntl(fds[0],F_GETFL)&O_NONBLOCK)==0);
 TRANSFER_CHECK("close temporary descriptors",close(copies[0])==0&&close(copies[1])==0&&close(file)==0);
 TRANSFER_CHECK("closed temporary descriptors reject access",pipe_exec_closed(copies[0])&&pipe_exec_closed(copies[1])&&pipe_exec_closed(file));
 char row[320];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%d,%u,%u,%llu\n",sequence,slot,getpid(),parent,getpgrp(),getuid(),child,checks,errors,(unsigned long long)value);return lazy_log("/output/pipe-transfer.csv",row,n,sizeof(row))||errors?1:0;
}
#undef TRANSFER_CHECK
#ifndef RT_PIPE_TRANSFER_MAIN
#define RT_PIPE_TRANSFER_MAIN __wrap_main
#endif
int RT_PIPE_TRANSFER_MAIN(int argc,char**argv)
{if(argc==2&&!strcmp(argv[1],"--surviving-init"))return retained_pipe_exec_main(argc,argv)||lazy_init_file("/output/pipe-transfer.csv",0,"sequence,slot,pid,parent,pgrp,uid,child,checks,errors,value\n",0620);return retained_pipe_exec_main(argc,argv);}
