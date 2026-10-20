// SPDX-License-Identifier: GPL-2.0-only
#define RT_PERMISSION_EXEC retained_permission_exec
#define RT_PERMISSION_MAIN retained_permission_main
#include "../permission-file-views-20261020/reader.c"
#undef RT_PERMISSION_EXEC
#undef RT_PERMISSION_MAIN
#include "state.h"
static struct detached_window*detached_stages(void)
{
 int fd=open("/detached-stages",O_RDWR|O_CLOEXEC);if(fd<0)return MAP_FAILED;
 void*p=mmap(0,8192,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);close(fd);return p;
}
static int detached_row(const char*name,unsigned sequence,unsigned slot,pid_t relative,
                        pid_t oldgroup,pid_t oldsession,struct stat*st,unsigned checks,unsigned errors,int before,int after)
{
 char path[80];snprintf(path,sizeof(path),"/output/detached-%s.csv",name);
 int fd=open(path,O_WRONLY|O_APPEND|O_CLOEXEC);if(fd<0)return -1;
 char row[320];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%d,%d,%d,%llu,%llu,%u,%u,%d,%d\n",sequence,slot,getpid(),getpgrp(),getsid(0),getuid(),relative,oldgroup,oldsession,(unsigned long long)st->st_dev,(unsigned long long)st->st_ino,checks,errors,before,after);
 int bad=n<0||(size_t)n>=sizeof(row)||write(fd,row,n)!=n;if(close(fd))bad=1;return bad?-1:0;
}
#define DETACHED_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"detached seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int detached_writer(char**argv)
{
 unsigned sequence=strtoul(argv[2],0,10),slot=strtoul(argv[3],0,10);
 int fd=strtol(argv[4],0,10);pid_t parent=strtol(argv[5],0,10),oldgroup=strtol(argv[6],0,10),oldsession=strtol(argv[7],0,10);
 if(sequence>=170||slot>=2||fd<0||parent<=0||oldgroup<=0||oldsession<0)return 100;
 unsigned checks=0,errors=0;struct stat st={0};pid_t self=getpid();
 DETACHED_CHECK("new session and group",getpgrp()==self&&getsid(0)==self);
 DETACHED_CHECK("old job control left",oldgroup!=self&&oldsession!=self);
 DETACHED_CHECK("original parent",getppid()==parent);
 DETACHED_CHECK("unprivileged credentials",getuid()!=0&&geteuid()==getuid());
 DETACHED_CHECK("file size",fstat(fd,&st)==0&&st.st_size==4096);
 int before=exec_mappings();DETACHED_CHECK("exec removed old mappings",before==0);
 struct detached_window*all=detached_stages();if(all==MAP_FAILED)return 101;
 struct detached_window*w=all+sequence;
 uint64_t*shared=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
 uint64_t*readonly=mmap(0,4096,PROT_READ,MAP_SHARED,fd,0);
 uint64_t*private=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE,fd,0);
 if(shared==MAP_FAILED||readonly==MAP_FAILED||private==MAP_FAILED)return 102;
 int after=exec_mappings();DETACHED_CHECK("fresh mappings",after==3);
 for(unsigned i=0;i<2;i++)DETACHED_CHECK("fresh private bytes",private[i]==wanted(sequence,i));
 private[slot]=wanted(sequence,slot)+12000;
 atomic_fetch_or(&w->executed,1U<<slot);if(wait_bits(&w->executed,3))return 103;
 shared[slot]=wanted(sequence,slot)+13000;
 atomic_fetch_or(&w->children,1U<<slot);if(wait_bits(&w->children,3))return 104;
 uint64_t file[2]={0};DETACHED_CHECK("shared file read",pread(fd,file,sizeof(file),0)==sizeof(file));
 for(unsigned i=0;i<2;i++){
  DETACHED_CHECK("shared bytes",shared[i]==wanted(sequence,i)+13000);
  DETACHED_CHECK("readonly bytes",readonly[i]==wanted(sequence,i)+13000);
  DETACHED_CHECK("file bytes",file[i]==wanted(sequence,i)+13000);
  DETACHED_CHECK("private bytes",private[i]==wanted(sequence,i)+(i==slot?12000:0));
 }
 if(detached_row("children",sequence,slot,parent,oldgroup,oldsession,&st,checks,errors,before,after))return 105;
 if(munmap(shared,4096)||munmap(readonly,4096)||munmap(private,4096)||munmap(all,8192))return 106;
 return errors?107:0;
}
static int detached_views(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 108;
 unsigned uid=getuid(),slot=2,sequence=0;
 for(unsigned i=0;i<2;i++)if(atomic_load(&control->owner[i])==uid)slot=i;
 if(slot<2)sequence=atomic_load(&control->next[slot])-1;
 if(munmap(control,16384)||slot>=2||sequence>=170)return 109;
 int fd=exec_fd(sequence);struct stat st;if(fd<0||fstat(fd,&st)||st.st_size!=4096)return 110;
 struct detached_window*all=detached_stages();if(all==MAP_FAILED)return 111;
 struct detached_window*w=all+sequence;
 uint64_t*shared=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
 uint64_t*readonly=mmap(0,4096,PROT_READ,MAP_SHARED,fd,0);
 uint64_t*private=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE,fd,0);
 if(shared==MAP_FAILED||readonly==MAP_FAILED||private==MAP_FAILED)return 112;
 shared[slot]=wanted(sequence,slot);atomic_fetch_or(&w->ready,1U<<slot);if(wait_bits(&w->ready,3))return 113;
 private[slot]=wanted(sequence,slot)+11000;atomic_fetch_or(&w->copied,1U<<slot);if(wait_bits(&w->copied,3))return 114;
 pid_t parent=getpid(),oldgroup=getpgrp(),oldsession=getsid(0),child=fork();if(child<0)return 115;
 if(!child){
  if(setsid()!=getpid())_exit(116);
  char sequence_text[16],slot_text[16],fd_text[16],parent_text[16],group_text[16],session_text[16];
  snprintf(sequence_text,sizeof(sequence_text),"%u",sequence);snprintf(slot_text,sizeof(slot_text),"%u",slot);
  snprintf(fd_text,sizeof(fd_text),"%d",fd);snprintf(parent_text,sizeof(parent_text),"%d",parent);
  snprintf(group_text,sizeof(group_text),"%d",oldgroup);snprintf(session_text,sizeof(session_text),"%d",oldsession);
  execl("/shared-test","shared-test","--detached-writer",sequence_text,slot_text,fd_text,parent_text,group_text,session_text,(char*)0);_exit(117);
 }
 unsigned checks=0,errors=0;int status=-1;struct stat now;uint64_t file[2]={0};
 DETACHED_CHECK("session child drained",waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0);
 DETACHED_CHECK("retained size",fstat(fd,&now)==0&&now.st_size==4096);
 DETACHED_CHECK("retained file read",pread(fd,file,sizeof(file),0)==sizeof(file));
 for(unsigned i=0;i<2;i++){
  DETACHED_CHECK("parent shared bytes",shared[i]==wanted(sequence,i)+13000);
  DETACHED_CHECK("parent readonly bytes",readonly[i]==wanted(sequence,i)+13000);
  DETACHED_CHECK("parent file bytes",file[i]==wanted(sequence,i)+13000);
  DETACHED_CHECK("parent private bytes",private[i]==wanted(sequence,i)+(i==slot?11000:0));
 }
 atomic_fetch_or(&w->checked,1U<<slot);if(wait_bits(&w->checked,3))return 118;
 shared[slot]=wanted(sequence,slot)+15000;atomic_fetch_or(&w->dirty,1U<<slot);if(wait_bits(&w->dirty,3))return 119;
 DETACHED_CHECK("refilled file read",pread(fd,file,sizeof(file),0)==sizeof(file));
 for(unsigned i=0;i<2;i++){
  DETACHED_CHECK("parent shared refill",shared[i]==wanted(sequence,i)+15000);
  DETACHED_CHECK("parent readonly refill",readonly[i]==wanted(sequence,i)+15000);
  DETACHED_CHECK("parent file refill",file[i]==wanted(sequence,i)+15000);
  DETACHED_CHECK("parent private retained",private[i]==wanted(sequence,i)+(i==slot?11000:0));
 }
 if(detached_row("parents",sequence,slot,child,oldgroup,oldsession,&st,checks,errors,-1,-1))return 120;
 if(munmap(shared,4096)||munmap(readonly,4096)||munmap(private,4096))return 121;
 atomic_fetch_or(&w->finished,1U<<slot);if(wait_bits(&w->finished,3))return 122;
 if(munmap(all,8192))return 123;return errors?124:0;
}
#undef DETACHED_CHECK
static int audit_detached(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 125;
 unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;
 if(munmap(control,16384))return 126;
 struct detached_window*all=detached_stages();if(all==MAP_FAILED)return 127;
 for(unsigned i=0;i<170;i++){
  unsigned expected=i<count?3:0;
  errors+=atomic_load(&all[i].ready)!=expected;errors+=atomic_load(&all[i].copied)!=expected;
  errors+=atomic_load(&all[i].executed)!=expected;errors+=atomic_load(&all[i].children)!=expected;
  errors+=atomic_load(&all[i].checked)!=expected;errors+=atomic_load(&all[i].dirty)!=expected;
  errors+=atomic_load(&all[i].finished)!=expected;
 }
 printf("windows,participants,stages,errors\n%u,4,7,%d\n",count,errors);
 if(munmap(all,8192))return 128;return errors?129:0;
}
#ifndef RT_DETACHED_EXEC
#define RT_DETACHED_EXEC __wrap_execv
#endif
int RT_DETACHED_EXEC(const char*path,char*const argv[])
{if(getenv("RT_PAGE_READER")){int error=detached_views();if(error)_exit(error);}return retained_permission_exec(path,argv);}
#ifndef RT_DETACHED_MAIN
#define RT_DETACHED_MAIN __wrap_main
#endif
int RT_DETACHED_MAIN(int argc,char**argv)
{if(argc==8&&!strcmp(argv[1],"--detached-writer"))return detached_writer(argv);return argc==2&&!strcmp(argv[1],"--detached-audit")?audit_detached():retained_permission_main(argc,argv);}
