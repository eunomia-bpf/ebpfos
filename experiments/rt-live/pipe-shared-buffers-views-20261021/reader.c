// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
static int pipe_shared_buffers(unsigned,unsigned,int,int,int*,int*,int);
#define RT_FIFO_REBIND_AFTER pipe_shared_buffers
#define RT_FIFO_REBIND_MAIN retained_fifo_rebind_main
#include "../fifo-rebind-views-20261021/reader.c"
#undef RT_FIFO_REBIND_MAIN
static int tee_stage(int fd,unsigned sequence,unsigned slot,unsigned stage)
{return pwrite(fd,&stage,sizeof(stage),(off_t)sequence*8+slot*4)==sizeof(stage)?0:1;}
static int tee_wait(int fd,unsigned sequence,unsigned slot,unsigned stage)
{
 struct timespec start,now;if(clock_gettime(CLOCK_MONOTONIC,&start))return 1;
 for(;;){unsigned current=0;if(pread(fd,&current,sizeof(current),(off_t)sequence*8+slot*4)!=sizeof(current))return 1;if(current>=stage)return 0;
  if(clock_gettime(CLOCK_MONOTONIC,&now)||now.tv_sec-start.tv_sec>20)return 1;sched_yield();}
}
#ifndef RT_PIPE_SHARED_AFTER
#define RT_PIPE_SHARED_AFTER(sequence,slot,parent,child,fds,copies,file) 0
#endif
#define TEE_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"shared pipe seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int pipe_shared_buffers(unsigned sequence,unsigned slot,int parent,int child,int*fds,int*copies,int file)
{
 unsigned checks=0,errors=0;uint64_t value=wanted(sequence,0)+1830000,payload[4]={value,value+1,value+2,value+3},target[6],guard[2],zero[4]={0};int queued=-1,source=-1;
 int stages=open("/pipe-tee-stages",O_RDWR|O_CLOEXEC),local[2];TEE_CHECK("open shared control and private pipe",stages>=0&&pipe2(local,O_NONBLOCK|O_CLOEXEC)==0);if(errors)return 1;
 char path[128];snprintf(path,sizeof(path),"/output/pipe-fifos/shared-%u",sequence);
 if(!slot){TEE_CHECK("create FIFO shared by both groups",mkfifo(path,0660)==0&&chown(path,(uid_t)-1,603)==0&&chmod(path,0660)==0&&tee_stage(stages,sequence,0,1)==0);if(errors)return 1;}
 else{TEE_CHECK("wait for peer FIFO creation",tee_wait(stages,sequence,0,1)==0);if(errors)return 1;}
 struct stat info;TEE_CHECK("shared FIFO retains type permissions and group",lstat(path,&info)==0&&S_ISFIFO(info.st_mode)&&(info.st_mode&0777)==0660&&info.st_gid==603);
 int shared=open(path,O_RDWR|O_NONBLOCK|O_CLOEXEC);TEE_CHECK("open shared FIFO without changing endpoint flags",shared>=0&&fcntl(shared,F_GETFD)==FD_CLOEXEC&&(fcntl(shared,F_GETFL)&O_NONBLOCK));if(errors)return 1;
 TEE_CHECK("publish opened endpoint",tee_stage(stages,sequence,slot,slot?1:2)==0);
 if(!slot){
  TEE_CHECK("wait for second group endpoint",tee_wait(stages,sequence,1,1)==0);
  TEE_CHECK("queue four words and publish source",write(shared,payload,sizeof(payload))==sizeof(payload)&&tee_stage(stages,sequence,0,3)==0);
  TEE_CHECK("wait for peer duplicate and partial read",tee_wait(stages,sequence,1,2)==0);
  TEE_CHECK("peer duplication leaves original queue intact",ioctl(shared,FIONREAD,&queued)==0&&queued==32);
  TEE_CHECK("splice first two words to private pipe",splice(shared,NULL,local[1],NULL,16,SPLICE_F_NONBLOCK)==16&&ioctl(shared,FIONREAD,&queued)==0&&queued==16&&tee_stage(stages,sequence,0,4)==0);
  TEE_CHECK("wait for peer to drain independent duplicate",tee_wait(stages,sequence,1,3)==0);
  int memory=memfd_create("shared-pipe-output",MFD_CLOEXEC);TEE_CHECK("create distinct output inode",memory>=0);if(errors)return 1;
  TEE_CHECK("prepare output inode and independent offset",ftruncate(memory,64)==0&&lseek(memory,37,SEEK_SET)==37);
  loff_t offset=0;TEE_CHECK("splice remaining words with explicit output offset",splice(shared,NULL,memory,&offset,16,SPLICE_F_NONBLOCK)==16&&offset==16&&lseek(memory,0,SEEK_CUR)==37);
  memset(target,0,sizeof(target));TEE_CHECK("output file retains spliced suffix and zero tail",pread(memory,target,32,0)==32&&!memcmp(target,payload+2,16)&&target[2]==0&&target[3]==0&&fstat(memory,&info)==0&&info.st_size==64);
  TEE_CHECK("close output inode",close(memory)==0);
  memset(target,0x5a,sizeof(target));TEE_CHECK("first spliced words retain buffer guards",read(local[0],target+1,32)==16&&!memcmp(target+1,payload,16)&&target[0]==UINT64_C(0x5a5a5a5a5a5a5a5a)&&target[3]==UINT64_C(0x5a5a5a5a5a5a5a5a));
  TEE_CHECK("publish empty shared queue",tee_stage(stages,sequence,0,5)==0);
 }else{
  TEE_CHECK("wait for four-word source",tee_wait(stages,sequence,0,3)==0);
  TEE_CHECK("duplicate shared pipe buffers without consuming source",tee(shared,local[1],32,SPLICE_F_NONBLOCK)==32&&ioctl(shared,FIONREAD,&queued)==0&&queued==32&&ioctl(local[0],FIONREAD,&source)==0&&source==32);
  memset(target,0x5a,sizeof(target));TEE_CHECK("partially read duplicate with guards",read(local[0],target+1,16)==16&&!memcmp(target+1,payload,16)&&target[0]==UINT64_C(0x5a5a5a5a5a5a5a5a)&&target[3]==UINT64_C(0x5a5a5a5a5a5a5a5a));
  TEE_CHECK("publish duplicated prefix consumption",tee_stage(stages,sequence,1,2)==0);
  TEE_CHECK("wait for first source splice",tee_wait(stages,sequence,0,4)==0);
  TEE_CHECK("append second duplicate of surviving source suffix",tee(shared,local[1],16,SPLICE_F_NONBLOCK)==16&&ioctl(shared,FIONREAD,&queued)==0&&queued==16&&ioctl(local[0],FIONREAD,&source)==0&&source==32);
  memset(target,0x5a,sizeof(target));TEE_CHECK("both suffix references preserve bytes and guards",read(local[0],target+1,32)==32&&!memcmp(target+1,payload+2,16)&&!memcmp(target+3,payload+2,16)&&target[0]==UINT64_C(0x5a5a5a5a5a5a5a5a)&&target[5]==UINT64_C(0x5a5a5a5a5a5a5a5a));
  TEE_CHECK("publish complete duplicate consumption",tee_stage(stages,sequence,1,3)==0);
  TEE_CHECK("wait for final source splice",tee_wait(stages,sequence,0,5)==0);
 }
 errno=0;ssize_t result=read(shared,target,sizeof(target));int empty_error=errno;
 TEE_CHECK("empty shared FIFO retains both writers",result==-1&&empty_error==EAGAIN&&ioctl(shared,FIONREAD,&queued)==0&&queued==0);
 TEE_CHECK("private pipe is empty",ioctl(local[0],FIONREAD,&queued)==0&&queued==0);
 TEE_CHECK("close private endpoints",close(local[0])==0&&close(local[1])==0);
 if(slot){TEE_CHECK("publish peer queue inspection",tee_stage(stages,sequence,1,4)==0&&tee_wait(stages,sequence,0,6)==0);TEE_CHECK("close peer shared endpoint",close(shared)==0&&tee_stage(stages,sequence,1,5)==0);TEE_CHECK("wait for source removal",tee_wait(stages,sequence,0,7)==0);}
 else{TEE_CHECK("wait for peer queue inspection",tee_wait(stages,sequence,1,4)==0&&tee_stage(stages,sequence,0,6)==0);TEE_CHECK("wait for peer endpoint close",tee_wait(stages,sequence,1,5)==0);TEE_CHECK("close and remove source FIFO",close(shared)==0&&unlink(path)==0&&tee_stage(stages,sequence,0,7)==0);}
 errno=0;int absent=lstat(path,&info),missing_error=errno;TEE_CHECK("shared FIFO pathname is removed",absent==-1&&missing_error==ENOENT);
 TEE_CHECK("close shared control",close(stages)==0);
 TEE_CHECK("original queues retain final state",ioctl(copies[0],FIONREAD,&queued)==0&&queued==0&&ioctl(fds[0],FIONREAD,&source)==0&&source==32);
 uint64_t original=wanted(sequence,slot)+530000;TEE_CHECK("original file guards remain unchanged",pread(file,guard,sizeof(guard),0)==sizeof(guard)&&guard[0]==original+101&&guard[1]==original+102&&pread(file,guard,sizeof(guard),128)==sizeof(guard)&&guard[0]==original+101&&guard[1]==original+102);
 TEE_CHECK("original file bytes offset and size remain unchanged",pread(file,target,32,64)==32&&!memcmp(target,zero,32)&&lseek(file,0,SEEK_CUR)==256&&fstat(file,&info)==0&&info.st_size==4096);
 TEE_CHECK("original descriptor flags remain unchanged",fcntl(fds[0],F_GETFD)==0&&fcntl(fds[1],F_GETFD)==0&&fcntl(copies[0],F_GETFD)==FD_CLOEXEC&&fcntl(copies[1],F_GETFD)==FD_CLOEXEC);
 char row[320];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%d,%u,%u,32,48,32,%d,%d,%llu\n",sequence,slot,getpid(),parent,getpgrp(),getuid(),child,checks,errors,empty_error,missing_error,(unsigned long long)value);
 return lazy_log("/output/pipe-shared-buffers.csv",row,n,sizeof(row))||errors?1:RT_PIPE_SHARED_AFTER(sequence,slot,parent,child,fds,copies,file);
}
#undef TEE_CHECK
#ifndef RT_PIPE_SHARED_MAIN
#define RT_PIPE_SHARED_MAIN __wrap_main
#endif
int RT_PIPE_SHARED_MAIN(int argc,char**argv)
{if(argc==2&&!strcmp(argv[1],"--surviving-init"))return retained_fifo_rebind_main(argc,argv)||lazy_init_file("/pipe-tee-stages",1360,NULL,0660)||lazy_init_file("/output/pipe-shared-buffers.csv",0,"sequence,slot,pid,parent,pgrp,uid,child,checks,errors,source_bytes,duplicated_bytes,spliced_bytes,empty_errno,missing_errno,value\n",0620);return retained_fifo_rebind_main(argc,argv);}
