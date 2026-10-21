// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
static int pipe_fault(unsigned,unsigned,int,int,int*,int*,int);
#define RT_PIPE_VECTOR_AFTER pipe_fault
#define RT_PIPE_VECTOR_MAIN retained_pipe_vector_main
#include "../pipe-vector-views-20261021/reader.c"
#undef RT_PIPE_VECTOR_MAIN
static unsigned char fault_page[4096]__attribute__((aligned(4096)));
static uint64_t fault_source[512]__attribute__((aligned(4096)));
#define FAULT_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"pipe fault seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
#ifndef RT_PIPE_FAULT_AFTER
#define RT_PIPE_FAULT_AFTER(sequence,slot,parent,child,fds,copies,file) 0
#endif
static int pipe_fault(unsigned sequence,unsigned slot,int parent,int child,int*fds,int*copies,int file)
{
 unsigned checks=0,errors=0;uint64_t value=wanted(sequence,slot)+530000,expected[4],prefix[2],drained[4]={0},page[512],guards[2]={0},zero[4]={0};int source=-1,destination=-1;
 for(unsigned i=0;i<4;i++)expected[i]=value+i;for(unsigned i=0;i<512;i++)fault_source[i]=value+770000+i;
 FAULT_CHECK("protected page is aligned and initially zero",(uintptr_t)fault_page%4096==0&&fault_page[0]==0&&fault_page[4095]==0);
 FAULT_CHECK("make private BSS page inaccessible",mprotect(fault_page,sizeof(fault_page),PROT_NONE)==0);if(errors)return 1;
 FAULT_CHECK("duplicate complete original payload",tee(fds[0],copies[1],32,SPLICE_F_NONBLOCK)==32);
 memset(prefix,0x5a,sizeof(prefix));struct iovec first_bad[2]={{fault_page,16},{prefix,16}};errno=0;ssize_t result=readv(copies[0],first_bad,2);int read_error=errno;
 FAULT_CHECK("fault in first vector returns EFAULT",result==-1&&read_error==EFAULT);
 FAULT_CHECK("first-vector fault leaves valid target untouched",prefix[0]==UINT64_C(0x5a5a5a5a5a5a5a5a)&&prefix[1]==UINT64_C(0x5a5a5a5a5a5a5a5a));
 FAULT_CHECK("first-vector fault consumes no queued bytes",ioctl(copies[0],FIONREAD,&destination)==0&&destination==32&&ioctl(fds[0],FIONREAD,&source)==0&&source==32);
 struct iovec later_bad[2]={{prefix,16},{fault_page,16}};errno=0;result=readv(copies[0],later_bad,2);int prefix_error=errno;FAULT_CHECK("fault within one pipe buffer returns EFAULT",result==-1&&prefix_error==EFAULT);
 FAULT_CHECK("partial scatter prefix retains ordered words",prefix[0]==expected[0]&&prefix[1]==expected[1]);FAULT_CHECK("faulted kernel buffer remains wholly queued",ioctl(copies[0],FIONREAD,&destination)==0&&destination==32);
 FAULT_CHECK("read retained complete payload",read(copies[0],drained,sizeof(drained))==sizeof(drained));FAULT_CHECK("retained payload includes copied prefix again",!memcmp(drained,expected,sizeof(drained)));
 struct iovec write_bad[2]={{fault_page,16},{expected,16}};errno=0;result=writev(copies[1],write_bad,2);int write_error=errno;FAULT_CHECK("fault in first gather vector returns EFAULT",result==-1&&write_error==EFAULT);FAULT_CHECK("failed gather leaves destination empty",ioctl(copies[0],FIONREAD,&destination)==0&&destination==0);
 struct iovec large[2]={{fault_source,4096},{fault_page,4096}};result=writev(copies[1],large,2);FAULT_CHECK("later gather fault returns one committed page",result==4096);FAULT_CHECK("large gather queues only complete first page",ioctl(copies[0],FIONREAD,&destination)==0&&destination==4096);
 FAULT_CHECK("append second kernel buffer from original payload",tee(fds[0],copies[1],32,SPLICE_F_NONBLOCK)==32);struct iovec across[2]={{page,sizeof(page)},{fault_page,32}};result=readv(copies[0],across,2);FAULT_CHECK("later kernel buffer fault returns committed first page",result==4096);FAULT_CHECK("committed page preserves every word",!memcmp(page,fault_source,sizeof(page)));FAULT_CHECK("fault leaves second kernel buffer queued",ioctl(copies[0],FIONREAD,&destination)==0&&destination==32);FAULT_CHECK("drain unchanged second kernel buffer",read(copies[0],drained,sizeof(drained))==sizeof(drained)&&!memcmp(drained,expected,sizeof(drained)));
 FAULT_CHECK("restore protected BSS page",mprotect(fault_page,sizeof(fault_page),PROT_READ|PROT_WRITE)==0);if(errors)return 1;
 unsigned char changed=0;for(unsigned i=0;i<4096;i++)changed|=fault_page[i];FAULT_CHECK("faulting copies leave inaccessible page untouched",changed==0);
 FAULT_CHECK("both queues retain original final state",ioctl(copies[0],FIONREAD,&destination)==0&&destination==0&&ioctl(fds[0],FIONREAD,&source)==0&&source==32);
 FAULT_CHECK("file guards remain unchanged",pread(file,guards,sizeof(guards),0)==sizeof(guards)&&guards[0]==value+101&&guards[1]==value+102&&pread(file,guards,sizeof(guards),128)==sizeof(guards)&&guards[0]==value+101&&guards[1]==value+102);
 struct stat info;FAULT_CHECK("file bytes current offset and size remain unchanged",pread(file,expected,sizeof(expected),64)==sizeof(expected)&&!memcmp(expected,zero,sizeof(expected))&&lseek(file,0,SEEK_CUR)==256&&fstat(file,&info)==0&&info.st_size==4096);
 FAULT_CHECK("descriptor flags and blocking status remain unchanged",fcntl(fds[0],F_GETFD)==0&&fcntl(fds[1],F_GETFD)==0&&(fcntl(fds[0],F_GETFL)&O_NONBLOCK)==0&&fcntl(copies[0],F_GETFD)==FD_CLOEXEC&&fcntl(copies[1],F_GETFD)==FD_CLOEXEC);
 if(RT_PIPE_FAULT_AFTER(sequence,slot,parent,child,fds,copies,file))return 1;
 char row[320];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%d,%u,%u,%d,%d,16,4096,%d,4096,%llu\n",sequence,slot,getpid(),parent,getpgrp(),getuid(),child,checks,errors,read_error,prefix_error,write_error,(unsigned long long)value);return lazy_log("/output/pipe-fault.csv",row,n,sizeof(row))||errors?1:0;
}
#undef FAULT_CHECK
#ifndef RT_PIPE_FAULT_MAIN
#define RT_PIPE_FAULT_MAIN __wrap_main
#endif
int RT_PIPE_FAULT_MAIN(int argc,char**argv)
{if(argc==2&&!strcmp(argv[1],"--surviving-init"))return retained_pipe_vector_main(argc,argv)||lazy_init_file("/output/pipe-fault.csv",0,"sequence,slot,pid,parent,pgrp,uid,child,checks,errors,read_fault_errno,read_prefix_fault_errno,prefix_visible,read_partial,write_fault_errno,write_partial,value\n",0620);return retained_pipe_vector_main(argc,argv);}
