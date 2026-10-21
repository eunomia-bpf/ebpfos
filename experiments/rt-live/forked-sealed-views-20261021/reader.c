// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <stdint.h>
static int seal_children(uint64_t**,uint64_t**,uint64_t*,uint64_t*,unsigned,unsigned,uint64_t**);
#define RT_SEALMAP_AFTER seal_children
#define RT_SEALMAP_MAIN retained_sealmap_main
#include "../sealed-mapping-views-20261021/reader.c"
#undef RT_SEALMAP_AFTER
#undef RT_SEALMAP_MAIN
#include "state.h"
#ifndef RT_SEALCHILD_AFTER
#define RT_SEALCHILD_AFTER(source,moved,oldshared,newshared,sequence,slot,aliases) 0
#endif
#define CHILDSEAL_CHECK(label,expression) do{checks++;if(!(expression)){errors++;fprintf(stderr,"sealchild seq %u slot %u pid %d %s errno %d\n",sequence,slot,getpid(),label,errno);}}while(0)
static int sealed_child(uint64_t**source,unsigned sequence,unsigned slot,uint64_t**aliases,struct sealchild_window*w)
{
 unsigned checks=0,errors=0;long before=locked_kb();CHILDSEAL_CHECK("child inherits no locks",before==0);
 uint64_t*scratch=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);CHILDSEAL_CHECK("child scratch mapping",scratch!=MAP_FAILED);if(scratch==MAP_FAILED)return 1;
 CHILDSEAL_CHECK("child scratch initially zero",scratch[0]==0);scratch[0]=wanted(sequence,slot)+312000;
 errno=0;int result=mprotect(aliases[0],4096,PROT_READ),saved=errno;CHILDSEAL_CHECK("child inherits old seal",result==-1&&saved==EPERM);
 errno=0;result=munmap(aliases[1],4096);saved=errno;CHILDSEAL_CHECK("child inherits new seal",result==-1&&saved==EPERM);
 errno=0;void*p=mmap(aliases[0],4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);saved=errno;CHILDSEAL_CHECK("child sealed replacement refused",p==MAP_FAILED&&saved==EPERM);
 errno=0;p=mremap(aliases[1],4096,4096,MREMAP_MAYMOVE|MREMAP_FIXED,scratch);saved=errno;CHILDSEAL_CHECK("child sealed move refused",p==MAP_FAILED&&saved==EPERM);
 CHILDSEAL_CHECK("refused child move preserves scratch",scratch[0]==wanted(sequence,slot)+312000);
 CHILDSEAL_CHECK("child original view is unlocked",msync(source[0],4096,MS_SYNC|MS_INVALIDATE)==0);
 for(unsigned j=0;j<2;j++){
  CHILDSEAL_CHECK("child old sealed contents inherited",aliases[0][j]==wanted(sequence,j)+43000);
  CHILDSEAL_CHECK("child new sealed contents inherited",aliases[1][j]==wanted(sequence,j)+53000);
 }
 atomic_fetch_or(&w->child_ready,1U<<slot);if(wait_bits(&w->child_ready,3))return 1;
 source[2][slot]=wanted(sequence,slot)+310000;source[3][slot]=wanted(sequence,slot)+311000;
 aliases[0][slot]=wanted(sequence,slot)+320000;aliases[1][slot]=wanted(sequence,slot)+321000;
 for(unsigned j=0;j<2;j++){
  CHILDSEAL_CHECK("child old private copy independent",source[2][j]==wanted(sequence,j)+(j==slot?310000:43000));
  CHILDSEAL_CHECK("child new private copy independent",source[3][j]==wanted(sequence,j)+(j==slot?311000:53000));
 }
 CHILDSEAL_CHECK("release child scratch",munmap(scratch,4096)==0);long after=locked_kb();CHILDSEAL_CHECK("child accounting stays unlocked",after==0);
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%u,%u,%ld,%ld\n",sequence,slot,getpid(),getppid(),getpgrp(),getuid(),checks,errors,before,after);
 return lazy_log("/output/sealchild-children.csv",row,n,sizeof(row))||errors?1:0;
}
static int seal_children(uint64_t**source,uint64_t**moved,uint64_t*oldshared,uint64_t*newshared,unsigned sequence,unsigned slot,uint64_t**aliases)
{
 int fd=open("/sealchild-stages",O_RDWR|O_CLOEXEC);if(fd<0)return 1;
 struct sealchild_window*all=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(all==MAP_FAILED||close(fd))return 1;struct sealchild_window*w=all+sequence;
 unsigned checks=0,errors=0;long before=locked_kb();CHILDSEAL_CHECK("parent original locks",before==8);
 atomic_fetch_or(&w->ready,1U<<slot);if(wait_bits(&w->ready,3))return 1;
 pid_t child=fork();CHILDSEAL_CHECK("fork sealed aliases",child>=0);if(child<0)return 1;if(!child)_exit(sealed_child(source,sequence,slot,aliases,w));
 int status=-1;CHILDSEAL_CHECK("drain sealed child",waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0);
 CHILDSEAL_CHECK("parent lock charge survives child exit",locked_kb()==before);
 atomic_fetch_or(&w->done,1U<<slot);if(wait_bits(&w->done,3))return 1;
 for(unsigned j=0;j<2;j++){
  CHILDSEAL_CHECK("child old shared writes reach parents",aliases[0][j]==wanted(sequence,j)+320000&&source[0][j]==aliases[0][j]&&moved[0][j]==aliases[0][j]&&oldshared[j]==aliases[0][j]);
  CHILDSEAL_CHECK("child new shared writes reach parents",aliases[1][j]==wanted(sequence,j)+321000&&source[1][j]==aliases[1][j]&&moved[1][j]==aliases[1][j]&&newshared[j]==aliases[1][j]);
  CHILDSEAL_CHECK("parent old private copies preserved",source[2][j]==wanted(sequence,j)+(j==slot?95000:43000)&&moved[2][j]==wanted(sequence,j)+(j==slot?91000:43000));
  CHILDSEAL_CHECK("parent new private copies preserved",source[3][j]==wanted(sequence,j)+(j==slot?97000:53000)&&moved[3][j]==wanted(sequence,j)+(j==slot?93000:53000));
 }
 atomic_fetch_or(&w->checked,1U<<slot);if(wait_bits(&w->checked,3))return 1;
 source[0][slot]=wanted(sequence,slot)+43000;source[1][slot]=wanted(sequence,slot)+53000;
 atomic_fetch_or(&w->restored,1U<<slot);if(wait_bits(&w->restored,3))return 1;
 for(unsigned j=0;j<2;j++){CHILDSEAL_CHECK("old parent state restored",aliases[0][j]==wanted(sequence,j)+43000&&oldshared[j]==aliases[0][j]);CHILDSEAL_CHECK("new parent state restored",aliases[1][j]==wanted(sequence,j)+53000&&newshared[j]==aliases[1][j]);}
 errno=0;int result=msync(source[0],4096,MS_SYNC|MS_INVALIDATE),saved=errno;CHILDSEAL_CHECK("parent original lock remains",result==-1&&saved==EBUSY);
 long after=locked_kb();CHILDSEAL_CHECK("original parent accounting restored",after==before);
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%d,%u,%u,%u,%ld,%ld\n",sequence,slot,getpid(),child,getpgrp(),getuid(),checks,errors,before,after);
 if(lazy_log("/output/sealchild-parents.csv",row,n,sizeof(row))||munmap(all,4096))return 1;return errors?1:RT_SEALCHILD_AFTER(source,moved,oldshared,newshared,sequence,slot,aliases);
}
#undef CHILDSEAL_CHECK
static int sealchild_init(void)
{return lazy_init_file("/sealchild-stages",4096,0,0660)||lazy_init_file("/output/sealchild-parents.csv",0,"sequence,slot,pid,child,pgrp,uid,checks,errors,before_kb,after_kb\n",0620)||lazy_init_file("/output/sealchild-children.csv",0,"sequence,slot,pid,ppid,pgrp,uid,checks,errors,before_kb,after_kb\n",0620);}
static int audit_sealchild(void)
{
 struct shared*control=map_shared(0);if(control==MAP_FAILED)return 1;unsigned count=atomic_load(&control->next[0]);int errors=!count||count!=atomic_load(&control->next[1])||count>170;if(munmap(control,16384))return 1;
 int fd=open("/sealchild-stages",O_RDWR|O_CLOEXEC);if(fd<0)return 1;struct sealchild_window*all=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(all==MAP_FAILED||close(fd))return 1;
 for(unsigned i=0;i<170;i++){unsigned expected=i<count?3:0;errors+=atomic_load(&all[i].ready)!=expected;errors+=atomic_load(&all[i].child_ready)!=expected;errors+=atomic_load(&all[i].done)!=expected;errors+=atomic_load(&all[i].checked)!=expected;errors+=atomic_load(&all[i].restored)!=expected;}
 printf("windows,participants,stages,errors\n%u,2,5,%d\n",count,errors);if(munmap(all,4096))return 1;return errors?1:0;
}
#ifndef RT_SEALCHILD_MAIN
#define RT_SEALCHILD_MAIN __wrap_main
#endif
int RT_SEALCHILD_MAIN(int argc,char**argv)
{if(argc==2&&!strcmp(argv[1],"--sealchild-init"))return sealchild_init();if(argc==2&&!strcmp(argv[1],"--sealchild-audit"))return audit_sealchild();return retained_sealmap_main(argc,argv);}
