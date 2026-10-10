// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: compare a queued pipe page with its actual source folio. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/file.h>
#include <linux/pipe_fs_i.h>
#include <linux/pagemap.h>
#include <linux/uaccess.h>
#include <linux/mutex.h>
#include <linux/limits.h>
#define SNAP 0x7c1
#define FINISH 0x7c2
/* Same all-signed-64-bit diagnostic ABI in client.cpp. */
struct snapshot {
 s64 rfd, source_fd, slots, bytes;
 s64 offset0, len0, flags0, source_match0, mapping0, confirm0, release0;
 s64 offset1, len1, flags1, source_match1, mapping1, confirm1, release1;
 s64 same_ops;
};
static DEFINE_MUTEX(control_lock);
static unsigned snapshots, cases;
static long control_ioctl(struct file *file, unsigned cmd, unsigned long arg)
{
 struct snapshot s;
 struct file *reader, *source = NULL;
 struct folio *folio = NULL;
 struct page *source_page = NULL;
 struct pipe_inode_info *pipe;
 struct pipe_buffer *b;
 unsigned i;
 int error = 0;
 if (cmd != SNAP && cmd != FINISH) return -ENOTTY;
 if (copy_from_user(&s, (void __user *)arg, sizeof(s))) return -EFAULT;
 if (s.rfd < 0 || s.rfd > INT_MAX || s.source_fd < -1 || s.source_fd > INT_MAX) return -EINVAL;
 reader = fget(s.rfd);
 if (!reader) return -EBADF;
 if (s.source_fd >= 0) {
  source = fget(s.source_fd);
  if (!source) { error = -EBADF; goto release_files; }
  folio = filemap_get_folio(source->f_mapping, 0);
  if (IS_ERR(folio)) { error = PTR_ERR(folio); folio = NULL; goto release_files; }
  source_page = folio_file_page(folio, 0);
 }
 /* The client supplies only its real pipe reader and one-page memfd source. */
 pipe = reader->private_data;
 mutex_lock(&control_lock); mutex_lock(&pipe->mutex);
 s.slots = pipe_buf_usage(pipe); s.bytes = 0;
 s.offset0 = s.len0 = s.flags0 = s.mapping0 = s.confirm0 = s.release0 = 0;
 s.offset1 = s.len1 = s.flags1 = s.mapping1 = s.confirm1 = s.release1 = 0;
 s.source_match0 = s.source_match1 = s.same_ops = -1;
 for (i = 0; i < s.slots; i++) s.bytes += pipe_buf(pipe, pipe->tail+i)->len;
 if (s.slots) {
  b = pipe_buf(pipe, pipe->tail);
  s.offset0 = b->offset; s.len0 = b->len; s.flags0 = b->flags;
  s.source_match0 = source_page ? b->page == source_page : -1;
  s.mapping0 = !!folio_mapping(page_folio(b->page));
  s.confirm0 = !!b->ops->confirm; s.release0 = !!b->ops->release;
 }
 if (s.slots > 1) {
  b = pipe_buf(pipe, pipe->tail+1);
  s.offset1 = b->offset; s.len1 = b->len; s.flags1 = b->flags;
  s.source_match1 = source_page ? b->page == source_page : -1;
  s.mapping1 = !!folio_mapping(page_folio(b->page));
  s.confirm1 = !!b->ops->confirm; s.release1 = !!b->ops->release;
  s.same_ops = b->ops == pipe_buf(pipe, pipe->tail)->ops;
 }
 snapshots++;
 if (cmd == FINISH) { if (s.slots) error = -EINVAL; else cases++; }
 mutex_unlock(&pipe->mutex); mutex_unlock(&control_lock);
release_files:
 if (folio) folio_put(folio);
 if (source) fput(source);
 fput(reader);
 if (error) return error;
 if (copy_to_user((void __user *)arg, &s, sizeof(s))) return -EFAULT;
 return 0;
}
static const struct file_operations ops = { .owner = THIS_MODULE, .unlocked_ioctl = control_ioctl };
static struct miscdevice device = { .minor = MISC_DYNAMIC_MINOR, .name = "px1pipesplice", .fops = &ops };
static int __init probe_init(void) { return misc_register(&device); }
static void __exit probe_exit(void)
{
 misc_deregister(&device);
 pr_info("PX1_RESULT cases=%u snapshots=%u status=%s\n", cases, snapshots, cases == 96 && snapshots == 480 ? "pass" : "incomplete");
}
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Queued pipe buffers retain file pages across writes and source close");
