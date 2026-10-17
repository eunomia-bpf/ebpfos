/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_FUNCTION_VIEW_CREATE_H
#define RT_FUNCTION_VIEW_CREATE_H
#include "function_view_update.h"
/* Construct and bind an object while the selected view is stable. Every
 * constructor and updater for this process uses the same owner. A constructor
 * therefore sees either the completed update or its restored old selection;
 * it cannot retain a view from an update which later refuses. Pending selector
 * recovery refuses with EOWNERDEAD before construct runs; the owner must first
 * complete rt_function_view_recover.
 *
 * construct returns its normal result and errno. It owns partial-construction
 * cleanup and publishes the object only when construction succeeds. It must
 * not throw or recursively acquire this owner, including through an update.
 * Cancellation is deferred through unlock, as for view updates. Existing
 * objects keep their own code leases; subsequent calls take no new lock.
 * This is a cooperating constructor API, not automatic syscall interception.
 */
/* A surviving owner may receive construction's result before cancellation is
 * enabled again. The sink and the created object's leases must outlive this
 * invocation/thread. A successful delivered object belongs to that owner even
 * if the constructing thread never observes the return. Negative results keep
 * their errno; successful results have error=0. No resource is automatically
 * closed or rolled back. The constructor still owns partial-failure cleanup.
 * This is cold result delivery, not ordinary-call dispatch. */
struct rt_function_view_result {int value,error;};
#define RT_FUNCTION_VIEW_RESULT_DELIVERY 1
static inline int rt_function_view_create_owned(struct rt_function_view_process *process,
 int (*construct)(void *),void *argument,struct rt_function_view_result *delivery)
{
 int previous_cancel,result;
 if(rt_function_view_lock_owner(process,&previous_cancel))return -1;
 if(process->recovery_fd>=0 || process->recover_effect){errno=EOWNERDEAD;result=-1;}
 else result=construct(argument);
 if(delivery){delivery->value=result;delivery->error=result<0?errno:0;}
 rt_function_view_unlock(process,previous_cancel);
 return result;
}
/* Return-only compatibility API. Its caller owns cancellation-safe resource
 * handoff after return; use delivered storage when that handoff must survive
 * the constructor thread's cancellation. */
static inline int rt_function_view_create(struct rt_function_view_process *process,
 int (*construct)(void *),void *argument)
{return rt_function_view_create_owned(process,construct,argument,0);}
/* Initialize a persistent sink before starting the constructor thread. A
 * lock-acquisition failure leaves it unchanged, having created no object.
 * Once the owner is acquired, both constructor and pending-recovery outcomes
 * are delivered under its lock. The caller serializes access to the sink. */
static inline int rt_function_view_create_delivered(struct rt_function_view_process *process,
 int (*construct)(void *),void *argument,struct rt_function_view_result *delivery)
{
 if(!delivery){errno=EINVAL;return -1;}
 return rt_function_view_create_owned(process,construct,argument,delivery);
}
#endif
