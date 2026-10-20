// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdint.h>
static int protection_views(int,int,uint64_t*,uint64_t*,uint64_t*,uint64_t*,uint64_t*,uint64_t*,unsigned,unsigned);
#define RT_REMAP_NEXT protection_views
#define RT_REMAP_MAIN retained_remap_main
#include "../remapped-file-views-20261020/reader.c"
#undef RT_REMAP_NEXT
#undef RT_REMAP_MAIN
#include "state.h"
static struct protection_window*protection_stages(void)
{
 int fd=open("/protection-stages",O_RDWR|O_CLOEXEC);if(fd<0)return MAP_FAILED;
 void*p=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);close(fd);return p;
}
static int protection_fault(uint64_t*address,unsigned slot,pid_t*child)
{
 *child=fork();if(*child<0)return 0;
 if(!*child){signal(SIGSEGV,SIG_DFL);((volatile uint64_t*)address)[slot]=0;_exit(251);}
 int status=0;if(waitpid(*child,&status,0)!=*child||!WIFSIGNALED(status))return 0;
 return WTERMSIG(status);
}
#define PROTECTION_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"protection seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int protection_views(int oldfd,int newfd,uint64_t*oldshared,uint64_t*oldreadonly,uint64_t*oldprivate,
                            uint64_t*newshared,uint64_t*newreadonly,uint64_t*newprivate,unsigned sequence,unsigned slot)
{
 struct protection_window*all=protection_stages();if(all==MAP_FAILED)return 241;struct protection_window*w=all+sequence;
 unsigned checks=0,errors=0;struct stat oldst={0},newst={0};
 PROTECTION_CHECK("old descriptor",fstat(oldfd,&oldst)==0&&oldst.st_size==4096);
 PROTECTION_CHECK("new descriptor",fstat(newfd,&newst)==0&&newst.st_size==4096);
 PROTECTION_CHECK("separate files",oldst.st_dev==newst.st_dev&&oldst.st_ino!=newst.st_ino);
 char path[64];snprintf(path,sizeof(path),"/proc/self/fd/%d",newfd);int ro=open(path,O_RDONLY|O_CLOEXEC);if(ro<0)return 242;
 PROTECTION_CHECK("read-only descriptor",(fcntl(ro,F_GETFL)&O_ACCMODE)==O_RDONLY);
 char*base=mmap(0,8192,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(base==MAP_FAILED)return 243;
 uint64_t*first=(void*)base,*second=(void*)(base+4096);
 void*p=mmap(first,4096,PROT_READ,MAP_SHARED|MAP_FIXED,oldfd,0);
 PROTECTION_CHECK("first mapping",p==(void*)first);if(p!=(void*)first)return 244;
 p=mmap(second,4096,PROT_READ,MAP_SHARED|MAP_FIXED,ro,0);close(ro);
 PROTECTION_CHECK("second mapping",p==(void*)second);if(p!=(void*)second)return 245;
 for(unsigned i=0;i<2;i++){
  PROTECTION_CHECK("initial old bytes",first[i]==wanted(sequence,i)+43000);
  PROTECTION_CHECK("initial new bytes",second[i]==wanted(sequence,i)+53000);
 }
 atomic_fetch_or(&w->mapped,1U<<slot);if(wait_bits(&w->mapped,3))return 246;
 errno=0;int protect=mprotect(base,8192,PROT_READ|PROT_WRITE),protect_error=errno;
 PROTECTION_CHECK("partial change refused",protect==-1&&protect_error==EACCES);
 atomic_fetch_or(&w->attempted,1U<<slot);if(wait_bits(&w->attempted,3))return 247;
 first[slot]=wanted(sequence,slot)+81000;
 atomic_fetch_or(&w->written,1U<<slot);if(wait_bits(&w->written,3))return 248;
 for(unsigned i=0;i<2;i++){
  PROTECTION_CHECK("prefix is writable despite error",first[i]==wanted(sequence,i)+81000&&oldshared[i]==wanted(sequence,i)+81000&&oldreadonly[i]==wanted(sequence,i)+81000);
  PROTECTION_CHECK("suffix bytes unchanged",second[i]==wanted(sequence,i)+53000&&newshared[i]==wanted(sequence,i)+53000&&newreadonly[i]==wanted(sequence,i)+53000);
  PROTECTION_CHECK("old private copy",oldprivate[i]==wanted(sequence,i)+(i==slot?42000:41000));
  PROTECTION_CHECK("new private copy",newprivate[i]==wanted(sequence,i)+(i==slot?52000:51000));
 }
 pid_t newchild=0,oldchild=0;int newsignal=protection_fault(second,slot,&newchild);
 PROTECTION_CHECK("suffix remains read only",newsignal==SIGSEGV);
 PROTECTION_CHECK("downgrade prefix",mprotect(first,4096,PROT_READ)==0);
 int oldsignal=protection_fault(first,slot,&oldchild);
 PROTECTION_CHECK("downgraded prefix faults",oldsignal==SIGSEGV);
 PROTECTION_CHECK("restore prefix write permission",mprotect(first,4096,PROT_READ|PROT_WRITE)==0);
 atomic_fetch_or(&w->checked,1U<<slot);if(wait_bits(&w->checked,3))return 249;
 first[slot]=wanted(sequence,slot)+43000;
 atomic_fetch_or(&w->restored,1U<<slot);if(wait_bits(&w->restored,3))return 250;
 for(unsigned i=0;i<2;i++){
  PROTECTION_CHECK("old file restored",first[i]==wanted(sequence,i)+43000&&oldshared[i]==wanted(sequence,i)+43000&&oldreadonly[i]==wanted(sequence,i)+43000);
  PROTECTION_CHECK("new file unchanged",second[i]==wanted(sequence,i)+53000&&newshared[i]==wanted(sequence,i)+53000&&newreadonly[i]==wanted(sequence,i)+53000);
 }
 char row[384];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%u,%llu,%llu,%llu,%u,%u,%d,%d,%d,%d,%d\n",sequence,slot,getpid(),getpgrp(),getuid(),(unsigned long long)oldst.st_dev,(unsigned long long)oldst.st_ino,(unsigned long long)newst.st_ino,checks,errors,protect_error,newchild,oldchild,newsignal,oldsignal);
 int log=open("/output/protection-participants.csv",O_WRONLY|O_APPEND|O_CLOEXEC);if(log<0||n<0||(size_t)n>=sizeof(row)||write(log,row,n)!=n||close(log))return 252;
 if(munmap(base,8192)||munmap(all,4096))return 253;
#ifdef RT_PROTECTION_NEXT
 if(!errors){int rc=RT_PROTECTION_NEXT(oldfd,newfd,oldshared,oldreadonly,oldprivate,newshared,newreadonly,newprivate,sequence,slot);if(rc)return rc;}
#endif
 return errors?254:0;
}
#undef PROTECTION_CHECK
static int audit_protection(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 241;
 unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;
 if(munmap(control,16384))return 242;
 struct protection_window*all=protection_stages();if(all==MAP_FAILED)return 243;
 for(unsigned i=0;i<170;i++){
  unsigned expected=i<count?3:0;
  errors+=atomic_load(&all[i].mapped)!=expected;errors+=atomic_load(&all[i].attempted)!=expected;
  errors+=atomic_load(&all[i].written)!=expected;errors+=atomic_load(&all[i].checked)!=expected;
  errors+=atomic_load(&all[i].restored)!=expected;
 }
 printf("windows,participants,stages,errors\n%u,2,5,%d\n",count,errors);
 if(munmap(all,4096))return 244;return errors?245:0;
}
#ifndef RT_PROTECTION_MAIN
#define RT_PROTECTION_MAIN __wrap_main
#endif
int RT_PROTECTION_MAIN(int argc,char**argv)
{return argc==2&&!strcmp(argv[1],"--protection-audit")?audit_protection():retained_remap_main(argc,argv);}
