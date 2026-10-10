// SPDX-License-Identifier: GPL-2.0
/* Native bounded pipe-like objects; task comm selects only creation.
 * Observe a reader mapping inherited by fork through socket-cycle collection. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/file.h>
#include <linux/anon_inodes.h>
#include <linux/slab.h>
#include <linux/uaccess.h>
#include <linux/sched.h>
#include <linux/mutex.h>
#include <linux/wait.h>
#include <linux/refcount.h>
#include <linux/kprobes.h>
#include <linux/ktime.h>
#include <linux/mm.h>

#define CREATE 0x701
#define INFO 0x702
#define GC_INFO 0x703
#define MAP_STORE 0x704
struct gc_info { u64 started, finished, total_ns, last_ns; u32 missed, pad; };
static atomic64_t gc_started, gc_finished, gc_total_ns, gc_last_ns;
static int gc_enter(struct kretprobe_instance *ri, struct pt_regs *regs)
{
 *(u64 *)ri->data = ktime_get_ns();
 atomic64_inc(&gc_started);
 return 0;
}
static int gc_return(struct kretprobe_instance *ri, struct pt_regs *regs)
{
 u64 elapsed = ktime_get_ns() - *(u64 *)ri->data;
 atomic64_add(elapsed, &gc_total_ns); atomic64_set(&gc_last_ns, elapsed);
 atomic64_inc(&gc_finished);
 return 0;
}
static struct kretprobe gc_probe = {
 .kp.symbol_name="unix_gc", .entry_handler=gc_enter, .handler=gc_return,
 .data_size=sizeof(u64), .maxactive=8,
};
struct pair { int reader, writer; };
struct info { u32 view, queued, writers, waiters, registered, entries, interrupts; s32 last_interrupt; u32 readers, active, release_waiters, release_registered, release_active; u32 vmas, faults, fault_view, stores, release_vmas; };
struct mapped_ring { u32 magic, view; u8 bytes[32]; };
struct mapped_linear { u8 bytes[32]; u32 view, magic; };
struct common {
 struct mutex lock;
 wait_queue_head_t wait;
 refcount_t endpoints;
 atomic_t writers, waiters, entries, interrupts, readers, active;
 s32 last_interrupt;
 u32 release_waiters, release_registered, release_active;
 u32 view;
 struct page *mapped;
 atomic_t vmas, faults, stores;
 u32 fault_view, release_vmas;
};
struct ring { struct common c; u32 magic, head, count; char data[64]; };
struct linear { char data[64]; u32 count, magic; struct common c; };
struct endpoint { struct common *c; void *allocation; bool writer; };
static atomic64_t created, freed, live, bad, reads, writes, sleeps, entries, interrupts, reader_releases, dirty_releases;
static atomic64_t mappings_opened, mappings_closed, map_faults, map_stores;
static const struct file_operations ring_ops, linear_ops;

static u32 *count_ptr(struct common *c)
{
 if (c->view == 1) return &container_of(c, struct ring, c)->count;
 return &container_of(c, struct linear, c)->count;
}
static bool ready(struct common *c)
{
 return READ_ONCE(*count_ptr(c)) || !atomic_read(&c->writers);
}
static bool valid(struct common *c, unsigned int view)
{
 if (c->view != view || (view == 1 ?
     container_of(c, struct ring, c)->magic != 0x1122aabb :
     container_of(c, struct linear, c)->magic != 0x3344aabb)) {
  atomic64_inc(&bad);
  return false;
 }
 return true;
}
static ssize_t read_body(struct file *file, char __user *dst, size_t len, unsigned int view)
{
 struct endpoint *e = file->private_data;
 struct common *c = e->c;
 char tmp[32];
 unsigned int take, i;
 bool slept = false;
 int rc;
 if (e->writer || !valid(c, view)) return -EINVAL;
 if (!len) return 0;
 atomic_inc(&c->entries); atomic64_inc(&entries); atomic_inc(&c->active);
 for (;;) {
  mutex_lock(&c->lock);
  take = min_t(size_t, min_t(size_t, len, sizeof(tmp)), *count_ptr(c));
  if (take || !atomic_read(&c->writers)) break;
  mutex_unlock(&c->lock);
  slept = true;
  atomic_inc(&c->waiters);
  rc = wait_event_interruptible(c->wait, ready(c));
  atomic_dec(&c->waiters);
  if (rc) {
   WRITE_ONCE(c->last_interrupt, rc);
   atomic_inc(&c->interrupts); atomic64_inc(&interrupts);
   atomic_dec(&c->active);
   return rc;
  }
 }
 if (view == 1) {
  struct ring *o = container_of(c, struct ring, c);
  for (i = 0; i < take; i++) tmp[i] = o->data[(o->head + i) % 64];
 } else memcpy(tmp, container_of(c, struct linear, c)->data, take);
 if (copy_to_user(dst, tmp, take)) {
  mutex_unlock(&c->lock);
  atomic_dec(&c->active);
  return -EFAULT;
 }
 if (view == 1) {
  struct ring *o = container_of(c, struct ring, c);
  o->head = (o->head + take) % 64;
  WRITE_ONCE(o->count, o->count - take);
 } else {
  struct linear *o = container_of(c, struct linear, c);
  WRITE_ONCE(o->count, o->count - take);
  memmove(o->data, o->data + take, o->count);
 }
 mutex_unlock(&c->lock);
 atomic64_inc(&reads);
 if (slept) atomic64_inc(&sleeps);
 atomic_dec(&c->active);
 return take;
}
static ssize_t write_body(struct file *file, const char __user *src, size_t len, unsigned int view)
{
 struct endpoint *e = file->private_data;
 struct common *c = e->c;
 char tmp[32];
 unsigned int take = min_t(size_t, len, sizeof(tmp)), i;
 if (!e->writer || !valid(c, view)) return -EINVAL;
 if (copy_from_user(tmp, src, take)) return -EFAULT;
 mutex_lock(&c->lock);
 if (64 - *count_ptr(c) < take) {
  mutex_unlock(&c->lock);
  return -EAGAIN;
 }
 if (view == 1) {
  struct ring *o = container_of(c, struct ring, c);
  for (i = 0; i < take; i++) o->data[(o->head + o->count + i) % 64] = tmp[i];
  WRITE_ONCE(o->count, o->count + take);
 } else {
  struct linear *o = container_of(c, struct linear, c);
  memcpy(o->data + o->count, tmp, take);
  WRITE_ONCE(o->count, o->count + take);
 }
 mutex_unlock(&c->lock);
 atomic64_inc(&writes);
 wake_up_interruptible(&c->wait);
 return take;
}
static ssize_t ring_read(struct file *f, char __user *d, size_t n, loff_t *p) { return read_body(f,d,n,1); }
static ssize_t linear_read(struct file *f, char __user *d, size_t n, loff_t *p) { return read_body(f,d,n,2); }
static ssize_t ring_write(struct file *f, const char __user *d, size_t n, loff_t *p) { return write_body(f,d,n,1); }
static ssize_t linear_write(struct file *f, const char __user *d, size_t n, loff_t *p) { return write_body(f,d,n,2); }
static long info(struct file *file, unsigned int cmd, unsigned long arg)
{
 struct endpoint *e = file->private_data;
 struct common *c = e->c;
 struct info out;
 if (cmd == MAP_STORE) {
  u8 bytes[32];
  if (!e->writer) return -EINVAL;
  if (copy_from_user(bytes, (void __user *)arg, sizeof(bytes))) return -EFAULT;
  mutex_lock(&c->lock);
  if (c->view == 1) memcpy(((struct mapped_ring *)page_address(c->mapped))->bytes, bytes, sizeof(bytes));
  else memcpy(((struct mapped_linear *)page_address(c->mapped))->bytes, bytes, sizeof(bytes));
  atomic_inc(&c->stores); atomic64_inc(&map_stores);
  mutex_unlock(&c->lock);
  return 0;
 }
 if (cmd != INFO) return -ENOTTY;
 mutex_lock(&c->lock);
 out.view = c->view; out.queued = *count_ptr(c);
 out.writers = atomic_read(&c->writers); out.waiters = atomic_read(&c->waiters);
 out.registered = waitqueue_active(&c->wait);
 out.entries = atomic_read(&c->entries); out.interrupts = atomic_read(&c->interrupts);
 out.last_interrupt = READ_ONCE(c->last_interrupt);
 out.readers = atomic_read(&c->readers); out.active = atomic_read(&c->active);
 out.release_waiters = READ_ONCE(c->release_waiters);
 out.release_registered = READ_ONCE(c->release_registered);
 out.release_active = READ_ONCE(c->release_active);
 out.vmas = atomic_read(&c->vmas); out.faults = atomic_read(&c->faults);
 out.fault_view = READ_ONCE(c->fault_view); out.stores = atomic_read(&c->stores);
 out.release_vmas = READ_ONCE(c->release_vmas);
 mutex_unlock(&c->lock);
 return copy_to_user((void __user *)arg, &out, sizeof(out)) ? -EFAULT : 0;
}
static int release(struct inode *inode, struct file *file)
{
 struct endpoint *e = file->private_data;
 struct common *c = e->c;
 if (e->writer) {
  atomic_dec(&c->writers);
  wake_up_interruptible(&c->wait);
 } else {
  c->release_waiters = atomic_read(&c->waiters);
  c->release_registered = waitqueue_active(&c->wait);
  c->release_active = atomic_read(&c->active);
  c->release_vmas = atomic_read(&c->vmas);
  if (c->release_waiters || c->release_registered || c->release_active || c->release_vmas)
   atomic64_inc(&dirty_releases);
  atomic_dec(&c->readers); atomic64_inc(&reader_releases);
 }
 if (refcount_dec_and_test(&c->endpoints)) {
  __free_page(c->mapped);
  kfree(e->allocation);
  atomic64_inc(&freed); atomic64_dec(&live);
 }
 kfree(e);
 return 0;
}
static void map_open(struct vm_area_struct *vma)
{
 struct common *c = vma->vm_private_data;
 atomic_inc(&c->vmas); atomic64_inc(&mappings_opened);
}
static void map_close(struct vm_area_struct *vma)
{
 struct common *c = vma->vm_private_data;
 atomic_dec(&c->vmas); atomic64_inc(&mappings_closed);
}
static vm_fault_t map_fault(struct vm_fault *vmf, unsigned int view)
{
 struct common *c = vmf->vma->vm_private_data;
 if (vmf->pgoff || !valid(c, view)) return VM_FAULT_SIGBUS;
 WRITE_ONCE(c->fault_view, view); atomic_inc(&c->faults); atomic64_inc(&map_faults);
 get_page(c->mapped); vmf->page = c->mapped;
 return 0;
}
static vm_fault_t ring_fault(struct vm_fault *vmf) { return map_fault(vmf, 1); }
static vm_fault_t linear_fault(struct vm_fault *vmf) { return map_fault(vmf, 2); }
static const struct vm_operations_struct ring_vm_ops = { .open=map_open, .close=map_close, .fault=ring_fault };
static const struct vm_operations_struct linear_vm_ops = { .open=map_open, .close=map_close, .fault=linear_fault };
static int map_reader(struct file *file, struct vm_area_struct *vma, unsigned int view)
{
 struct endpoint *e = file->private_data;
 struct common *c = e->c;
 if (e->writer || vma->vm_pgoff || vma_pages(vma) != 1 || (vma->vm_flags & VM_WRITE) || !valid(c, view)) return -EINVAL;
 vm_flags_set(vma, VM_DONTEXPAND | VM_DONTDUMP);
 vma->vm_private_data = c;
 vma->vm_ops = view == 1 ? &ring_vm_ops : &linear_vm_ops;
 map_open(vma);
 return 0;
}
static int ring_mmap(struct file *file, struct vm_area_struct *vma) { return map_reader(file, vma, 1); }
static int linear_mmap(struct file *file, struct vm_area_struct *vma) { return map_reader(file, vma, 2); }
static const struct file_operations ring_ops = {
 .owner=THIS_MODULE, .read=ring_read, .write=ring_write, .release=release, .unlocked_ioctl=info, .mmap=ring_mmap,
};
static const struct file_operations linear_ops = {
 .owner=THIS_MODULE, .read=linear_read, .write=linear_write, .release=release, .unlocked_ioctl=info, .mmap=linear_mmap,
};
static long create(struct file *file, unsigned int cmd, unsigned long arg)
{
 const struct file_operations *ops;
 struct endpoint *r, *w;
 struct common *c;
 struct file *rf, *wf;
 struct pair out;
 void *allocation;
 struct page *mapped;
 unsigned int view = !strcmp(current->comm, "px1-a") ? 1 : 2;
 int error;
 if (cmd == GC_INFO) {
  struct gc_info out = {
   .started=atomic64_read(&gc_started), .finished=atomic64_read(&gc_finished),
   .total_ns=atomic64_read(&gc_total_ns), .last_ns=atomic64_read(&gc_last_ns),
   .missed=READ_ONCE(gc_probe.nmissed), .pad=0,
  };
  return copy_to_user((void __user *)arg, &out, sizeof(out)) ? -EFAULT : 0;
 }
 if (cmd != CREATE) return -ENOTTY;
 r = kzalloc(sizeof(*r), GFP_KERNEL); w = kzalloc(sizeof(*w), GFP_KERNEL);
 allocation = kzalloc(view == 1 ? sizeof(struct ring) : sizeof(struct linear), GFP_KERNEL);
 mapped = alloc_page(GFP_KERNEL | __GFP_ZERO);
 if (!r || !w || !allocation || !mapped) { kfree(r); kfree(w); kfree(allocation); if (mapped) __free_page(mapped); return -ENOMEM; }
 if (view == 1) {
  struct ring *o = allocation; o->magic = 0x1122aabb; c = &o->c; ops = &ring_ops;
 } else {
  struct linear *o = allocation; o->magic = 0x3344aabb; c = &o->c; ops = &linear_ops;
 }
 c->view = view; mutex_init(&c->lock); init_waitqueue_head(&c->wait);
 c->mapped = mapped;
 if (view == 1) {
  struct mapped_ring *o = page_address(mapped); o->magic = 0x1122aabb; o->view = view; memset(o->bytes, 0x40 + view, sizeof(o->bytes));
 } else {
  struct mapped_linear *o = page_address(mapped); o->magic = 0x3344aabb; o->view = view; memset(o->bytes, 0x40 + view, sizeof(o->bytes));
 }
 refcount_set(&c->endpoints, 2); atomic_set(&c->writers, 1); atomic_set(&c->waiters, 0);
 atomic_set(&c->entries, 0); atomic_set(&c->interrupts, 0); atomic_set(&c->readers, 1); atomic_set(&c->active, 0);
 r->c = w->c = c; r->allocation = w->allocation = allocation; w->writer = true;
 rf = anon_inode_getfile("px1-pipe-reader", ops, r, O_RDONLY);
 if (IS_ERR(rf)) { error=PTR_ERR(rf); kfree(r); kfree(w); __free_page(mapped); kfree(allocation); return error; }
 /* Count allocation before any endpoint release can free it. */
 atomic64_inc(&created); atomic64_inc(&live);
 wf = anon_inode_getfile("px1-pipe-writer", ops, w, O_WRONLY);
 if (IS_ERR(wf)) {
  error=PTR_ERR(wf); refcount_dec(&c->endpoints); kfree(w); fput(rf); return error;
 }
 out.reader = get_unused_fd_flags(O_CLOEXEC);
 if (out.reader < 0) { error=out.reader; goto put_files; }
 out.writer = get_unused_fd_flags(O_CLOEXEC);
 if (out.writer < 0) { error=out.writer; put_unused_fd(out.reader); goto put_files; }
 if (copy_to_user((void __user *)arg, &out, sizeof(out))) {
  error=-EFAULT; put_unused_fd(out.reader); put_unused_fd(out.writer); goto put_files;
 }
 fd_install(out.reader, rf); fd_install(out.writer, wf);
 return 0;
put_files:
 fput(wf); fput(rf); return error;
}
static const struct file_operations control_ops = { .owner=THIS_MODULE, .unlocked_ioctl=create };
static struct miscdevice device = { .minor=MISC_DYNAMIC_MINOR, .name="px1scmcycleforkmap", .fops=&control_ops };
static int __init start(void)
{
 int error = register_kretprobe(&gc_probe);
 if (error) return error;
 error = misc_register(&device);
 if (error) unregister_kretprobe(&gc_probe);
 return error;
}
static void __exit finish(void)
{
 misc_deregister(&device);
 unregister_kretprobe(&gc_probe);
 pr_info("PX1_GC started=%lld finished=%lld total_ns=%lld missed=%d\n",
  atomic64_read(&gc_started), atomic64_read(&gc_finished), atomic64_read(&gc_total_ns), gc_probe.nmissed);
 pr_info("PX1_RESULT created=%lld freed=%lld live=%lld wrong_layout=%lld reads=%lld writes=%lld sleeping_reads=%lld entries=%lld interrupted_waits=%lld reader_releases=%lld dirty_releases=%lld mappings_opened=%lld mappings_closed=%lld map_faults=%lld map_stores=%lld\n",
  atomic64_read(&created), atomic64_read(&freed), atomic64_read(&live), atomic64_read(&bad),
  atomic64_read(&reads), atomic64_read(&writes), atomic64_read(&sleeps),
  atomic64_read(&entries), atomic64_read(&interrupts), atomic64_read(&reader_releases), atomic64_read(&dirty_releases),
  atomic64_read(&mappings_opened), atomic64_read(&mappings_closed), atomic64_read(&map_faults), atomic64_read(&map_stores));
}
module_init(start);
module_exit(finish);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Native socket-cycle collection with an inherited reader mapping");
