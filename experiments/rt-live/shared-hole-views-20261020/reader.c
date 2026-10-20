// SPDX-License-Identifier: GPL-2.0-only
#define __wrap_execv retained_page_exec
#include "../page-reader-views-20261020/reader.c"
#undef __wrap_execv
#include <stddef.h>
#define HOLE_WINDOWS 170
struct hole_window {_Atomic unsigned ready,done;_Atomic uint64_t values[2];};
_Static_assert(HOLE_WINDOWS*sizeof(struct hole_window)<=4096,"one file page holds all windows");
static uint64_t wanted(unsigned sequence,unsigned slot)
{return UINT64_C(100000)*(sequence+1)+slot;}
static int holes(void)
{
 struct shared *control=map_shared(0);if(control==MAP_FAILED)return 120;
 unsigned uid=getuid(),slot=2,sequence=0;
 for(unsigned i=0;i<2;i++)if(atomic_load(&control->owner[i])==uid)slot=i;
 if(slot<2)sequence=atomic_load(&control->next[slot])-1;
 if(munmap(control,16384)||slot>=2||sequence>=HOLE_WINDOWS)return 121;
 int fd=open("/shared-writes",O_RDWR|O_CLOEXEC);if(fd<0)return 122;
 unsigned char *mapped=mmap(NULL,12288,PROT_READ|PROT_WRITE,MAP_SHARED,fd,4096);
 unsigned char *alias=mmap(NULL,12288,PROT_READ|PROT_WRITE,MAP_SHARED,fd,4096);
 if(mapped==MAP_FAILED||alias==MAP_FAILED)return 123;
 if(munmap(mapped+4096,4096))return 124;
 void *filled=mmap(mapped+4096,4096,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_FIXED,fd,8192);
 if(filled!=mapped+4096)return 125;
 struct hole_window *own=(void *)(mapped+4096),*other=(void *)(alias+4096);
 struct hole_window *w=&own[sequence],*a=&other[sequence];
 atomic_store(&w->values[slot],wanted(sequence,slot));atomic_fetch_or(&w->ready,1U<<slot);
 if(wait_bits(&a->ready,3))return 126;
 int errors=0;
 for(unsigned i=0;i<2;i++)errors+=atomic_load(&a->values[i])!=wanted(sequence,i);
 uint64_t file_values[2]={0};off_t offset=8192+sequence*sizeof(*w)+offsetof(struct hole_window,values);
 if(pread(fd,file_values,sizeof(file_values),offset)!=sizeof(file_values))return 127;
 for(unsigned i=0;i<2;i++)errors+=file_values[i]!=wanted(sequence,i);
 atomic_fetch_or(&w->done,1U<<slot);if(wait_bits(&a->done,3))return 128;
 if(munmap(mapped,12288)||munmap(alias,12288)||close(fd))return 129;
 fd=open("/output/hole-writes.csv",O_WRONLY|O_APPEND|O_CLOEXEC);if(fd<0)return 130;
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%u,%d\n",sequence,slot,getpid(),getpgrp(),uid,errors);
 int bad=n<0||(size_t)n>=sizeof(row)||write(fd,row,n)!=n;close(fd);
 return bad||errors?131:0;
}
static int audit_holes(void)
{
 struct shared *control=map_shared(0);if(control==MAP_FAILED)return 140;
 unsigned n=atomic_load(&control->next[0]);
 int errors=!n||n>HOLE_WINDOWS||n!=atomic_load(&control->next[1]);
 if(munmap(control,16384))return 141;
 int fd=open("/shared-writes",O_RDONLY|O_CLOEXEC);if(fd<0)return 142;
 struct hole_window *windows=mmap(NULL,4096,PROT_READ,MAP_SHARED,fd,8192);close(fd);
 if(windows==MAP_FAILED)return 143;
 for(unsigned i=0;i<HOLE_WINDOWS;i++){
  errors+=atomic_load(&windows[i].ready)!=(i<n?3:0);
  errors+=atomic_load(&windows[i].done)!=(i<n?3:0);
  for(unsigned slot=0;slot<2;slot++)errors+=atomic_load(&windows[i].values[slot])!=(i<n?wanted(i,slot):0);
 }
 printf("windows,participants,values,errors\n%u,2,%u,%d\n",n,n*2,errors);
 if(munmap(windows,4096))return 144;return errors?145:0;
}
#ifndef RT_HOLE_EXEC
#define RT_HOLE_EXEC __wrap_execv
#endif
int RT_HOLE_EXEC(const char *path,char *const argv[])
{
 if(getenv("RT_PAGE_READER")){int error=holes();if(error)_exit(error);}
 return retained_page_exec(path,argv);
}
extern int __real_main(int,char **);
#ifndef RT_HOLE_MAIN
#define RT_HOLE_MAIN __wrap_main
#endif
int RT_HOLE_MAIN(int argc,char **argv)
{return argc==2&&!strcmp(argv[1],"--hole-audit")?audit_holes():__real_main(argc,argv);}
