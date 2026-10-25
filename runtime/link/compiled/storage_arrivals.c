/* SPDX-License-Identifier: GPL-2.0-only */
#include "storage_arrivals.h"
#include "execution_writer.h"
#include "arrival_writer.h"
#ifdef EBPFOS_TEST_STORAGE_WRITER_HOLD
/* Diagnostic pause only; absent from ordinary compiled runtime objects. */
extern void ebpfos_test_storage_writer_hold(unsigned int operation);
#define storage_writer_hold(operation) ebpfos_test_storage_writer_hold(operation)
#else
#define storage_writer_hold(operation) ((void)0)
#endif
long long ebpfos_storage_arrival_accept(struct ebpfos_execution_inventory *inventory,const struct ebpfos_storage_reference *storage,
 struct ebpfos_arrival_record *record,ebpfos_u64 operation,const struct ebpfos_arrival_arguments *arguments)
{
 if(!inventory || !storage || !record || !operation || !arguments)return -EINVAL;
 ebpfos_u64 first=arguments->first,second=arguments->second,generation;
 int error=claim(inventory,&generation);if(error)return error;
 storage_writer_hold(1);
 long long result=storage->handle?accept_record(record,operation,first,second,generation):-ENODEV;
 release(inventory,generation);return result;
}
int ebpfos_storage_scan_begin(struct ebpfos_storage_scan *scan,ebpfos_u64 handle,
 ebpfos_u64 generation,ebpfos_u64 executions,ebpfos_u64 arrivals)
{
 if(!scan || !handle)return -EINVAL;
 scan->storage_handle=handle;scan->remaining=arrivals;scan->pending=0;scan->finished=0;scan->error=0;
 return ebpfos_drain_begin_absent(&scan->executions,executions,generation);
}
int ebpfos_storage_scan_execution(struct ebpfos_storage_scan *scan,const struct ebpfos_execution_record *record,ebpfos_u64 generation)
{
 if(!scan || !record)return -EINVAL;
 if(scan->error)return scan->error;
 if(scan->finished)return -EBUSY;
 int error=ebpfos_drain_consider(&scan->executions,record,generation);
 if(error)scan->error=error;
 return error;
}
int ebpfos_storage_scan_arrival(struct ebpfos_storage_scan *scan,const struct ebpfos_arrival_record *record,ebpfos_u64 generation)
{
 if(!scan || !record)return -EINVAL;
 if(scan->error)return scan->error;
 if(scan->finished || !scan->remaining)return -EBUSY;
 if(scan->executions.inventory_generation!=generation)return scan->error=-ESTALE;
 if(record->state==EBPFOS_ARRIVAL_WAITING || record->state==EBPFOS_ARRIVAL_CLAIMED)++scan->pending;
 else if(record->state!=EBPFOS_ARRIVAL_EMPTY && record->state!=EBPFOS_ARRIVAL_DONE)return scan->error=-EINVAL;
 --scan->remaining;return 0;
}
int ebpfos_storage_scan_finish(struct ebpfos_storage_scan *scan,ebpfos_u64 generation)
{
 if(!scan)return -EINVAL;
 if(scan->error)return scan->error;
 if(scan->remaining)return -EAGAIN;
 int error=ebpfos_drain_finish(&scan->executions,generation);
 if(error && error!=-EBUSY)return scan->error=error;
 scan->finished=1;
 return error?error:(scan->pending?-EBUSY:0);
}
int ebpfos_storage_remove(struct ebpfos_execution_inventory *inventory,struct ebpfos_entry_binding *binding,
 const struct ebpfos_storage_scan *scan,struct ebpfos_storage_reference *storage,ebpfos_u64 expected)
{
 if(!inventory || !binding || !scan || !storage)return -EINVAL;
 ebpfos_u64 generation;int error=claim(inventory,&generation);if(error)return error;
 storage_writer_hold(2);
 if(!expected || storage->handle!=expected || scan->storage_handle!=expected)error=-ESTALE;
 else if(binding->code_version)error=-EBUSY;
 else if(scan->error)error=scan->error;
 else if(!scan->finished || scan->remaining)error=-EAGAIN;
 else if(scan->pending)error=-EBUSY;
 else error=drained(binding,&scan->executions,generation);
 if(!error)error=ebpfos_storage_release(storage,expected);
 release(inventory,generation);return error;
}
int ebpfos_storage_rotate(struct ebpfos_execution_inventory *inventory,struct ebpfos_storage_owner *owner,
 struct ebpfos_storage_reference *storage,struct ebpfos_storage_reference *replacement,ebpfos_u64 expected)
{
 if(!inventory || !owner || !storage || !replacement || storage==replacement)return -EINVAL;
 ebpfos_u64 generation;int error=claim(inventory,&generation);if(error)return error;
 if(!expected || storage->handle!=expected)error=-ESTALE;
 else error=ebpfos_storage_acquire(owner,replacement,storage->map_id);
 if(!error)error=ebpfos_storage_release(storage,expected);
 if(!error){*storage=*replacement;replacement->handle=0;replacement->fd=0;replacement->map_id=0;}
 release(inventory,generation);return error;
}
