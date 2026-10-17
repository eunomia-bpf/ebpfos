// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <sys/mman.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <sys/syscall.h>
#include <sys/resource.h>
#include <linux/capability.h>
#include <dirent.h>
#include <sched.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdatomic.h>
#include "abi.h"
#include "aligned.h"
#include "../rt-live/function_view_process.h"
#include "../rt-live/function_view_create.h"
#include "../rt-live/function_view_resolver.h"
static struct rt_function_view_process owner=RT_FUNCTION_VIEW_PROCESS_INITIALIZER(PP_PROCESS_VIEW_FD);
static unsigned group,phase,memory_id,versions[4],programs[4];
static int device,source,missing_view;
static unsigned char *maps[4][2][2];
#ifdef PP_MEMORY_COMPONENT
static unsigned char *retained[4][2];
#endif
static void fail(int line){printf("factory-worker-error,%u,%u,%d,%d\n",group,phase,line,errno);_exit(100);}
#define CHECK(x) do{if(!(x))fail(__LINE__);}while(0)
static void transfer(int fd,void *data,unsigned size,int writing)
{CHECK(!rt_function_view_transfer(fd,data,size,writing));}
static void token(int fd,char value,int sending)
{char actual=value;transfer(fd,&actual,1,sending);CHECK(actual==value);}
static unsigned description(int fd,unsigned native,unsigned *generation)
{
 char path[80],line[256];snprintf(path,sizeof(path),"/proc/thread-self/fdinfo/%d",fd);
 FILE *input=fopen(path,"r");CHECK(input);unsigned program=0,id,value;
 while(fgets(line,sizeof(line),input)){
  if(generation&&(sscanf(line,"generation: %u",&value)==1||sscanf(line,"policy_generation: %u",&value)==1))*generation=value;
  if(sscanf(line,"function: %u %u",&id,&value)==2&&id==native)program=value;
  if(sscanf(line,"policy_program: %u",&value)==1)program=value;
 }
 rewind(input);unsigned bytes,slots,preserved,passed;
#ifdef PP_MEMORY_COMPONENT
 unsigned remap_program=~0U;
#endif
 while(fgets(line,sizeof(line),input))if(sscanf(line,"policy_table: %u %u %u %u",&bytes,&slots,&preserved,&passed)==4){
  CHECK(passed==1&&bytes==112&&slots==
#ifdef PP_MEMORY_COMPONENT
   2&&preserved==96
#else
   1&&preserved==104
#endif
  );
  printf("factory-table,%u,%u,%u,%u,%u,%u,1\n",group,phase,generation?*generation:0,bytes,slots,preserved);
 }
#ifdef PP_MEMORY_COMPONENT
 rewind(input);
 while(fgets(line,sizeof(line),input))if(sscanf(line,"policy_remap_program: %u",&remap_program)==1)break;
 CHECK(remap_program==program);
 printf("factory-component-table,%u,%u,%u,%u,%u\n",group,phase,generation?*generation:0,program,remap_program);
#endif
 fclose(input);return program;
}
static int construct(void *argument)
{struct pp_file_create request={.source=*(int *)argument};return ioctl(device,PP_FILE_CREATE,&request);}
static int unchanged(void *unused){(void)unused;return 0;}
static unsigned fd_count(void)
{
 DIR *directory=opendir("/proc/thread-self/fd");CHECK(directory);unsigned count=0;struct dirent *entry;
 while((entry=readdir(directory)))if(entry->d_name[0]!='.')count++;
 closedir(directory);return count;
}
static void controls(void)
{
 unsigned count=fd_count();int saved=fcntl(PP_PROCESS_VIEW_FD,F_DUPFD_CLOEXEC,200),unrelated=open("/dev/null",O_RDWR);
 CHECK(saved>=0&&unrelated>=0);
 for(unsigned test=0;test<4;test++){
  int input=source;
  if(test==0)CHECK(!close(PP_PROCESS_VIEW_FD));
  if(test==1)CHECK(dup2(unrelated,PP_PROCESS_VIEW_FD)==PP_PROCESS_VIEW_FD);
  if(test==2)input=-1;
  if(test==3)input=unrelated;
  errno=0;int result=rt_function_view_create(&owner,construct,&input),error=errno;
  CHECK(result==-1&&error==(test==0||test==2?EBADF:test==1?EINVAL:EOPNOTSUPP));
  if(test<2)CHECK(dup2(saved,PP_PROCESS_VIEW_FD)==PP_PROCESS_VIEW_FD);
  printf("factory-control,%u,%u,%d,%d,1\n",group,test,result,error);
 }
 if(missing_view>=0){
  CHECK(dup2(missing_view,PP_PROCESS_VIEW_FD)==PP_PROCESS_VIEW_FD);
  errno=0;int result=rt_function_view_create(&owner,construct,&source),error=errno;
  CHECK(result==-1&&error==ENOENT);
  CHECK(dup2(saved,PP_PROCESS_VIEW_FD)==PP_PROCESS_VIEW_FD);
  printf("factory-lease-refusal,%u,%d,%d,1\n",group,result,error);
 }
 close(saved);close(unrelated);CHECK(fd_count()==count);
 int readonly=open("/file-store/factory-policy",O_RDONLY);CHECK(readonly>=0);
 int file=rt_function_view_create(&owner,construct,&readonly);CHECK(file>=0);
 CHECK((fcntl(file,F_GETFL)&O_ACCMODE)==O_RDONLY&&fcntl(file,F_GETFD)==FD_CLOEXEC);
 errno=0;CHECK(write(file,"!",1)==-1&&errno==EBADF);
 errno=0;CHECK(mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_SHARED,file,0)==MAP_FAILED&&errno==EACCES);
 unsigned char *p=mmap(NULL,4096,PROT_READ,MAP_SHARED,file,0);CHECK(p!=MAP_FAILED&&p[0]=='Z'&&!munmap(p,4096));
 close(readonly);close(file);CHECK(fd_count()==count);
 printf("factory-control,%u,4,-1,%d,1\n",group,EACCES);
}
#ifdef PP_MEMORY_COMPONENT
static unsigned char *remap_call(unsigned object,unsigned char *p,unsigned version,unsigned shared,unsigned kind,int keeping)
{
 unsigned long length=65536;
 unsigned byte=8192+256*group+8*object+kind;
 CHECK(p!=MAP_FAILED&&p[0]=='Z'&&!p[byte]);p[byte]=0xc0+group;
 int wanted=version==2&&!shared?-EINVAL:0;
#ifndef PP_FUNCTIONAL_ONLY
 for(unsigned window=0;window<16;window++){
  struct pp_file_measure sample={.address=(unsigned long)p};CHECK(!ioctl(device,PP_FILE_REMAP_MEASURE,&sample));
  CHECK(sample.result.calls==1024&&sample.result.sum==1024*wanted);
  printf("%s,%u,%u,%u,%u,%u,%u,%u,%u,%llu,%llu,%lld,%llu\n",keeping?"factory-retained-remap-cost":"factory-remap-cost",group,phase,object,version,programs[object],shared,kind,window,
   (unsigned long long)sample.result.calls,(unsigned long long)sample.result.cycles,(long long)sample.result.sum,(unsigned long long)sample.result.tsc_khz);
 }
#endif
 void *target=mmap(NULL,length,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);CHECK(target!=MAP_FAILED);
 errno=0;unsigned char *moved=mremap(p,length,length,MREMAP_MAYMOVE|MREMAP_FIXED,target);int error=errno;
 int actual=moved==target?0:moved==MAP_FAILED?-error:1;CHECK(actual==wanted);
 unsigned char *live=actual?p:moved;unsigned char present[16];
 errno=0;CHECK(mincore(actual?target:p,length,present)==-1&&errno==ENOMEM);
 CHECK(live[0]=='Z'&&live[byte]==0xc0+group);live[byte]=0;
 if(!keeping)CHECK(!munmap(live,length));
 printf("%s,%u,%u,%u,%u,%u,%u,%u,%d,1\n",keeping?"factory-retained-remap":"factory-remap",group,phase,object,version,programs[object],shared,kind,actual);
 return live;
}
static void remap_trial(unsigned object,int file,unsigned version,unsigned shared,unsigned kind)
{
 unsigned char *p=mmap(NULL,65536,PROT_READ|PROT_WRITE,shared?MAP_SHARED:MAP_PRIVATE,file,0);
 remap_call(object,p,version,shared,kind,0);
}
static void retained_calls(void)
{
 errno=0;CHECK(fcntl(PP_PROCESS_VIEW_FD,F_GETFD)==-1&&errno==EBADF);
 for(unsigned object=0;object<4;object++)for(unsigned shared=0;shared<2;shared++)
  retained[object][shared]=remap_call(object,retained[object][shared],versions[object],shared,0,1);
 printf("factory-retained-state,%u,%u,8,1\n",group,phase);
}
static void selector_snapshot(char *buffer,unsigned size)
{
 char path[80];snprintf(path,sizeof(path),"/proc/thread-self/fdinfo/%d",PP_PROCESS_VIEW_FD);
 int fd=open(path,O_RDONLY);CHECK(fd>=0);int length=read(fd,buffer,size-1);
 CHECK(length>0&&(unsigned)length<size-1&&!close(fd));buffer[length]=0;
}
/* The updater holds owner.update_lock across the real incomplete constructor
 * and the rendezvous. The cooperating constructor first observes contention,
 * then uses the public API. Its callback must see the restored selector. */
struct rollback_waiter {
 pthread_mutex_t lock;
 pthread_cond_t ready;
 pthread_t thread;
 unsigned flags;
 int started,file;
 atomic_int entered;
 char restored[2048];
};
static int capture_restored(void *argument)
{
 struct rollback_waiter *waiter=argument;char snapshot[2048];
 atomic_store(&waiter->entered,1);
 selector_snapshot(snapshot,sizeof(snapshot));
 CHECK(!strcmp(snapshot,waiter->restored));
 CHECK(fcntl(PP_PROCESS_VIEW_FD,F_GETFD)==(int)waiter->flags);
 return construct(&source);
}
static void *waiting_constructor(void *argument)
{
 struct rollback_waiter *waiter=argument;
 CHECK(pthread_mutex_trylock(&owner.update_lock)==EBUSY);
 CHECK(!pthread_mutex_lock(&waiter->lock));
 waiter->started=1;
 printf("factory-waiter-contended,%u,%u,%u,1\n",group,phase,waiter->flags);
 CHECK(!pthread_cond_signal(&waiter->ready)&&!pthread_mutex_unlock(&waiter->lock));
 waiter->file=rt_function_view_create(&owner,capture_restored,waiter);
 CHECK(waiter->file>=0);return NULL;
}
static int refuse_with_waiter(void *argument)
{
 struct rollback_waiter *waiter=argument;
 errno=0;int result=construct(&source),error=errno;
 CHECK(result==-1&&error==ENOENT);
 printf("factory-waiter-partial-refusal,%u,%u,%u,%d,%d\n",group,phase,waiter->flags,result,error);
 CHECK(!pthread_create(&waiter->thread,NULL,waiting_constructor,waiter));
 CHECK(!pthread_mutex_lock(&waiter->lock));
 while(!waiter->started)CHECK(!pthread_cond_wait(&waiter->ready,&waiter->lock));
 CHECK(!atomic_load(&waiter->entered));
 CHECK(!pthread_mutex_unlock(&waiter->lock));
 errno=error;return result;
}
static void check_policy(int file,unsigned version,unsigned program,unsigned flags,unsigned role,const char *tag)
{
 char path[80],line[256];snprintf(path,sizeof(path),"/proc/thread-self/fdinfo/%d",file);
 FILE *input=fopen(path,"r");CHECK(input);unsigned generation=0,split=~0U,remap=~0U;
 while(fgets(line,sizeof(line),input)){
  sscanf(line,"policy_generation: %u",&generation);
  sscanf(line,"policy_program: %u",&split);
  sscanf(line,"policy_remap_program: %u",&remap);
 }
 CHECK(!fclose(input)&&generation==version&&split==program&&remap==program);
 printf("%s-object,%u,%u,%u,%u,%u,%u,%u\n",tag,group,phase,flags,role,version,split,remap);
 for(unsigned shared=0;shared<2;shared++){
  /* Align the mapping so the split request is deliberately off the policy's
   * 64 KiB boundary. The remap uses a separate complete VMA. */
  unsigned long reserve_length=196608;
  void *reservation=mmap(NULL,reserve_length,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);CHECK(reservation!=MAP_FAILED);
  unsigned long start=((unsigned long)reservation+65535)&~65535UL;
  unsigned char *p=mmap((void*)start,131072,PROT_READ|PROT_WRITE,(shared?MAP_SHARED:MAP_PRIVATE)|MAP_FIXED,file,0);CHECK(p!=MAP_FAILED);
  if(start>(unsigned long)reservation)CHECK(!munmap(reservation,start-(unsigned long)reservation));
  unsigned long end=start+131072,limit=(unsigned long)reservation+reserve_length;
  if(end<limit)CHECK(!munmap((void*)end,limit-end));
  int wanted=version==2?-EINVAL:0;
  errno=0;int rc=mprotect(p+4096,4096,PROT_READ),error=errno;
  int actual=rc==0?0:rc==-1?-error:1;CHECK(actual==wanted);
  if(!actual)CHECK(!mprotect(p+4096,4096,PROT_READ|PROT_WRITE));
  CHECK(!munmap(p,131072));
  printf("%s-policy,%u,%u,%u,%u,%u,%u,%u,split,%d,1\n",tag,group,phase,flags,role,version,program,shared,actual);
  p=mmap(NULL,65536,PROT_READ|PROT_WRITE,shared?MAP_SHARED:MAP_PRIVATE,file,0);CHECK(p!=MAP_FAILED&&p[0]=='Z');
  unsigned byte=16384+256*group+8*phase+2*flags+role;CHECK(!p[byte]);p[byte]=0xd0+group;
  void *target=mmap(NULL,65536,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);CHECK(target!=MAP_FAILED);
  wanted=version==2&&!shared?-EINVAL:0;
  errno=0;unsigned char *moved=mremap(p,65536,65536,MREMAP_MAYMOVE|MREMAP_FIXED,target);error=errno;
  actual=moved==target?0:moved==MAP_FAILED?-error:1;CHECK(actual==wanted);
  unsigned char *live=actual?p:moved,present[16];
  errno=0;CHECK(mincore(actual?target:p,65536,present)==-1&&errno==ENOMEM);
  CHECK(live[0]=='Z'&&live[byte]==0xd0+group);live[byte]=0;CHECK(!munmap(live,65536));
  printf("%s-policy,%u,%u,%u,%u,%u,%u,%u,remap,%d,1\n",tag,group,phase,flags,role,version,program,shared,actual);
 }
}
static void rollback_policy(int file,unsigned version,unsigned program,unsigned flags,unsigned role)
{check_policy(file,version,program,flags,role,"factory-rollback");}
struct successful_update {int file,flags;};
static int construct_selected(void *argument)
{
 struct successful_update *update=argument;
 update->flags=fcntl(PP_PROCESS_VIEW_FD,F_GETFD);CHECK(update->flags>=0);
 update->file=construct(&source);return update->file<0?-1:0;
}
/* Unlike rollback, a successful replacement used to clear FD_CLOEXEC. Run
 * exactly the same diagnostic before and after the owner repair: record the
 * actual inherited selector rather than repairing it before the exec probe. */
static void successful_updates(int existing,int incoming,unsigned version,unsigned program,const char *executable)
{
 int original_flags=fcntl(PP_PROCESS_VIEW_FD,F_GETFD);CHECK(original_flags>=0);
 int previous=fcntl(PP_PROCESS_VIEW_FD,F_DUPFD_CLOEXEC,0);CHECK(previous>=0);
 for(unsigned flags=0;flags<2;flags++){
  CHECK(!fcntl(PP_PROCESS_VIEW_FD,F_SETFD,flags));unsigned count=fd_count();
  struct successful_update update={.file=-1,.flags=-1};
  CHECK(!rt_function_view_update(&owner,incoming,construct_selected,&update)&&update.file>=0);
  int selected_flags=fcntl(PP_PROCESS_VIEW_FD,F_GETFD);CHECK(selected_flags>=0);
  unsigned generation=0,next_program=description(update.file,memory_id,&generation);CHECK(generation==3-version);
  pid_t child=fork();CHECK(child>=0);
  if(!child){execl(executable,executable,"--selector-exec-probe",(char *)NULL);_exit(127);}
  int status;CHECK(waitpid(child,&status,0)==child&&WIFEXITED(status));
  int inherited=WEXITSTATUS(status)==10;CHECK(inherited||WEXITSTATUS(status)==11);
  CHECK(inherited==!(selected_flags&FD_CLOEXEC));
  check_policy(existing,version,program,flags,0,"factory-success");
  check_policy(update.file,generation,next_program,flags,1,"factory-success");
  CHECK(!close(update.file)&&fd_count()==count);
  CHECK(!rt_function_view_update(&owner,previous,unchanged,NULL));
  int restored_file=rt_function_view_create(&owner,construct,&source);CHECK(restored_file>=0);
  unsigned restored=0;CHECK(description(restored_file,memory_id,&restored)==program&&restored==version);
  CHECK(!close(restored_file)&&fd_count()==count);
  printf("factory-success-flags,%u,%u,%u,%u,%u,%d,%d,%d,1,1\n",group,phase,flags,version,generation,update.flags,selected_flags,inherited);
 }
 CHECK(!close(previous)&&!fcntl(PP_PROCESS_VIEW_FD,F_SETFD,original_flags));
}
struct restore_fault {struct rlimit limit;int entered;};
static int refuse_with_lower_limit(void *argument)
{
 struct restore_fault *fault=argument;
 /* An existing selected slot survives a lower soft limit, but Linux refuses
  * dup3 back into that slot. No descriptor is closed behind the owner. */
 CHECK(!setrlimit(RLIMIT_NOFILE,&fault->limit));
 errno=ECANCELED;return -1;
}
static int counted_constructor(void *argument)
{struct restore_fault *fault=argument;fault->entered++;return construct(&source);}
static int counted_prepare(int selected,void *argument)
{(void)selected;struct restore_fault *fault=argument;fault->entered++;errno=EINVAL;return -1;}
static void restore_faults(int existing,int incoming,unsigned version,unsigned program)
{
 struct rlimit original;CHECK(!getrlimit(RLIMIT_NOFILE,&original)&&original.rlim_cur>PP_PROCESS_VIEW_FD);
 int original_flags=fcntl(PP_PROCESS_VIEW_FD,F_GETFD);CHECK(original_flags>=0);
 for(unsigned flags=0;flags<2;flags++){
  CHECK(!fcntl(PP_PROCESS_VIEW_FD,F_SETFD,flags));unsigned count=fd_count();char before[2048],after[2048];
  selector_snapshot(before,sizeof(before));
  struct restore_fault fault={.limit=original};fault.limit.rlim_cur=PP_PROCESS_VIEW_FD;
#ifndef RT_FUNCTION_VIEW_RECOVERY
  int external=fcntl(PP_PROCESS_VIEW_FD,F_DUPFD_CLOEXEC,200);CHECK(external>=0);
#endif
  errno=0;int result=rt_function_view_update(&owner,incoming,refuse_with_lower_limit,&fault),error=errno;
  CHECK(result==-1&&error==EBADF);selector_snapshot(after,sizeof(after));CHECK(strcmp(before,after));
#ifdef RT_FUNCTION_VIEW_RECOVERY
  CHECK(owner.recovery_fd>=0&&owner.apply_error==ECANCELED&&owner.restore_error==EBADF);
  CHECK(fd_count()==count+1);int backup=owner.recovery_fd;
  errno=0;CHECK(rt_function_view_create(&owner,counted_constructor,&fault)==-1&&errno==EOWNERDEAD&&!fault.entered);
#ifdef RT_FUNCTION_VIEW_RESULT_DELIVERY
  struct rt_function_view_result delivery={-1,EINPROGRESS};errno=0;
  CHECK(rt_function_view_create_delivered(&owner,counted_constructor,&fault,&delivery)==-1&&errno==EOWNERDEAD&&!fault.entered);
  CHECK(delivery.value==-1&&delivery.error==EOWNERDEAD);
  printf("factory-delivery-pending,%u,%u,%u,%d,1\n",group,phase,flags,delivery.error);
#endif
  errno=0;CHECK(rt_function_view_update_prepared(&owner,counted_prepare,&fault,unchanged,NULL)==-1&&errno==EOWNERDEAD&&!fault.entered);
  check_policy(existing,version,program,flags,0,"factory-pending");
  errno=0;CHECK(rt_function_view_recover(&owner)==-1&&errno==EBADF&&owner.recovery_fd==backup);
  CHECK(fd_count()==count+1&&fcntl(backup,F_GETFD)==FD_CLOEXEC);
  CHECK(!setrlimit(RLIMIT_NOFILE,&original)&&!rt_function_view_recover(&owner));
  CHECK(owner.recovery_fd==-1&&owner.restore_error==0&&fd_count()==count);
  selector_snapshot(after,sizeof(after));CHECK(!strcmp(before,after)&&fcntl(PP_PROCESS_VIEW_FD,F_GETFD)==(int)flags);
  int fresh=rt_function_view_create(&owner,counted_constructor,&fault);CHECK(fresh>=0&&fault.entered==1);
  CHECK(!rt_function_view_recover(&owner)&&fcntl(fresh,F_GETFD)>=0);
  check_policy(existing,version,program,flags,0,"factory-recovery");
  check_policy(fresh,version,program,flags,1,"factory-recovery");
  CHECK(!close(fresh)&&fd_count()==count&&!rt_function_view_recover(&owner));
  printf("factory-restore-fault,%u,%u,%u,%d,%d,%d,1,1,1,1,1\n",group,phase,flags,result,error,ECANCELED);
#else
  /* Diagnostic with the exact pre-fix header: the rejected selection escapes
   * to a successful real constructor. Restore externally only after recording
   * both wrong methods; this is not credited as a successful rollback. */
  int wrong=rt_function_view_create(&owner,counted_constructor,&fault);CHECK(wrong>=0&&fault.entered==1);
  unsigned generation=0,wrong_program=description(wrong,memory_id,&generation);CHECK(generation==3-version);
  CHECK(!setrlimit(RLIMIT_NOFILE,&original));
  check_policy(wrong,generation,wrong_program,flags,0,"factory-exposed");CHECK(!close(wrong));
  CHECK(syscall(SYS_dup3,external,PP_PROCESS_VIEW_FD,flags?O_CLOEXEC:0)==PP_PROCESS_VIEW_FD&&!close(external));
  selector_snapshot(after,sizeof(after));CHECK(!strcmp(before,after)&&fd_count()==count);
  printf("factory-restore-exposed,%u,%u,%u,%d,%d,%u,%u,1\n",group,phase,flags,result,error,version,generation);
#endif
 }
 CHECK(!fcntl(PP_PROCESS_VIEW_FD,F_SETFD,original_flags));
}
static void rollback_updates(int existing,unsigned version,unsigned program)
{
 CHECK(missing_view>=0);int original_flags=fcntl(PP_PROCESS_VIEW_FD,F_GETFD);CHECK(original_flags>=0);
 for(unsigned flags=0;flags<2;flags++){
  CHECK(!fcntl(PP_PROCESS_VIEW_FD,F_SETFD,flags));unsigned count=fd_count();char before[2048],after[2048];
  selector_snapshot(before,sizeof(before));
  struct rollback_waiter waiter={.lock=PTHREAD_MUTEX_INITIALIZER,.ready=PTHREAD_COND_INITIALIZER,.flags=flags,.file=-1};
  atomic_init(&waiter.entered,0);strcpy(waiter.restored,before);
  errno=0;int result=rt_function_view_update(&owner,missing_view,refuse_with_waiter,&waiter),error=errno;
  CHECK(result==-1&&error==ENOENT);
  CHECK(!pthread_join(waiter.thread,NULL)&&atomic_load(&waiter.entered));
  selector_snapshot(after,sizeof(after));CHECK(!strcmp(before,after));
  CHECK(fcntl(PP_PROCESS_VIEW_FD,F_GETFD)==(int)flags&&fd_count()==count+1);
  int fresh=waiter.file;
  rollback_policy(existing,version,program,flags,0);rollback_policy(fresh,version,program,flags,1);
  CHECK(!close(fresh)&&fd_count()==count);
  CHECK(!pthread_cond_destroy(&waiter.ready)&&!pthread_mutex_destroy(&waiter.lock));
  printf("factory-waiter-restored,%u,%u,%u,%u,%u,1,1,1\n",group,phase,flags,version,program);
  printf("factory-rollback-update,%u,%u,%u,%u,%u,%d,%d,1,1,1\n",group,phase,flags,version,program,result,error);
 }
 CHECK(!fcntl(PP_PROCESS_VIEW_FD,F_SETFD,original_flags));
}
#endif
#ifdef PP_MEMORY_COMPONENT
static void update_delivery_pending(int incoming,unsigned flags,unsigned mode);
#include "factory_effects.h"
#include "factory_effect_cancel.h"
#include "factory_recovery_delivery.h"
#include "factory_interruptible.h"
#include "factory_effect_commit.h"
#include "factory_effect_prefix.h"
#include "factory_delivery.h"
#include "factory_update_delivery.h"
#endif
static void mapping(unsigned object,int file,unsigned version)
{
 versions[object]=version;unsigned generation=0;programs[object]=description(file,memory_id,&generation);CHECK(generation==version);
 struct stat original,actual;CHECK(!fstat(source,&original)&&!fstat(file,&actual)&&original.st_dev==actual.st_dev&&original.st_ino==actual.st_ino);
 for(unsigned shared=0;shared<2;shared++)for(unsigned kind=0;kind<2;kind++){
  unsigned long length=PP_ALIGNED_LENGTH+131072;
  void *reservation=mmap(NULL,length,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);CHECK(reservation!=MAP_FAILED);
  unsigned long start=((unsigned long)reservation+65535)&~65535UL;if(kind)start+=61440;
  void *p=mmap((void*)start,PP_ALIGNED_LENGTH,PROT_READ|PROT_WRITE,(shared?MAP_SHARED:MAP_PRIVATE)|MAP_FIXED,file,0);CHECK(p!=MAP_FAILED);
  if(start>(unsigned long)reservation)CHECK(!munmap(reservation,start-(unsigned long)reservation));
  unsigned long end=start+PP_ALIGNED_LENGTH,limit=(unsigned long)reservation+length;
  if(end<limit)CHECK(!munmap((void*)end,limit-end));
  maps[object][shared][kind]=p;
#ifdef PP_MEMORY_COMPONENT
  remap_trial(object,file,version,shared,kind);
  if(!kind){
   retained[object][shared]=mmap(NULL,65536,PROT_READ|PROT_WRITE,shared?MAP_SHARED:MAP_PRIVATE,file,0);
   CHECK(retained[object][shared]!=MAP_FAILED);
  }
#endif
 }
 printf("factory-created,%u,%u,%u,%u,%u,%lu,4,0\n",group,phase,object,version,programs[object],(unsigned long)actual.st_ino);
}
static int expected(unsigned version,unsigned shared,unsigned long address)
{return version==0||(version==2&&(!shared||(address&65535)))?-EINVAL:0;}
static void observe(unsigned count)
{
 for(unsigned object=0;object<count;object++)for(unsigned shared=0;shared<2;shared++)for(unsigned kind=0;kind<2;kind++){
  unsigned char *p=maps[object][shared][kind];unsigned long address=(unsigned long)p+4096+phase*131072;
  int wanted=expected(versions[object],shared,address);
#ifndef PP_FUNCTIONAL_ONLY
  for(unsigned window=0;window<16;window++){
   struct pp_file_measure sample={.address=(unsigned long)p};CHECK(!ioctl(device,PP_FILE_MEASURE,&sample));
   CHECK(sample.result.calls==1024&&sample.result.sum==1024*wanted);
   printf("factory-cost,%u,%u,%u,%u,%u,%u,%u,%u,%llu,%llu,%lld,%llu\n",group,phase,object,versions[object],programs[object],shared,kind,window,
    (unsigned long long)sample.result.calls,(unsigned long long)sample.result.cycles,(long long)sample.result.sum,(unsigned long long)sample.result.tsc_khz);
  }
#endif
  errno=0;int rc=mprotect((void*)address,65536,PROT_READ),error=errno;
  int actual=rc==0?0:rc==-1&&error==EINVAL?-EINVAL:1;CHECK(actual==wanted);
  if(!actual)CHECK(!mprotect((void*)address,65536,PROT_READ|PROT_WRITE));
  unsigned char *alias=mmap(NULL,PP_ALIGNED_LENGTH,PROT_READ|PROT_WRITE,MAP_SHARED,source,0);CHECK(alias!=MAP_FAILED);
  unsigned byte=1048576+256*group+8*object+phase;CHECK(!p[byte]&&!alias[byte]);p[byte]=0xb0+group;
  CHECK(p[byte]==0xb0+group&&alias[byte]==(shared?0xb0+group:0));p[byte]=0;
  CHECK(!p[byte]&&!alias[byte]&&!munmap(alias,PP_ALIGNED_LENGTH));
  printf("factory-policy,%u,%u,%u,%u,%u,%u,%u,%lu,%d,1\n",group,phase,object,versions[object],programs[object],shared,kind,address,actual);
 }
}
static void busybox(int file)
{
 int pipefd[2],status;CHECK(!pipe(pipefd));pid_t child=fork();CHECK(child>=0);
 if(!child){
  if(dup2(file,0)!=0||dup2(pipefd[1],1)!=1)_exit(2);
  close(pipefd[0]);close(pipefd[1]);
  execl("/bin/busybox","busybox","dd","bs=4096","count=1","status=none",(char*)NULL);_exit(127);
 }
 close(pipefd[1]);char bytes[4096];transfer(pipefd[0],bytes,sizeof(bytes),0);close(pipefd[0]);
 CHECK(waitpid(child,&status,0)==child&&WIFEXITED(status)&&!WEXITSTATUS(status));
 for(unsigned i=0;i<sizeof(bytes);i++)CHECK(bytes[i]=='Z');
 printf("factory-busybox,%u,%d,4096,1\n",group,child);
}
int main(int argc,char **argv)
{
 if(argc==2&&!strcmp(argv[1],"--selector-exec-probe")){
  errno=0;int flags=fcntl(PP_PROCESS_VIEW_FD,F_GETFD);
  return flags>=0?10:errno==EBADF?11:12;
 }
 if(argc!=8)return 2;
 alarm(90);setvbuf(stdout,NULL,_IOLBF,0);
 group=atoi(argv[1]);device=atoi(argv[2]);int next=atoi(argv[3]),input=atoi(argv[5]),output=atoi(argv[6]);memory_id=atoi(argv[4]);
 missing_view=atoi(argv[7]);
 CHECK(rt_function_view_enter_private(PP_PROCESS_VIEW_FD,PP_PROCESS_VIEW_FD)==PP_PROCESS_VIEW_FD);
 cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(2+group,&mask);CHECK(!sched_setaffinity(0,sizeof(mask),&mask));
 struct __user_cap_header_struct header={_LINUX_CAPABILITY_VERSION_3,0};struct __user_cap_data_struct caps[2]={};
 CHECK(!syscall(SYS_capget,&header,caps)&&getuid()==1000&&getgid()==1000&&!getgroups(0,NULL)&&
  !caps[0].effective&&!caps[1].effective&&!caps[0].permitted&&!caps[1].permitted&&!caps[0].inheritable&&!caps[1].inheritable);
 printf("factory-identity,%u,%d,%d,%d,1000,0\n",group,getpid(),getppid(),getpgrp());
 source=open("/file-store/factory-policy",O_RDWR);CHECK(source>=0);controls();
#ifndef PP_MEMORY_COMPONENT
 if(missing_view>=0)CHECK(!close(missing_view));
#endif
 int first=rt_function_view_create(&owner,construct,&source);CHECK(first>=0);
 mapping(0,first,group+1);
#ifdef PP_MEMORY_COMPONENT
 rollback_updates(first,group+1,programs[0]);
 restore_faults(first,next,group+1,programs[0]);
 successful_updates(first,next,group+1,programs[0],argv[0]);
 effect_updates(first,next,group+1,programs[0]);
 cancel_updates(first,next,group+1,programs[0]);
 recovery_delivery_updates(first,next,group+1,programs[0]);
 interrupt_updates(first,next,group+1,programs[0]);
 commit_updates(first,next,group+1,programs[0]);
 prefix_updates(first,next,group+1,programs[0]);
 delivery_updates(group+1,programs[0]);
 update_delivery_updates(next,group+1);
 int previous=fcntl(PP_PROCESS_VIEW_FD,F_DUPFD_CLOEXEC,0);CHECK(previous>=0);
#endif
 observe(1);token(output,'r',1);token(input,'g',0);
 phase=1;CHECK(rt_function_view_update(&owner,next,unchanged,NULL)==0);close(next);
 mapping(1,first,group+1);int second=rt_function_view_create(&owner,construct,&source);CHECK(second>=0);
 mapping(2,second,2-group);
#ifdef PP_MEMORY_COMPONENT
 rollback_updates(second,2-group,programs[2]);CHECK(!close(missing_view));
 restore_faults(second,previous,2-group,programs[2]);
 successful_updates(second,previous,2-group,programs[2],argv[0]);
 effect_updates(second,previous,2-group,programs[2]);
 cancel_updates(second,previous,2-group,programs[2]);
 recovery_delivery_updates(second,previous,2-group,programs[2]);
 interrupt_updates(second,previous,2-group,programs[2]);
 commit_updates(second,previous,2-group,programs[2]);
 prefix_updates(second,previous,2-group,programs[2]);
 delivery_updates(2-group,programs[2]);update_delivery_updates(previous,2-group);CHECK(!close(previous));
#endif
 observe(3);
 struct rt_function_view_offer offer={getpid(),second,0};transfer(output,&offer,sizeof(offer),1);transfer(input,&offer,sizeof(offer),0);
 phase=2;int peer=rt_function_view_pull(&offer);CHECK(peer>=0);mapping(3,peer,group+1);busybox(peer);
 token(output,'r',1);token(input,'g',0);close(first);close(second);close(peer);close(PP_PROCESS_VIEW_FD);
 observe(4);
#ifdef PP_MEMORY_COMPONENT
 retained_calls();
#endif
 token(output,'r',1);token(input,'g',0);
 int release[2];CHECK(!pipe(release));pid_t child=fork();CHECK(child>=0);
 if(!child){close(release[1]);token(release[0],'g',0);phase=3;observe(4);
#ifdef PP_MEMORY_COMPONENT
  retained_calls();
  for(unsigned object=0;object<4;object++)for(unsigned shared=0;shared<2;shared++)CHECK(!munmap(retained[object][shared],65536));
#endif
  close(release[0]);_exit(0);}
 close(release[0]);
 for(unsigned object=0;object<4;object++)for(unsigned shared=0;shared<2;shared++)for(unsigned kind=0;kind<2;kind++)CHECK(!munmap(maps[object][shared][kind],PP_ALIGNED_LENGTH));
#ifdef PP_MEMORY_COMPONENT
 for(unsigned object=0;object<4;object++)for(unsigned shared=0;shared<2;shared++)CHECK(!munmap(retained[object][shared],65536));
 printf("factory-retained-parent-release,%u,%d,8,1\n",group,child);
#endif
 printf("factory-child,%u,%d,%d,16\n",group,child,getpid());token(output,'r',1);token(input,'g',0);token(release[1],'g',1);close(release[1]);
 int status;CHECK(waitpid(child,&status,0)==child&&WIFEXITED(status)&&!WEXITSTATUS(status));close(source);close(device);
 CHECK(!pthread_mutex_destroy(&owner.update_lock));printf("factory-worker,%u,%d,0\n",group,getpid());return 0;
}
