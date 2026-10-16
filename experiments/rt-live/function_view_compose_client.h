/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_FUNCTION_VIEW_COMPOSE_CLIENT_H
#define RT_FUNCTION_VIEW_COMPOSE_CLIENT_H
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include "function_view_compose.h"
/* The caller serializes this manager's request map. Imports replace existing
 * exports by native identity. Other bindings retain the same verified graphs.
 * Return transport status; result is a new descriptor or a service errno.
 * The new view does not retain its parent files or overridden code graphs.
 */
static inline int rt_function_view_compose(struct bpf_object *manager,
 struct rt_function_view_composition *request)
{
 struct bpf_program *program=bpf_object__find_program_by_name(manager,"compose_view");
 unsigned key=0;int error,map=bpf_object__find_map_fd_by_name(manager,"view_compositions");
 if(!program||map<0)return -ENOENT;
 error=bpf_map_update_elem(map,&key,request,BPF_ANY);if(error)return error;
 LIBBPF_OPTS(bpf_test_run_opts,run);
 error=bpf_prog_test_run_opts(bpf_program__fd(program),&run);if(error)return error;
 if(run.retval)return -EIO;
 return bpf_map_lookup_elem(map,&key,request);
}
#endif
