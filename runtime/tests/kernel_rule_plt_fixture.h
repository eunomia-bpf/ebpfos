/* SPDX-License-Identifier: GPL-2.0-only */
/* Direct calls through the same source entry in task, timer and kthread
 * contexts. This extends the rule fixture; it installs no binding system. */
#include <linux/kthread.h>
#include <linux/file.h>
#include <linux/stacktrace.h>
#include <linux/smp.h>
#include <linux/vmalloc.h>
long l6_plt_target(long value);
BODY long l6_plt_target(long value) { return value + 10; }
long l6_plt_unrelated(long value);
BODY long l6_plt_unrelated(long value) { return value + 10; }
#include "kernel_rule_plt_pages.h"
struct l6_plt_context {
 struct completion done;
 struct timer_list timer;
 struct l6_plt_sample *sample;
};
static u32 l6_plt_token(void)
{
#ifdef CONFIG_EBPFOS_PLT
 return READ_ONCE(current->ebpfos_version);
#else
 return 0;
#endif
}
#include "kernel_rule_plt_workers.h"
static void l6_plt_cpu_stack(void *opaque)
{
 unsigned long entries[32];unsigned cpu=smp_processor_id();
 if(cpu>=L6_PLT_STACK_BYTES/4096)return;
 char *text=(char *)opaque+cpu*4096;
 int used=scnprintf(text,4096,"cpu=%u pid=%d comm=%s\n",cpu,current->pid,current->comm);
 unsigned count=stack_trace_save(entries,ARRAY_SIZE(entries),0);
 for(unsigned i=0;i<count && used<4096;++i)
  used+=scnprintf(text+used,4096-used,"%px %pS\n",(void *)entries[i],(void *)entries[i]);
}
static long l6_plt_stacks(unsigned long argument)
{
 char *text=kvzalloc(L6_PLT_STACK_BYTES,GFP_KERNEL);if(!text)return -ENOMEM;
 on_each_cpu(l6_plt_cpu_stack,text,1);
 long error=copy_to_user((void __user *)argument,text,L6_PLT_STACK_BYTES)?-EFAULT:0;
 kvfree(text);return error;
}
static long l6_plt_file_info(unsigned long argument)
{
 struct l6_plt_file info;
 if(copy_from_user(&info,(void __user *)argument,sizeof(info)))return -EFAULT;
 if(info.method_offset>sizeof(struct file_operations)-sizeof(void *))return -EINVAL;
 struct fd opened=fdget(info.fd);if(!fd_file(opened))return -EBADF;
 struct file *file=fd_file(opened);
 info.identity=(unsigned long)file;info.table=(unsigned long)file->f_op;
 memcpy(&info.method,(char *)file->f_op+info.method_offset,sizeof(info.method));
 info.binding=0;
#if defined(CONFIG_EBPFOS_ENTRY_LINK) && !defined(CONFIG_EBPFOS_AUTOBIND)
 info.binding=(unsigned long)file->ebpfos_operations;
#endif
 info.inode=file_inode(file)->i_ino;info.device=file_inode(file)->i_sb->s_dev;
 info.file_bytes=sizeof(*file);info.token=l6_plt_token();fdput(opened);
 return copy_to_user((void __user *)argument,&info,sizeof(info))?-EFAULT:0;
}
static long l6_plt_read_code(unsigned long argument, const void *entry)
{
 struct l6_plt_code code={.entry_address=(unsigned long)entry,.token=l6_plt_token()};
 code.error=copy_from_kernel_nofault(code.entry,entry,sizeof(code.entry));
 if(!code.error)for(unsigned i=0;i+5<=sizeof(code.entry);++i)if(code.entry[i]==0xe9) {
  s32 relative;memcpy(&relative,code.entry+i+1,4);
  code.jump_address=code.entry_address+i+5+relative;
  code.error=copy_from_kernel_nofault(code.jump,(void *)code.jump_address,sizeof(code.jump));break;
 }
 return copy_to_user((void __user *)argument,&code,sizeof(code))?-EFAULT:0;
}
static void l6_plt_timer(struct timer_list *timer)
{
 struct l6_plt_context *ctx = timer_container_of(ctx, timer, timer);
 struct l6_plt_sample *s = ctx->sample;
 for (u64 i = 0; i < s->iterations; ++i) {
  long value = l6_plt_target(7);
  ++s->softirq_calls;s->softirq_wrong += value != 17;
  s->softirq_context += !!in_serving_softirq();
 }
 complete(&ctx->done);
}
static int l6_plt_thread(void *opaque)
{
 struct l6_plt_context *ctx = opaque;
 struct l6_plt_sample *s = ctx->sample;
 for (u64 i = 0; i < s->iterations; ++i) {
  long value = l6_plt_target(7);
  ++s->kthread_calls;s->kthread_wrong += value != 17;
  s->kthread_context += !!(current->flags & PF_KTHREAD);
 }
 complete(&ctx->done);
 while (!kthread_should_stop()) msleep(1);
 return 0;
}
BODY static u64 l6_plt_timed(struct l6_object *object, u64 iterations)
{
 u64 sum = 0;
 for (u64 i = 0; i < iterations; ++i) sum += l6_plt_target(7);
 return sum;
}
BODY static u64 l6_plt_unrelated_timed(u64 iterations)
{
 u64 sum = 0;
 for (u64 i = 0; i < iterations; ++i) sum += l6_plt_unrelated(7);
 return sum;
}
static long l6_plt_command(struct l6_object *object, unsigned number, unsigned long argument)
{
 struct l6_plt_sample s;
 if (number == L6_PLT_WORK || number == L6_PLT_WORK_STATS) return l6_work_command(number,argument);
 if (number == L6_PLT_FILE) return l6_plt_file_info(argument);
 if (number == L6_PLT_STACK) return l6_plt_stacks(argument);
 if (number == L6_PLT_CODE) return l6_plt_read_code(argument,l6_plt_target);
 if (number == L6_PLT_OTHER_CODE) return l6_plt_read_code(argument,l6_plt_unrelated);
 if (number == L6_PLT_OTHER_CALL) return l6_plt_unrelated(7);
 if (number == L6_PLT_INFO) return l6_plt_pages(argument);
 if (number == L6_PLT_HOLD) return l6_plt_target(argument);
 if (number == L6_PLT_CALL) return l6_plt_target(7);
 if (copy_from_user(&s, (void __user *)argument, sizeof(s))) return -EFAULT;
 if (!s.iterations) return -EINVAL;
 s.token = l6_plt_token();
 if (number == L6_PLT_CONTEXT) {
  struct l6_plt_context ctx = {.sample = &s};
  struct task_struct *thread;
  init_completion(&ctx.done);timer_setup(&ctx.timer, l6_plt_timer, 0);
  mod_timer(&ctx.timer, jiffies + 1);wait_for_completion(&ctx.done);timer_delete_sync(&ctx.timer);
  reinit_completion(&ctx.done);
  thread = kthread_run(l6_plt_thread, &ctx, "l6-plt-default");
  if (IS_ERR(thread)) return PTR_ERR(thread);
  wait_for_completion(&ctx.done);kthread_stop(thread);
 } else {
  struct perf_event_attr attr = {.type=PERF_TYPE_HARDWARE,.size=sizeof(attr),
   .config=PERF_COUNT_HW_INSTRUCTIONS,.disabled=1,.pinned=1,.exclude_user=1,.exclude_hv=1};
  struct perf_event *event = perf_event_create_kernel_counter(&attr, -1, current, NULL, NULL);
  u64 before = 0, after, enabled = 0, running = 0, en0 = 0, run0 = 0, start;
  s.perf_error = IS_ERR(event) ? PTR_ERR(event) : 0;
  if (!IS_ERR(event)) {perf_event_enable(event);before = perf_event_read_value(event, &en0, &run0);}
  start = ktime_get_ns();
  s.result = number == L6_PLT_UNRELATED ? l6_plt_unrelated_timed(s.iterations) : l6_plt_timed(object, s.iterations);
  s.ns = ktime_get_ns() - start;
  if (!IS_ERR(event)) {
   after = perf_event_read_value(event, &enabled, &running);
   perf_event_disable(event);s.instructions = after - before;
   s.enabled = enabled - en0;s.running = running - run0;perf_event_release_kernel(event);
  }
 }
 return copy_to_user((void __user *)argument, &s, sizeof(s)) ? -EFAULT : 0;
}
