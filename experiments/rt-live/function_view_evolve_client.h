/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_FUNCTION_VIEW_EVOLVE_CLIENT_H
#define RT_FUNCTION_VIEW_EVOLVE_CLIENT_H
#include "function_view_update.h"
#include "function_view_compose_client.h"
struct rt_function_view_evolution {
 struct bpf_object *manager;
 struct rt_function_view_composition request;
};
static inline int rt_function_view_prepare_evolution(int selected,void *argument)
{
 struct rt_function_view_evolution *evolution=(struct rt_function_view_evolution *)argument;
 int error;
 evolution->request.base=selected;
 error=rt_function_view_compose(evolution->manager,&evolution->request);
 if(error){if(error!=-1)errno=-error;return -1;}
 if(evolution->request.result<0){errno=-evolution->request.result;return -1;}
 return evolution->request.result;
}
/* Derive from the current selection, import the specified checked exports,
 * select the result and apply the object's update under one process writer
 * lock. Unchanged exports retain their original graph references. Failed
 * preparation leaves the selector untouched; failed apply restores it and
 * its descriptor flags. The apply contract is function_view_update.h's.
 *
 * This owner also serializes the manager's request map: dedicate the manager
 * to this owner, or serialize its other users externally. Import descriptors
 * must remain stable for the operation. A selected-slot import intentionally
 * refers to the selection when the writer lock is acquired. The existing
 * publication service's privilege requirements still apply. No hot call uses
 * this API, its descriptor operations or its lock. */
static inline int rt_function_view_evolve(struct rt_function_view_process *process,
 struct bpf_object *manager,const struct rt_function_view_import *imports,
 unsigned count,__u64 generation,int (*apply)(void *),void *argument)
{
 struct rt_function_view_evolution evolution={0};
 unsigned i;
 if(!count||count>sizeof(evolution.request.imports)/sizeof(evolution.request.imports[0])){
  errno=EINVAL;return -1;
 }
 evolution.manager=manager;evolution.request.generation=generation;
 evolution.request.import_bytes=count*sizeof(*imports);
 for(i=0;i<count;i++)evolution.request.imports[i]=imports[i];
 return rt_function_view_update_prepared(process,rt_function_view_prepare_evolution,
  &evolution,apply,argument);
}
#endif
