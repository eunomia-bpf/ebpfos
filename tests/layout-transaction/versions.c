// SPDX-License-Identifier: GPL-2.0-only
/* Identical algorithms compiled against the two fixture declarations. */
#include <linux/compiler.h>
#include <linux/mutex.h>
#include <linux/types.h>
#ifdef EPOCH_NEW
struct epoch_record { u64 right, left; };
#else
struct epoch_record { u64 left, right; };
#endif
extern struct epoch_record epoch_records[8];
extern struct mutex epoch_mutex;
static struct epoch_record *const epoch_schema __used;
#define EPOCH_ENTRY notrace noinline __attribute__((patchable_function_entry(5,0)))
EPOCH_ENTRY u64 EPOCH_READ(unsigned int index);
EPOCH_ENTRY void EPOCH_WRITE(unsigned int index, u64 delta);
EPOCH_ENTRY u64 EPOCH_READ(unsigned int index)
{
 u64 result;
 mutex_lock(&epoch_mutex);
 result = epoch_records[index].left * 3 + epoch_records[index].right;
 mutex_unlock(&epoch_mutex);
 return result;
}
EPOCH_ENTRY void EPOCH_WRITE(unsigned int index, u64 delta)
{
 mutex_lock(&epoch_mutex);
 epoch_records[index].left += delta;
 mutex_unlock(&epoch_mutex);
}
