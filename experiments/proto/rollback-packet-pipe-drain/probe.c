// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: packet drains can discard more bytes than the read returns. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/file.h>
#include <linux/pipe_fs_i.h>
#include <linux/uaccess.h>
#include <linux/mutex.h>
#include <linux/ktime.h>
#include <linux/limits.h>

#define BEGIN 0x79b
#define WRITE_COMPONENT 0x79c
#define ABORT 0x79d
#define FINISH 0x79e
/* Same all-signed-64-bit diagnostic ABI in client.cpp. */
struct record {
 s64 index, method, packet, order, own_bytes, other_bytes, pattern, repeat, wfd, rfd;
 s64 own_write, discarded_bytes, discarded_lo, discarded_hi, discard_calls, discard_result, failure;
 s64 candidate_generation, candidate_counter, candidate_status, candidate_result;
 s64 restored_generation, restored_counter, restored_status, restored_result;
 s64 before_slots, before_bytes, before_flags, after_slots, after_bytes, removed_bytes, errors;
 s64 write_begin_ns, write_end_ns, write_ns, rollback_begin_ns, rollback_end_ns, rollback_ns;
};
struct request { s64 generation, counter, status, result; };
static struct record r;
static struct request current_request, saved;
static struct file *writer, *reader;
static DEFINE_MUTEX(control_lock);
static unsigned stage, cases;

static void release_files(void)
{
 if (writer) fput(writer);
 if (reader) fput(reader);
 writer = reader = NULL; stage = 0;
}
static int begin_case(struct record *input)
{
 if (stage) return -EBUSY;
 r = *input;
 writer = fget(r.wfd); reader = fget(r.rfd);
 if (!writer || !reader) { release_files(); return -EBADF; }
 saved = (struct request){ 1, 100, -EINPROGRESS, -1 }; current_request = saved;
 stage = 1;
 return 0;
}
static void component_write(void)
{
 char data[7];
 unsigned i;
 current_request.generation = 2; current_request.counter += r.own_bytes;
 if (r.method != 2) {
  for (i = 0; i < r.own_bytes; i++) data[i] = r.pattern ? 'Z'-i : 'A'+i;
  r.write_begin_ns = ktime_get_ns(); r.own_write = kernel_write(writer, data, r.own_bytes, NULL);
  r.write_end_ns = ktime_get_ns(); r.write_ns = r.write_end_ns-r.write_begin_ns;
  current_request.result = r.own_write;
  current_request.status = r.own_write == r.own_bytes ? 0 : -EIO;
  r.errors += r.own_write != r.own_bytes;
 }
 r.candidate_generation = current_request.generation; r.candidate_counter = current_request.counter;
 r.candidate_status = current_request.status; r.candidate_result = current_request.result;
 stage = 2;
}
static void inspect_pipe(bool before)
{
 /* The client supplies its actual pipe endpoint; no unrelated file is used. */
 struct pipe_inode_info *pipe = reader->private_data;
 unsigned slots, i, bytes = 0, flags = 0;
 mutex_lock(&pipe->mutex);
 slots = pipe_buf_usage(pipe);
 for (i = 0; i < slots; i++) bytes += pipe_buf(pipe, pipe->tail+i)->len;
 if (slots) flags = pipe_buf(pipe, pipe->tail)->flags;
 if (before) { r.before_slots = slots; r.before_bytes = bytes; r.before_flags = flags; }
 else { r.after_slots = slots; r.after_bytes = bytes; }
 mutex_unlock(&pipe->mutex);
}
static void remember_discard(const char *data, unsigned count)
{
 unsigned i;
 for (i = 0; i < count; i++) {
  if (r.discarded_bytes < 8) r.discarded_lo |= (u64)(unsigned char)data[i] << (8*r.discarded_bytes);
  else if (r.discarded_bytes < 16) r.discarded_hi |= (u64)(unsigned char)data[i] << (8*(r.discarded_bytes-8));
  r.discarded_bytes++;
 }
}
static void abort_case(void)
{
 char data[32];
 ssize_t count;
 inspect_pipe(true);
 r.rollback_begin_ns = ktime_get_ns(); r.failure = -EIO;
 if (r.method == 0) {
  for (;;) {
   count = kernel_read(reader, data, sizeof(data), NULL); r.discard_calls++;
   if (count <= 0) { r.discard_result = count; break; }
   remember_discard(data, count);
  }
  r.errors += r.discard_result != -EAGAIN;
 } else if (r.method == 1) {
  count = kernel_read(reader, data, r.own_bytes, NULL); r.discard_calls++;
  r.discard_result = count;
  if (count > 0) remember_discard(data, count);
  r.errors += count != (r.packet && r.order ? min(r.own_bytes, r.other_bytes) : r.own_bytes);
 }
 current_request = saved;
 r.restored_generation = current_request.generation; r.restored_counter = current_request.counter;
 r.restored_status = current_request.status; r.restored_result = current_request.result;
 r.errors += memcmp(&current_request, &saved, sizeof(saved)) != 0;
 r.rollback_end_ns = ktime_get_ns(); r.rollback_ns = r.rollback_end_ns-r.rollback_begin_ns;
 inspect_pipe(false);
 r.errors += r.before_slots != (r.packet && r.method != 2 ? 2 : 1) || r.before_bytes != r.own_write+r.other_bytes;
 r.removed_bytes = r.before_bytes-r.after_bytes;
 r.errors += r.removed_bytes < r.discarded_bytes;
 stage = 3;
}
static long control_ioctl(struct file *file, unsigned cmd, unsigned long arg)
{
 struct record input;
 int error = 0;
 if (cmd != BEGIN && cmd != WRITE_COMPONENT && cmd != ABORT && cmd != FINISH) return -ENOTTY;
 mutex_lock(&control_lock);
 if (cmd == BEGIN) {
  if (copy_from_user(&input, (void __user *)arg, sizeof(input))) { error = -EFAULT; goto unlock; }
  if (input.method < 0 || input.method > 2 || input.packet < 0 || input.packet > 1 || input.order < 0 || input.order > 1 ||
      (input.own_bytes != 1 && input.own_bytes != 7) || (input.other_bytes != 1 && input.other_bytes != 5) ||
      input.pattern < 0 || input.pattern > 1 || input.repeat < 0 || input.repeat > 1 ||
      input.wfd < 0 || input.wfd > INT_MAX || input.rfd < 0 || input.rfd > INT_MAX) { error = -EINVAL; goto unlock; }
  error = begin_case(&input);
 } else if (cmd == WRITE_COMPONENT && stage == 1) component_write();
 else if (cmd == ABORT && stage == 2) { abort_case(); error = -EIO; }
 else if (cmd == FINISH && stage == 3) {
  if (r.errors) error = -EINVAL; else cases++;
  release_files();
 } else { error = -EINVAL; goto unlock; }
 if (copy_to_user((void __user *)arg, &r, sizeof(r))) error = -EFAULT;
unlock:
 mutex_unlock(&control_lock);
 return error;
}
static int control_release(struct inode *inode, struct file *file)
{
 mutex_lock(&control_lock); release_files(); mutex_unlock(&control_lock);
 return 0;
}
static const struct file_operations ops = { .owner = THIS_MODULE, .unlocked_ioctl = control_ioctl, .release = control_release };
static struct miscdevice device = { .minor = MISC_DYNAMIC_MINOR, .name = "px1packetdrain", .fops = &ops };
static int __init probe_init(void) { return misc_register(&device); }
static void __exit probe_exit(void)
{
 misc_deregister(&device);
 pr_info("PX1_RESULT cases=%u status=%s\n", cases, cases == 192 ? "pass" : "incomplete");
}
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Packet-mode rollback drain drops unread bytes beyond its returned count");
