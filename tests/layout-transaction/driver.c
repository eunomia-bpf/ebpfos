// SPDX-License-Identifier: GPL-2.0-only
/* Diagnostic of the stopped L1 primitive, not a complete layout linker. */
#include <linux/module.h>
#include <linux/kthread.h>
#include <linux/delay.h>
#include <linux/sched.h>
#include <linux/mutex.h>
#include <linux/string.h>
#include <linux/sort.h>
#include <asm/text-patching.h>
#include "code_quiescence.h"
#ifdef EPOCH_JOURNAL
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/uaccess.h>
#include "function_entries.h"
#include "journal.h"
static int journal_fd;
#endif

struct epoch_record { u64 left, right; };
struct epoch_record epoch_records[8];
DEFINE_MUTEX(epoch_mutex);
extern u64 epoch_read_old(unsigned int);
extern u64 epoch_read_new(unsigned int);
extern void epoch_write_old(unsigned int, u64);
extern void epoch_write_new(unsigned int, u64);
#ifdef EPOCH_JOURNAL
static const void *const epoch_entry_storage[] = { epoch_read_old, epoch_write_old };
static const u8 epoch_entry_offset_storage[] = {4,4};
const void *const *const ebpfos_native_entry_functions = epoch_entry_storage;
const u8 *const ebpfos_native_entry_offsets = epoch_entry_offset_storage;
const u32 ebpfos_native_entry_function_count = 2;
#endif

extern int gm_migrate_generated(const void *, size_t, void *, size_t);
extern int gm_migrate_reverse_generated(const void *, size_t, void *, size_t);

static u64 expected[8];
static atomic_t bad_reads = ATOMIC_INIT(0);
static atomic64_t reads = ATOMIC64_INIT(0);
static unsigned int failures;
static void expect(const char *name, long actual, long wanted)
{
 pr_info("layout-transaction,%s,%ld,%ld\n",name,actual,wanted);
 if (actual != wanted) ++failures;
}
/* Cold observations read both retained fields; the weighted reader alone
 * could hide compensating field corruption. No version calls this helper.
 */
static void check_fields(const char *stage, bool new_layout, u64 progress)
{
 unsigned int i;
 for (i=0;i<8;++i) {
  u64 fields[2];
  memcpy(fields,&epoch_records[i],sizeof(fields));
  expect(stage,fields[new_layout ? 1 : 0],11+i+progress);
  expect(stage,fields[new_layout ? 0 : 1],7+i);
 }
}
static int reader(void *unused)
{
 unsigned int i;
 while (!kthread_should_stop()) {
  for (i = 0; i < 8; ++i) {
   if (epoch_read_old(i) != expected[i]) atomic_inc(&bad_reads);
   atomic64_inc(&reads);
  }
  cond_resched();
 }
 return 0;
}
static const struct ebpfos_code_range ranges[] = {
 { (unsigned long)epoch_read_old, (unsigned long)epoch_read_old + EPOCH_OLD_READ_SIZE },
 { (unsigned long)epoch_write_old, (unsigned long)epoch_write_old + EPOCH_OLD_WRITE_SIZE },
 { (unsigned long)epoch_read_new, (unsigned long)epoch_read_new + EPOCH_NEW_READ_SIZE },
 { (unsigned long)epoch_write_new, (unsigned long)epoch_write_new + EPOCH_NEW_WRITE_SIZE },
};
struct change {
 bool reverse, inject, saved;
 u8 before[sizeof(epoch_records)] __aligned(__alignof__(struct epoch_record));
 u8 next[sizeof(epoch_records)] __aligned(__alignof__(struct epoch_record));
};
static int migrate(void *opaque)
{
 struct change *change = opaque;
 unsigned int i;
 int error = ebpfos_code_stopped_ranges(ranges, ARRAY_SIZE(ranges));
 if (error) return error;
 memcpy(change->before, epoch_records, sizeof(epoch_records));
 change->saved = true;
 for (i = 0; i < ARRAY_SIZE(epoch_records); ++i) {
  error = change->reverse ?
   gm_migrate_reverse_generated(&epoch_records[i], sizeof(epoch_records[i]),
    change->next+i*sizeof(struct epoch_record), sizeof(struct epoch_record)) :
   gm_migrate_generated(&epoch_records[i], sizeof(epoch_records[i]),
    change->next+i*sizeof(struct epoch_record), sizeof(struct epoch_record));
  if (error) return error;
 }
 for (i = 0; i < ARRAY_SIZE(epoch_records); ++i) {
  memcpy(&epoch_records[i], change->next+i*sizeof(struct epoch_record), sizeof(epoch_records[i]));
  if (change->inject && i == ARRAY_SIZE(epoch_records)/2) return -ECANCELED;
 }
 return 0;
}
static void undo(void *opaque)
{
 struct change *change = opaque;
 if (change->saved) memcpy(epoch_records, change->before, sizeof(epoch_records));
}
static int pair_order(const void *a, const void *b)
{
 const struct text_poke_pair *x = a, *y = b;
 return x->addr < y->addr ? -1 : x->addr > y->addr;
}
static int entry_pair(struct text_poke_pair *pair, void *source, void *target)
{
 static const u8 endbr[] = { 0xf3, 0x0f, 0x1e, 0xfa };
 static const u8 nop[] = { 0x0f, 0x1f, 0x44, 0x00, 0x08 };
 u8 bytes[9];
 long displacement = (unsigned long)target + 9 - ((unsigned long)source + 9);
 s32 relative = displacement;
 if (displacement != (s32)displacement) return -ERANGE;
 memcpy(bytes, source, sizeof(bytes));
 if (memcmp(bytes,endbr,4) || memcmp(bytes+4,nop,5)) return -ENOEXEC;
 pair->addr = source + 4;
 memcpy(pair->before, bytes+4, 5);
 memcpy(bytes, target, sizeof(bytes));
 if (memcmp(bytes,endbr,4) || memcmp(bytes+4,nop,5)) return -ENOEXEC;
 pair->after[0] = 0xe9;
 memcpy(pair->after+1, &relative, sizeof(relative));
 return 0;
}
static int run_epoch(struct text_poke_pair *pairs, bool reverse, bool inject)
{
 struct change change = { .reverse = reverse, .inject = inject };
 int error, retry;
 for (retry = 0; retry < 100; ++retry) {
#ifdef EPOCH_JOURNAL
  error = ebpfos_function_entries_epoch(journal_fd, reverse ? 1 : 0,
   reverse ? 0 : 1, migrate, undo, &change);
#else
  error = smp_text_poke_quiescent_transaction(pairs, 2, migrate, undo, &change);
#endif
  if (error != -EADDRINUSE && error != -EBUSY) return error;
  usleep_range(1000,2000);
 }
 return error;
}
static int epoch_test(void)
{
 struct text_poke_pair pairs[2], reverse[2], stale[2];
 struct task_struct *worker;
 struct change change = {};
 unsigned int i, attempt;
 int error;
 for (i = 0; i < 8; ++i) {
  epoch_records[i] = (struct epoch_record){11+i,7+i};
  expected[i] = (11+i)*3+7+i;
 }
 error = entry_pair(&pairs[0], epoch_read_old, epoch_read_new);
 if (!error) error = entry_pair(&pairs[1], epoch_write_old, epoch_write_new);
 expect("compiler-entry-reservations", error, 0);
 if (error) return error;
 sort(pairs,2,sizeof(*pairs),pair_order,NULL);
 memcpy(stale,pairs,sizeof(stale));stale[1].before[0] ^= 1;
 expect("stale-pair-no-update",smp_text_poke_quiescent_transaction(stale,2,migrate,undo,&change),-ESTALE);
 expect("stale-data-not-touched",change.saved,0);
#ifdef EPOCH_JOURNAL
 expect("journal-stale-generation",ebpfos_function_entries_epoch(journal_fd,1,0,migrate,undo,&change),-ESTALE);
 expect("journal-stale-data-not-touched",change.saved,0);
#endif
 mutex_lock(&epoch_mutex);
 worker = kthread_run(reader,NULL,"epoch-reader");
 if (IS_ERR(worker)) {mutex_unlock(&epoch_mutex);return PTR_ERR(worker);}
 for (attempt=0;attempt<5000 && READ_ONCE(worker->__state)!=TASK_UNINTERRUPTIBLE;++attempt)
  usleep_range(1000,2000);
 expect("ordinary-mutex-wait-observed",READ_ONCE(worker->__state)==TASK_UNINTERRUPTIBLE,1);
#ifdef EPOCH_JOURNAL
 expect("old-frame-refused",ebpfos_function_entries_epoch(journal_fd,0,1,migrate,undo,&change),-EADDRINUSE);
#else
 expect("old-frame-refused",smp_text_poke_quiescent_transaction(pairs,2,migrate,undo,&change),-EADDRINUSE);
#endif
 expect("old-frame-no-data-write",change.saved,0);
 mutex_unlock(&epoch_mutex);
 expect("partial-data-write-undone",run_epoch(pairs,false,true),-ECANCELED);
 for (i=0;i<8;++i) expect("old-value-after-undo",epoch_read_old(i),expected[i]);
 check_fields("fields-after-undo",false,0);
 error=run_epoch(pairs,false,false);expect("forward-publication",error,0);
 if (!error) {
  for (i=0;i<8;++i) expect("new-value",epoch_read_old(i),expected[i]);
  check_fields("fields-after-forward",true,0);
  kthread_stop(worker);worker=NULL;
  for (i=0;i<8;++i) {epoch_write_old(i,13);expected[i]+=39;}
  worker=kthread_run(reader,NULL,"epoch-reader");
  if (IS_ERR(worker)) worker=NULL;
  memcpy(reverse,pairs,sizeof(reverse));
  for(i=0;i<2;++i) {
   memcpy(reverse[i].before,pairs[i].after,5);
   memcpy(reverse[i].after,pairs[i].before,5);
  }
  expect("reverse-current-values",run_epoch(reverse,true,false),0);
  for (i=0;i<8;++i) expect("retained-progress",epoch_read_old(i),expected[i]);
  check_fields("fields-after-reverse",false,13);
 }
 if (worker) kthread_stop(worker);
 expect("concurrent-read-errors",atomic_read(&bad_reads),0);
 expect("ordinary-read-calls-positive",atomic64_read(&reads)>0,1);
 expect("failures",failures,0);
 return failures ? -EINVAL : 0;
}
#ifdef EPOCH_JOURNAL
static long epoch_ioctl(struct file *file, unsigned int command, unsigned long argument)
{
 struct epoch_journal_request request;
 struct ebpfos_function_link entries[2];
 unsigned int i;
 int error;
 if (command == EPOCH_JOURNAL_FORWARD) {
  error = run_epoch(NULL,false,false);
  expect("forward-before-active-close",error,0);
  return error;
 }
 if (command == EPOCH_JOURNAL_READ) {
  for (i=0;i<8;++i) expect("after-active-close",epoch_read_old(i),expected[i]);
  check_fields("fields-after-active-close",true,13);
  return failures ? -EINVAL : 0;
 }
 if (command == EPOCH_JOURNAL_RUN) return epoch_test();
 if (command != EPOCH_JOURNAL_OPEN) return -ENOTTY;
 if (copy_from_user(&request,(void __user *)argument,sizeof(request))) return -EFAULT;
 for (i=0;i<2;++i) entries[i] = (struct ebpfos_function_link){request.sources[i],
  request.btf_fd + 1,request.targets[i],request.targets[i]};
 journal_fd = ebpfos_function_entries_open_epoch(request.btf_fd,entries,2);
 expect("journal-open-native-module",journal_fd>=0,1);
 if (journal_fd < 0) return journal_fd;
 request.journal_fd = journal_fd;
 /* Return the retained journal even if a diagnostic assertion fails, so the
  * controller owns its descriptor and can report/restore before unloading.
  */
 if (copy_to_user((void __user *)argument,&request,sizeof(request))) return -EFAULT;
 return 0;
}
static const struct file_operations epoch_operations = { .owner=THIS_MODULE,
 .unlocked_ioctl=epoch_ioctl, .llseek=noop_llseek };
static struct miscdevice epoch_device = { .minor=MISC_DYNAMIC_MINOR,
 .name="epoch-journal", .fops=&epoch_operations, .mode=0600 };
static int __init epoch_test_init(void) {return misc_register(&epoch_device);}
static void __exit epoch_test_exit(void) {misc_deregister(&epoch_device);}
#else
static int __init epoch_test_init(void) {return epoch_test();}
static void __exit epoch_test_exit(void) {}
#endif
module_init(epoch_test_init);
module_exit(epoch_test_exit);
MODULE_LICENSE("GPL");
