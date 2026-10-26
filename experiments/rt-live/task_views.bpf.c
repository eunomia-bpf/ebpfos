// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "task_views.h"
#ifdef RT_MEASURE_TASK_SELECT
#include "../../runtime/link/include/task_select_timing.h"
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);
 __type(key,__u32);__type(value,struct rt_task_select_timing);} task_sel_times SEC(".maps");
#endif
extern int bpf_ebpfos_task_view_open(const struct rt_function_view_source *sources,
 __u32 sources__sz, __u64 generation) __ksym;
extern int bpf_ebpfos_task_view_select(int descriptor) __ksym;
extern int bpf_ebpfos_task_view_request(int pidfd,int expected,int next) __ksym;
extern int bpf_ebpfos_task_view_pending(int pidfd) __ksym;
extern int bpf_ebpfos_task_view_cancel(int pidfd) __ksym;
extern int bpf_ebpfos_task_view_import(__u32 descriptor,__u64 generation) __ksym;
extern int bpf_ebpfos_task_view_revoke(void) __ksym;
extern int bpf_ebpfos_function_view_open_native_btf(
 const struct rt_function_view_native_source *,__u32 sources__sz,__u64 generation,__u32 descriptor) __ksym;
extern int bpf_ebpfos_function_view_open_native(
 const struct rt_function_view_native_source *,__u32 sources__sz,__u64 generation) __ksym;
extern int bpf_ebpfos_task_view_open_revocable(const struct rt_function_view_source *sources,
 __u32 sources__sz, __u64 generation) __ksym;
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);
 __type(key,__u32);__type(value,struct rt_task_request);} task_requests SEC(".maps");
/* Per-manager scratch for cold derivation only. Requests to one manager are
 * serialized by the transport. Retain every inserted key before the helper
 * call, so a refusal/partial request can be cleared on the next derivation.
 * Ordinary selected syscalls never consult these maps. */
struct merge_key { __u32 domain,function; };
struct merge_history { struct merge_key keys[2*RT_TASK_EXPORTS]; };
struct {__uint(type,BPF_MAP_TYPE_HASH);__uint(max_entries,2*RT_TASK_EXPORTS);
 __type(key,struct merge_key);__type(value,__u32);} merge_seen SEC(".maps");
struct {__uint(type,BPF_MAP_TYPE_ARRAY);__uint(max_entries,1);
 __type(key,__u32);__type(value,struct merge_history);} merge_keys SEC(".maps");
struct merge_context { struct rt_task_request *request; __u32 count; int result; };
/* Use the stock bounded callback helper for source compaction. It executes
 * every supplied update (at most the declared transport capacity), preserving
 * the completed output count and reporting any refusal before publication. */
static long merge_update(__u32 i,void *opaque)
{
 struct merge_context *c=opaque;struct rt_task_request *r=c->request;
 if(i>=RT_TASK_EXPORTS){c->result=-7;return 1;}
 struct merge_key k={0,r->updates[i].native_function};
 __u32 *position=bpf_map_lookup_elem(&merge_seen,&k),destination=c->count;
 if(position){destination=*position;if(destination>=r->count){c->result=-22;return 1;}}
 if(destination>=RT_TASK_EXPORTS){c->result=-7;return 1;}
 r->sources[destination]=r->updates[i];
 if(destination==c->count)++c->count;
 return 0;
}
SEC("syscall") int task_control(void *context)
{
 __u32 key=0;struct rt_task_request *r=bpf_map_lookup_elem(&task_requests,&key);
 if(!r)return 0;
 if(r->operation==1 || r->operation==4){
  __u32 bytes=r->count*sizeof(r->sources[0]);
  if(r->count>RT_TASK_EXPORTS){r->result=-22;return 0;}
  r->result=r->operation==4?bpf_ebpfos_task_view_open_revocable(r->sources,bytes,r->generation):bpf_ebpfos_task_view_open(r->sources,bytes,r->generation);
 }else if(r->operation==2){
#ifdef RT_MEASURE_TASK_SELECT
  __u64 clock_begin=bpf_ktime_get_ns(),clock_end=bpf_ktime_get_ns();
  __u64 begin=bpf_ktime_get_ns();
#endif
  r->result=bpf_ebpfos_task_view_select(r->descriptor);
#ifdef RT_MEASURE_TASK_SELECT
  __u64 end=bpf_ktime_get_ns();
  struct rt_task_select_timing *t=bpf_map_lookup_elem(&task_sel_times,&key);
  if(t){t->sequence++;t->begin_ns=begin;t->end_ns=end;
   t->clock_begin_ns=clock_begin;t->clock_end_ns=clock_end;
   t->descriptor=r->descriptor;t->result=r->result;}
#endif
 }
 else if(r->operation==3){
  /* Derive one flat immutable component in verified cold runtime code.
   * Keep updates separate so compaction cannot erase a duplicate witness. */
  __u32 count=r->count,updates=r->update_count;
  if(count>RT_TASK_EXPORTS||updates>RT_TASK_EXPORTS){r->result=-7;return 0;}
  struct merge_history *history=bpf_map_lookup_elem(&merge_keys,&key);
  if(!history){r->result=-2;return 0;}
  #pragma clang loop unroll(disable)
  for(__u32 i=0;i<2*RT_TASK_EXPORTS;++i)
   bpf_map_delete_elem(&merge_seen,&history->keys[i]);
  /* Check both complete input sets before compaction can erase duplicates. */
  #pragma clang loop unroll(disable)
  for(__u32 i=0;i<RT_TASK_EXPORTS;++i){
   if(i>=count)break;
   struct merge_key k={0,r->sources[i].native_function};history->keys[i]=k;
   int rc=bpf_map_update_elem(&merge_seen,&k,&i,BPF_NOEXIST);
   if(rc){r->result=rc==-17?-76:rc;return 0;}
  }
  #pragma clang loop unroll(disable)
  for(__u32 i=0;i<RT_TASK_EXPORTS;++i){
   if(i>=updates)break;
   struct merge_key k={1,r->updates[i].native_function};history->keys[RT_TASK_EXPORTS+i]=k;
   int rc=bpf_map_update_elem(&merge_seen,&k,&i,BPF_NOEXIST);
   if(rc){r->result=rc==-17?-76:rc;return 0;}
  }
  struct merge_context c={r,count,0};
  long completed=bpf_loop(updates,merge_update,&c,0);
  if(completed<0){r->result=completed;return 0;}
  if(c.result){r->result=c.result;return 0;}
  if(!c.count||c.count>RT_TASK_EXPORTS){r->result=-22;return 0;}
  r->count=c.count;
  r->result=bpf_ebpfos_task_view_open(r->sources,c.count*sizeof(r->sources[0]),r->generation);
 }
 else if(r->operation==5)r->result=bpf_ebpfos_task_view_request(r->pidfd,r->expected_descriptor,r->descriptor);
 else if(r->operation==6)r->result=bpf_ebpfos_task_view_pending(r->pidfd);
 else if(r->operation==7)r->result=bpf_ebpfos_task_view_cancel(r->pidfd);
 else if(r->operation==8)r->result=bpf_ebpfos_task_view_import(r->descriptor,r->generation);
 else if(r->operation==9 && r->count && r->count<=RT_TASK_EXPORTS)
  r->result=bpf_ebpfos_function_view_open_native_btf(r->native_sources,r->count*sizeof(r->native_sources[0]),r->generation,r->descriptor);
 else if(r->operation==10)r->result=bpf_ebpfos_task_view_revoke();
 else if(r->operation==11 && r->count && r->count<=RT_TASK_EXPORTS)
  r->result=bpf_ebpfos_function_view_open_native(r->native_sources,r->count*sizeof(r->native_sources[0]),r->generation);
 else r->result=-22;
 return 0;
}
char LICENSE[] SEC("license")="GPL";
