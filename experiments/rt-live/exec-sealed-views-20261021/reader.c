// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdint.h>
static int sealed_exec(uint64_t**,uint64_t**,uint64_t*,uint64_t*,unsigned,unsigned,uint64_t**);
#define RT_SEALCHILD_AFTER sealed_exec
#define RT_SEALCHILD_MAIN retained_sealchild_main
#include "../forked-sealed-views-20261021/reader.c"
#undef RT_SEALCHILD_AFTER
#undef RT_SEALCHILD_MAIN
#include "state.h"
#ifndef RT_SEALEXEC_AFTER
#define RT_SEALEXEC_AFTER(source,moved,oldshared,newshared,sequence,slot,inherited,controlled) 0
#endif
#define EXECSEAL_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"sealexec seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int exec_sealed_child(char**argv)
{
 unsigned sequence=strtoul(argv[2],0,10),slot=strtoul(argv[3],0,10);uint64_t*address[2]={(void*)(uintptr_t)strtoull(argv[4],0,10),(void*)(uintptr_t)strtoull(argv[5],0,10)};
 unsigned checks=0,errors=0;long before=locked_kb();EXECSEAL_CHECK("exec child lock accounting",before==0);
 for(unsigned i=0;i<2;i++){
  uint64_t*p=mmap(address[i],4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);
  EXECSEAL_CHECK("exec removes old sealed mapping",p==address[i]);if(p!=address[i])return 1;
  unsigned nonzero=0;for(unsigned j=0;j<512;j++)nonzero+=p[j]!=0;EXECSEAL_CHECK("replacement anonymous page is zero",nonzero==0);
  p[0]=wanted(sequence,slot)+330000+i;p[511]=wanted(sequence,slot)+331000+i;
  EXECSEAL_CHECK("fresh page writable",p[0]==wanted(sequence,slot)+330000+i&&p[511]==wanted(sequence,slot)+331000+i);
  EXECSEAL_CHECK("fresh page has no inherited seal",mprotect(p,4096,PROT_READ)==0);
  EXECSEAL_CHECK("fresh protection can be restored",mprotect(p,4096,PROT_READ|PROT_WRITE)==0);
  EXECSEAL_CHECK("fresh page removable",munmap(p,4096)==0);
 }
 long after=locked_kb();EXECSEAL_CHECK("exec child stays unlocked",after==0);
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%u,%u,%ld,%ld\n",sequence,slot,getpid(),getppid(),getpgrp(),getuid(),checks,errors,before,after);
 return lazy_log("/output/sealexec-children.csv",row,n,sizeof(row))||errors?1:0;
}
static int sealed_exec(uint64_t**source,uint64_t**moved,uint64_t*oldshared,uint64_t*newshared,unsigned sequence,unsigned slot,uint64_t**inherited_aliases)
{
 int fd=open("/sealexec-stages",O_RDWR|O_CLOEXEC);if(fd<0)return 1;
 struct sealexec_window*all=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(all==MAP_FAILED||close(fd))return 1;struct sealexec_window*w=all+sequence;
 unsigned checks=0,errors=0;long before=locked_kb();EXECSEAL_CHECK("original parent accounting",before==8);
 uint64_t*address[2]={(void*)(uintptr_t)(0x4000000000ULL+slot*65536ULL),(void*)(uintptr_t)(0x4000002000ULL+slot*65536ULL)};
 for(unsigned i=0;i<2;i++){
  void*p=mmap(address[i],4096,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);EXECSEAL_CHECK("reserve controlled alias address",p==address[i]);if(p!=address[i])return 1;
  p=mremap(source[i],0,4096,MREMAP_FIXED|MREMAP_MAYMOVE,address[i]);EXECSEAL_CHECK("clone live shared view at controlled address",p==address[i]);if(p!=address[i])return 1;
  if(!i){EXECSEAL_CHECK("old clone lock charged",locked_kb()==before+4);EXECSEAL_CHECK("unlock old controlled alias",munlock(address[i],4096)==0);}
  EXECSEAL_CHECK("seal controlled alias",syscall(SYS_mseal,address[i],4096,0)==0);
 }
 EXECSEAL_CHECK("controlled aliases add no lock charge",locked_kb()==before);
 atomic_fetch_or(&w->ready,1U<<slot);if(wait_bits(&w->ready,3))return 1;
 pid_t child=fork();EXECSEAL_CHECK("fork exec child",child>=0);if(child<0)return 1;
 if(!child){char seq[24],part[24],oldaddr[32],newaddr[32];snprintf(seq,sizeof(seq),"%u",sequence);snprintf(part,sizeof(part),"%u",slot);snprintf(oldaddr,sizeof(oldaddr),"%llu",(unsigned long long)(uintptr_t)address[0]);snprintf(newaddr,sizeof(newaddr),"%llu",(unsigned long long)(uintptr_t)address[1]);char*args[]={"/shared-test","--sealexec-child",seq,part,oldaddr,newaddr,0};syscall(SYS_execve,args[0],args,environ);_exit(127);}
 int status=-1;EXECSEAL_CHECK("drain exec child",waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0);
 atomic_fetch_or(&w->done,1U<<slot);if(wait_bits(&w->done,3))return 1;
 for(unsigned j=0;j<2;j++){
  EXECSEAL_CHECK("old parent shared state survives exec",address[0][j]==wanted(sequence,j)+43000&&source[0][j]==address[0][j]&&moved[0][j]==address[0][j]&&oldshared[j]==address[0][j]&&inherited_aliases[0][j]==address[0][j]);
  EXECSEAL_CHECK("new parent shared state survives exec",address[1][j]==wanted(sequence,j)+53000&&source[1][j]==address[1][j]&&moved[1][j]==address[1][j]&&newshared[j]==address[1][j]&&inherited_aliases[1][j]==address[1][j]);
  EXECSEAL_CHECK("old parent private copies preserved",source[2][j]==wanted(sequence,j)+(j==slot?95000:43000)&&moved[2][j]==wanted(sequence,j)+(j==slot?91000:43000));
  EXECSEAL_CHECK("new parent private copies preserved",source[3][j]==wanted(sequence,j)+(j==slot?97000:53000)&&moved[3][j]==wanted(sequence,j)+(j==slot?93000:53000));
 }
 for(unsigned i=0;i<2;i++){errno=0;int result=mprotect(address[i],4096,PROT_READ),saved=errno;EXECSEAL_CHECK("parent seal survives child exec",result==-1&&saved==EPERM);}
 errno=0;int result=msync(source[0],4096,MS_SYNC|MS_INVALIDATE),saved=errno;EXECSEAL_CHECK("original parent lock survives child exec",result==-1&&saved==EBUSY);
 long after=locked_kb();EXECSEAL_CHECK("original parent accounting restored",after==before);
 atomic_fetch_or(&w->checked,1U<<slot);if(wait_bits(&w->checked,3))return 1;
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%u,%u,%ld,%ld\n",sequence,slot,getpid(),child,getpgrp(),getuid(),checks,errors,before,after);
 if(lazy_log("/output/sealexec-parents.csv",row,n,sizeof(row))||munmap(all,4096))return 1;return errors?1:RT_SEALEXEC_AFTER(source,moved,oldshared,newshared,sequence,slot,inherited_aliases,address); /* Controlled sealed aliases live until reader exit. */
}
#undef EXECSEAL_CHECK
static int sealexec_init(void)
{return lazy_init_file("/sealexec-stages",4096,0,0660)||lazy_init_file("/output/sealexec-parents.csv",0,"sequence,slot,pid,child,pgrp,uid,checks,errors,before_kb,after_kb\n",0620)||lazy_init_file("/output/sealexec-children.csv",0,"sequence,slot,pid,ppid,pgrp,uid,checks,errors,before_kb,after_kb\n",0620);}
static int audit_sealexec(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 1;unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;if(munmap(control,16384))return 1;
 int fd=open("/sealexec-stages",O_RDWR|O_CLOEXEC);if(fd<0)return 1;struct sealexec_window*all=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(all==MAP_FAILED||close(fd))return 1;
 for(unsigned i=0;i<170;i++){unsigned expected=i<count?3:0;errors+=atomic_load(&all[i].ready)!=expected;errors+=atomic_load(&all[i].done)!=expected;errors+=atomic_load(&all[i].checked)!=expected;}
 printf("windows,participants,stages,errors\n%u,2,3,%d\n",count,errors);if(munmap(all,4096))return 1;return errors?1:0;
}
#ifndef RT_SEALEXEC_MAIN
#define RT_SEALEXEC_MAIN __wrap_main
#endif
int RT_SEALEXEC_MAIN(int argc,char**argv)
{if(argc==6&&!strcmp(argv[1],"--sealexec-child"))return exec_sealed_child(argv);if(argc==2&&!strcmp(argv[1],"--sealexec-init"))return sealexec_init();if(argc==2&&!strcmp(argv[1],"--sealexec-audit"))return audit_sealexec();return retained_sealchild_main(argc,argv);}
