/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_FUNCTION_VIEWS_CLIENT_H
#define RT_FUNCTION_VIEWS_CLIENT_H
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include "function_views.h"
/* Call in the process that will own the returned descriptor. Descriptor and
 * graph ownership transfer to that process; closing the manager has no effect
 * on a successfully published view. Return transport status; request->result
 * holds the descriptor or service errno. The caller serializes this map.
 */
static inline int rt_function_view_publish(struct bpf_object *manager,
 struct rt_function_view_request *request)
{
 struct bpf_program *program=bpf_object__find_program_by_name(manager,"publish_view");
 unsigned key=0;int error,map=bpf_object__find_map_fd_by_name(manager,"view_requests");
 if(!program||map<0)return -ENOENT;
 error=bpf_map_update_elem(map,&key,request,BPF_ANY);if(error)return error;
 LIBBPF_OPTS(bpf_test_run_opts,run);
 error=bpf_prog_test_run_opts(bpf_program__fd(program),&run);if(error)return error;
 if(run.retval)return -EIO;
 error=bpf_map_lookup_elem(map,&key,request);
 return error;
}
#endif
