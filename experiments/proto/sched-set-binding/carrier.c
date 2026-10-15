// SPDX-License-Identifier: GPL-2.0-only
// Native test machinery. The quiescent boundary is outside the source calls.
#include <linux/module.h>
#include <linux/bpf.h>
#include <linux/btf.h>
#include <linux/static_call.h>
#include <linux/rcupdate.h>
#include <linux/kthread.h>
#include <linux/completion.h>
#include <linux/miscdevice.h>
#include <linux/uaccess.h>
#include <linux/delay.h>
#include <asm/msr.h>
#include "abi.h"
#include "layout.h"
#define AUX(p,name,type) (*(type *)((char *)(p)->aux+AUX_##name))
#define MEMBER(index,id,name) extern U64 native_##id(U64,U64,U64,U64); DEFINE_STATIC_CALL(set_##id,native_##id);
#include "members.h"
#undef MEMBER
static noinline U64 native_generation(U64 a,U64 b,U64 c,U64 d){return 0;}
DEFINE_STATIC_CALL(set_generation,native_generation);
struct slot {void (*update)(void *);void *native;struct static_call_key *key;};
#define MEMBER(index,id,name) static void update_##id(void *p){static_call_update(set_##id,p);}
#include "members.h"
#undef MEMBER
static void update_generation(void *p){static_call_update(set_generation,p);}
static struct slot slots[]={
#define MEMBER(index,id,name) {update_##id,native_##id,&STATIC_CALL_KEY(set_##id)},
#include "members.h"
#undef MEMBER
 {update_generation,native_generation,&STATIC_CALL_KEY(set_generation)}};
static struct bpf_prog *parent;
static DEFINE_MUTEX(publisher);
static bool park_request,hold_request,release_hold;
static U64 epoch,held,late; /* late counts cold patch-target mismatches. */
struct worker {struct task_struct *task;struct completion parked,resume;U64 calls,bad,mixed,expected;};
static struct worker workers[4];
static U64 batch(void){U64 sum=0;
#define MEMBER(index,id,name) sum+=static_call(set_##id)(1,256,512,1);
#include "members.h"
#undef MEMBER
 return sum;}
static int work(void *data){struct worker *w=data;while(!kthread_should_stop()){
 U64 first=static_call(set_generation)(0,0,0,0),sum=batch(),last;
 if(w==workers&&READ_ONCE(hold_request)){WRITE_ONCE(held,1);while(!READ_ONCE(release_hold)&&!kthread_should_stop())cond_resched();WRITE_ONCE(held,0);}
 last=static_call(set_generation)(0,0,0,0);w->calls+=63;w->bad+=sum!=w->expected;w->mixed+=first!=last;
 if(READ_ONCE(park_request)){complete(&w->parked);wait_for_completion(&w->resume);}
 cond_resched_tasks_rcu_qs();
 }return 0;}
static unsigned park_all(void){unsigned i,n=0;WRITE_ONCE(park_request,true);for(i=0;i<4;i++)if(workers[i].task){wait_for_completion(&workers[i].parked);n++;}return n;}
static void resume_all(void){unsigned i;WRITE_ONCE(park_request,false);for(i=0;i<4;i++)if(workers[i].task){reinit_completion(&workers[i].parked);complete(&workers[i].resume);}}
static void stop_all(void){unsigned i;WRITE_ONCE(release_hold,true);WRITE_ONCE(hold_request,false);for(i=0;i<4;i++)if(workers[i].task){complete(&workers[i].resume);kthread_stop(workers[i].task);workers[i].task=NULL;}}
static const struct btf_type *base_type(const struct btf *b,u32 id){unsigned n;for(n=0;n<32;n++){const struct btf_type *t=btf_type_by_id(b,id);u32 k;if(!t)return NULL;k=BTF_INFO_KIND(t->info);if(k!=BTF_KIND_TYPEDEF&&k!=BTF_KIND_CONST&&k!=BTF_KIND_VOLATILE&&k!=BTF_KIND_RESTRICT&&k!=BTF_KIND_TYPE_TAG)return t;id=t->type;}return NULL;}
static bool scalar64(const struct btf *b,u32 id){const struct btf_type *t=base_type(b,id);const u32 *p;if(!t||BTF_INFO_KIND(t->info)!=BTF_KIND_INT||t->size!=8)return false;p=(const u32 *)(t+1);return !(BTF_INT_ENCODING(*p)&BTF_INT_SIGNED)&&BTF_INT_BITS(*p)==64;}
static bool contract(struct bpf_prog *p,unsigned index){const struct btf *b=AUX(p,btf,struct btf *);struct bpf_func_info *info=AUX(p,func_info,struct bpf_func_info *);struct bpf_prog **functions=AUX(p,func,struct bpf_prog **);const struct btf_type *f,*proto;const struct btf_param *args;unsigned i;if(!b||!info||!functions||!index||index>=AUX(p,func_cnt,u32)||index>=AUX(p,func_info_cnt,u32))return false;f=btf_type_by_id(b,info[index].type_id);if(!f||BTF_INFO_KIND(f->info)!=BTF_KIND_FUNC||BTF_INFO_VLEN(f->info)!=BTF_FUNC_GLOBAL)return false;proto=btf_type_by_id(b,f->type);if(!proto||BTF_INFO_KIND(proto->info)!=BTF_KIND_FUNC_PROTO||BTF_INFO_VLEN(proto->info)!=4||!scalar64(b,proto->type))return false;args=(const struct btf_param *)(proto+1);for(i=0;i<4;i++)if(!scalar64(b,args[i].type))return false;return functions[index]->jited;}
static long command(struct file *unused,unsigned cmd,unsigned long arg){
 unsigned i;
 if(cmd==SET_RELEASE){WRITE_ONCE(release_hold,true);WRITE_ONCE(hold_request,false);return 0;}
 if(cmd==SET_HOLD){WRITE_ONCE(release_hold,false);WRITE_ONCE(hold_request,true);return 0;}
 if(cmd==SET_STATUS){struct status s={.epoch=READ_ONCE(epoch),.ready=READ_ONCE(park_request),.held=READ_ONCE(held),.late=READ_ONCE(late),.tsc_khz=tsc_khz};for(i=0;i<4;i++){s.calls+=READ_ONCE(workers[i].calls);s.bad+=READ_ONCE(workers[i].bad);s.mixed+=READ_ONCE(workers[i].mixed);s.parked+=completion_done(&workers[i].parked);}return copy_to_user((void __user*)arg,&s,sizeof(s))?-EFAULT:0;}
 if(cmd==SET_START){U64 expected=0;mutex_lock(&publisher);
#define MEMBER(index,id,name) expected+=native_##id(1,256,512,1);
#include "members.h"
#undef MEMBER
 for(i=0;i<4;i++){if(workers[i].task){mutex_unlock(&publisher);return -EBUSY;}init_completion(&workers[i].parked);init_completion(&workers[i].resume);workers[i].expected=expected;workers[i].task=kthread_create(work,&workers[i],"px2-set/%u",i);if(IS_ERR(workers[i].task)){workers[i].task=NULL;stop_all();mutex_unlock(&publisher);return -ENOMEM;}kthread_bind(workers[i].task,i);wake_up_process(workers[i].task);}mutex_unlock(&publisher);return 0;}
 if(cmd==SET_STOP){mutex_lock(&publisher);stop_all();mutex_unlock(&publisher);return 0;}
 if(cmd==SET_BIND){struct publication r;struct bpf_prog *next=NULL,*old;void *targets[64];U64 begin,parked,patched;unsigned n;if(copy_from_user(&r,(void __user*)arg,sizeof(r)))return -EFAULT;
 if(r.fd>=0){next=bpf_prog_get_type_dev(r.fd,BPF_PROG_TYPE_RAW_TRACEPOINT,false);if(IS_ERR(next))return PTR_ERR(next);if(next->sleepable){bpf_prog_put(next);return -EINVAL;}for(i=0;i<64;i++)if(!contract(next,r.indexes[i])){bpf_prog_put(next);return -EINVAL;}}
 for(i=0;i<64;i++)targets[i]=next?(void *)AUX(next,func,struct bpf_prog **)[r.indexes[i]]->bpf_func:slots[i].native;
 mutex_lock(&publisher);begin=rdtsc_ordered();n=park_all();parked=rdtsc_ordered();old=parent;
 // All fixture callers are parked after their entire call batches. This is
 // one common quiescent boundary, not one grace period per function.
 for(i=0;i<64;i++)slots[i].update(targets[i]);
 patched=rdtsc_ordered();for(i=0;i<64;i++)if(READ_ONCE(slots[i].key->func)!=targets[i])late++;
 parent=next;epoch++;r.epoch=epoch;r.parked=n;r.boundary_ticks=parked-begin;r.patch_ticks=patched-parked;
 if(old){bpf_prog_put(old);}resume_all();mutex_unlock(&publisher);return copy_to_user((void __user*)arg,&r,sizeof(r))?-EFAULT:0;}
 if(cmd==SET_RUN){struct sample r;U64 begin=0,sum=0;unsigned long flags;unsigned j;if(copy_from_user(&r,(void __user*)arg,sizeof(r)))return -EFAULT;if(r.slot>=63||!r.repetitions||r.repetitions>4096||r.direct_native>1)return -EINVAL;mutex_lock(&publisher);preempt_disable();local_irq_save(flags);
 switch(r.slot){
#define MEMBER(index,id,name) case index: begin=rdtsc_ordered();if(r.direct_native)for(j=0;j<r.repetitions;j++)sum+=native_##id(r.args[0],r.args[1],r.args[2],r.args[3]);else for(j=0;j<r.repetitions;j++)sum+=static_call(set_##id)(r.args[0],r.args[1],r.args[2],r.args[3]);r.ticks=rdtsc_ordered()-begin;break;
#include "members.h"
#undef MEMBER
 }local_irq_restore(flags);preempt_enable();r.result=sum;mutex_unlock(&publisher);return copy_to_user((void __user*)arg,&r,sizeof(r))?-EFAULT:0;}
 return -ENOTTY;}
static const struct file_operations ops={.owner=THIS_MODULE,.unlocked_ioctl=command};static struct miscdevice device={.minor=MISC_DYNAMIC_MINOR,.name="px2-sched-set",.fops=&ops};
static int __init start(void){unsigned i;for(i=0;i<4;i++){init_completion(&workers[i].parked);init_completion(&workers[i].resume);}return misc_register(&device);}
static void __exit finish(void){unsigned i;misc_deregister(&device);stop_all();for(i=0;i<64;i++)slots[i].update(slots[i].native);if(parent)bpf_prog_put(parent);}
module_init(start);module_exit(finish);MODULE_LICENSE("GPL");
