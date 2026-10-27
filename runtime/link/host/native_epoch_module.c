// SPDX-License-Identifier: GPL-2.0-only
/* Cold fixed-image experiment. No source function calls this controller. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/uaccess.h>
#include <linux/sysfs.h>
#include <linux/slab.h>
#include <linux/mutex.h>
#include <linux/kthread.h>
#include <linux/delay.h>
#include <asm/text-patching.h>
#include "code_quiescence.h"
#include "function_entries.h"
#include "native_epoch.h"
#include "epoch-descriptors.h"
extern int gm_migrate_generated(const void *,size_t,void *,size_t);
extern int gm_migrate_reverse_generated(const void *,size_t,void *,size_t);
static DEFINE_MUTEX(control_lock);
static int journal_fd=-1;
static unsigned int generation,failures;
static char *observer_buffer;
#ifndef EPOCH_ORACLE
struct reader {
 struct task_struct *task;
 char *buffer;
 const struct epoch_getter *getter;
 long wanted;
 atomic64_t calls,bad;
};
static struct reader readers[ARRAY_SIZE(epoch_getters)];
static unsigned int frame_refusals;
#endif
struct observation { long actual,wanted; };
struct change {
 bool reverse,inject,saved,diagnostic,same_layout,modified;
 unsigned int count;
 struct observation observations[ARRAY_SIZE(epoch_getters)*3];
 u8 before[ARRAY_SIZE(epoch_objects)][EPOCH_BYTES] __aligned(EPOCH_ALIGNMENT);
 u8 next[ARRAY_SIZE(epoch_objects)][EPOCH_BYTES] __aligned(EPOCH_ALIGNMENT);
};
static void expect(const char *label,long actual,long wanted)
{
 pr_info("native-epoch,%s,%ld,%ld\n",label,actual,wanted);
 if(actual!=wanted)++failures;
}
static unsigned long long field_value(const void *object,const struct epoch_field *field,bool next)
{
 unsigned long long value=0;
 memcpy(&value,object+(next?field->new_offset:field->old_offset),field->bytes);
 return value;
}
static void seed_objects(void)
{
 unsigned int i,j;
 for(i=0;i<ARRAY_SIZE(epoch_objects);++i)
  for(j=0;j<ARRAY_SIZE(epoch_fields);++j)
   memcpy(epoch_objects[i]+epoch_fields[j].old_offset,&epoch_fields[j].seed,epoch_fields[j].bytes);
}
/* Source proof admits only two unused pointer arguments, a scalar load and
 * a fixed integer format. The buffer is allocated before stop_machine. */
static void observe(struct change *change,unsigned int version,bool seeded)
{
 unsigned int i;
 for(i=0;i<ARRAY_SIZE(epoch_getters);++i){
  const struct epoch_getter *getter=&epoch_getters[i];
  const struct epoch_field *field=&epoch_fields[getter->field];
  unsigned long address=version==0?getter->old:version==1?getter->first:getter->second;
  typeof(((struct kobj_attribute *)0)->show) function=(void *)address;
  ssize_t length;
  long actual=-EINVAL,wanted;
  unsigned long long value=seeded?field->seed:field_value(epoch_objects[getter->object],field,generation!=0);
  memset(observer_buffer,0,PAGE_SIZE);
  length=function(NULL,NULL,observer_buffer);
  if(length>0&&length<PAGE_SIZE){
   if(getter->signed_format){int parsed;if(!kstrtoint(observer_buffer,10,&parsed))actual=parsed;}
   else {unsigned int parsed;if(!kstrtouint(observer_buffer,10,&parsed))actual=parsed;}
  }
  wanted=getter->signed_format?(long)(s32)value:(long)(u32)value;
  change->observations[change->count++]=(struct observation){actual,wanted};
 }
}
static int migrate_objects(bool reverse,u8 target[][EPOCH_BYTES])
{
 unsigned int i;
 for(i=0;i<ARRAY_SIZE(epoch_objects);++i){
  int error=reverse?gm_migrate_reverse_generated(epoch_objects[i],EPOCH_BYTES,target[i],EPOCH_BYTES):
   gm_migrate_generated(epoch_objects[i],EPOCH_BYTES,target[i],EPOCH_BYTES);
  if(error)return error;
 }
 return 0;
}
static void copy_objects(u8 source[][EPOCH_BYTES])
{
 unsigned int i;
 for(i=0;i<ARRAY_SIZE(epoch_objects);++i)memcpy(epoch_objects[i],source[i],EPOCH_BYTES);
}
static int update(void *opaque)
{
 struct change *change=opaque;
 unsigned int i;
 int error=ebpfos_code_stopped_ranges(epoch_ranges,ARRAY_SIZE(epoch_ranges));
 if(error)return error;
 for(i=0;i<ARRAY_SIZE(epoch_objects);++i)memcpy(change->before[i],epoch_objects[i],EPOCH_BYTES);
 change->saved=true;
 if(change->same_layout)return 0;
 if(change->diagnostic){
  seed_objects();observe(change,0,true);
#ifndef EPOCH_ORACLE
  error=migrate_objects(false,change->next);if(error)return error;
  copy_objects(change->next);observe(change,1,true);
  error=migrate_objects(true,change->next);if(error)return error;
  copy_objects(change->next);observe(change,0,true);
#endif
  copy_objects(change->before);
 }
 if(change->inject){
  seed_objects();
  error=migrate_objects(false,change->next);if(error)return error;
  memcpy(epoch_objects[0],change->next[0],EPOCH_BYTES/2);
  change->modified=memcmp(epoch_objects[0],change->before[0],EPOCH_BYTES)!=0;
  return -ECANCELED;
 }
#ifndef EPOCH_ORACLE
 error=migrate_objects(change->reverse,change->next);if(error)return error;
 copy_objects(change->next);
#endif
 return 0;
}
static void undo(void *opaque)
{
 struct change *change=opaque;
 if(change->saved)copy_objects(change->before);
}
static void report_observations(struct change *change)
{
 unsigned int i;
 for(i=0;i<change->count;++i)expect("source-getter",change->observations[i].actual,change->observations[i].wanted);
}
#ifndef EPOCH_ORACLE
/* Diagnostic callers, outside every replaced Linux body. Each owns its page
 * and compares against the initial logical value, never a raw layout read. */
static int reader_main(void *opaque)
{
 struct reader *reader=opaque;
 typeof(((struct kobj_attribute *)0)->show) function=(void *)reader->getter->old;
 while(!kthread_should_stop()){
  ssize_t length=function(NULL,NULL,reader->buffer);
  long value=-EINVAL;
  if(length>0&&length<PAGE_SIZE){
   if(reader->getter->signed_format){int parsed;if(!kstrtoint(reader->buffer,10,&parsed))value=parsed;}
   else {unsigned int parsed;if(!kstrtouint(reader->buffer,10,&parsed))value=parsed;}
  }
  if(value!=reader->wanted)atomic64_inc(&reader->bad);
  atomic64_inc(&reader->calls);
  cond_resched();
 }
 return 0;
}
static void stop_readers(void)
{
 unsigned int i;
 for(i=0;i<ARRAY_SIZE(readers);++i){
  if(readers[i].task){kthread_stop(readers[i].task);readers[i].task=NULL;}
  if(readers[i].buffer){free_page((unsigned long)readers[i].buffer);readers[i].buffer=NULL;}
 }
}
static int reader_progress(void)
{
 unsigned int i,attempt;
 s64 initial[ARRAY_SIZE(readers)];
 for(i=0;i<ARRAY_SIZE(readers);++i)initial[i]=atomic64_read(&readers[i].calls);
 for(attempt=0;attempt<1000;++attempt){
  bool ready=true;
  for(i=0;i<ARRAY_SIZE(readers);++i)if(readers[i].task&&atomic64_read(&readers[i].calls)-initial[i]<256)ready=false;
  if(ready)break;
  usleep_range(1000,2000);
 }
 for(i=0;i<ARRAY_SIZE(readers);++i)if(readers[i].task){
  s64 count=atomic64_read(&readers[i].calls)-initial[i];
  pr_info("native-epoch-progress,%u,%u,%lld\n",generation,i,count);
  expect("reader-progress",count>=256,1);
  expect("reader-errors",atomic64_read(&readers[i].bad),0);
 }
 return attempt==1000?-ETIMEDOUT:0;
}
static int start_readers(void)
{
 unsigned int i;
 for(i=0;i<ARRAY_SIZE(readers);++i){
  const struct epoch_field *field=&epoch_fields[epoch_getters[i].field];
  unsigned long long value=field_value(epoch_objects[epoch_getters[i].object],field,false);
  if(readers[i].task)return -EBUSY;
  readers[i].getter=&epoch_getters[i];
  readers[i].wanted=epoch_getters[i].signed_format?(long)(s32)value:(long)(u32)value;
  readers[i].buffer=(char *)get_zeroed_page(GFP_KERNEL);
  if(!readers[i].buffer){stop_readers();return -ENOMEM;}
  atomic64_set(&readers[i].calls,0);atomic64_set(&readers[i].bad,0);
  readers[i].task=kthread_run(reader_main,&readers[i],"epoch-observer-%u",i);
  if(IS_ERR(readers[i].task)){int error=PTR_ERR(readers[i].task);readers[i].task=NULL;stop_readers();return error;}
 }
 return reader_progress();
}
static void check_text(unsigned int state)
{
 unsigned int i;
 for(i=0;i<ARRAY_SIZE(epoch_text);++i){
  const u8 *address=(void *)epoch_text[i].address;
  if(!state)expect("entry-restored",memcmp(address,epoch_text[i].original,5),0);
  else {
   s32 displacement;unsigned long target=state==1?epoch_text[i].first:epoch_text[i].second;
   memcpy(&displacement,address+1,4);
   expect("entry-target",address[0]==0xe9&&epoch_text[i].address+5+displacement==target,1);
  }
 }
}
static int step(unsigned int from,unsigned int to,bool inject,bool diagnostic)
{
 struct change change={.reverse=to==0,.inject=inject,.diagnostic=diagnostic,.same_layout=from&&to};
 int error,attempt;
 for(attempt=0;attempt<1000;++attempt){
  error=ebpfos_function_entries_epoch(journal_fd,from,to,update,undo,&change);
  if(error!=-EADDRINUSE&&error!=-EBUSY)break;
  if(change.saved){expect("refused-before-data-write",change.saved,0);return -EINVAL;}
  ++frame_refusals;
  usleep_range(1000,2000);
 }
 report_observations(&change);
 check_text(error?generation:to);
 if(error==-ESTALE)expect("stale-no-data-write",change.saved,0);
 if(error==-ECANCELED){
  unsigned int i;
  expect("partial-write-observed",change.modified,1);
  for(i=0;i<ARRAY_SIZE(epoch_objects);++i)expect("rollback-bytes",memcmp(epoch_objects[i],change.before[i],EPOCH_BYTES),0);
 }
 if(!error){
  unsigned int i,j;
  for(i=0;i<ARRAY_SIZE(epoch_objects);++i)for(j=0;j<ARRAY_SIZE(epoch_fields);++j)
   expect("migration-field",field_value(epoch_objects[i],&epoch_fields[j],to!=0),field_value(change.before[i],&epoch_fields[j],from!=0));
  generation=to;
  change.count=0;observe(&change,0,false);report_observations(&change);
  if(reader_progress())return -ETIMEDOUT;
 }
 return error;
}
static long control(struct file *file,unsigned int command,unsigned long argument)
{
 struct native_epoch_request request;
 int error=0;
 mutex_lock(&control_lock);
 if(command==NATIVE_EPOCH_READERS){
  error=generation?-EBUSY:start_readers();
 }else if(command==NATIVE_EPOCH_READERS_STOP){
  unsigned int i;
  for(i=0;i<ARRAY_SIZE(readers);++i)expect("final-reader-errors",atomic64_read(&readers[i].bad),0);
  stop_readers();
  pr_info("native-epoch-refusals,%u\n",frame_refusals);
  if(failures)error=-EINVAL;
 }else if(command==NATIVE_EPOCH_OPEN){
  if(journal_fd>=0){error=-EBUSY;goto done;}
  journal_fd=ebpfos_function_entries_open_epoch(U32_MAX,epoch_links,ARRAY_SIZE(epoch_links));
  if(journal_fd<0){error=journal_fd;goto done;}
  request=(struct native_epoch_request){.fd=journal_fd};
  if(copy_to_user((void __user *)argument,&request,sizeof(request)))error=-EFAULT;
 }else if(command==NATIVE_EPOCH_TEST){
  expect("stale",step(1,0,false,false),-ESTALE);
  expect("partial-write",step(0,1,true,false),-ECANCELED);
  expect("forward",step(0,1,false,true),0);
  if(failures)error=-EINVAL;
 }else if(command==NATIVE_EPOCH_STEP){
  if(copy_from_user(&request,(void __user *)argument,sizeof(request))){error=-EFAULT;goto done;}
  error=step(request.from,request.to,false,false);expect("transition",error,0);
 }else error=-ENOTTY;
done:
 mutex_unlock(&control_lock);return error;
}
static const struct file_operations operations={.owner=THIS_MODULE,.unlocked_ioctl=control};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="native-epoch",.fops=&operations,.mode=0600};
#endif
static int __init start(void)
{
 if(system_state!=SYSTEM_RUNNING)return -EAGAIN;
 observer_buffer=(char *)get_zeroed_page(GFP_KERNEL);if(!observer_buffer)return -ENOMEM;
#ifdef EPOCH_ORACLE
 {
  struct change change={.diagnostic=true};
  int error=smp_text_poke_quiescent_transaction(NULL,0,update,undo,&change);
  expect("oracle-transaction",error,0);report_observations(&change);
  free_page((unsigned long)observer_buffer);
  return error?error:failures?-EINVAL:0;
 }
#else
 return misc_register(&device);
#endif
}
static void __exit finish(void)
{
#ifndef EPOCH_ORACLE
 stop_readers();misc_deregister(&device);free_page((unsigned long)observer_buffer);
#endif
}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
