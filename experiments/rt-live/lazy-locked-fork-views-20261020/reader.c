// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdint.h>
static int lazy_locked(uint64_t**,uint64_t**,uint64_t*,uint64_t*,unsigned,unsigned);
#define RT_LOCKGROW_AFTER lazy_locked
#define RT_LOCKGROW_MAIN retained_lockgrow_main
#include "../grown-locked-views-20261020/reader.c"
#undef RT_LOCKGROW_AFTER
#undef RT_LOCKGROW_MAIN
#include "state.h"
#ifndef RT_LAZYFORK_AFTER
#define RT_LAZYFORK_AFTER(source,moved,oldshared,newshared,sequence,slot) 0
#endif
static int residents(void*p){unsigned char v[3]={0};if(mincore(p,12288,v))return -1;return !!(v[0]&1)+!!(v[1]&1)+!!(v[2]&1);}
static int lazy_log(const char*path,const char*row,int n,size_t capacity)
{int fd=open(path,O_WRONLY|O_APPEND|O_CLOEXEC);return fd<0||n<0||(size_t)n>=capacity||write(fd,row,n)!=n||close(fd);}
#define LAZY_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"lazyfork seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int lazy_child(char*shared,char*copy,unsigned sequence,unsigned slot)
{
 unsigned checks=0,errors=0;long before=locked_kb();LAZY_CHECK("fork child inherits no locks",before==0);
 uint64_t*scratch=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);LAZY_CHECK("child anonymous map",scratch!=MAP_FAILED);if(scratch==MAP_FAILED)return 1;
 LAZY_CHECK("child anonymous page initially zero",scratch[0]==0);scratch[0]=wanted(sequence,slot);LAZY_CHECK("release child anonymous page",munmap(scratch,4096)==0);
 ((uint64_t*)(copy+8192))[slot]=wanted(sequence,slot)+220000;((uint64_t*)(shared+4096))[slot]=wanted(sequence,slot)+221000;
 for(unsigned j=0;j<2;j++){
  LAZY_CHECK("child private first page inherited",((uint64_t*)copy)[j]==wanted(sequence,j)+(j==slot?211000:210000));
  LAZY_CHECK("child private middle page inherited",((uint64_t*)(copy+4096))[j]==(j==slot?wanted(sequence,j)+216000:0));
  LAZY_CHECK("child private last page independent",((uint64_t*)(copy+8192))[j]==(j==slot?wanted(sequence,j)+220000:0));
  LAZY_CHECK("child shared first page inherited",((uint64_t*)shared)[j]==wanted(sequence,j)+210000);
 }
 long after=locked_kb();LAZY_CHECK("child faults do not inherit lazy locks",after==0);
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%u,%u,%ld,%ld\n",sequence,slot,getpid(),getppid(),getpgrp(),getuid(),checks,errors,before,after);
 return lazy_log("/output/lazyfork-children.csv",row,n,sizeof(row))||errors?1:0;
}
static int lazy_locked(uint64_t**source,uint64_t**moved,uint64_t*oldshared,uint64_t*newshared,unsigned sequence,unsigned slot)
{
 int fd=open("/lazyfork-stages",O_RDWR|O_CLOEXEC);if(fd<0)return 1;
 struct lazyfork_window*all=mmap(0,8192,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(all==MAP_FAILED)return 1;struct lazyfork_window*w=all+sequence;
 off_t offset=8192+(off_t)sequence*12288;
 char*shared=mmap(0,12288,PROT_READ|PROT_WRITE,MAP_SHARED,fd,offset),*copy=mmap(0,12288,PROT_READ|PROT_WRITE,MAP_PRIVATE,fd,offset);if(shared==MAP_FAILED||copy==MAP_FAILED)return 1;
 unsigned checks=0,errors=0;long before=locked_kb();LAZY_CHECK("original locks",before==8);
 ((uint64_t*)shared)[slot]=wanted(sequence,slot)+210000;
 atomic_fetch_or(&w->ready,1U<<slot);if(wait_bits(&w->ready,3))return 1;
 for(unsigned j=0;j<2;j++)LAZY_CHECK("shared first page initialized",((uint64_t*)shared)[j]==wanted(sequence,j)+210000);
 ((uint64_t*)copy)[slot]=wanted(sequence,slot)+211000;((uint64_t*)(copy+4096))[slot]=wanted(sequence,slot)+216000;
 atomic_fetch_or(&w->copied,1U<<slot);if(wait_bits(&w->copied,3))return 1;
 int shared_before=residents(shared),private_before=residents(copy);LAZY_CHECK("residency queries succeed",shared_before>=0&&private_before>=0);
 errno=0;int result=syscall(SYS_mlock2,shared,12288,8),saved=errno;LAZY_CHECK("unknown lazy lock flag refused",result==-1&&saved==EINVAL);LAZY_CHECK("refused lock preserves accounting",locked_kb()==before);
 LAZY_CHECK("lazy lock shared extent",syscall(SYS_mlock2,shared,12288,MLOCK_ONFAULT)==0);LAZY_CHECK("lazy lock private extent",syscall(SYS_mlock2,copy,12288,MLOCK_ONFAULT)==0);
 LAZY_CHECK("lazy lock charges all six pages",locked_kb()==before+24);
 int shared_locked=residents(shared),private_locked=residents(copy);LAZY_CHECK("lazy shared lock adds no resident pages",shared_locked==shared_before);LAZY_CHECK("lazy private lock adds no resident pages",private_locked==private_before);
 atomic_fetch_or(&w->locked,1U<<slot);if(wait_bits(&w->locked,3))return 1;
 pid_t child=fork();LAZY_CHECK("fork lazy views",child>=0);if(child<0)return 1;if(!child)_exit(lazy_child(shared,copy,sequence,slot));
 int status=-1;LAZY_CHECK("drain lazy child",waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0);
 LAZY_CHECK("parent retains lazy locks after child exit",locked_kb()==before+24);
 atomic_fetch_or(&w->child_done,1U<<slot);if(wait_bits(&w->child_done,3))return 1;
 for(unsigned j=0;j<2;j++){
  LAZY_CHECK("child shared writes cross groups",((uint64_t*)(shared+4096))[j]==wanted(sequence,j)+221000);
  LAZY_CHECK("child last-page writes stay private",((uint64_t*)(copy+8192))[j]==0);
  LAZY_CHECK("parent private middle page preserved",((uint64_t*)(copy+4096))[j]==(j==slot?wanted(sequence,j)+216000:0));
 }
 ((uint64_t*)(copy+8192))[slot]=wanted(sequence,slot)+222000;
 atomic_fetch_or(&w->private_written,1U<<slot);if(wait_bits(&w->private_written,3))return 1;
 ((uint64_t*)(shared+8192))[slot]=wanted(sequence,slot)+223000;
 atomic_fetch_or(&w->shared_written,1U<<slot);if(wait_bits(&w->shared_written,3))return 1;
 for(unsigned j=0;j<2;j++){
  LAZY_CHECK("parent shared last-page writes cross groups",((uint64_t*)(shared+8192))[j]==wanted(sequence,j)+223000);
  LAZY_CHECK("parent private last-page copy independent",((uint64_t*)(copy+8192))[j]==(j==slot?wanted(sequence,j)+222000:0));
  LAZY_CHECK("parent private first page preserved",((uint64_t*)copy)[j]==wanted(sequence,j)+(j==slot?211000:210000));
  LAZY_CHECK("old component state preserved",source[0][j]==wanted(sequence,j)+43000&&oldshared[j]==wanted(sequence,j)+43000&&moved[0][j]==wanted(sequence,j)+43000);
  LAZY_CHECK("new component state preserved",source[1][j]==wanted(sequence,j)+53000&&newshared[j]==wanted(sequence,j)+53000&&moved[1][j]==wanted(sequence,j)+53000);
 }
 for(unsigned page=0;page<3;page++){
  errno=0;result=msync(shared+4096*page,4096,MS_SYNC|MS_INVALIDATE);saved=errno;LAZY_CHECK("shared lazy lock prevents invalidation",result==-1&&saved==EBUSY);
  errno=0;result=msync(copy+4096*page,4096,MS_SYNC|MS_INVALIDATE);saved=errno;LAZY_CHECK("private lazy lock prevents invalidation",result==-1&&saved==EBUSY);
 }
 LAZY_CHECK("unlock shared middle page",munlock(shared+4096,4096)==0);LAZY_CHECK("one lazy charge removed",locked_kb()==before+20);LAZY_CHECK("shared middle invalidation succeeds",msync(shared+4096,4096,MS_SYNC|MS_INVALIDATE)==0);
 LAZY_CHECK("unlock private last page",munlock(copy+8192,4096)==0);LAZY_CHECK("two lazy charges removed",locked_kb()==before+16);LAZY_CHECK("private last-page invalidation succeeds",msync(copy+8192,4096,MS_SYNC|MS_INVALIDATE)==0);
 LAZY_CHECK("release shared lazy extent",munmap(shared,12288)==0);LAZY_CHECK("only private lazy charges remain",locked_kb()==before+8);LAZY_CHECK("release private lazy extent",munmap(copy,12288)==0);
 long after=locked_kb();LAZY_CHECK("original accounting restored",after==before);
 atomic_fetch_or(&w->restored,1U<<slot);if(wait_bits(&w->restored,3))return 1;LAZY_CHECK("close temporary descriptor",close(fd)==0);
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%u,%u,%ld,%ld,%d,%d,%d,%d\n",sequence,slot,getpid(),child,getpgrp(),getuid(),checks,errors,before,after,shared_before,shared_locked,private_before,private_locked);
 if(lazy_log("/output/lazyfork-parents.csv",row,n,sizeof(row))||munmap(all,8192))return 1;return errors?1:RT_LAZYFORK_AFTER(source,moved,oldshared,newshared,sequence,slot);
}
#undef LAZY_CHECK
static int lazy_init_file(const char*path,off_t length,const char*header,mode_t mode)
{int fd=open(path,O_CREAT|O_TRUNC|O_RDWR|O_CLOEXEC,0600);if(fd<0)return 1;size_t n=header?strlen(header):0;return ftruncate(fd,length)||fchown(fd,0,603)||fchmod(fd,mode)||(n&&write(fd,header,n)!=(ssize_t)n)||close(fd);}
static int lazy_init(void)
{return lazy_init_file("/lazyfork-stages",2097152,0,0660)||lazy_init_file("/output/lazyfork-parents.csv",0,"sequence,slot,pid,child,pgrp,uid,checks,errors,before_kb,after_kb,shared_before,shared_locked,private_before,private_locked\n",0620)||lazy_init_file("/output/lazyfork-children.csv",0,"sequence,slot,pid,ppid,pgrp,uid,checks,errors,before_kb,after_kb\n",0620);}
static int audit_lazy(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 1;unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;if(munmap(control,16384))return 1;
 int fd=open("/lazyfork-stages",O_RDWR|O_CLOEXEC);if(fd<0)return 1;struct lazyfork_window*all=mmap(0,8192,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(all==MAP_FAILED||close(fd))return 1;
 for(unsigned i=0;i<170;i++){unsigned expected=i<count?3:0;errors+=atomic_load(&all[i].ready)!=expected;errors+=atomic_load(&all[i].copied)!=expected;errors+=atomic_load(&all[i].locked)!=expected;errors+=atomic_load(&all[i].child_done)!=expected;errors+=atomic_load(&all[i].private_written)!=expected;errors+=atomic_load(&all[i].shared_written)!=expected;errors+=atomic_load(&all[i].restored)!=expected;}
 printf("windows,participants,stages,errors\n%u,2,7,%d\n",count,errors);if(munmap(all,8192))return 1;return errors?1:0;
}
#ifndef RT_LAZYFORK_MAIN
#define RT_LAZYFORK_MAIN __wrap_main
#endif
int RT_LAZYFORK_MAIN(int argc,char**argv)
{if(argc==2&&!strcmp(argv[1],"--lazyfork-init"))return lazy_init();if(argc==2&&!strcmp(argv[1],"--lazyfork-audit"))return audit_lazy();return retained_lockgrow_main(argc,argv);}
