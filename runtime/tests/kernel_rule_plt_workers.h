/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
/* Exercise the same entry from real fput task_work and io_uring executors. */
#include <linux/anon_inodes.h>
#include <linux/perf_event.h>
#include <linux/io_uring/cmd.h>
static DEFINE_SPINLOCK(l6_work_lock);
static struct l6_plt_work l6_work_result[3];
static long l6_work_run(struct l6_plt_work_payload input)
{
 struct l6_plt_work result = {.iterations=input.iterations,.expected=input.expected,
  .kind=input.kind,.flags=current->flags,.token=l6_plt_token()};
 if(input.kind!=1)result.execution|=1;
 if(current->flags & PF_IO_WORKER)result.execution|=2;
 if(current->flags & PF_USER_WORKER)result.execution|=4;
 struct perf_event_attr attr={.type=PERF_TYPE_HARDWARE,.size=sizeof(attr),
  .config=PERF_COUNT_HW_INSTRUCTIONS,.disabled=1,.pinned=1,.exclude_user=1,.exclude_hv=1};
 struct perf_event *counter=perf_event_create_kernel_counter(&attr,-1,current,NULL,NULL);
 u64 before=0,en0=0,run0=0;
 result.perf_error=IS_ERR(counter)?PTR_ERR(counter):0;
 if(!IS_ERR(counter)){perf_event_enable(counter);before=perf_event_read_value(counter,&en0,&run0);}
 u64 start=ktime_get_ns();long value=0;unsigned long flags;
 for (u64 i=0;i<input.iterations;++i) {
  value=l6_plt_target(7);++result.calls;result.wrong+=value!=input.expected;
  result.native_calls+=value==17;result.selected_calls+=value==101;
  result.other_calls+=value!=17&&value!=101;
 }
 result.ns=ktime_get_ns()-start;
 if(!IS_ERR(counter)) {
  result.instructions=perf_event_read_value(counter,&result.enabled,&result.running)-before;
  perf_event_disable(counter);result.enabled-=en0;result.running-=run0;
  perf_event_release_kernel(counter);
 }
 spin_lock_irqsave(&l6_work_lock,flags);l6_work_result[input.kind]=result;
 spin_unlock_irqrestore(&l6_work_lock,flags);return value;
}
static int l6_work_release(struct inode *inode,struct file *file)
{
 struct l6_plt_work_payload *input=file->private_data;
 l6_work_run(*input);kfree(input);return 0;
}
static const struct file_operations l6_work_files={.owner=THIS_MODULE,.release=l6_work_release};
static long l6_work_command(unsigned number,unsigned long argument)
{
 struct l6_plt_work result;unsigned long flags;
 if(copy_from_user(&result,(void __user *)argument,sizeof(result)))return -EFAULT;
 if(result.kind>=ARRAY_SIZE(l6_work_result))return -EINVAL;
 if(number==L6_PLT_WORK_STATS) {
  spin_lock_irqsave(&l6_work_lock,flags);result=l6_work_result[result.kind];
  spin_unlock_irqrestore(&l6_work_lock,flags);
  return copy_to_user((void __user *)argument,&result,sizeof(result))?-EFAULT:0;
 }
 struct l6_plt_work_payload *input=kmalloc(sizeof(*input),GFP_KERNEL);
 if(!input)return -ENOMEM;
 *input=(struct l6_plt_work_payload){result.iterations,result.expected,0};
 struct file *file=anon_inode_getfile("plt-taskwork",&l6_work_files,input,O_RDWR);
 if(IS_ERR(file)){kfree(input);return PTR_ERR(file);}
 fput(file);return 0; /* fput uses Linux TWA_RESUME; no test-only work queue. */
}
#ifdef CONFIG_IO_URING
static void l6_uring_task(struct io_tw_req tw,struct io_tw_state ts)
{
 struct io_uring_cmd *cmd=io_uring_cmd_from_tw(tw);
 struct l6_plt_work_payload input;memcpy(&input,cmd->pdu,sizeof(input));
 long value=l6_work_run(input);
 io_uring_cmd_done(cmd,value,IO_URING_CMD_TASK_WORK_ISSUE_FLAGS);
}
static int l6_uring_command(struct io_uring_cmd *cmd,unsigned issue_flags)
{
 struct l6_plt_work_payload input;
 memcpy(&input,cmd->sqe->cmd,sizeof(input));
 if(cmd->cmd_op>1)return -EINVAL;
 input.kind=cmd->cmd_op?2:1;
 if(cmd->cmd_op) {
  memcpy(cmd->pdu,&input,sizeof(input));
  io_uring_cmd_complete_in_task(cmd,l6_uring_task);return -EIOCBQUEUED;
 }
 return l6_work_run(input);
}
#endif
