// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
static int fifo_rebind(unsigned,unsigned,int,int,int*,int*,int);
#define RT_PIPE_ASYNC_AFTER fifo_rebind
#define RT_PIPE_ASYNC_MAIN retained_pipe_async_main
#include "../pipe-async-views-20261021/reader.c"
#undef RT_PIPE_ASYNC_MAIN
#ifndef RT_FIFO_REBIND_AFTER
#define RT_FIFO_REBIND_AFTER(sequence,slot,parent,child,fds,copies,file) 0
#endif
#define FIFO_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"fifo rebind seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int fifo_rebind(unsigned sequence,unsigned slot,int parent,int child,int*fds,int*copies,int file)
{
 unsigned checks=0,errors=0;uint64_t value=wanted(sequence,slot)+530000,payload[6],fresh[2]={value+1200100,value+1200101},target[8],guard[2],zero[4]={0};int queued=-1,source=-1;char path[160];snprintf(path,sizeof(path),"/output/pipe-fifos/%u-%u-%d",sequence,slot,getpid());for(unsigned i=0;i<6;i++)payload[i]=value+1200000+i;
 FIFO_CHECK("create private FIFO path",mkfifo(path,0600)==0);if(errors)return 1;struct stat old_info,new_info,fd_info;FIFO_CHECK("FIFO has current owner and private permissions",lstat(path,&old_info)==0&&S_ISFIFO(old_info.st_mode)&&(old_info.st_mode&0777)==0600&&old_info.st_uid==getuid());
 errno=0;int orphan=open(path,O_WRONLY|O_NONBLOCK|O_CLOEXEC),open_error=errno;FIFO_CHECK("nonblocking writer without reader returns ENXIO",orphan==-1&&open_error==ENXIO);
 int old_read=open(path,O_RDONLY|O_NONBLOCK|O_CLOEXEC);FIFO_CHECK("open original FIFO reader",old_read>=0);if(errors)return 1;memset(target,0x5a,sizeof(target));FIFO_CHECK("FIFO without writer returns EOF without writes",read(old_read,target,sizeof(target))==0&&target[0]==UINT64_C(0x5a5a5a5a5a5a5a5a));
 int old_write=open(path,O_WRONLY|O_NONBLOCK|O_CLOEXEC);FIFO_CHECK("open original FIFO writer",old_write>=0);int alias=fcntl(old_write,F_DUPFD_CLOEXEC,3);FIFO_CHECK("duplicate original writer",alias>=0);if(errors)return 1;
 FIFO_CHECK("original descriptors refer to original FIFO",fstat(old_read,&fd_info)==0&&fd_info.st_ino==old_info.st_ino&&fstat(alias,&fd_info)==0&&fd_info.st_ino==old_info.st_ino);FIFO_CHECK("queue original four words",write(old_write,payload,32)==32);
 FIFO_CHECK("unlink FIFO while endpoints stay open",unlink(path)==0);errno=0;int missing=open(path,O_RDONLY|O_NONBLOCK|O_CLOEXEC),missing_error=errno;FIFO_CHECK("unlinked pathname returns ENOENT",missing==-1&&missing_error==ENOENT);
 FIFO_CHECK("recreate FIFO at identical pathname",mkfifo(path,0600)==0);FIFO_CHECK("recreated FIFO has distinct inode and same ownership",lstat(path,&new_info)==0&&S_ISFIFO(new_info.st_mode)&&new_info.st_dev==old_info.st_dev&&new_info.st_ino!=old_info.st_ino&&new_info.st_uid==getuid());if(errors)return 1;
 int new_read=open(path,O_RDONLY|O_NONBLOCK|O_CLOEXEC),new_write=open(path,O_WRONLY|O_NONBLOCK|O_CLOEXEC);FIFO_CHECK("open recreated FIFO endpoints",new_read>=0&&new_write>=0);if(errors)return 1;FIFO_CHECK("new descriptors refer only to recreated FIFO",fstat(new_read,&fd_info)==0&&fd_info.st_ino==new_info.st_ino&&fstat(new_write,&fd_info)==0&&fd_info.st_ino==new_info.st_ino);
 FIFO_CHECK("old queue survives pathname replacement",ioctl(old_read,FIONREAD,&queued)==0&&queued==32);FIFO_CHECK("new queue starts independently empty",ioctl(new_read,FIONREAD,&queued)==0&&queued==0);errno=0;ssize_t result=read(new_read,target,sizeof(target));int empty_error=errno;FIFO_CHECK("new FIFO with live writer returns EAGAIN",result==-1&&empty_error==EAGAIN);
 FIFO_CHECK("write distinct new queue and append through old alias",write(new_write,fresh,sizeof(fresh))==sizeof(fresh)&&write(alias,payload+4,16)==16);FIFO_CHECK("queues retain distinct byte counts",ioctl(old_read,FIONREAD,&queued)==0&&queued==48&&ioctl(new_read,FIONREAD,&source)==0&&source==16);
 memset(target,0x5a,sizeof(target));FIFO_CHECK("old reader sees all six original words with guards",read(old_read,target+1,48)==48&&!memcmp(target+1,payload,48)&&target[0]==UINT64_C(0x5a5a5a5a5a5a5a5a)&&target[7]==UINT64_C(0x5a5a5a5a5a5a5a5a));memset(target,0x5a,sizeof(target));FIFO_CHECK("new reader sees only new payload with guards",read(new_read,target+1,48)==16&&!memcmp(target+1,fresh,16)&&target[0]==UINT64_C(0x5a5a5a5a5a5a5a5a)&&target[3]==UINT64_C(0x5a5a5a5a5a5a5a5a));
 FIFO_CHECK("close original writer while alias keeps it live",close(old_write)==0);errno=0;result=read(old_read,target,sizeof(target));FIFO_CHECK("old writer alias postpones EOF",result==-1&&errno==EAGAIN);FIFO_CHECK("close last original writer",close(alias)==0);FIFO_CHECK("old FIFO reaches EOF independently",read(old_read,target,sizeof(target))==0&&endpoint_events(old_read,POLLIN)==POLLHUP);errno=0;result=read(new_read,target,sizeof(target));FIFO_CHECK("new writer prevents new FIFO EOF",result==-1&&errno==EAGAIN&&endpoint_events(new_read,POLLIN)==0);
 FIFO_CHECK("unlink recreated FIFO without invalidating endpoints",unlink(path)==0);errno=0;result=lstat(path,&fd_info);FIFO_CHECK("final pathname is absent",result==-1&&errno==ENOENT);FIFO_CHECK("unlinked new endpoints still transfer complete data",write(new_write,fresh,sizeof(fresh))==sizeof(fresh)&&read(new_read,target,sizeof(target))==sizeof(fresh)&&!memcmp(target,fresh,sizeof(fresh)));
 FIFO_CHECK("close final new writer and observe EOF",close(new_write)==0&&read(new_read,target,sizeof(target))==0);FIFO_CHECK("close remaining independent readers",close(new_read)==0&&close(old_read)==0);
 FIFO_CHECK("original queues retain final state",ioctl(copies[0],FIONREAD,&queued)==0&&queued==0&&ioctl(fds[0],FIONREAD,&source)==0&&source==32);FIFO_CHECK("file guards remain unchanged",pread(file,guard,sizeof(guard),0)==sizeof(guard)&&guard[0]==value+101&&guard[1]==value+102&&pread(file,guard,sizeof(guard),128)==sizeof(guard)&&guard[0]==value+101&&guard[1]==value+102);
 FIFO_CHECK("file bytes offset and size remain unchanged",pread(file,target,32,64)==32&&!memcmp(target,zero,32)&&lseek(file,0,SEEK_CUR)==256&&fstat(file,&fd_info)==0&&fd_info.st_size==4096);FIFO_CHECK("original descriptor flags remain unchanged",fcntl(fds[0],F_GETFD)==0&&fcntl(fds[1],F_GETFD)==0&&fcntl(copies[0],F_GETFD)==FD_CLOEXEC&&fcntl(copies[1],F_GETFD)==FD_CLOEXEC);
 char row[384];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%d,%u,%u,%llu,%llu,48,32,%d,%d,%d,%llu\n",sequence,slot,getpid(),parent,getpgrp(),getuid(),child,checks,errors,(unsigned long long)old_info.st_ino,(unsigned long long)new_info.st_ino,open_error,missing_error,empty_error,(unsigned long long)value);return lazy_log("/output/fifo-rebind.csv",row,n,sizeof(row))||errors?1:RT_FIFO_REBIND_AFTER(sequence,slot,parent,child,fds,copies,file);
}
#undef FIFO_CHECK
#ifndef RT_FIFO_REBIND_MAIN
#define RT_FIFO_REBIND_MAIN __wrap_main
#endif
int RT_FIFO_REBIND_MAIN(int argc,char**argv)
{if(argc==2&&!strcmp(argv[1],"--surviving-init")){if(retained_pipe_async_main(argc,argv))return 1;if(mkdir("/output/pipe-fifos",01777)&&errno!=EEXIST)return 1;return chmod("/output/pipe-fifos",01777)||lazy_init_file("/output/fifo-rebind.csv",0,"sequence,slot,pid,parent,pgrp,uid,child,checks,errors,old_inode,new_inode,old_bytes,new_bytes,open_errno,missing_errno,empty_errno,value\n",0620);}return retained_pipe_async_main(argc,argv);}
