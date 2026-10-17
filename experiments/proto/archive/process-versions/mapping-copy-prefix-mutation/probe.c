// SPDX-License-Identifier: GPL-2.0
/* Native retry recovery after retained source-prefix mutation. */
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
#include <linux/completion.h>
#include <linux/hrtimer.h>
#include <linux/ktime.h>
#include <asm/cpufeature.h>

#define CREATE 0x701
#define INFO 0x702
#define ARM 0x705
#define COPY_AT 0x706
#define UNMAP 0x707
#define RELEASE 0x708
#define MUTATE 0x709
struct mutation_request { u32 prefix, byte; };
#define PAGES 3
struct copy_request { u64 address; u32 length, offset, nozero, reserved; };
#define COPY_BYTES 96
struct unmap_request { u64 address, length; u32 reserved[2]; };
struct pair { int reader, writer; };
struct info {
 u32 view, readers, vmas, opens, closes, faults, fault_view;
 u32 page_faults[PAGES], stores, release_vmas, release_closes;
 u32 last_close_pgoff, last_close_pages;
 u32 gated, fault_completed, close_completed, fault_flags, gate_page;
 u32 timer_readers, timer_vmas, timer_closes, timer_completed, copy_length, copy_left;
 u32 copy_done, unmap_done;
 u32 drop, pins, timer_pins, timer_file_refs, timer_unmap_done;
 u32 resume_readers, resume_vmas, resume_closes, resume_file_refs, resume_view, resume_magic, resume_valid, fault_result;
 u64 fault_begin_ns, unmap_begin_ns, wake_ns, fault_end_ns, close_ns, unmap_end_ns;
 u64 unlock_ns, delay_origin_ns, reader_release_ns;
 u32 object_id, page_magic, last_fault_flags;
 u64 last_fault_ns;
 u32 data_byte, copy_offset, destination_mod8, outside_bad, erms, fsrm, nozero;
 u8 copied[COPY_BYTES];
 u32 mutations, mutation_prefix, mutation_byte;
 u64 mutation_begin_ns, mutation_end_ns;
};
struct mapped_ring { u32 magic, view, page; u8 bytes[32]; };
struct mapped_linear { u8 bytes[32]; u32 page, view, magic; };
struct common {
 struct mutex lock;
 refcount_t endpoints;
 struct page *pages[PAGES];
 u32 view, fault_view, release_vmas, release_closes, last_close_pgoff, last_close_pages;
 atomic_t readers, vmas, opens, closes, faults, page_faults[PAGES], stores;
 atomic_t armed, gated, fault_completed, copy_done, unmap_done;
 struct file *fault_file;
 struct completion entered, unblock;
 struct hrtimer timer;
 u32 close_completed, fault_flags, gate_page, timer_readers, timer_vmas, timer_closes, timer_completed, copy_length, copy_left;
 u32 drop, pins, timer_pins, timer_file_refs, timer_unmap_done;
 u32 resume_readers, resume_vmas, resume_closes, resume_file_refs, resume_view, resume_magic, resume_valid, fault_result;
 u64 fault_begin_ns, unmap_begin_ns, wake_ns, fault_end_ns, close_ns, unmap_end_ns;
 u64 unlock_ns, delay_origin_ns, reader_release_ns;
 u32 object_id, page_magic, last_fault_flags;
 u64 last_fault_ns;
 u32 data_byte, copy_offset, nozero;
 u8 copied[COPY_BYTES + 7] __aligned(8);
 u32 mutations, mutation_prefix, mutation_byte;
 u64 mutation_begin_ns, mutation_end_ns;
};
struct ring { struct common c; u32 magic; };
struct linear { u32 magic; struct common c; };
struct endpoint { struct common *c; void *allocation; bool writer; };
static atomic64_t created, freed, live, wrong_layout, reader_releases, dirty_releases;
static atomic64_t mappings_opened, mappings_closed, map_faults, map_stores, pages_allocated, pages_freed;
static atomic64_t gated_faults, timer_wakes, copy_calls, short_copies, unmap_calls, closes_during_fault;
static atomic64_t pin_gets, pin_puts, retry_returns, object_serial, prefix_mutations;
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
static enum hrtimer_restart wake_fault(struct hrtimer *timer)
{
 struct common *c = container_of(timer, struct common, timer);
 WRITE_ONCE(c->timer_readers, atomic_read(&c->readers)); WRITE_ONCE(c->timer_vmas, atomic_read(&c->vmas));
 WRITE_ONCE(c->timer_closes, atomic_read(&c->closes)); WRITE_ONCE(c->timer_completed, atomic_read(&c->fault_completed));
 WRITE_ONCE(c->timer_pins, READ_ONCE(c->pins)); WRITE_ONCE(c->timer_file_refs, file_count(c->fault_file));
 WRITE_ONCE(c->timer_unmap_done, atomic_read(&c->unmap_done));
 WRITE_ONCE(c->wake_ns, ktime_get_ns()); atomic64_inc(&timer_wakes); complete(&c->unblock);
 return HRTIMER_NORESTART;
}
static long inspect(struct file *file, unsigned int cmd, unsigned long arg)
{
 struct endpoint *e = file->private_data;
 struct common *c = e->c;
 struct info out = {};
 unsigned int p;
 if (cmd == MUTATE) {
  struct mutation_request request;
  if (!e->writer) return -EINVAL;
  if (copy_from_user(&request, (void __user *)arg, sizeof(request))) return -EFAULT;
  if (!request.prefix || request.prefix > 32 || request.byte > 255) return -EINVAL;
  // The source update must happen while the controlled copy is asleep.
  if (!atomic_read(&c->gated) || atomic_read(&c->fault_completed) != 1 ||
      atomic_read(&c->copy_done) || atomic_read(&c->unmap_done) != 1) return -EBUSY;
  WRITE_ONCE(c->mutation_begin_ns, ktime_get_ns());
  memset((u8 *)page_address(c->pages[0]) + PAGE_SIZE - request.prefix, request.byte, request.prefix);
  WRITE_ONCE(c->mutation_prefix, request.prefix); WRITE_ONCE(c->mutation_byte, request.byte);
  WRITE_ONCE(c->mutations, READ_ONCE(c->mutations) + 1); atomic64_inc(&prefix_mutations);
  WRITE_ONCE(c->mutation_end_ns, ktime_get_ns()); return 0;
 }
 if (cmd == ARM) {
  if (!e->writer) return -EINVAL;
  WRITE_ONCE(c->drop, !!arg); atomic_set(&c->armed, 1); return 0;
 }
 if (cmd == RELEASE) {
  if (!e->writer) return -EINVAL;
  WRITE_ONCE(c->delay_origin_ns, ktime_get_ns());
  hrtimer_start(&c->timer, ms_to_ktime(arg), HRTIMER_MODE_REL_HARD); return 0;
 }
 if (cmd == COPY_AT) {
  struct copy_request request;
  unsigned long left;
  if (!e->writer) return -EINVAL;
  if (copy_from_user(&request, (void __user *)arg, sizeof(request))) return -EFAULT;
  if (!request.length || request.length > COPY_BYTES || request.offset > 7 || request.nozero > 1) return -EINVAL;
  if (!access_ok((void __user *)(unsigned long)request.address, request.length)) return -EFAULT;
  WRITE_ONCE(c->nozero, request.nozero);
  WRITE_ONCE(c->copy_offset, request.offset);
  WRITE_ONCE(c->copy_length, request.length); WRITE_ONCE(c->copy_left, U32_MAX);
  memset(c->copied, 0xee, sizeof(c->copied));
  atomic64_inc(&copy_calls);
  if (request.nozero)
   left = __copy_from_user(c->copied + request.offset, (void __user *)(unsigned long)request.address, request.length);
  else
   left = copy_from_user(c->copied + request.offset, (void __user *)(unsigned long)request.address, request.length);
  WRITE_ONCE(c->copy_left, left);
  if (left) atomic64_inc(&short_copies);
  atomic_inc(&c->copy_done); return 0;
 }
 if (cmd == UNMAP) {
  struct unmap_request request;
  int ret;
  if (!e->writer) return -EINVAL;
  if (copy_from_user(&request, (void __user *)arg, sizeof(request))) return -EFAULT;
  if (!wait_for_completion_timeout(&c->entered, 5 * HZ)) return -ETIMEDOUT;
  WRITE_ONCE(c->unmap_begin_ns, ktime_get_ns()); atomic64_inc(&unmap_calls);
  ret = vm_munmap(request.address, request.length);
  WRITE_ONCE(c->unmap_end_ns, ktime_get_ns()); atomic_inc(&c->unmap_done);
  return ret;
 }
 if (cmd != INFO) return -ENOTTY;
 out.object_id = c->object_id; out.page_magic = c->page_magic;
 out.last_fault_flags = READ_ONCE(c->last_fault_flags); out.last_fault_ns = READ_ONCE(c->last_fault_ns);
 out.mutations = READ_ONCE(c->mutations); out.mutation_prefix = READ_ONCE(c->mutation_prefix); out.mutation_byte = READ_ONCE(c->mutation_byte);
 out.mutation_begin_ns = READ_ONCE(c->mutation_begin_ns); out.mutation_end_ns = READ_ONCE(c->mutation_end_ns);
 out.view = c->view; out.readers = atomic_read(&c->readers); out.vmas = atomic_read(&c->vmas);
 out.opens = atomic_read(&c->opens); out.closes = atomic_read(&c->closes); out.faults = atomic_read(&c->faults);
 out.fault_view = READ_ONCE(c->fault_view); out.stores = atomic_read(&c->stores);
 for (p = 0; p < PAGES; p++) out.page_faults[p] = atomic_read(&c->page_faults[p]);
 out.release_vmas = READ_ONCE(c->release_vmas); out.release_closes = READ_ONCE(c->release_closes);
 out.last_close_pgoff = READ_ONCE(c->last_close_pgoff); out.last_close_pages = READ_ONCE(c->last_close_pages);
 out.gated = atomic_read(&c->gated); out.fault_completed = atomic_read(&c->fault_completed);
 out.close_completed = READ_ONCE(c->close_completed); out.fault_flags = READ_ONCE(c->fault_flags); out.gate_page = READ_ONCE(c->gate_page);
 out.timer_readers = READ_ONCE(c->timer_readers); out.timer_vmas = READ_ONCE(c->timer_vmas);
 out.timer_closes = READ_ONCE(c->timer_closes); out.timer_completed = READ_ONCE(c->timer_completed);
 out.copy_length = READ_ONCE(c->copy_length); out.copy_left = READ_ONCE(c->copy_left);
 out.nozero = READ_ONCE(c->nozero); out.data_byte = c->data_byte; out.copy_offset = READ_ONCE(c->copy_offset);
 out.destination_mod8 = (unsigned long)(c->copied + out.copy_offset) & 7;
 out.erms = boot_cpu_has(X86_FEATURE_ERMS); out.fsrm = boot_cpu_has(X86_FEATURE_FSRM);
 memcpy(out.copied, c->copied + out.copy_offset, sizeof(out.copied));
 if (out.copy_length) for (p = 0; p < sizeof(c->copied); p++)
  if ((p < out.copy_offset || p >= out.copy_offset + out.copy_length) && c->copied[p] != 0xee)
   out.outside_bad++;
 out.copy_done = atomic_read(&c->copy_done); out.unmap_done = atomic_read(&c->unmap_done);
 out.drop = READ_ONCE(c->drop); out.pins = READ_ONCE(c->pins);
 out.timer_pins = READ_ONCE(c->timer_pins); out.timer_file_refs = READ_ONCE(c->timer_file_refs);
 out.timer_unmap_done = READ_ONCE(c->timer_unmap_done);
 out.resume_readers = READ_ONCE(c->resume_readers); out.resume_vmas = READ_ONCE(c->resume_vmas);
 out.resume_closes = READ_ONCE(c->resume_closes); out.resume_file_refs = READ_ONCE(c->resume_file_refs);
 out.resume_view = READ_ONCE(c->resume_view); out.resume_magic = READ_ONCE(c->resume_magic);
 out.resume_valid = READ_ONCE(c->resume_valid); out.fault_result = READ_ONCE(c->fault_result);
 out.unlock_ns = READ_ONCE(c->unlock_ns); out.delay_origin_ns = READ_ONCE(c->delay_origin_ns);
 out.reader_release_ns = READ_ONCE(c->reader_release_ns);
 out.fault_begin_ns = READ_ONCE(c->fault_begin_ns); out.unmap_begin_ns = READ_ONCE(c->unmap_begin_ns);
 out.wake_ns = READ_ONCE(c->wake_ns); out.fault_end_ns = READ_ONCE(c->fault_end_ns);
 out.close_ns = READ_ONCE(c->close_ns); out.unmap_end_ns = READ_ONCE(c->unmap_end_ns);
 return copy_to_user((void __user *)arg, &out, sizeof(out)) ? -EFAULT : 0;
}
static int release(struct inode *inode, struct file *file)
{
 struct endpoint *e = file->private_data;
 struct common *c = e->c;
 unsigned int p;
 if (!e->writer) {
  WRITE_ONCE(c->reader_release_ns, ktime_get_ns());
  c->release_vmas = atomic_read(&c->vmas); c->release_closes = atomic_read(&c->closes);
  if (c->release_vmas || c->release_closes != atomic_read(&c->opens)) atomic64_inc(&dirty_releases);
  atomic_dec(&c->readers); atomic64_inc(&reader_releases);
 }
 if (refcount_dec_and_test(&c->endpoints)) {
  hrtimer_cancel(&c->timer);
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
 WRITE_ONCE(c->close_completed, atomic_read(&c->fault_completed)); WRITE_ONCE(c->close_ns, ktime_get_ns());
 if (atomic_read(&c->fault_completed) != atomic_read(&c->faults)) atomic64_inc(&closes_during_fault);
 WRITE_ONCE(c->last_close_pgoff, vma->vm_pgoff); WRITE_ONCE(c->last_close_pages, vma_pages(vma));
 atomic_dec(&c->vmas); atomic_inc(&c->closes); atomic64_inc(&mappings_closed);
}
static vm_fault_t map_fault(struct vm_fault *vmf, unsigned int view)
{
 struct common *c = vmf->vma->vm_private_data;
 const pgoff_t page = vmf->pgoff;
 struct file *original = vmf->vma->vm_file;
 struct mm_struct *mm = vmf->vma->vm_mm;
 struct endpoint *e;
 if (page >= PAGES || !valid(c, view)) return VM_FAULT_SIGBUS;
 if (READ_ONCE(c->drop) &&
     (!(vmf->flags & FAULT_FLAG_ALLOW_RETRY) ||
      (vmf->flags & (FAULT_FLAG_RETRY_NOWAIT | FAULT_FLAG_TRIED | FAULT_FLAG_VMA_LOCK))))
  return VM_FAULT_SIGBUS;
 WRITE_ONCE(c->last_fault_flags, vmf->flags); WRITE_ONCE(c->last_fault_ns, ktime_get_ns());
 WRITE_ONCE(c->fault_view, view); atomic_inc(&c->faults); atomic_inc(&c->page_faults[page]);
 atomic64_inc(&map_faults);
 if (page == 1 && atomic_read(&c->armed) && atomic_cmpxchg(&c->gated, 0, 1) == 0) {
  WRITE_ONCE(c->fault_flags, vmf->flags); WRITE_ONCE(c->gate_page, page);
  WRITE_ONCE(c->fault_begin_ns, ktime_get_ns()); WRITE_ONCE(c->fault_file, original);
  atomic64_inc(&gated_faults);
  if (READ_ONCE(c->drop)) {
   get_file(original); WRITE_ONCE(c->pins, 1); atomic64_inc(&pin_gets);
   // Capture everything above. VMA and vmf->vma are unusable after unlock.
   mmap_read_unlock(mm); WRITE_ONCE(c->unlock_ns, ktime_get_ns());
  }
  complete(&c->entered); wait_for_completion(&c->unblock);
  WRITE_ONCE(c->fault_end_ns, ktime_get_ns());
  // In the retry case this file has its own reference, even with no VMA.
  e = original->private_data;
  WRITE_ONCE(c->resume_valid, e->c == c && !e->writer && valid(e->c, view));
  WRITE_ONCE(c->resume_view, e->c->view); WRITE_ONCE(c->resume_file_refs, file_count(original));
  WRITE_ONCE(c->resume_readers, atomic_read(&c->readers)); WRITE_ONCE(c->resume_vmas, atomic_read(&c->vmas));
  WRITE_ONCE(c->resume_closes, atomic_read(&c->closes));
  WRITE_ONCE(c->resume_magic, view == 1 ?
   ((struct mapped_ring *)page_address(c->pages[page]))->magic :
   ((struct mapped_linear *)page_address(c->pages[page]))->magic);
  if (READ_ONCE(c->drop)) {
   WRITE_ONCE(c->fault_result, VM_FAULT_RETRY); atomic64_inc(&retry_returns);
   atomic_inc(&c->fault_completed); WRITE_ONCE(c->pins, 0); atomic64_inc(&pin_puts);
   fput(original); return VM_FAULT_RETRY;
  }
 }
 get_page(c->pages[page]); vmf->page = c->pages[page];
 atomic_inc(&c->fault_completed); return 0;
}
static void ring_open(struct vm_area_struct *v) { map_open(v, 1); }
static void linear_open(struct vm_area_struct *v) { map_open(v, 2); }
static void ring_close(struct vm_area_struct *v) { map_close(v, 1); }
static void linear_close(struct vm_area_struct *v) { map_close(v, 2); }
static vm_fault_t ring_fault(struct vm_fault *v) { return map_fault(v, 1); }
static vm_fault_t linear_fault(struct vm_fault *v) { return map_fault(v, 2); }
static const struct vm_operations_struct ring_vm_ops = { .open=ring_open, .close=ring_close, .fault=ring_fault };
static const struct vm_operations_struct linear_vm_ops = { .open=linear_open, .close=linear_close, .fault=linear_fault };
static int map_reader(struct file *file, struct vm_area_struct *vma, unsigned int view)
{
 struct endpoint *e = file->private_data;
 if (e->writer || vma->vm_pgoff || vma_pages(vma) != PAGES || (vma->vm_flags & VM_WRITE) || !valid(e->c, view)) return -EINVAL;
 vm_flags_set(vma, VM_DONTEXPAND | VM_DONTDUMP); vma->vm_private_data = e->c;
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
 c->view = view; c->object_id = atomic64_inc_return(&object_serial);
 c->data_byte = 0x20 + c->object_id;
 c->page_magic = 0x51000000U | (view << 16) | c->object_id;
 init_completion(&c->entered); init_completion(&c->unblock);
 hrtimer_setup(&c->timer, wake_fault, CLOCK_MONOTONIC, HRTIMER_MODE_REL_HARD);
 mutex_init(&c->lock); refcount_set(&c->endpoints, 2); atomic_set(&c->readers, 1);
 for (p = 0; p < PAGES; p++) {
  u8 bytes[32];
  c->pages[p] = alloc_page(GFP_KERNEL | __GFP_ZERO);
  if (!c->pages[p]) { error = -ENOMEM; goto free_pages; }
  memset(page_address(c->pages[p]), c->data_byte + p, PAGE_SIZE);
  if (view == 1) {
   struct mapped_ring *o = page_address(c->pages[p]); o->magic = c->page_magic; o->view = view; o->page = p;
  } else {
   struct mapped_linear *o = page_address(c->pages[p]); o->magic = c->page_magic; o->view = view; o->page = p;
  }
  memset(bytes, c->data_byte + p, sizeof(bytes)); page_store(c, p, bytes);
 }
 r->c = w->c = c; r->allocation = w->allocation = allocation; w->writer = true;
 rf = anon_inode_getfile("px1-mutate-reader", ops, r, O_RDONLY);
 if (IS_ERR(rf)) { error = PTR_ERR(rf); goto free_pages; }
 atomic64_inc(&created); atomic64_inc(&live); atomic64_add(PAGES, &pages_allocated);
 wf = anon_inode_getfile("px1-mutate-writer", ops, w, O_WRONLY);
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
 for (p = 0; p < PAGES; p++) if (c->pages[p]) __free_page(c->pages[p]);
free_alloc:
 kfree(allocation); kfree(r); kfree(w); return error;
}
static const struct file_operations control_ops = { .owner=THIS_MODULE, .unlocked_ioctl=create };
static struct miscdevice device = { .minor=MISC_DYNAMIC_MINOR, .name="px1copymutate", .fops=&control_ops };
static int __init start(void) { return misc_register(&device); }
static void __exit finish(void)
{
 misc_deregister(&device);
 pr_info("PX1_RESULT created=%lld freed=%lld live=%lld wrong_layout=%lld reader_releases=%lld dirty_releases=%lld mappings_opened=%lld mappings_closed=%lld map_faults=%lld map_stores=%lld pages_allocated=%lld pages_freed=%lld gated_faults=%lld timer_wakes=%lld copy_calls=%lld short_copies=%lld unmap_calls=%lld closes_during_fault=%lld pin_gets=%lld pin_puts=%lld retry_returns=%lld prefix_mutations=%lld\n",
  atomic64_read(&created), atomic64_read(&freed), atomic64_read(&live), atomic64_read(&wrong_layout),
  atomic64_read(&reader_releases), atomic64_read(&dirty_releases), atomic64_read(&mappings_opened), atomic64_read(&mappings_closed),
  atomic64_read(&map_faults), atomic64_read(&map_stores), atomic64_read(&pages_allocated), atomic64_read(&pages_freed), atomic64_read(&gated_faults), atomic64_read(&timer_wakes), atomic64_read(&copy_calls), atomic64_read(&short_copies), atomic64_read(&unmap_calls), atomic64_read(&closes_during_fault), atomic64_read(&pin_gets), atomic64_read(&pin_puts), atomic64_read(&retry_returns), atomic64_read(&prefix_mutations));
}
module_init(start); module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Native short copy after retained source-prefix mutation");
