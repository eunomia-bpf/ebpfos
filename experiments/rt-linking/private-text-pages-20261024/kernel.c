// SPDX-License-Identifier: GPL-2.0-only
/* Isolated, built-in native text-page experiment. Not a general link API.
 * Only this immutable full-page test export is eligible. No code is admitted
 * by this driver, and no claim about general source compatibility is made.
 */
#include <linux/capability.h>
#include <linux/completion.h>
#include <linux/fs.h>
#include <linux/hrtimer.h>
#include <linux/init.h>
#include <linux/kthread.h>
#include <linux/miscdevice.h>
#include <linux/mm.h>
#include <linux/moduleparam.h>
#include <linux/mutex.h>
#include <linux/slab.h>
#include <linux/uaccess.h>
#include <linux/vmalloc.h>
#include <linux/workqueue.h>
#include <asm/mmu_context.h>
#include <asm/pgalloc.h>
#include <asm/set_memory.h>
#include <asm/text_page_test.h>
#include <asm/tlbflush.h>
#include "text_page_control.h"

extern unsigned long native_text_probe(unsigned long, unsigned long *);
extern char native_text_aux[], native_text_second[], native_text_second_end[];
static DEFINE_MUTEX(control_lock);
static bool registered;
/* Negative control for this test image only: demonstrate the stale sibling
 * entry caused by omitting CPA propagation. No changed permission is used.
 */
static bool mirror_cpa = true;
module_param(mirror_cpa, bool, 0400);
static atomic_t live_views = ATOMIC_INIT(0), released_views = ATOMIC_INIT(0);
struct counter_line { unsigned long value; char pad[120]; } __aligned(128);
static struct counter_line shared_counts[3];

struct text_page_view {
 pud_t *pud;
 pmd_t *pmd;
 pte_t *pte;
 unsigned long text[2], address;
 pgd_t original;
 struct work_struct release_work;
};

static unsigned long target(void) { return (unsigned long)native_text_probe; }

/* Called with pgd_lock held. Unchanged mappings stay shared. Only the path
 * to this one text page is private; its sibling entries follow init_mm.
 */
bool text_page_test_sync_path(struct mm_struct *mm, unsigned long address)
{
 struct text_page_view *view = mm->context.text_page_view;
 pud_t *pud;
 pmd_t *pmd;
 pte_t *pte;
 unsigned long a;
 unsigned int i;
 if (!view || pgd_index(address) != pgd_index(view->address)) return false;
 a = view->address;
 pud = pud_offset(p4d_offset(pgd_offset_k(a), a), a);
 pmd = pmd_offset(pud, a);
 pte = pte_offset_kernel(pmd, a);
 pud -= pud_index(a); pmd -= pmd_index(a); pte -= pte_index(a);
 for (i=0;i<PTRS_PER_PUD;++i)
  if (i!=pud_index(a)) set_pud(&view->pud[i], READ_ONCE(pud[i]));
 for (i=0;i<PTRS_PER_PMD;++i)
  if (i!=pmd_index(a)) set_pmd(&view->pmd[i], READ_ONCE(pmd[i]));
 for (i=0;i<PTRS_PER_PTE;++i)
  if (i!=pte_index(a)) set_pte(&view->pte[i], READ_ONCE(pte[i]));
 return mm->context.text_page_selected;
}

void text_page_test_sync_cpa(void)
{
 if (READ_ONCE(registered) && mirror_cpa)
  arch_sync_kernel_mappings(target(), target()+PAGE_SIZE);
}

static void free_view(struct work_struct *work)
{
 struct text_page_view *view = container_of(work, struct text_page_view, release_work);
 unsigned int i;
 for (i=0;i<2;++i) if (view->text[i]) {
  set_memory_rw(view->text[i],1);
  free_page(view->text[i]);
 }
 if (view->pud) free_page((unsigned long)view->pud);
 if (view->pmd) free_page((unsigned long)view->pmd);
 if (view->pte) free_page((unsigned long)view->pte);
 kfree(view);
 atomic_dec(&live_views); atomic_inc(&released_views);
}

/* pgd_free runs after cleanup_lazy_tlbs: no CPU can retain this mm. CPA
 * cleanup can sleep, so defer it rather than adding sleep to __mmdrop.
 */
void text_page_test_release(struct mm_struct *mm)
{
 struct text_page_view *view;
 spin_lock(&pgd_lock);
 view = mm->context.text_page_view;
 if (view) {
  set_pgd(&mm->pgd[pgd_index(view->address)], view->original);
  mm->context.text_page_view = NULL;
  mm->context.text_page_selected = false;
 }
 spin_unlock(&pgd_lock);
 if (view) schedule_work(&view->release_work);
}

static int prepare_view(struct mm_struct *mm)
{
 struct text_page_view *view;
 unsigned long a = target(), flags;
 pud_t *pud;
 pmd_t *pmd;
 pte_t *pte;
 void *baseline;
 unsigned int level,i;
 int rc;
 if (!registered) return -EAGAIN;
 if (!mm || atomic_read(&mm->mm_users)!=1) return -EBUSY;
 if (mm->context.text_page_view) return -EALREADY;
 pte = lookup_address(a,&level);
 if (!pte || level!=PG_LEVEL_4K) return -EOPNOTSUPP;
 flags = pte_flags(*pte);
 if (flags & (_PAGE_GLOBAL|_PAGE_RW|_PAGE_NX|_PAGE_USER)) return -EPERM;
 /* During fork the calling CPU can still execute the parent's private view.
  * Read the canonical frame through the direct map, not that virtual text.
  */
 baseline=page_address(pfn_to_page(pte_pfn(*pte)));
 view = kzalloc(sizeof(*view),GFP_KERNEL); if (!view) return -ENOMEM;
 atomic_inc(&live_views); INIT_WORK(&view->release_work,free_view);
 view->address = a;
 view->pud = (void *)get_zeroed_page(GFP_KERNEL);
 view->pmd = (void *)get_zeroed_page(GFP_KERNEL);
 view->pte = (void *)get_zeroed_page(GFP_KERNEL);
 for (i=0;i<2;++i) view->text[i]=get_zeroed_page(GFP_KERNEL);
 if (!view->pud || !view->pmd || !view->pte || !view->text[0] || !view->text[1]) {rc=-ENOMEM;goto fail;}
 for (i=0;i<2;++i) memcpy((void *)view->text[i],baseline,PAGE_SIZE);
 memcpy((void *)view->text[1],native_text_second,native_text_second_end-native_text_second);
 for (i=0;i<2;++i) {rc=set_memory_ro(view->text[i],1);if(rc)goto fail;}
 pud = pud_offset(p4d_offset(pgd_offset_k(a),a),a);
 pmd = pmd_offset(pud,a); pte = pte_offset_kernel(pmd,a);
 memcpy(view->pud,pud-pud_index(a),PAGE_SIZE);
 memcpy(view->pmd,pmd-pmd_index(a),PAGE_SIZE);
 memcpy(view->pte,pte-pte_index(a),PAGE_SIZE);
 pmd_populate_kernel(mm,&view->pmd[pmd_index(a)],view->pte);
 pud_populate(mm,&view->pud[pud_index(a)],view->pmd);
 view->original = mm->pgd[pgd_index(a)];
 spin_lock(&pgd_lock);
 mm->context.text_page_view = view;
 text_page_test_sync_path(mm,a);
 spin_unlock(&pgd_lock);
 return 0;
fail:
 free_view(&view->release_work); return rc;
}

static int select_mm_view(struct mm_struct *mm,unsigned long mode)
{
 struct text_page_view *view=mm?mm->context.text_page_view:NULL;
 pte_t *original;
 unsigned int level;
 if (!view || mode>2) return -EINVAL;
 if (atomic_read(&mm->mm_users)!=1) return -EBUSY;
 original=lookup_address(view->address,&level);
 if (!original || level!=PG_LEVEL_4K) return -EFAULT;
 spin_lock(&pgd_lock);
 text_page_test_sync_path(mm,view->address);
 if (mode) {
  set_pte(&view->pte[pte_index(view->address)],
    pfn_pte(__pa(view->text[mode-1])>>PAGE_SHIFT,pte_pgprot(*original)));
  set_pgd(&mm->pgd[pgd_index(view->address)],
    __pgd(__pa(view->pud)|pgd_flags(view->original)));
 } else set_pgd(&mm->pgd[pgd_index(view->address)],view->original);
 mm->context.text_page_selected=mode;
 spin_unlock(&pgd_lock);
 flush_tlb_mm(mm);
 return 0;
}

int text_page_test_fork(struct mm_struct *mm,struct mm_struct *oldmm)
{
 int rc;
 if (!oldmm->context.text_page_view) return 0;
 rc=prepare_view(mm);
 if (rc) return rc;
 return select_mm_view(mm,READ_ONCE(oldmm->context.text_page_selected));
}

static unsigned long (*volatile indirect_target)(unsigned long,unsigned long *)=native_text_probe;
static noinline unsigned long trampoline(unsigned long input,unsigned long *counter)
{ return indirect_target(input,counter); }

struct context_test {
 struct hrtimer timer;
 struct work_struct work;
 struct completion complete;
 struct text_page_request *request;
 struct mm_struct *mm;
 unsigned long *counter;
 int done;
};
static enum hrtimer_restart irq_test(struct hrtimer *timer)
{
 struct context_test *test=container_of(timer,struct context_test,timer);
 test->request->irq_result=native_text_probe(0,test->counter);
 test->request->irq_hard=!!in_hardirq();
 smp_store_release(&test->done,1);
 return HRTIMER_NORESTART;
}
static void worker_test(struct work_struct *work)
{
 struct context_test *test=container_of(work,struct context_test,work);
 test->request->work_result=native_text_probe(0,test->counter);
 test->request->work_has_mm=!!current->mm;
 test->request->work_init_mm=this_cpu_read(cpu_tlbstate.loaded_mm)==&init_mm;
 kthread_use_mm(test->mm);
 test->request->work_attached_result=native_text_probe(0,test->counter);
 kthread_unuse_mm(test->mm);
 test->request->work_detached_result=native_text_probe(0,test->counter);
 complete(&test->complete);
}
static int context_test(struct text_page_request *r,unsigned long *counter)
{
 struct context_test test={.request=r,.counter=counter};
 u64 deadline;
 hrtimer_setup_on_stack(&test.timer,irq_test,CLOCK_MONOTONIC,HRTIMER_MODE_REL_HARD);
 preempt_disable();
 deadline=ktime_get_ns()+NSEC_PER_SEC;
 hrtimer_start(&test.timer,ns_to_ktime(1000000),HRTIMER_MODE_REL_HARD);
 while (!smp_load_acquire(&test.done) && ktime_get_ns()<deadline) cpu_relax();
 hrtimer_cancel(&test.timer);
 preempt_enable(); destroy_hrtimer_on_stack(&test.timer);
 if (!test.done) return -ETIMEDOUT;
 test.mm=current->mm;mmget(test.mm);
 INIT_WORK(&test.work,worker_test);init_completion(&test.complete);
 schedule_work_on(raw_smp_processor_id(),&test.work);
 wait_for_completion(&test.complete);
 mmput(test.mm);
 return 0;
}

static long control(struct file *file,unsigned int command,unsigned long argument)
{
 struct text_page_request r;
 unsigned long *counter,a=target(),before;
 unsigned int level;
 pte_t *entry;
 u64 begin,end;
 unsigned long i;
 int rc=0;
 if (!capable(CAP_SYS_ADMIN)) return -EPERM;
 if (copy_from_user(&r,(void __user *)argument,sizeof(r))) return -EFAULT;
 if (r.group>=ARRAY_SIZE(shared_counts)) return -EINVAL;
 counter=&shared_counts[r.group].value;
 /* Cold operations serialize across processes. Timed calls deliberately do
  * not hold this lock; two address spaces execute different pages together.
  */
 if (command!=TV_RUN) mutex_lock(&control_lock);
 begin=ktime_get_ns();
 switch(command) {
 case TV_GLOBAL:
  if (registered) {rc=-EALREADY;break;}
  registered=true;
  rc=set_memory_nonglobal(a,1);
  if (rc) registered=false;
  break;
 case TV_PREPARE: rc=prepare_view(current->mm);break;
 case TV_SELECT: rc=select_mm_view(current->mm,r.mode);break;
 case TV_RUN:
  if (!r.iterations || r.iterations>2000000 || r.kind>1) {rc=-EINVAL;break;}
  r.sum=0;before=READ_ONCE(*counter);
  preempt_disable(); r.cpu_begin=smp_processor_id();
  r.cycles=rdtsc_ordered();
  if (r.kind) for(i=0;i<r.iterations;++i) r.sum+=trampoline(i,counter);
  else for(i=0;i<r.iterations;++i) r.sum+=native_text_probe(i,counter);
  r.cycles=rdtsc_ordered()-r.cycles;r.cpu_end=smp_processor_id();preempt_enable();
  r.result=READ_ONCE(*counter)-before;
  break;
 case TV_CONTEXT: rc=context_test(&r,counter);break;
 case TV_SIBLING:
  if (!registered) {rc=-EAGAIN;break;}
  rc=set_memory_nonglobal((unsigned long)native_text_aux,1);
  if (rc) break;
  entry=lookup_address((unsigned long)native_text_aux,&level);
  r.original_flags=pte_flags(*entry);
  entry=lookup_address_in_pgd(current->mm->pgd+pgd_index((unsigned long)native_text_aux),
      (unsigned long)native_text_aux,&level);
  r.private_flags=pte_flags(*entry);
  r.errors=!!((r.original_flags^r.private_flags)&_PAGE_GLOBAL);
  rc=set_memory_global((unsigned long)native_text_aux,1);
  break;
 case TV_STATUS: break;
 default: rc=-EINVAL;
 }
 end=ktime_get_ns();r.elapsed_ns=end-begin;
 entry=lookup_address_in_pgd(current->mm->pgd+pgd_index(a),a,&level);
 if(entry && level==PG_LEVEL_4K) r.code_pfn=pte_pfn(*entry);else r.code_pfn=0;
 r.data_pfn=__pa(shared_counts)>>PAGE_SHIFT;r.cr3=__read_cr3();
 r.live_views=atomic_read(&live_views);r.released_views=atomic_read(&released_views);
 for(i=0;i<ARRAY_SIZE(shared_counts);++i)r.counts[i]=READ_ONCE(shared_counts[i].value);
 if(command!=TV_RUN)mutex_unlock(&control_lock);
 if(copy_to_user((void __user *)argument,&r,sizeof(r)))return -EFAULT;
 return rc;
}
static const struct file_operations control_ops={.owner=THIS_MODULE,.unlocked_ioctl=control};
static struct miscdevice control_device={.minor=MISC_DYNAMIC_MINOR,.name="text-page-test",.fops=&control_ops,.mode=0600};
static int __init text_page_init(void)
{
 if(pgtable_l5_enabled() || boot_cpu_has(X86_FEATURE_PTI))return -EOPNOTSUPP;
 if(target()&(PAGE_SIZE-1))return -EINVAL;
 if(native_text_second_end-native_text_second>PAGE_SIZE)return -E2BIG;
 return misc_register(&control_device);
}
device_initcall(text_page_init);
