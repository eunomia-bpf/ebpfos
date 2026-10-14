/* SPDX-License-Identifier: GPL-2.0-only */
#include "arrival_triplet.h"
#include "execution_writer.h"
#include "arrival_writer.h"
long long ebpfos_arrival_accept_triplet(struct ebpfos_execution_inventory *inventory,
 struct ebpfos_arrival_triplet_record *record,ebpfos_u64 operation,
 const struct ebpfos_arrival_triplet_arguments *arguments)
{
 if(!inventory || !record || !arguments || !operation)return -EINVAL;
 ebpfos_u64 first=arguments->base.first,second=arguments->base.second,third=arguments->third,generation;
 int error=claim(inventory,&generation);if(error)return error;
 long long result=accept_record(&record->base,operation,first,second,generation);
 if(result>0)record->third=third;
 release(inventory,generation);return result;
}
