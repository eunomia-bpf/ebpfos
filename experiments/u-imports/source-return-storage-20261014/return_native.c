// SPDX-License-Identifier: GPL-2.0-only
// Independent C prefix through back from include/linux/sched.h; private data.
#include <stdint.h>
#include <string.h>
struct list_head {struct list_head *next,*prev;};
struct sched_rt_entity_prefix {
 struct list_head run_list;
 unsigned long timeout,watchdog_stamp;
 unsigned int time_slice;
 unsigned short on_rq,on_list;
 struct sched_rt_entity_prefix *back;
};
__attribute__((noinline))static struct sched_rt_entity_prefix *private_factory(struct sched_rt_entity_prefix *p,unsigned short a){return (a&1)?0:p;}
__attribute__((noinline))static struct sched_rt_entity_prefix *retain_pair(struct sched_rt_entity_prefix *storage,unsigned short a,unsigned short b){struct sched_rt_entity_prefix *p=private_factory(storage,a);if(p){p->on_rq=a;p->on_list=b;}return p;}
unsigned scalar_entry(unsigned long *input) {
 struct sched_rt_entity_prefix value;memset(&value,0xa5,sizeof(value));
 struct sched_rt_entity_prefix *returned=retain_pair(&value,input[0],input[1]);uint32_t pair;uint64_t guard;
 memcpy(&pair,&value.on_rq,sizeof(pair));memcpy(&guard,&value.back,sizeof(guard));
 input[22]=pair;input[23]=value.time_slice;input[24]=guard;input[25]=returned!=0;return pair;
}
