// SPDX-License-Identifier: GPL-2.0
/* Native diagnostic: restoring request state cannot retract a reader's bytes. */
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/file.h>
#include <linux/uaccess.h>
#include <linux/mutex.h>
#include <linux/ktime.h>
#include <linux/limits.h>

#define BEGIN 0x793
#define ABORT 0x794
#define RETRY 0x795
#define FINISH 0x796
struct record {
 s64 index, method, bytes, pattern, consume, repeat, wfd, rfd;
 s64 initial_write, discarded_bytes, discarded_packed, discard_calls, discard_terminal, retry_write, failure;
 s64 candidate_generation, candidate_counter, candidate_status, candidate_result;
 s64 restored_generation, restored_counter, restored_status, restored_result;
 s64 final_generation, final_counter, final_status, final_result, errors;
 s64 initial_begin_ns, initial_end_ns, initial_ns, rollback_begin_ns, rollback_end_ns, rollback_ns;
 s64 retry_begin_ns, retry_end_ns, retry_ns;
};
struct request { s64 generation, counter, status, result; };
static struct record r;
static struct request current_request, saved;
static struct file *writer, *reader;
static DEFINE_MUTEX(control_lock);
static unsigned stage, cases;

static ssize_t write_payload(void)
{
 char data[7];
 unsigned i;
 for (i = 0; i < r.bytes; i++) data[i] = r.pattern ? 'Z'-i : 'A'+i;
 return kernel_write(writer, data, r.bytes, NULL);
}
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
 saved = (struct request){ 1, 100, -EINPROGRESS, -1 };
 current_request = saved;
 current_request.generation = 2; current_request.counter += r.bytes;
 if (r.method != 2) {
  r.initial_begin_ns = ktime_get_ns(); r.initial_write = write_payload();
  r.initial_end_ns = ktime_get_ns(); r.initial_ns = r.initial_end_ns-r.initial_begin_ns;
  current_request.result = r.initial_write;
  current_request.status = r.initial_write == r.bytes ? 0 : -EIO;
  r.errors += r.initial_write != r.bytes;
 }
 r.candidate_generation = current_request.generation; r.candidate_counter = current_request.counter;
 r.candidate_status = current_request.status; r.candidate_result = current_request.result;
 stage = 1;
 return 0;
}
static void abort_case(void)
{
 char data[32];
 ssize_t count;
 unsigned i;
 r.rollback_begin_ns = ktime_get_ns();
 r.failure = -EIO;
 if (r.method == 1) {
  /* The external reader is parked; only unread bytes can be discarded. */
  for (;;) {
   count = kernel_read(reader, data, sizeof(data), NULL);
   r.discard_calls++;
   if (count <= 0) { r.discard_terminal = count; break; }
   for (i = 0; i < count; i++) {
    if (r.discarded_bytes < 7)
     r.discarded_packed |= (u64)(unsigned char)data[i] << (8*r.discarded_bytes);
    r.discarded_bytes++;
   }
  }
  r.errors += r.discard_terminal != -EAGAIN;
 }
 current_request = saved;
 r.restored_generation = current_request.generation; r.restored_counter = current_request.counter;
 r.restored_status = current_request.status; r.restored_result = current_request.result;
 r.errors += memcmp(&current_request, &saved, sizeof(saved)) != 0;
 r.rollback_end_ns = ktime_get_ns(); r.rollback_ns = r.rollback_end_ns-r.rollback_begin_ns;
 stage = 2;
}
static void retry_case(void)
{
 r.errors += current_request.status != -EINPROGRESS;
 r.retry_begin_ns = ktime_get_ns(); r.retry_write = write_payload();
 r.retry_end_ns = ktime_get_ns(); r.retry_ns = r.retry_end_ns-r.retry_begin_ns;
 current_request.counter += r.bytes; current_request.result = r.retry_write;
 current_request.status = r.retry_write == r.bytes ? 0 : -EIO;
 r.final_generation = current_request.generation; r.final_counter = current_request.counter;
 r.final_status = current_request.status; r.final_result = current_request.result;
 r.errors += r.retry_write != r.bytes || r.final_generation != 1 || r.final_counter != 100+r.bytes;
 r.errors += r.final_status != 0 || r.final_result != r.bytes;
 stage = 3;
}
static long control_ioctl(struct file *file, unsigned cmd, unsigned long arg)
{
 struct record input;
 int error = 0;
 if (cmd != BEGIN && cmd != ABORT && cmd != RETRY && cmd != FINISH) return -ENOTTY;
 mutex_lock(&control_lock);
 if (cmd == BEGIN) {
  if (copy_from_user(&input, (void __user *)arg, sizeof(input))) { error = -EFAULT; goto unlock; }
  if (input.method < 0 || input.method > 2 || (input.bytes != 1 && input.bytes != 7) ||
      input.pattern < 0 || input.pattern > 1 || input.consume < 0 || input.consume > 2 ||
      input.repeat < 0 || input.repeat > 1 || input.wfd < 0 || input.wfd > INT_MAX ||
      input.rfd < 0 || input.rfd > INT_MAX) { error = -EINVAL; goto unlock; }
  error = begin_case(&input);
 } else if (cmd == ABORT && stage == 1) {
  abort_case(); error = -EIO;
 } else if (cmd == RETRY && stage == 2) {
  retry_case();
 } else if (cmd == FINISH && stage == 3) {
  if (r.errors) error = -EINVAL;
  else cases++;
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
static struct miscdevice device = { .minor = MISC_DYNAMIC_MINOR, .name = "px1rollbackpipe", .fops = &ops };
static int __init probe_init(void) { return misc_register(&device); }
static void __exit probe_exit(void)
{
 misc_deregister(&device);
 pr_info("PX1_RESULT cases=%u status=%s\n", cases, cases == 72 ? "pass" : "incomplete");
}
module_init(probe_init); module_exit(probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Native request rollback after pipe output reaches another process");
