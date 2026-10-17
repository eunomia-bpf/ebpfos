/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_TASK_VIEW_DERIVE_H
#define RT_TASK_VIEW_DERIVE_H
#include "task_views_client.h"
#include <vector>
#include <unistd.h>
/* Cold bootstrap references, not callback addresses or a code cache. Reopen
 * ordinary verified-program descriptors only for the publication transaction.
 * A task or an existing view must still own every source graph. The kernel
 * rechecks the complete callable/context contract before publishing the table.
 * Selection is separate, so any acquisition/publication failure leaves the
 * calling task and all existing views unchanged. */
struct rt_task_graph_export {
 unsigned program_id,native_function,compiled_function;
};
static inline int rt_task_view_derive(bpf_object *manager,
 const std::vector<rt_task_graph_export> &base,
 const std::vector<rt_task_graph_export> &updates,unsigned long long generation)
{
 if(base.size()>RT_TASK_EXPORTS||updates.size()>RT_TASK_EXPORTS)return -E2BIG;
 rt_task_request request{};request.operation=3;request.count=base.size();request.update_count=updates.size();request.generation=generation;
 std::vector<int> descriptors;int result=0;
 for(unsigned side=0;side<2&&!result;++side){
  const auto &input=side?updates:base;
  for(unsigned i=0;i<input.size();++i){
   int fd=bpf_prog_get_fd_by_id(input[i].program_id);
   if(fd<0){result=-errno;break;}
   descriptors.push_back(fd);
   auto &destination=side?request.updates[i]:request.sources[i];
   destination={(unsigned)fd,input[i].native_function,input[i].compiled_function};
  }
 }
 if(!result)result=rt_task_view_request(manager,&request);
 for(int fd:descriptors)::close(fd);
 return result;
}
#endif
