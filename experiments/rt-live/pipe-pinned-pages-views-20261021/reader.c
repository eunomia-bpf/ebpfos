// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
static int pipe_pinned_pages(unsigned,unsigned,int,int,int*,int*,int);
#define RT_PIPE_SHARED_AFTER pipe_pinned_pages
#define RT_PIPE_SHARED_MAIN retained_pipe_shared_main
#include "../pipe-shared-buffers-views-20261021/reader.c"
#undef RT_PIPE_SHARED_MAIN
#define PIN_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"pinned pipe seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int pipe_pinned_pages(unsigned sequence,unsigned slot,int parent,int child,int*fds,int*copies,int file)
{
 unsigned checks=0,errors=0;uint64_t value=wanted(sequence,0)+1930000,payload[512],guard[2],zero[4]={0};int queued=-1,private_pipe[2];
 for(unsigned i=0;i<512;i++)payload[i]=value+i;
 int stages=open("/pipe-pinned-stages",O_RDWR|O_CLOEXEC);PIN_CHECK("open shared control",stages>=0);if(errors)return 1;
 char path[128];snprintf(path,sizeof(path),"/output/pipe-fifos/pinned-%u",sequence);
 if(!slot){PIN_CHECK("create shared FIFO with explicit peer group",mkfifo(path,0660)==0&&chown(path,(uid_t)-1,603)==0&&chmod(path,0660)==0&&tee_stage(stages,sequence,0,1)==0);}
 else{PIN_CHECK("wait for shared FIFO creation",tee_wait(stages,sequence,0,1)==0);}if(errors)return 1;
 struct stat info;PIN_CHECK("shared FIFO retains type permissions and peer group",lstat(path,&info)==0&&S_ISFIFO(info.st_mode)&&(info.st_mode&0777)==0660&&info.st_gid==603);
 int shared=open(path,(slot?O_RDONLY:O_RDWR)|O_NONBLOCK|O_CLOEXEC);PIN_CHECK("open shared endpoint with private descriptor flag",shared>=0&&fcntl(shared,F_GETFD)==FD_CLOEXEC&&(fcntl(shared,F_GETFL)&O_NONBLOCK));if(errors)return 1;
 if(!slot){
  PIN_CHECK("wait for peer reader",tee_wait(stages,sequence,1,1)==0);
  unsigned char *pages=mmap(NULL,8192,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);PIN_CHECK("allocate source and independent guard page",pages!=MAP_FAILED);if(errors)return 1;
  memcpy(pages,payload,4096);memset(pages+4096,0xa5,4096);struct iovec vector={pages,4096};
  PIN_CHECK("pin complete source page into FIFO",vmsplice(shared,&vector,1,SPLICE_F_NONBLOCK)==4096&&ioctl(shared,FIONREAD,&queued)==0&&queued==4096);
  PIN_CHECK("remove supplying virtual mapping",munmap(pages,4096)==0);
  void *replacement=mmap(pages,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);PIN_CHECK("replace removed mapping at identical address",replacement==pages);if(errors)return 1;
  memset(pages,0x3c,4096);PIN_CHECK("make replacement inaccessible to subsequent reads",mprotect(pages,4096,PROT_NONE)==0);
  unsigned char dirty=0;for(unsigned i=0;i<4096;i++)dirty|=pages[4096+i]^0xa5;PIN_CHECK("second page survives first-page replacement",dirty==0);
  PIN_CHECK("publish detached pinned page",tee_stage(stages,sequence,0,2)==0&&tee_wait(stages,sequence,1,2)==0);
  PIN_CHECK("restore replacement permissions",mprotect(pages,4096,PROT_READ|PROT_WRITE)==0);if(errors)return 1;
  dirty=0;for(unsigned i=0;i<4096;i++)dirty|=(pages[i]^0x3c)|(pages[4096+i]^0xa5);PIN_CHECK("peer reads preserve replacement and adjacent page",dirty==0);
  PIN_CHECK("remove both current mappings after peer drain",munmap(pages,8192)==0);
  PIN_CHECK("shared queue drained original pinned page",ioctl(shared,FIONREAD,&queued)==0&&queued==0);
  PIN_CHECK("close writer and remove source pathname",close(shared)==0&&unlink(path)==0&&tee_stage(stages,sequence,0,3)==0);
 }else{
  PIN_CHECK("create private duplicate queue",pipe2(private_pipe,O_NONBLOCK|O_CLOEXEC)==0);
  PIN_CHECK("publish opened reader and await detached page",tee_stage(stages,sequence,1,1)==0&&tee_wait(stages,sequence,0,2)==0);if(errors)return 1;
  PIN_CHECK("duplicate pinned page without consuming source",tee(shared,private_pipe[1],4096,SPLICE_F_NONBLOCK)==4096&&ioctl(shared,FIONREAD,&queued)==0&&queued==4096);
  struct {uint64_t before;unsigned char bytes[4096];uint64_t after;} target;memset(&target,0x5a,sizeof(target));
  PIN_CHECK("duplicate reads original bytes after source address reuse",read(private_pipe[0],target.bytes,4096)==4096&&!memcmp(target.bytes,payload,4096)&&target.before==UINT64_C(0x5a5a5a5a5a5a5a5a)&&target.after==UINT64_C(0x5a5a5a5a5a5a5a5a));
  memset(&target,0x5a,sizeof(target));PIN_CHECK("partial source read retains original prefix and guards",read(shared,target.bytes,17)==17&&!memcmp(target.bytes,payload,17)&&target.bytes[17]==0x5a&&target.before==UINT64_C(0x5a5a5a5a5a5a5a5a)&&target.after==UINT64_C(0x5a5a5a5a5a5a5a5a));
  PIN_CHECK("source retains only unread suffix",ioctl(shared,FIONREAD,&queued)==0&&queued==4079);
  int memory=memfd_create("pinned-pipe-output",MFD_CLOEXEC);PIN_CHECK("prepare independent destination and position",memory>=0&&ftruncate(memory,4096)==0&&lseek(memory,53,SEEK_SET)==53);if(errors)return 1;
  loff_t offset=17;PIN_CHECK("splice suffix using explicit file offset",splice(shared,NULL,memory,&offset,4096,SPLICE_F_NONBLOCK)==4079&&offset==4096&&lseek(memory,0,SEEK_CUR)==53);
  memset(&target,0x5a,sizeof(target));PIN_CHECK("spliced file retains original suffix and output guards",pread(memory,target.bytes,4096,0)==4096&&!memcmp(target.bytes+17,(unsigned char*)payload+17,4079)&&target.before==UINT64_C(0x5a5a5a5a5a5a5a5a)&&target.after==UINT64_C(0x5a5a5a5a5a5a5a5a));
  unsigned char dirty=0;for(unsigned i=0;i<17;i++)dirty|=target.bytes[i];PIN_CHECK("splice preserves zero file prefix and size",dirty==0&&fstat(memory,&info)==0&&info.st_size==4096);
  errno=0;ssize_t result=read(shared,target.bytes,1);PIN_CHECK("drained FIFO with live writer returns EAGAIN",result==-1&&errno==EAGAIN);
  PIN_CHECK("close duplicate endpoints and file",close(private_pipe[0])==0&&close(private_pipe[1])==0&&close(memory)==0);
  PIN_CHECK("publish complete consumption and await last writer close",tee_stage(stages,sequence,1,2)==0&&tee_wait(stages,sequence,0,3)==0);
  PIN_CHECK("unlinked FIFO reaches EOF and reports hangup",read(shared,target.bytes,1)==0&&endpoint_events(shared,POLLIN)==POLLHUP);
  PIN_CHECK("close surviving unlinked reader",close(shared)==0);
 }
 errno=0;int absent=lstat(path,&info);PIN_CHECK("source pathname remains absent",absent==-1&&errno==ENOENT);
 PIN_CHECK("close shared control",close(stages)==0);
 int source=-1;PIN_CHECK("original queues retain final state",ioctl(copies[0],FIONREAD,&queued)==0&&queued==0&&ioctl(fds[0],FIONREAD,&source)==0&&source==32);
 uint64_t original=wanted(sequence,slot)+530000;PIN_CHECK("original file guards remain unchanged",pread(file,guard,sizeof(guard),0)==sizeof(guard)&&guard[0]==original+101&&guard[1]==original+102&&pread(file,guard,sizeof(guard),128)==sizeof(guard)&&guard[0]==original+101&&guard[1]==original+102);
 PIN_CHECK("original file bytes position and size remain unchanged",pread(file,guard,sizeof(guard),64)==sizeof(guard)&&!memcmp(guard,zero,sizeof(guard))&&lseek(file,0,SEEK_CUR)==256&&fstat(file,&info)==0&&info.st_size==4096);
 PIN_CHECK("original descriptor flags remain unchanged",fcntl(fds[0],F_GETFD)==0&&fcntl(fds[1],F_GETFD)==0&&fcntl(copies[0],F_GETFD)==FD_CLOEXEC&&fcntl(copies[1],F_GETFD)==FD_CLOEXEC);
 char row[320];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%d,%u,%u,4096,4096,17,4079,11,2,%llu\n",sequence,slot,getpid(),parent,getpgrp(),getuid(),child,checks,errors,(unsigned long long)value);
 return lazy_log("/output/pipe-pinned-pages.csv",row,n,sizeof(row))||errors?1:0;
}
#undef PIN_CHECK
int __wrap_main(int argc,char**argv)
{if(argc==2&&!strcmp(argv[1],"--surviving-init"))return retained_pipe_shared_main(argc,argv)||lazy_init_file("/pipe-pinned-stages",1360,NULL,0660)||lazy_init_file("/output/pipe-pinned-pages.csv",0,"sequence,slot,pid,parent,pgrp,uid,child,checks,errors,pinned_bytes,duplicated_bytes,read_bytes,spliced_bytes,empty_errno,missing_errno,value\n",0620);return retained_pipe_shared_main(argc,argv);}
