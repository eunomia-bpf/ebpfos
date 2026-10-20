// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdint.h>
static int exec_locked(uint64_t**,uint64_t**,uint64_t*,uint64_t*,unsigned,unsigned);
#define RT_LOCKFORK_AFTER exec_locked
#define RT_LOCKFORK_MAIN retained_lockfork_main
#include "../forked-locked-views-20261020/reader.c"
#undef RT_LOCKFORK_AFTER
#undef RT_LOCKFORK_MAIN
#include <sys/sysmacros.h>
#include <sys/syscall.h>
#include "state.h"
static struct lockexec_window*lockexec_stages(void)
{
 int fd=open("/lockexec-stages",O_RDWR|O_CLOEXEC);if(fd<0)return MAP_FAILED;
 void*p=mmap(0,8192,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);close(fd);return p;
}
static int map_refs(dev_t device,unsigned long long oldino,unsigned long long newino,unsigned*old,unsigned*new)
{
 FILE*f=fopen("/proc/self/maps","r");if(!f)return -1;char line[512];*old=*new=0;
 while(fgets(line,sizeof(line),f)){
  unsigned long start,end,offset;unsigned maj,min;unsigned long long ino;char mode[8];
  if(sscanf(line,"%lx-%lx %7s %lx %x:%x %llu",&start,&end,mode,&offset,&maj,&min,&ino)==7&&makedev(maj,min)==device){*old+=ino==oldino;*new+=ino==newino;}
 }
 int failed=ferror(f);if(fclose(f)||failed)return -1;return 0;
}
#define LOCKEXEC_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"lockexec seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int exec_child(int argc,char**argv)
{
 if(argc!=9)return 1;unsigned long long numbers[7];
 for(unsigned i=0;i<7;i++){char*end=0;errno=0;numbers[i]=strtoull(argv[i+2],&end,10);if(errno||!*argv[i+2]||*end)return 1;}
 unsigned sequence=numbers[0],slot=numbers[1];if(numbers[0]>=170||numbers[1]>=2)return 1;
 int ready=numbers[5],release=numbers[6];unsigned checks=0,errors=0,oldrefs=0,newrefs=0;
 long before=locked_kb();LOCKEXEC_CHECK("exec releases child page locks",before==0);
 LOCKEXEC_CHECK("exec preserves unprivileged credentials",getuid()!=0&&geteuid()==getuid());
 if(map_refs(numbers[2],numbers[3],numbers[4],&oldrefs,&newrefs))return 1;
 LOCKEXEC_CHECK("exec drops old file mappings",oldrefs==0);LOCKEXEC_CHECK("exec drops new file mappings",newrefs==0);
 struct lockexec_window*all=lockexec_stages();LOCKEXEC_CHECK("new shared mapping after exec",all!=MAP_FAILED);if(all==MAP_FAILED)return 1;
 struct lockexec_window*w=all+sequence;uint64_t*temporary=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 LOCKEXEC_CHECK("new private mapping after exec",temporary!=MAP_FAILED);if(temporary==MAP_FAILED)return 1;
 temporary[0]=wanted(sequence,slot);LOCKEXEC_CHECK("new mapping contents",temporary[0]==wanted(sequence,slot));
 w->values[slot]=wanted(sequence,slot)+127000;atomic_fetch_or(&w->written,1U<<slot);if(wait_bits(&w->written,3))return 1;
 for(unsigned j=0;j<2;j++)LOCKEXEC_CHECK("exec children share new state",w->values[j]==wanted(sequence,j)+127000);
 char byte='r';if(write(ready,&byte,1)!=1||close(ready))return 1;int received=read(release,&byte,1);if(close(release))return 1;
 LOCKEXEC_CHECK("parent release after exec",received==1&&byte=='g');w->values[slot]=0;
 long after=locked_kb();LOCKEXEC_CHECK("new mappings remain unlocked",after==0);
 LOCKEXEC_CHECK("private unmap after exec",munmap(temporary,4096)==0);LOCKEXEC_CHECK("shared unmap after exec",munmap(all,8192)==0);
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%u,%u,%ld,%ld,%u,%u\n",sequence,slot,getpid(),getppid(),getpgrp(),getuid(),checks,errors,before,after,oldrefs,newrefs);
 int log=open("/output/lockexec-after.csv",O_WRONLY|O_APPEND|O_CLOEXEC);if(log<0||n<0||(size_t)n>=sizeof(row)||write(log,row,n)!=n||close(log))return 1;return errors?1:0;
}
static void before_exec(uint64_t**source,uint64_t**moved,unsigned sequence,unsigned slot,int ready,int release)
{
 unsigned checks=0,errors=0;long before=locked_kb();LOCKEXEC_CHECK("fork does not inherit parent locks",before==0);
 LOCKEXEC_CHECK("child shared mapping initially unlocked",msync(source[0],4096,MS_SYNC|MS_INVALIDATE)==0);
 LOCKEXEC_CHECK("child private mapping initially unlocked",msync(moved[3],4096,MS_SYNC|MS_INVALIDATE)==0);
 LOCKEXEC_CHECK("child locks old shared page",mlock(source[0],4096)==0);LOCKEXEC_CHECK("child locks new private page",mlock(moved[3],4096)==0);
 long during=locked_kb();LOCKEXEC_CHECK("child owns locks before exec",during==8);
 LOCKEXEC_CHECK("child is unprivileged",getuid()!=0&&geteuid()==getuid());
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%u,%u,%ld,%ld\n",sequence,slot,getpid(),getppid(),getpgrp(),getuid(),checks,errors,before,during);
 int log=open("/output/lockexec-before.csv",O_WRONLY|O_APPEND|O_CLOEXEC);if(log<0||n<0||(size_t)n>=sizeof(row)||write(log,row,n)!=n||close(log)||errors)_exit(1);
 unsigned long long fields[]={sequence,slot,held.oldst.st_dev,held.oldst.st_ino,held.newst.st_ino,(unsigned)ready,(unsigned)release};
 char text[7][32];char*arguments[10]={"/shared-test","--locked-exec"};for(unsigned i=0;i<7;i++){snprintf(text[i],sizeof(text[i]),"%llu",fields[i]);arguments[i+2]=text[i];}arguments[9]=0;
 syscall(SYS_execve,"/shared-test",arguments,environ);_exit(1);
}
static int exec_locked(uint64_t**source,uint64_t**moved,uint64_t*oldshared,uint64_t*newshared,unsigned sequence,unsigned slot)
{
 struct lockexec_window*all=lockexec_stages();if(all==MAP_FAILED)return 1;struct lockexec_window*w=all+sequence;
 unsigned checks=0,errors=0;long before=locked_kb();LOCKEXEC_CHECK("parent retains two locked pages",before==8);
 atomic_fetch_or(&w->ready,1U<<slot);if(wait_bits(&w->ready,3))return 1;
 int ready[2],release[2];if(pipe(ready)||pipe(release))return 1;pid_t child=fork();if(child<0)return 1;
 if(!child){close(ready[0]);close(release[1]);before_exec(source,moved,sequence,slot,ready[1],release[0]);_exit(1);}
 close(ready[1]);close(release[0]);char byte=0;int received=read(ready[0],&byte,1);if(close(ready[0])||received!=1)return 1;
 LOCKEXEC_CHECK("exec child handshake",byte=='r');LOCKEXEC_CHECK("parent locks survive child exec",locked_kb()==before);
 errno=0;int result=msync(source[0],4096,MS_SYNC|MS_INVALIDATE),saved=errno;
 LOCKEXEC_CHECK("parent shared lock survives exec",result==-1&&saved==EBUSY);
 errno=0;result=msync(moved[3],4096,MS_SYNC|MS_INVALIDATE);saved=errno;
 LOCKEXEC_CHECK("parent private lock survives exec",result==-1&&saved==EBUSY);
 for(unsigned j=0;j<2;j++){
  LOCKEXEC_CHECK("parent old shared data survives exec",source[0][j]==wanted(sequence,j)+43000&&moved[0][j]==wanted(sequence,j)+43000&&oldshared[j]==wanted(sequence,j)+43000);
  LOCKEXEC_CHECK("parent new shared data survives exec",source[1][j]==wanted(sequence,j)+53000&&moved[1][j]==wanted(sequence,j)+53000&&newshared[j]==wanted(sequence,j)+53000);
  LOCKEXEC_CHECK("parent old private copy survives exec",source[2][j]==wanted(sequence,j)+(j==slot?95000:43000));
  LOCKEXEC_CHECK("parent new private copy survives exec",moved[3][j]==wanted(sequence,j)+(j==slot?93000:53000));
  LOCKEXEC_CHECK("parent sees new exec child state",w->values[j]==wanted(sequence,j)+127000);
 }
 atomic_fetch_or(&w->checked,1U<<slot);if(wait_bits(&w->checked,3))return 1;
 byte='g';if(write(release[1],&byte,1)!=1||close(release[1]))return 1;
 int status=-1;pid_t waited=waitpid(child,&status,0);LOCKEXEC_CHECK("exec child drained",waited==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0);
 atomic_fetch_or(&w->restored,1U<<slot);if(wait_bits(&w->restored,3))return 1;
 long after=locked_kb();LOCKEXEC_CHECK("parent lock accounting unchanged",after==before);
 for(unsigned j=0;j<2;j++)LOCKEXEC_CHECK("new shared child state cleared",w->values[j]==0);
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%u,%u,%ld,%ld\n",sequence,slot,getpid(),child,getpgrp(),getuid(),checks,errors,before,after);
 int log=open("/output/lockexec-parents.csv",O_WRONLY|O_APPEND|O_CLOEXEC);if(log<0||n<0||(size_t)n>=sizeof(row)||write(log,row,n)!=n||close(log))return 1;
#ifdef RT_LOCKEXEC_AFTER
 if(!errors){int moved_locked=RT_LOCKEXEC_AFTER(source,moved,oldshared,newshared,sequence,slot);if(moved_locked)return moved_locked;}
#endif
 if(munmap(all,8192))return 1;return errors?1:0;
}
#undef LOCKEXEC_CHECK
static int audit_lockexec(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 1;unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;
 if(munmap(control,16384))return 1;struct lockexec_window*all=lockexec_stages();if(all==MAP_FAILED)return 1;
 for(unsigned i=0;i<170;i++){
  unsigned expected=i<count?3:0;errors+=atomic_load(&all[i].ready)!=expected;errors+=atomic_load(&all[i].written)!=expected;errors+=atomic_load(&all[i].checked)!=expected;errors+=atomic_load(&all[i].restored)!=expected;
  errors+=all[i].values[0]!=0;errors+=all[i].values[1]!=0;
 }
 printf("windows,participants,stages,errors\n%u,2,4,%d\n",count,errors);if(munmap(all,8192))return 1;return errors?1:0;
}
#ifndef RT_LOCKEXEC_MAIN
#define RT_LOCKEXEC_MAIN __wrap_main
#endif
int RT_LOCKEXEC_MAIN(int argc,char**argv)
{
 if(argc>1&&!strcmp(argv[1],"--locked-exec"))return exec_child(argc,argv);
 return argc==2&&!strcmp(argv[1],"--lockexec-audit")?audit_lockexec():retained_lockfork_main(argc,argv);
}
