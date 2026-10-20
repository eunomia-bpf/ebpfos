// SPDX-License-Identifier: GPL-2.0-only
#define RT_HOLE_EXEC retained_hole_exec
#define RT_HOLE_MAIN retained_hole_main
#include "../shared-hole-views-20261020/reader.c"
#undef RT_HOLE_MAIN
#undef RT_HOLE_EXEC
struct cow_window {_Atomic unsigned ready,done;};
_Static_assert(HOLE_WINDOWS*sizeof(struct cow_window)<=4096,"COW synchronization fits one page");
_Static_assert(HOLE_WINDOWS*2*sizeof(uint64_t)<=4096,"COW values fit one page");
static int cow(void)
{
 struct shared *control=map_shared(0);if(control==MAP_FAILED)return 150;
 unsigned uid=getuid(),slot=2,sequence=0;
 for(unsigned i=0;i<2;i++)if(atomic_load(&control->owner[i])==uid)slot=i;
 if(slot<2)sequence=atomic_load(&control->next[slot])-1;
 if(munmap(control,16384)||slot>=2||sequence>=HOLE_WINDOWS)return 151;
 int fd=open("/shared-writes",O_RDWR|O_CLOEXEC);if(fd<0)return 152;
 uint64_t *private=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE,fd,4096);
 const uint64_t *fresh=mmap(NULL,4096,PROT_READ,MAP_PRIVATE,fd,4096);
 const uint64_t *shared=mmap(NULL,4096,PROT_READ,MAP_SHARED,fd,4096);
 struct cow_window *stage=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,12288);
 if(private==MAP_FAILED||fresh==MAP_FAILED||shared==MAP_FAILED||stage==MAP_FAILED)return 153;
 unsigned index=sequence*2;private[index+slot]=wanted(sequence,slot);
 atomic_fetch_or(&stage[sequence].ready,1U<<slot);
 if(wait_bits(&stage[sequence].ready,3))return 154;
 int errors=private[index+slot]!=wanted(sequence,slot);
 errors+=private[index+(slot^1)]!=0;
 for(unsigned i=0;i<2;i++){errors+=fresh[index+i]!=0;errors+=shared[index+i]!=0;}
 uint64_t file_values[2]={1,1};
 if(pread(fd,file_values,sizeof(file_values),4096+index*sizeof(uint64_t))!=sizeof(file_values))return 155;
 for(unsigned i=0;i<2;i++)errors+=file_values[i]!=0;
 if(munmap(private,4096))return 156;
 void *refilled=mmap(private,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_FIXED,fd,4096);
 if(refilled!=private)return 156;
 for(unsigned i=0;i<2;i++)errors+=private[index+i]!=0;
 atomic_fetch_or(&stage[sequence].done,1U<<slot);
 if(wait_bits(&stage[sequence].done,3))return 157;
 if(munmap(private,4096)||munmap((void *)fresh,4096)||munmap((void *)shared,4096)||munmap(stage,4096)||close(fd))return 158;
 fd=open("/output/cow-writes.csv",O_WRONLY|O_APPEND|O_CLOEXEC);if(fd<0)return 159;
 char row[256];int n=snprintf(row,sizeof(row),"%u,%u,%d,%d,%u,10,%d\n",sequence,slot,getpid(),getpgrp(),uid,errors);
 int bad=n<0||(size_t)n>=sizeof(row)||write(fd,row,n)!=n;close(fd);
 return bad||errors?160:0;
}
static int audit_cow(void)
{
 struct shared *control=map_shared(0);if(control==MAP_FAILED)return 161;
 unsigned n=atomic_load(&control->next[0]);int errors=!n||n>HOLE_WINDOWS||n!=atomic_load(&control->next[1]);
 if(munmap(control,16384))return 162;
 int fd=open("/shared-writes",O_RDONLY|O_CLOEXEC);if(fd<0)return 163;
 const uint64_t *values=mmap(NULL,4096,PROT_READ,MAP_SHARED,fd,4096);
 const struct cow_window *stage=mmap(NULL,4096,PROT_READ,MAP_SHARED,fd,12288);close(fd);
 if(values==MAP_FAILED||stage==MAP_FAILED)return 164;
 for(unsigned i=0;i<4096/sizeof(*values);i++)errors+=values[i]!=0;
 for(unsigned i=0;i<HOLE_WINDOWS;i++){
  errors+=atomic_load(&stage[i].ready)!=(i<n?3:0);
  errors+=atomic_load(&stage[i].done)!=(i<n?3:0);
 }
 printf("windows,participants,private_writes,shared_nonzero,errors\n%u,2,%u,%d,%d\n",n,n*2,0,errors);
 if(munmap((void *)values,4096)||munmap((void *)stage,4096))return 165;
 return errors?166:0;
}
#ifndef RT_COW_EXEC
#define RT_COW_EXEC __wrap_execv
#endif
int RT_COW_EXEC(const char *path,char *const argv[])
{
 if(getenv("RT_PAGE_READER")){int error=cow();if(error)_exit(error);}
 return retained_hole_exec(path,argv);
}
#ifndef RT_COW_MAIN
#define RT_COW_MAIN __wrap_main
#endif
int RT_COW_MAIN(int argc,char **argv)
{return argc==2&&!strcmp(argv[1],"--cow-audit")?audit_cow():retained_hole_main(argc,argv);}
