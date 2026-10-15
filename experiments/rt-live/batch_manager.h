/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_LIVE_BATCH_MANAGER_H
#define EBPFOS_LIVE_BATCH_MANAGER_H
#include "manager.h"
#ifndef EBPFOS_LIVE_MEMBER_CAPACITY
#define EBPFOS_LIVE_MEMBER_CAPACITY 1
#endif
enum { LIVE_GROUP_BIND=7,LIVE_GROUP_UPDATE,LIVE_GROUP_REMOVE,LIVE_GROUP_CLOSE,LIVE_GROUP_RECOVER };
enum { LIVE_GROUP_EMPTY,LIVE_GROUP_BOUND,LIVE_GROUP_RECOVERING };
struct live_batch_request { struct ebpfos_native_function_request call;unsigned member; };
struct live_batch_member {
 struct ebpfos_tracing_binding binding;
 struct live_code_owner code[2];
 unsigned previous_fd,changed;
 int result,rollback_result;
};
struct live_batch_plan { unsigned member,version; };
struct live_batch_group { ebpfos_u64 epoch;unsigned phase,published,changed;int failure,rollback_error; };
extern struct live_batch_member live_members[EBPFOS_LIVE_MEMBER_CAPACITY];
extern struct live_batch_plan live_plan[EBPFOS_LIVE_MEMBER_CAPACITY];
extern struct live_batch_group live_group;
extern struct live_prepared live_batch_prepared;
extern struct ebpfos_program_batch live_batch_programs;
int live_batch_manager(struct live_batch_request *);
#endif
