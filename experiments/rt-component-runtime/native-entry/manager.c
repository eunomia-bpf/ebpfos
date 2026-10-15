/* SPDX-License-Identifier: GPL-2.0-only */
#include "manager.h"
struct rt_native_state rt_native_state;
struct ebpfos_tracing_set rt_native_set=EBPFOS_TRACING_SET_INITIALIZER(RT_ENTRY_COUNT);
#ifdef RT_MULTIPLE_COMPONENTS
struct ebpfos_tracing_set rt_secondary_set=EBPFOS_TRACING_SET_INITIALIZER(RT_SECONDARY_COUNT);
#endif
#ifdef RT_BUSYBOX_ALLOCATOR
struct ebpfos_tracing_set rt_allocator_set=EBPFOS_TRACING_SET_INITIALIZER(1);
#endif
#ifdef RT_BUSYBOX_WAIT
struct ebpfos_tracing_set rt_wait_set=EBPFOS_TRACING_SET_INITIALIZER(1);
#endif
#ifdef RT_BUSYBOX_FAULT
struct ebpfos_tracing_set rt_fault_set=EBPFOS_TRACING_SET_INITIALIZER(1);
#endif
#ifdef RT_BUSYBOX_SIGABI
struct ebpfos_tracing_set rt_sigabi_set=EBPFOS_TRACING_SET_INITIALIZER(1);
#endif
#ifdef RT_BUSYBOX_TRACEFS
struct ebpfos_tracing_set rt_tracefs_set=EBPFOS_TRACING_SET_INITIALIZER(1);
#endif
#ifdef RT_BUSYBOX_TIMESTAMP
struct ebpfos_tracing_set rt_timestamp_set=EBPFOS_TRACING_SET_INITIALIZER(1);
#endif
#ifdef RT_PENDING_LINK
struct ebpfos_tracing_set rt_pending_set=EBPFOS_TRACING_SET_INITIALIZER(1);
#endif
#ifdef RT_RANDOM_LINK
struct ebpfos_tracing_set rt_random_link_set=EBPFOS_TRACING_SET_INITIALIZER(1);
#endif
#ifdef RT_BUSYBOX_PENDING
struct ebpfos_program_batch rt_pending_candidates;
#endif
#ifdef RT_BUSYBOX_OWNER
struct ebpfos_program_batch rt_owner_candidates;
#endif
#ifdef RT_BUSYBOX_RANDOM
struct ebpfos_program_batch rt_boundary_candidates;
#endif
#ifdef RT_PREPARE_TEST
struct ebpfos_program_batch rt_candidates;
#endif
__attribute__((section("syscall"),used)) int rt_native_manager(struct rt_native_request *r)
{
 struct ebpfos_tracing_set *set=&rt_native_set;
#ifdef RT_MULTIPLE_COMPONENTS
#ifdef RT_BUSYBOX_ALLOCATOR
#ifdef RT_BUSYBOX_WAIT
 #ifdef RT_BUSYBOX_FAULT
 #ifdef RT_BUSYBOX_SIGABI
 #ifdef RT_BUSYBOX_TRACEFS
 #ifdef RT_BUSYBOX_TIMESTAMP
#ifdef RT_PENDING_LINK
#ifdef RT_RANDOM_LINK
 if(r->group>9)return -22;
 if(r->group==9)set=&rt_random_link_set;else
#else
 if(r->group>8)return -22;
#endif
 if(r->group==8)set=&rt_pending_set;else
#else
 if(r->group>7)return -22;
#endif
 if(r->group==7)set=&rt_timestamp_set;else
 #else
 if(r->group>6)return -22;
 #endif
 if(r->group==6)set=&rt_tracefs_set;else
 #else
 if(r->group>5)return -22;
 #endif
 if(r->group==5)set=&rt_sigabi_set;else
 #else
 if(r->group>4)return -22;
 #endif
 if(r->group==4)set=&rt_fault_set;else
 #else
 if(r->group>3)return -22;
 #endif
 if(r->group==3)set=&rt_wait_set;else
#else
 if(r->group>2)return -22;
#endif
 if(r->group==2)set=&rt_allocator_set;else
#else
 if(r->group>1)return -22;
#endif
 if(r->group==1)set=&rt_secondary_set;
#endif
 if(r->index>=set->count || r->index>=EBPFOS_TRACING_SET_CAPACITY)return -22;
 struct rt_native_state *s=&rt_native_state;
 if(s->description.instructions>2048 || s->description.functions>64 || s->count>128)return -22;
 struct ebpfos_tracing_binding *b=&set->bindings[r->index];
 switch(r->operation){
#ifdef RT_BUSYBOX_PENDING
 case 20:r->result=ebpfos_program_batch_load(&rt_pending_candidates,r->epoch,&s->description,s->instructions,s->functions,&s->attachment,s->count?s->fields:0,s->count);break;
 case 21:r->result=ebpfos_program_batch_release(&rt_pending_candidates,r->epoch);break;
#endif
#ifdef RT_BUSYBOX_RANDOM
 case 20:r->result=ebpfos_program_batch_load(&rt_boundary_candidates,r->epoch,&s->description,s->instructions,s->functions,&s->attachment,s->count?s->fields:0,s->count);break;
 case 21:r->result=ebpfos_program_batch_release(&rt_boundary_candidates,r->epoch);break;
#endif
#ifdef RT_BUSYBOX_OWNER
 case 20:r->result=ebpfos_program_batch_load(&rt_owner_candidates,r->epoch,&s->description,s->instructions,s->functions,&s->attachment,s->count?s->fields:0,s->count);break;
 case 21:r->result=ebpfos_program_batch_release(&rt_owner_candidates,r->epoch);break;
#endif
#ifdef RT_STEPPED_UPDATE
 case 15:r->result=ebpfos_tracing_set_update_begin(set,s->next,r->epoch);r->token=set->update_token;break;
 case 16:r->result=ebpfos_tracing_set_update_step(set,r->token);break;
 case 17:r->result=ebpfos_tracing_set_update_recover(set,r->token);break;
#ifdef RT_RECOVERY_STEPS
 case 18:r->result=ebpfos_tracing_set_update_cancel(set,r->token);break;
 case 19:r->result=ebpfos_tracing_set_update_recover_step(set,r->token);break;
#endif
#endif
#ifdef RT_PREPARE_TEST
 case 13:r->result=ebpfos_program_batch_load(&rt_candidates,r->epoch,&s->description,s->instructions,s->functions,&s->attachment,s->count?s->fields:0,s->count);break;
 case 14:r->result=ebpfos_program_batch_release(&rt_candidates,r->epoch);break;
#endif
 case 1:r->result=ebpfos_program_load_fields(&s->description,s->instructions,s->functions,&s->attachment,s->count?s->fields:0,s->count);break;
 case 3:r->result=ebpfos_tracing_update(b,r->fd,r->epoch);break;
 case 4:r->result=ebpfos_tracing_remove(b,r->epoch);break;
 case 6:r->result=ebpfos_tracing_set_update(set,s->next,r->epoch);break;
 case 10:r->result=ebpfos_tracing_set_remove_begin(set,r->epoch);break;
 case 11:r->result=ebpfos_tracing_set_remove_step(set,r->epoch);break;
 case 12:r->result=ebpfos_tracing_set_bind(set,s->next,BPF_TRACE_REPLACE,r->epoch);break;
 case 9:r->result=ebpfos_program_detach_tracing(r->fd);break;
 case 8:r->result=ebpfos_program_attach_tracing(r->fd,BPF_TRACE_REPLACE,0);break;
 case 7:r->result=ebpfos_tracing_set_recover(set);break;
 case 5:r->result=ebpfos_program_close(r->fd);break;
 default:return -22;
 }
 return 0;
}
char rt_native_license[] __attribute__((section("license"),used))="GPL";
