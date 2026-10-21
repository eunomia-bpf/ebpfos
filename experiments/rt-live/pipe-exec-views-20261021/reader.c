// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
struct pipe_flags_context;
static int pipe_exec_prepare(unsigned,unsigned,int,int*),pipe_exec_child(unsigned,unsigned,int,unsigned),pipe_exec_parent(unsigned,unsigned,int,int,int*,struct pipe_flags_context*);
#define RT_PIPE_FLAGS_CHILD_PREPARE pipe_exec_prepare
#define RT_PIPE_FLAGS_CHILD_AFTER pipe_exec_child
#define RT_PIPE_FLAGS_PARENT_AFTER pipe_exec_parent
#define RT_PIPE_FLAGS_MAIN retained_pipe_flags_main
#include "../pipe-flags-views-20261021/reader.c"
#undef RT_PIPE_FLAGS_MAIN
static struct {int read,write,read_copy,write_copy;} pipe_exec_fds;
#define PIPE_EXEC_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"pipe exec seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int pipe_exec_closed(int fd){errno=0;int rc=fcntl(fd,F_GETFD);return rc==-1&&errno==EBADF;}
static int pipe_exec_log(const char*phase,unsigned sequence,unsigned slot,pid_t parent,pid_t child,int read_fd,int write_fd,int read_copy,int write_copy,unsigned checks,unsigned errors,uint64_t value)
{char row[384];int n=snprintf(row,sizeof(row),"%s,%u,%u,%d,%d,%d,%u,%d,%d,%d,%d,%d,%u,%u,%llu\n",phase,sequence,slot,getpid(),parent,getpgrp(),getuid(),child,read_fd,write_fd,read_copy,write_copy,checks,errors,(unsigned long long)value);return lazy_log("/output/pipe-exec.csv",row,n,sizeof(row))||errors?1:0;}
static int pipe_exec_prepare(unsigned sequence,unsigned slot,int parent,int*fds)
{
 unsigned checks=0,errors=0;pipe_exec_fds.read=fds[0];pipe_exec_fds.write=fds[1];pipe_exec_fds.read_copy=fcntl(fds[0],F_DUPFD_CLOEXEC,0);PIPE_EXEC_CHECK("duplicate read side with close-on-exec",pipe_exec_fds.read_copy>=0);pipe_exec_fds.write_copy=fcntl(fds[1],F_DUPFD,0);PIPE_EXEC_CHECK("duplicate write side without close-on-exec",pipe_exec_fds.write_copy>=0);
 PIPE_EXEC_CHECK("duplicate descriptor flags are distinct",fcntl(pipe_exec_fds.read_copy,F_GETFD)==FD_CLOEXEC&&fcntl(pipe_exec_fds.write_copy,F_GETFD)==0);
 PIPE_EXEC_CHECK("read copy sees restored blocking status",(fcntl(pipe_exec_fds.read_copy,F_GETFL)&O_NONBLOCK)==0);
 struct stat read_info,write_info;PIPE_EXEC_CHECK("duplicates refer to the same pipe",fstat(pipe_exec_fds.read_copy,&read_info)==0&&fstat(pipe_exec_fds.write_copy,&write_info)==0&&S_ISFIFO(read_info.st_mode)&&S_ISFIFO(write_info.st_mode)&&read_info.st_ino==write_info.st_ino);
 PIPE_EXEC_CHECK("duplicate numbers differ from original descriptors",pipe_exec_fds.read_copy!=fds[0]&&pipe_exec_fds.read_copy!=fds[1]&&pipe_exec_fds.write_copy!=fds[0]&&pipe_exec_fds.write_copy!=fds[1]&&pipe_exec_fds.read_copy!=pipe_exec_fds.write_copy);
 return pipe_exec_log("before",sequence,slot,parent,0,fds[0],fds[1],pipe_exec_fds.read_copy,pipe_exec_fds.write_copy,checks,errors,wanted(sequence,slot)+530000);
}
static int pipe_exec_child(unsigned sequence,unsigned slot,int parent,unsigned uid)
{
 char seq[24],part[24],ppid[24],pid[24],user[24],rd[24],wr[24],rdcopy[24],wrcopy[24];snprintf(seq,sizeof(seq),"%u",sequence);snprintf(part,sizeof(part),"%u",slot);snprintf(ppid,sizeof(ppid),"%d",parent);snprintf(pid,sizeof(pid),"%d",getpid());snprintf(user,sizeof(user),"%u",uid);snprintf(rd,sizeof(rd),"%d",pipe_exec_fds.read);snprintf(wr,sizeof(wr),"%d",pipe_exec_fds.write);snprintf(rdcopy,sizeof(rdcopy),"%d",pipe_exec_fds.read_copy);snprintf(wrcopy,sizeof(wrcopy),"%d",pipe_exec_fds.write_copy);char*args[]={"/shared-test","--pipe-exec-child",seq,part,ppid,pid,user,rd,wr,rdcopy,wrcopy,0};syscall(SYS_execve,args[0],args,environ);perror("pipe child exec");return 127;
}
static int pipe_exec_after(unsigned sequence,unsigned slot,pid_t parent,pid_t pid,uid_t uid,int rd,int wr,int rd_copy,int wr_copy)
{
 unsigned checks=0,errors=0;PIPE_EXEC_CHECK("exec retains child identity and original credentials",getpid()==pid&&getppid()==parent&&getuid()==uid);PIPE_EXEC_CHECK("exec retains independent process group",getpgrp()==pid);
 PIPE_EXEC_CHECK("new image starts with fresh descriptor bookkeeping",pipe_exec_fds.read==0&&pipe_exec_fds.write==0&&pipe_exec_fds.read_copy==0&&pipe_exec_fds.write_copy==0);
 PIPE_EXEC_CHECK("old read descriptor was closed before exec",pipe_exec_closed(rd));PIPE_EXEC_CHECK("old write descriptor was closed before exec",pipe_exec_closed(wr));PIPE_EXEC_CHECK("exec closes only marked duplicate",pipe_exec_closed(rd_copy));PIPE_EXEC_CHECK("exec retains unmarked write duplicate",fcntl(wr_copy,F_GETFD)==0);
 struct stat info;PIPE_EXEC_CHECK("retained duplicate still refers to pipe",fstat(wr_copy,&info)==0&&S_ISFIFO(info.st_mode));
 void*page=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);PIPE_EXEC_CHECK("map new-image private page",page!=MAP_FAILED);uint64_t value=wanted(sequence,slot)+530000;
 if(page!=MAP_FAILED){volatile uint64_t*p=page;p[0]=value;p[511]=value+37;PIPE_EXEC_CHECK("new-image private data is usable",p[0]==value&&p[511]==value+37);uint64_t words[4];for(unsigned i=0;i<4;i++)words[i]=p[0]+i;PIPE_EXEC_CHECK("retained writer sends new-image payload",write(wr_copy,words,sizeof(words))==sizeof(words));PIPE_EXEC_CHECK("remove new-image page",munmap(page,4096)==0);}
 PIPE_EXEC_CHECK("close retained writer after payload",close(wr_copy)==0);PIPE_EXEC_CHECK("retained writer is now closed",pipe_exec_closed(wr_copy));return pipe_exec_log("after",sequence,slot,parent,0,rd,wr,rd_copy,wr_copy,checks,errors,value);
}
#ifndef RT_PIPE_EXEC_TRANSFER
#define RT_PIPE_EXEC_TRANSFER(sequence,slot,parent,child,fds) 0
#endif
static int pipe_exec_parent(unsigned sequence,unsigned slot,int parent,int child,int*fds,struct pipe_flags_context*c)
{
 unsigned checks=0,errors=0;PIPE_EXEC_CHECK("child exec leaves parent descriptor flags unchanged",fcntl(fds[0],F_GETFD)==0&&fcntl(fds[1],F_GETFD)==0);PIPE_EXEC_CHECK("child exec leaves shared blocking status restored",(fcntl(fds[0],F_GETFL)&O_NONBLOCK)==0);
 struct pollfd ready={.fd=fds[0],.events=POLLIN};int available=poll(&ready,1,0);PIPE_EXEC_CHECK("new-image payload reaches parent pipe",available==1&&(ready.revents&POLLIN));if(available!=1)return 1;
 if(RT_PIPE_EXEC_TRANSFER(sequence,slot,parent,child,fds))return 1;
 uint64_t words[4];PIPE_EXEC_CHECK("read complete new-image payload",read(fds[0],words,sizeof(words))==sizeof(words));for(unsigned i=0;i<4;i++)PIPE_EXEC_CHECK("new-image words preserve order and value",words[i]==wanted(sequence,slot)+530000+i);
 PIPE_EXEC_CHECK("exec does not change old shared mapped value",c->value==wanted(sequence,slot)+523000);return pipe_exec_log("parent",sequence,slot,parent,child,fds[0],fds[1],-1,-1,checks,errors,words[0]);
}
#undef PIPE_EXEC_CHECK
#ifndef RT_PIPE_EXEC_MAIN
#define RT_PIPE_EXEC_MAIN __wrap_main
#endif
int RT_PIPE_EXEC_MAIN(int argc,char**argv)
{if(argc==11&&!strcmp(argv[1],"--pipe-exec-child"))return pipe_exec_after(strtoul(argv[2],0,10),strtoul(argv[3],0,10),strtoul(argv[4],0,10),strtoul(argv[5],0,10),strtoul(argv[6],0,10),strtol(argv[7],0,10),strtol(argv[8],0,10),strtol(argv[9],0,10),strtol(argv[10],0,10));if(argc==2&&!strcmp(argv[1],"--surviving-init"))return retained_pipe_flags_main(argc,argv)||lazy_init_file("/output/pipe-exec.csv",0,"phase,sequence,slot,pid,parent,pgrp,uid,child,read_fd,write_fd,read_copy,write_copy,checks,errors,value\n",0620);return retained_pipe_flags_main(argc,argv);}
