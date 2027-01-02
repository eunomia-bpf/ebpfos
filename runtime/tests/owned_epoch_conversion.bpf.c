// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "owned_epoch_types.h"
#define COUNT 256
#ifdef REVERSE
#define MEMBER v_epoch_reverse
#define CONVERT gm_migrate_reverse_generated
#define DIRECTION 1
#else
#define MEMBER v_epoch_forward
#define CONVERT gm_migrate_generated
#define DIRECTION 0
#endif
extern int CONVERT(const void *,unsigned long,void *,unsigned long);
extern int bpf_v_epoch_prepare(void *buffer,unsigned int buffer__sz) __ksym;
extern int bpf_v_epoch_commit(const void *buffer,unsigned int buffer__sz,unsigned int reverse) __ksym;
extern int bpf_v_epoch_restore(void) __ksym;
/* Temporary epoch storage only. Ordinary versions retain the native objects.
 * Each callback owns its workspace; the next APPLY overwrites its input.
 * Ordinary versions never access these copies or the JIT call counter. */
struct workspace {
 unsigned long long calls;
 unsigned char source[sizeof(struct v_epoch_old)*COUNT];
 unsigned char target[sizeof(struct v_epoch_new)*COUNT];
};
struct workspace workspace;
__attribute__((noinline)) int MEMBER(unsigned int action)
{
 int error;unsigned int i;
 ++workspace.calls;
 if(action==BPF_ENTRY_EPOCH_UNDO)return bpf_v_epoch_restore();
 if(action!=BPF_ENTRY_EPOCH_APPLY)return -22;
 error=bpf_v_epoch_prepare(workspace.source,sizeof(workspace.source));
 if(error)return error;
#pragma clang loop unroll(disable)
 for(i=0;i<COUNT;++i){
  error=CONVERT(workspace.source+i*sizeof(struct v_epoch_old),sizeof(struct v_epoch_old),
                workspace.target+i*sizeof(struct v_epoch_new),sizeof(struct v_epoch_new));
  if(error)return error;
 }
 return bpf_v_epoch_commit(workspace.target,sizeof(workspace.target),DIRECTION);
}
#ifdef REVERSE
SEC("component/v_epoch_reverse") int reverse(unsigned long *context)
{ return MEMBER(context[0]); }
#else
SEC("component/v_epoch_forward") int forward(unsigned long *context)
{ return MEMBER(context[0]); }
#endif
char LICENSE[] SEC("license")="GPL";
