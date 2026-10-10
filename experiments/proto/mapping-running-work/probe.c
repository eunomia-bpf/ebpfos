// SPDX-License-Identifier: GPL-2.0
/* Native file/VMA ownership diagnostic; no component switching. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/file.h>
#include <linux/anon_inodes.h>
#include <linux/slab.h>
#include <linux/uaccess.h>
#include <linux/sched.h>
#include <linux/mutex.h>
#include <linux/refcount.h>
#include <linux/mm.h>
#include <linux/workqueue.h>
#include <linux/completion.h>
#include <linux/ktime.h>

#define CREATE 0x701
#define INFO 0x702
#define MAP_STORE 0x704
#define DRAIN 0x705
#define CANCEL 0x706
#define SNAPSHOT 0x707
#define START 0x708
#define RELEASE_WORK 0x709
#define PAGES 3
struct pair { int reader, writer; };
struct info {
 u32 view, readers, vmas, opens, closes, faults, fault_view;
 u32 page_faults[PAGES], stores, release_vmas, release_closes;
 u32 last_close_pgoff, last_close_pages;
 u32 mremap_calls, mremap_view, mremap_pgoff, mremap_pages;
 u32 queued, runs, pending, canceled, run_readers, run_vmas, run_closes, run_view;
 u32 started, cancel_calls, cancel_done, cancel_result;
 u64 work_delay_ns;
};
struct mapped_ring { u32 magic, view, page; u8 bytes[32]; };
struct mapped_linear { u8 bytes[32]; u32 page, view, magic; };
struct common {
 struct mutex lock;
 refcount_t endpoints;
 struct page *pages[PAGES];
 u32 view, fault_view, release_vmas, release_closes, last_close_pgoff, last_close_pages;
 atomic_t readers, vmas, opens, closes, faults, page_faults[PAGES], stores;
 u32 mremap_view, mremap_pgoff, mremap_pages;
 atomic_t mremap_calls, queued, runs, canceled;
 struct workqueue_struct *wq;
 struct work_struct blocker, effect;
 struct completion entered, unblock, effect_entered, effect_unblock;
 atomic_t started, cancel_calls, cancel_done;
 u32 cancel_result;
 u32 run_readers, run_vmas, run_closes, run_view;
 u64 enqueue_ns, work_delay_ns;
};
struct ring { struct common c; u32 magic; };
struct linear { u32 magic; struct common c; };
struct endpoint { struct common *c; void *allocation; bool writer; };
static atomic64_t created, freed, live, wrong_layout, reader_releases, dirty_releases;
static atomic64_t mappings_opened, mappings_closed, map_faults, map_stores, pages_allocated, pages_freed;
static atomic64_t remap_calls, remap_failures, work_queued, work_runs, work_canceled, work_after_release;
static atomic64_t work_started, cancel_calls;
static bool valid(struct common *c, unsigned int view)
{
 if (c->view != view || (view == 1 ?
     container_of(c, struct ring, c)->magic != 0x1122aabb :
     container_of(c, struct linear, c)->magic != 0x3344aabb)) {
  atomic64_inc(&wrong_layout); return false;
 }
 return true;
}
static void page_store(struct common *c, unsigned int page, const u8 *bytes)
{
 if (c->view == 1) memcpy(((struct mapped_ring *)page_address(c->pages[page]))->bytes, bytes, 32);
 else memcpy(((struct mapped_linear *)page_address(c->pages[page]))->bytes, bytes, 32);
}
/* Keep the effect queued until the client opens this gate. */
static void block_queue(struct work_struct *work)
{
 struct common *c = container_of(work, struct common, blocker);
 complete(&c->entered); wait_for_completion(&c->unblock);
}
static void run_effect(struct work_struct *work, unsigned int view)
{
 struct common *c = container_of(work, struct common, effect);
 unsigned int p;
 u8 bytes[32];
 if (!valid(c, view)) return;
 WRITE_ONCE(c->work_delay_ns, ktime_get_ns() - READ_ONCE(c->enqueue_ns));
 atomic_inc(&c->started); atomic64_inc(&work_started);
 complete(&c->effect_entered); wait_for_completion(&c->effect_unblock);
 WRITE_ONCE(c->run_readers, atomic_read(&c->readers)); WRITE_ONCE(c->run_vmas, atomic_read(&c->vmas));
 WRITE_ONCE(c->run_closes, atomic_read(&c->closes)); WRITE_ONCE(c->run_view, view);
 mutex_lock(&c->lock);
 for (p = 0; p < PAGES; p++) { memset(bytes, 0x90 + view + p, sizeof(bytes)); page_store(c, p, bytes); }
 atomic_inc(&c->stores); atomic64_inc(&map_stores); mutex_unlock(&c->lock);
 if (!atomic_read(&c->readers)) atomic64_inc(&work_after_release);
 atomic_inc(&c->runs); atomic64_inc(&work_runs);
}
static void ring_effect(struct work_struct *work) { run_effect(work, 1); }
static void linear_effect(struct work_struct *work) { run_effect(work, 2); }
static long inspect(struct file *file, unsigned int cmd, unsigned long arg)
{
 struct endpoint *e = file->private_data;
 struct common *c = e->c;
 struct info out = {};
 unsigned int p;
 if (cmd == START) {
  if (!e->writer) return -EINVAL;
  complete(&c->unblock);
  return wait_for_completion_timeout(&c->effect_entered, 5 * HZ) ? 0 : -ETIMEDOUT;
 }
 if (cmd == RELEASE_WORK) {
  if (!e->writer) return -EINVAL;
  complete(&c->effect_unblock); return 0;
 }
 if (cmd == DRAIN) {
  if (!e->writer) return -EINVAL;
  complete(&c->unblock); complete(&c->effect_unblock); flush_workqueue(c->wq); return 0;
 }
 if (cmd == CANCEL) {
  bool canceled;
  if (!e->writer) return -EINVAL;
  atomic_inc(&c->cancel_calls); atomic64_inc(&cancel_calls);
  canceled = cancel_work_sync(&c->effect);
  WRITE_ONCE(c->cancel_result, canceled); atomic_inc(&c->cancel_done);
  if (canceled) { atomic_inc(&c->canceled); atomic64_inc(&work_canceled); }
  return canceled;
 }
 if (cmd == SNAPSHOT) {
  u8 bytes[PAGES][32];
  if (!e->writer) return -EINVAL;
  mutex_lock(&c->lock);
  for (p = 0; p < PAGES; p++) {
   const void *page = page_address(c->pages[p]);
   memcpy(bytes[p], c->view == 1 ? ((const struct mapped_ring *)page)->bytes : ((const struct mapped_linear *)page)->bytes, 32);
  }
  mutex_unlock(&c->lock);
  return copy_to_user((void __user *)arg, bytes, sizeof(bytes)) ? -EFAULT : 0;
 }
 if (cmd == MAP_STORE) {
  u8 bytes[PAGES][32];
  if (!e->writer) return -EINVAL;
  if (copy_from_user(bytes, (void __user *)arg, sizeof(bytes))) return -EFAULT;
  mutex_lock(&c->lock);
  for (p = 0; p < PAGES; p++) page_store(c, p, bytes[p]);
  atomic_inc(&c->stores); atomic64_inc(&map_stores);
  mutex_unlock(&c->lock); return 0;
 }
 if (cmd != INFO) return -ENOTTY;
 out.view = c->view; out.readers = atomic_read(&c->readers); out.vmas = atomic_read(&c->vmas);
 out.opens = atomic_read(&c->opens); out.closes = atomic_read(&c->closes); out.faults = atomic_read(&c->faults);
 out.fault_view = READ_ONCE(c->fault_view); out.stores = atomic_read(&c->stores);
 for (p = 0; p < PAGES; p++) out.page_faults[p] = atomic_read(&c->page_faults[p]);
 out.release_vmas = READ_ONCE(c->release_vmas); out.release_closes = READ_ONCE(c->release_closes);
 out.last_close_pgoff = READ_ONCE(c->last_close_pgoff); out.last_close_pages = READ_ONCE(c->last_close_pages);
 out.mremap_calls = atomic_read(&c->mremap_calls); out.mremap_view = READ_ONCE(c->mremap_view);
 out.mremap_pgoff = READ_ONCE(c->mremap_pgoff); out.mremap_pages = READ_ONCE(c->mremap_pages);
 out.queued = atomic_read(&c->queued); out.runs = atomic_read(&c->runs); out.pending = work_pending(&c->effect);
 out.canceled = atomic_read(&c->canceled); out.run_readers = READ_ONCE(c->run_readers);
 out.run_vmas = READ_ONCE(c->run_vmas); out.run_closes = READ_ONCE(c->run_closes); out.run_view = READ_ONCE(c->run_view);
 out.started = atomic_read(&c->started); out.cancel_calls = atomic_read(&c->cancel_calls);
 out.cancel_done = atomic_read(&c->cancel_done); out.cancel_result = READ_ONCE(c->cancel_result);
 out.work_delay_ns = READ_ONCE(c->work_delay_ns);
 return copy_to_user((void __user *)arg, &out, sizeof(out)) ? -EFAULT : 0;
}
static int release(struct inode *inode, struct file *file)
{
 struct endpoint *e = file->private_data;
 struct common *c = e->c;
 unsigned int p;
 if (!e->writer) {
  c->release_vmas = atomic_read(&c->vmas); c->release_closes = atomic_read(&c->closes);
  if (c->release_vmas || c->release_closes != atomic_read(&c->opens)) atomic64_inc(&dirty_releases);
  atomic_dec(&c->readers); atomic64_inc(&reader_releases);
 }
 if (refcount_dec_and_test(&c->endpoints)) {
  complete(&c->unblock); complete(&c->effect_unblock); cancel_work_sync(&c->effect); destroy_workqueue(c->wq);
  for (p = 0; p < PAGES; p++) { __free_page(c->pages[p]); atomic64_inc(&pages_freed); }
  kfree(e->allocation); atomic64_inc(&freed); atomic64_dec(&live);
 }
 kfree(e); return 0;
}
static void map_open(struct vm_area_struct *vma, unsigned int view)
{
 struct common *c = vma->vm_private_data;
 if (!valid(c, view)) return;
 atomic_inc(&c->vmas); atomic_inc(&c->opens); atomic64_inc(&mappings_opened);
}
static void map_close(struct vm_area_struct *vma, unsigned int view)
{
 struct common *c = vma->vm_private_data;
 if (!valid(c, view)) return;
 WRITE_ONCE(c->last_close_pgoff, vma->vm_pgoff); WRITE_ONCE(c->last_close_pages, vma_pages(vma));
 atomic_dec(&c->vmas); atomic_inc(&c->closes); atomic64_inc(&mappings_closed);
}
static vm_fault_t map_fault(struct vm_fault *vmf, unsigned int view)
{
 struct common *c = vmf->vma->vm_private_data;
 if (vmf->pgoff >= PAGES || !valid(c, view)) return VM_FAULT_SIGBUS;
 WRITE_ONCE(c->fault_view, view); atomic_inc(&c->faults); atomic_inc(&c->page_faults[vmf->pgoff]);
 atomic64_inc(&map_faults); get_page(c->pages[vmf->pgoff]); vmf->page = c->pages[vmf->pgoff]; return 0;
}
static void ring_open(struct vm_area_struct *v) { map_open(v, 1); }
static void linear_open(struct vm_area_struct *v) { map_open(v, 2); }
static void ring_close(struct vm_area_struct *v) { map_close(v, 1); }
static void linear_close(struct vm_area_struct *v) { map_close(v, 2); }
static vm_fault_t ring_fault(struct vm_fault *v) { return map_fault(v, 1); }
static vm_fault_t linear_fault(struct vm_fault *v) { return map_fault(v, 2); }
/* Linux calls this after moving translations to the destination VMA. */
static int map_remap(struct vm_area_struct *vma, unsigned int view)
{
 struct common *c = vma->vm_private_data;
 if (!valid(c, view)) return -EINVAL;
 WRITE_ONCE(c->mremap_view, view); WRITE_ONCE(c->mremap_pgoff, vma->vm_pgoff);
 WRITE_ONCE(c->mremap_pages, vma_pages(vma)); atomic_inc(&c->mremap_calls);
 atomic64_inc(&remap_calls); atomic64_inc(&remap_failures);
 WRITE_ONCE(c->enqueue_ns, ktime_get_ns());
 if (!queue_work(c->wq, &c->effect)) return -EBUSY;
 atomic_inc(&c->queued); atomic64_inc(&work_queued);
 return -EIO;
}
static int ring_remap(struct vm_area_struct *v) { return map_remap(v, 1); }
static int linear_remap(struct vm_area_struct *v) { return map_remap(v, 2); }
static const struct vm_operations_struct ring_vm_ops = { .open=ring_open, .close=ring_close, .fault=ring_fault, .mremap=ring_remap };
static const struct vm_operations_struct linear_vm_ops = { .open=linear_open, .close=linear_close, .fault=linear_fault, .mremap=linear_remap };
static int map_reader(struct file *file, struct vm_area_struct *vma, unsigned int view)
{
 struct endpoint *e = file->private_data;
 if (e->writer || vma->vm_pgoff || vma_pages(vma) != PAGES || (vma->vm_flags & VM_WRITE) || !valid(e->c, view)) return -EINVAL;
 /* DONTUNMAP rejects VM_DONTEXPAND. Test only equal-size moves. */
 vm_flags_set(vma, VM_DONTDUMP); vma->vm_private_data = e->c;
 vma->vm_ops = view == 1 ? &ring_vm_ops : &linear_vm_ops; map_open(vma, view); return 0;
}
static int ring_mmap(struct file *f, struct vm_area_struct *v) { return map_reader(f, v, 1); }
static int linear_mmap(struct file *f, struct vm_area_struct *v) { return map_reader(f, v, 2); }
static const struct file_operations ring_ops = { .owner=THIS_MODULE, .release=release, .unlocked_ioctl=inspect, .mmap=ring_mmap };
static const struct file_operations linear_ops = { .owner=THIS_MODULE, .release=release, .unlocked_ioctl=inspect, .mmap=linear_mmap };
static long create(struct file *file, unsigned int cmd, unsigned long arg)
{
 struct endpoint *r = NULL, *w = NULL;
 struct common *c;
 struct file *rf, *wf;
 struct pair out;
 void *allocation;
 unsigned int view = !strcmp(current->comm, "px1-a") ? 1 : 2, p;
 const struct file_operations *ops = view == 1 ? &ring_ops : &linear_ops;
 int error;
 if (cmd != CREATE) return -ENOTTY;
 allocation = kzalloc(view == 1 ? sizeof(struct ring) : sizeof(struct linear), GFP_KERNEL);
 r = kzalloc(sizeof(*r), GFP_KERNEL); w = kzalloc(sizeof(*w), GFP_KERNEL);
 if (!allocation || !r || !w) { error = -ENOMEM; goto free_alloc; }
 if (view == 1) { struct ring *o = allocation; o->magic = 0x1122aabb; c = &o->c; }
 else { struct linear *o = allocation; o->magic = 0x3344aabb; c = &o->c; }
 c->view = view; mutex_init(&c->lock); refcount_set(&c->endpoints, 2); atomic_set(&c->readers, 1);
 for (p = 0; p < PAGES; p++) {
  u8 bytes[32];
  c->pages[p] = alloc_page(GFP_KERNEL | __GFP_ZERO);
  if (!c->pages[p]) { error = -ENOMEM; goto free_pages; }
  if (view == 1) {
   struct mapped_ring *o = page_address(c->pages[p]); o->magic = 0x1122aabb; o->view = view; o->page = p;
  } else {
   struct mapped_linear *o = page_address(c->pages[p]); o->magic = 0x3344aabb; o->view = view; o->page = p;
  }
  memset(bytes, 0x40 + view + p, sizeof(bytes)); page_store(c, p, bytes);
 }
 init_completion(&c->entered); init_completion(&c->unblock);
 init_completion(&c->effect_entered); init_completion(&c->effect_unblock);
 INIT_WORK(&c->blocker, block_queue); INIT_WORK(&c->effect, view == 1 ? ring_effect : linear_effect);
 c->wq = alloc_ordered_workqueue("px1-running-work", 0);
 if (!c->wq) { error = -ENOMEM; goto free_pages; }
 queue_work(c->wq, &c->blocker);
 if (!wait_for_completion_timeout(&c->entered, 5 * HZ)) { error = -ETIMEDOUT; goto free_pages; }
 r->c = w->c = c; r->allocation = w->allocation = allocation; w->writer = true;
 rf = anon_inode_getfile("px1-running-reader", ops, r, O_RDONLY);
 if (IS_ERR(rf)) { error = PTR_ERR(rf); goto free_pages; }
 atomic64_inc(&created); atomic64_inc(&live); atomic64_add(PAGES, &pages_allocated);
 wf = anon_inode_getfile("px1-running-writer", ops, w, O_WRONLY);
 if (IS_ERR(wf)) { error = PTR_ERR(wf); refcount_dec(&c->endpoints); kfree(w); fput(rf); return error; }
 out.reader = get_unused_fd_flags(O_CLOEXEC);
 if (out.reader < 0) { error = out.reader; goto put_files; }
 out.writer = get_unused_fd_flags(O_CLOEXEC);
 if (out.writer < 0) { error = out.writer; put_unused_fd(out.reader); goto put_files; }
 if (copy_to_user((void __user *)arg, &out, sizeof(out))) {
  error = -EFAULT; put_unused_fd(out.reader); put_unused_fd(out.writer); goto put_files;
 }
 fd_install(out.reader, rf); fd_install(out.writer, wf); return 0;
put_files:
 fput(wf); fput(rf); return error;
free_pages:
 if (c->wq) { complete(&c->unblock); complete(&c->effect_unblock); cancel_work_sync(&c->effect); destroy_workqueue(c->wq); }
 for (p = 0; p < PAGES; p++) if (c->pages[p]) __free_page(c->pages[p]);
free_alloc:
 kfree(allocation); kfree(r); kfree(w); return error;
}
static const struct file_operations control_ops = { .owner=THIS_MODULE, .unlocked_ioctl=create };
static struct miscdevice device = { .minor=MISC_DYNAMIC_MINOR, .name="px1runningwork", .fops=&control_ops };
static int __init start(void) { return misc_register(&device); }
static void __exit finish(void)
{
 misc_deregister(&device);
 pr_info("PX1_RESULT created=%lld freed=%lld live=%lld wrong_layout=%lld reader_releases=%lld dirty_releases=%lld mappings_opened=%lld mappings_closed=%lld map_faults=%lld map_stores=%lld pages_allocated=%lld pages_freed=%lld remap_calls=%lld remap_failures=%lld work_queued=%lld work_runs=%lld work_canceled=%lld work_after_release=%lld work_started=%lld cancel_calls=%lld\n",
  atomic64_read(&created), atomic64_read(&freed), atomic64_read(&live), atomic64_read(&wrong_layout),
  atomic64_read(&reader_releases), atomic64_read(&dirty_releases), atomic64_read(&mappings_opened), atomic64_read(&mappings_closed),
  atomic64_read(&map_faults), atomic64_read(&map_stores), atomic64_read(&pages_allocated), atomic64_read(&pages_freed), atomic64_read(&remap_calls), atomic64_read(&remap_failures), atomic64_read(&work_queued), atomic64_read(&work_runs), atomic64_read(&work_canceled), atomic64_read(&work_after_release), atomic64_read(&work_started), atomic64_read(&cancel_calls));
}
module_init(start); module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Native running versus pending work cancellation after failed mremap");
