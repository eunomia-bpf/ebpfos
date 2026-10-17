/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_FUNCTION_VIEW_EFFECT_H
#define RT_FUNCTION_VIEW_EFFECT_H
#include "function_view_update.h"
/* A native signed-word result preserves syscall-sized returns. Storage and
 * interpretation belong to a surviving caller, including any inverse/migration.
 * This records one operation; it infers no effects from its return value. */
struct rt_function_view_effect_result {long value;int error;};
/* A cold effect and recording its result form one non-interruptible interval.
 * The operation must return normally without changing cancellation mode,throwing
 * or longjmp. It owns partial-failure cleanup; it may block, in which case queued
 * cancellation waits for its return. The caller supplies serialization and keeps
 * the sink/arguments/object/code leases alive. A successful result has error0;
 * negative values retain errno. Acquisition failure leaves the sink unchanged.
 * No owner mutex is acquired here: this can run inside an interruptible apply.
 * Ordinary component methods and their call paths do not use this helper. */
static inline long rt_function_view_effect_delivered(long (*operation)(void *),
 void *argument,struct rt_function_view_effect_result *delivery)
{
 int previous_cancel,error;
 if(!delivery){errno=EINVAL;return -1;}
 error=pthread_setcancelstate(PTHREAD_CANCEL_DISABLE,&previous_cancel);
 if(error){errno=error;return -1;}
 long result=operation(argument);error=errno;
 delivery->value=result;delivery->error=result<0?error:0;
 rt_function_view_restore_cancel(previous_cancel);
 errno=error;return result;
}
#endif
