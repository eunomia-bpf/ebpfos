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
static inline int rt_function_view_create(struct rt_function_view_process *process,
 int (*construct)(void *),void *argument)
{
 int previous_cancel,result;
 if(rt_function_view_lock(process,&previous_cancel))return -1;
 result=construct(argument);
 rt_function_view_unlock(process,previous_cancel);
 return result;
}
#endif
