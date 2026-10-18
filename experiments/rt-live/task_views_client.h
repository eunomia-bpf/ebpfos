/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_TASK_VIEWS_CLIENT_H
#define RT_TASK_VIEWS_CLIENT_H
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include "task_views.h"
/* Cold transport. Serialize requests to one manager, or use one manager per
 * task. The kernel selects only the calling task; fork inherits its lease. */
/* A bootstrap helper may transfer these descriptors to a requester without
 * retaining its loader address space there. Requests still select the caller. */
static inline int rt_task_view_request_fds(int map, int program,
 struct rt_task_request *request)
{
 unsigned key=0;
 int rc;
 LIBBPF_OPTS(bpf_test_run_opts,options);
 if(map<0||program<0)return -ENOENT;
 if(bpf_map_update_elem(map,&key,request,BPF_ANY))return -errno;
 rc=bpf_prog_test_run_opts(program,&options);
 if(!rc&&bpf_map_lookup_elem(map,&key,request))return -errno;
 return rc?rc:request->result;
}
static inline int rt_task_view_request(struct bpf_object *manager,
 struct rt_task_request *request)
{
 struct bpf_program *program=bpf_object__find_program_by_name(manager,"task_control");
 return rt_task_view_request_fds(
  bpf_object__find_map_fd_by_name(manager,"task_requests"),
  program?bpf_program__fd(program):-1,request);
}
static inline int rt_task_view_select_fds(int map,int program,int descriptor)
{
 struct rt_task_request request={};
 request.operation=2;request.descriptor=descriptor;
 return rt_task_view_request_fds(map,program,&request);
}
static inline int rt_task_view_select(struct bpf_object *manager,int descriptor)
{
 struct rt_task_request request={};
 request.operation=2;request.descriptor=descriptor;
 return rt_task_view_request(manager,&request);
}
#endif
