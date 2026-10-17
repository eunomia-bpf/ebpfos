/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_FUNCTION_VIEW_EFFECT_H
#define RT_FUNCTION_VIEW_EFFECT_H
#include <stddef.h>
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
/* A caller-owned,serialized prefix of completed operation attempts. Initialize
 * before publishing an interruptible apply's inverse; keep entries and owner
 * alive until recovery no longer needs them. A failed operation is also a
 * completed attempt. Only entries below completed are authoritative. The
 * source interprets their effects;this helper neither retries nor aggregates.
 * The operation must not mutate ledger or its slots. Reset/reuse requires the
 * caller to finish every reader and recovery first. */
struct rt_function_view_effect_ledger {
 struct rt_function_view_effect_result *entries;
 size_t capacity,completed;
};
/* Capacity refusal invokes no operation and changes no receipt or prefix.
 * Operation/result/prefix publication shares one disabled-cancellation interval;
 * recording a result with effect_delivered and incrementing afterwards does
 * not provide this property. Same normal-return and lease contract as above. */
static inline long rt_function_view_effect_append(long (*operation)(void *),
 void *argument,struct rt_function_view_effect_ledger *ledger)
{
 int previous_cancel,error;
 if(!ledger||!ledger->entries||ledger->completed>ledger->capacity){errno=EINVAL;return -1;}
 if(ledger->completed==ledger->capacity){errno=ENOSPC;return -1;}
 error=pthread_setcancelstate(PTHREAD_CANCEL_DISABLE,&previous_cancel);
 if(error){errno=error;return -1;}
 long result=operation(argument);error=errno;
 struct rt_function_view_effect_result *entry=&ledger->entries[ledger->completed];
 entry->value=result;entry->error=result<0?error:0;
 ++ledger->completed;
 rt_function_view_restore_cancel(previous_cancel);
 errno=error;return result;
}
#endif
