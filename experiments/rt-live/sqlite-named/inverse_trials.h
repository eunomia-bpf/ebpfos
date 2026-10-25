/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_SQLITE_INVERSE_TRIALS_H
#define RT_SQLITE_INVERSE_TRIALS_H
#include "../../../runtime/link/include/cooperative_effects.h"
static int vma_covers(void *address,size_t length)
{
 FILE *maps=fopen("/proc/self/maps","r");if(!maps)return 0;
 char *line=NULL;size_t capacity=0;int found=0;
 while(getline(&line,&capacity,maps)>=0){unsigned long start,end;
  if(sscanf(line,"%lx-%lx",&start,&end)==2&&start<=(uintptr_t)address&&end>=(uintptr_t)address+length){found=1;break;}}
 free(line);fclose(maps);return found;
}
static int write_limit(int fd,const char *text,size_t length)
{return lseek(fd,0,SEEK_SET)<0||write(fd,text,length)!=(ssize_t)length;}
/* A guest-only VMA resource limit makes a real middle-unmap inverse fail.
 * No injected return value, record corruption or verifier change is used.
 * Both process groups are at the existing serial owner switch boundary. */
static int inverse_trial(unsigned group,int fd,struct rt_cooperative_views *views,
 unsigned selected,int compiled,FILE *out)
{
 int errors=0,duplicate=-1,limit=-1,old=compiled?views->owner.current:-1;
 const size_t page=4096;const off_t offset=4*1024*1024;
 void *range=MAP_FAILED,*middle=MAP_FAILED,*last=MAP_FAILED,*guard=MAP_FAILED;
 struct rt_cooperative_resource records[3]={};struct rt_cooperative_effect_trial trial={};
 char saved[64];ssize_t saved_size;unsigned char residency,expected[3*4096];
#define INVERSE_CHECK(label,expression,wanted,exercised,valid) do{int got=(expression),want=(wanted),bad=got!=want||!(valid);fprintf(out,"%u,%s,%d,%d,%d,%u,%d,%d,%d\n",group,label,exercised,got,want,compiled?trial.count:0,compiled?views->owner.active:0,compiled?views->owner.published:0,bad);fflush(out);errors+=bad;if(bad)return errors;}while(0)
 limit=open("/proc/sys/vm/max_map_count",O_RDWR|O_CLOEXEC);
 if(limit<0)return 1;saved_size=read(limit,saved,sizeof(saved));if(saved_size<=0||saved_size>=sizeof(saved))return 1;
 if(pread(fd,expected,sizeof(expected),offset)!=sizeof(expected))return 1;
 range=mmap(NULL,3*page,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(range==MAP_FAILED)return 1;
 INVERSE_CHECK("left-native-alias",mmap(range,page,PROT_READ,MAP_SHARED|MAP_FIXED,fd,offset)==range?0:-errno,0,1,1);
 INVERSE_CHECK("right-native-alias",mmap((char*)range+2*page,page,PROT_READ,MAP_SHARED|MAP_FIXED,fd,offset+2*page)==(char*)range+2*page?0:-errno,0,1,1);
 INVERSE_CHECK("middle-gap",munmap((char*)range+page,page)?-errno:0,0,1,1);
 INVERSE_CHECK("begin",compiled?rt_cooperative_effect_begin(&trial,views,3-selected,records,3):0,0,compiled,1);
 INVERSE_CHECK("owned-duplicate",compiled?rt_cooperative_effect_dup(&trial,fd,&duplicate):((duplicate=fcntl(fd,F_DUPFD_CLOEXEC,0))<0?-errno:0),0,1,duplicate>=0);
 INVERSE_CHECK("middle-journaled-alias",compiled?rt_cooperative_effect_map(&trial,(char*)range+page,page,PROT_READ,MAP_SHARED|MAP_FIXED_NOREPLACE,duplicate,offset+page,&middle):((middle=mmap((char*)range+page,page,PROT_READ,MAP_SHARED|MAP_FIXED_NOREPLACE,duplicate,offset+page))==MAP_FAILED?-errno:0),0,1,middle==(char*)range+page);
 INVERSE_CHECK("merged-vma-observed",0,0,1,vma_covers(range,3*page)&&!memcmp(range,expected,sizeof(expected)));
 INVERSE_CHECK("last-journaled-alias",compiled?rt_cooperative_effect_map(&trial,NULL,page,PROT_READ,MAP_SHARED,duplicate,0,&last):((last=mmap(NULL,page,PROT_READ,MAP_SHARED,duplicate,0))==MAP_FAILED?-errno:0),0,1,last!=MAP_FAILED);
 int current=compiled?views->owner.current:-1,previous=compiled?views->owner.previous:-1;
 /* Do not allocate,log or attempt code restoration while the limit is low.
  * Restore via an already-open fd immediately after the failed inverse. */
 if(write_limit(limit,"1\n",2))return 1;
 int result;
 if(compiled)result=rt_cooperative_effect_finish(&trial,0);
 else{result=munmap(last,page)?-errno:0;if(!result)result=munmap(middle,page)?-errno:0;}
 int restored=write_limit(limit,saved,(size_t)saved_size);close(limit);
 INVERSE_CHECK("real-unmap-refusal",result,-ENOMEM,1,!restored&&(!compiled||(trial.count==2&&trial.aborting&&views->owner.active&&views->owner.published)));
 errno=0;int last_gone=mincore(last,page,&residency)==-1&&errno==ENOMEM;
 INVERSE_CHECK("partial-inverse-keeps-live-graph",0,0,1,last_gone&&mincore(middle,page,&residency)==0&&fcntl(duplicate,F_GETFD)>=0&&!memcmp(range,expected,sizeof(expected))&&(!compiled||(views->owner.current==current&&views->owner.previous==previous&&fcntl(current,F_GETFD)>=0&&fcntl(previous,F_GETFD)>=0)));
 INVERSE_CHECK("pending-commit-refused",compiled?rt_cooperative_effect_finish(&trial,1):0,compiled?-EOWNERDEAD:0,compiled,1);
 int extra=-1;INVERSE_CHECK("pending-resource-refused",compiled?rt_cooperative_effect_dup(&trial,fd,&extra):0,compiled?-EOWNERDEAD:0,compiled,extra==-1);
 INVERSE_CHECK("transport-recovery-too-early",compiled?rt_cooperative_effect_recover(&trial,"/task-manager.o"):0,compiled?-EBUSY:0,compiled,1);
 guard=mmap(last,page,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);
 INVERSE_CHECK("completed-inverse-address-reused",guard==MAP_FAILED?-errno:0,0,1,guard==last);memset(guard,0x5a,page);
 result=compiled?rt_cooperative_effect_finish(&trial,0):(munmap(middle,page)||close(duplicate)?-errno:0);
 INVERSE_CHECK("retry-inverse-and-view-restore",result,0,1,!compiled||(!trial.views&&!views->owner.active&&views->owner.current==old));
 errno=0;int fd_gone=fcntl(duplicate,F_GETFD)==-1&&errno==EBADF;
 errno=0;int middle_gone=mincore(middle,page,&residency)==-1&&errno==ENOMEM;
 INVERSE_CHECK("retry-preserves-external-aliases-and-reused-address",0,0,1,fd_gone&&middle_gone&&mincore(guard,page,&residency)==0&&((unsigned char*)guard)[0]==0x5a&&((unsigned char*)guard)[page-1]==0x5a&&!memcmp(range,expected,page)&&!memcmp((char*)range+2*page,expected+2*page,page));
 INVERSE_CHECK("external-owner-drains",munmap(range,page)||munmap((char*)range+2*page,page)||munmap(guard,page)?-errno:0,0,1,1);
#undef INVERSE_CHECK
 return errors;
}
#endif
