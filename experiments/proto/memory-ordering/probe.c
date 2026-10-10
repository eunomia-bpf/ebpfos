// SPDX-License-Identifier: GPL-2.0
#include <linux/module.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/bpf.h>
#include <linux/filter.h>
#include <linux/skbuff.h>
#include <linux/kthread.h>
#include <linux/completion.h>
#include <linux/wait.h>
#include <linux/ktime.h>
#include <linux/smp.h>
struct cell{u64 value;char pad[56];} __aligned(64);
static struct {struct cell x,y,counter,fence;} native_state;
static struct bpf_prog *component;
static DECLARE_WAIT_QUEUE_HEAD(startq);
static DECLARE_WAIT_QUEUE_HEAD(doneq);
static atomic_t generation=ATOMIC_INIT(0),finished=ATOMIC_INIT(0);
static atomic_t arrived=ATOMIC_INIT(0);
static atomic64_t noise=ATOMIC64_INIT(0);
static bool exiting,compiled,ordered;
static unsigned counter_operation,results[4];
static struct task_struct *threads[4];
static noinline u32 native_op(unsigned op){
 switch(op){
 case 0:WRITE_ONCE(native_state.x.value,0);WRITE_ONCE(native_state.y.value,0);return 0;
 case 1:WRITE_ONCE(native_state.x.value,1);barrier();return READ_ONCE(native_state.y.value);
 case 2:WRITE_ONCE(native_state.y.value,1);barrier();return READ_ONCE(native_state.x.value);
 case 3:WRITE_ONCE(native_state.x.value,1);smp_mb();return READ_ONCE(native_state.y.value);
 case 4:WRITE_ONCE(native_state.y.value,1);smp_mb();return READ_ONCE(native_state.x.value);
 case 5:atomic64_inc((atomic64_t *)&native_state.counter.value);return 0;
 case 6:WRITE_ONCE(native_state.counter.value,READ_ONCE(native_state.counter.value)+1);return 0;
 case 7:return READ_ONCE(native_state.counter.value);
 case 8:WRITE_ONCE(native_state.counter.value,0);return 0;
 }
 return 0;
}
static u32 execute(unsigned op){
 struct sk_buff skb={};u32 result;skb.len=op;
 preempt_disable();result=compiled?bpf_prog_run(component,&skb):native_op(op);preempt_enable();return result;
}
static int worker(void *arg){
 unsigned id=(unsigned long)arg,seen=0;
 for(;;){
  unsigned gen;
  wait_event(startq,READ_ONCE(exiting)||atomic_read(&generation)!=seen);
  if(READ_ONCE(exiting))return 0;
  gen=atomic_read(&generation);
  preempt_disable();atomic_inc(&arrived);
  while(atomic_read(&arrived)!=4)cpu_relax();
  preempt_enable();
  if(counter_operation){for(unsigned i=0;i<50000;++i)execute(counter_operation);}
  else if(id<2)results[id]=execute((ordered?3:1)+id);
  else {for(unsigned i=0;i<16;++i){atomic64_inc(&noise);cpu_relax();}}
  seen=gen;
  if(atomic_inc_return(&finished)==4)wake_up(&doneq);
 }
}
static void step(void){
 atomic_set(&finished,0);atomic_set(&arrived,0);atomic_inc(&generation);wake_up_all(&startq);
 wait_event(doneq,atomic_read(&finished)==4);
}
static int experiment(bool mode){
 unsigned i,m,zerozero;u64 begin,elapsed;u32 count;
 compiled=mode;exiting=false;atomic_set(&generation,0);
 for(i=0;i<4;++i){threads[i]=kthread_create(worker,(void*)(unsigned long)i,"px3-order/%u",i);
  if(IS_ERR(threads[i])){unsigned j;long error=PTR_ERR(threads[i]);exiting=true;wake_up_all(&startq);for(j=0;j<i;++j)kthread_stop(threads[j]);return error;}
  kthread_bind(threads[i],i);wake_up_process(threads[i]);}
 for(m=0;m<2;++m){
  counter_operation=m?5:6;execute(8);begin=ktime_get_ns();step();elapsed=ktime_get_ns()-begin;count=execute(7);
  pr_info("PX3_COUNTER compiled=%u atomic=%u cpus=4 expected=200000 actual=%u ns=%llu\n",mode,m,count,elapsed);
  if(m&&count!=200000){exiting=true;wake_up_all(&startq);for(i=0;i<4;++i)kthread_stop(threads[i]);return -EINVAL;}
 }
 counter_operation=0;
 for(m=0;m<2;++m){
  ordered=m;zerozero=0;begin=ktime_get_ns();
  for(i=0;i<10000;++i){execute(0);step();if(!results[0]&&!results[1])++zerozero;}
  elapsed=ktime_get_ns()-begin;
  pr_info("PX3_STORE_BUFFER compiled=%u barrier=%u cpus=4 iterations=10000 zero_zero=%u ns=%llu\n",mode,m,zerozero,elapsed);
  if(m&&zerozero){exiting=true;wake_up_all(&startq);for(i=0;i<4;++i)kthread_stop(threads[i]);return -EINVAL;}
 }
 exiting=true;wake_up_all(&startq);for(i=0;i<4;++i)kthread_stop(threads[i]);return 0;
}
static long invoke(struct file *file,unsigned int cmd,unsigned long arg){
 if(cmd==_IO(0xf7,1)){
  if(component)return -EBUSY;
  component=bpf_prog_get_type(arg,BPF_PROG_TYPE_SOCKET_FILTER);
  if(IS_ERR(component)){long err=PTR_ERR(component);component=NULL;return err;}return 0;
 }
 if(cmd==_IO(0xf7,2)||cmd==_IO(0xf7,3)){
  if(!component||num_online_cpus()<4)return -EINVAL;
  return experiment(cmd==_IO(0xf7,3));
 }
 return -EINVAL;
}
static const struct file_operations operations={.owner=THIS_MODULE,.unlocked_ioctl=invoke};
static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="px3-ordering",.fops=&operations};
static int __init start(void){return misc_register(&device);}
static void __exit stop(void){misc_deregister(&device);if(component)bpf_prog_put(component);}
module_init(start);module_exit(stop);MODULE_LICENSE("GPL");MODULE_DESCRIPTION("Native and stock-JIT four-CPU ordering prototype");
