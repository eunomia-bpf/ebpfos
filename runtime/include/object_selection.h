/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_OBJECT_SELECTION_H
#define RT_OBJECT_SELECTION_H
#include <errno.h>
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include "object_views.h"
/* Cold selection from a process that already owns its object descriptors.
 * Opening the control program is deliberately outside ordinary file calls. */
static inline int rt_object_view_select(const char *manager,int descriptor)
{
 struct bpf_object *object=bpf_object__open_file(manager,NULL);
 long error=libbpf_get_error(object);
 if(error)return error;
 struct bpf_program *program=bpf_object__find_program_by_name(object,"manage_objects");
 if(!program){error=-ENOENT;goto out;}
 bpf_program__set_flags(program,BPF_F_SLEEPABLE);
 error=bpf_object__load(object);if(error)goto out;
 int map=bpf_object__find_map_fd_by_name(object,"object_requests");
 struct rt_object_request request={.operation=1,.descriptor=descriptor};
 unsigned key=0;
 if(map<0){error=-ENOENT;goto out;}
 if(bpf_map_update_elem(map,&key,&request,BPF_ANY)){error=-errno;goto out;}
 LIBBPF_OPTS(bpf_test_run_opts,run);
 if(bpf_prog_test_run_opts(bpf_program__fd(program),&run)){error=-errno;goto out;}
 if(run.retval){error=-EIO;goto out;}
 if(bpf_map_lookup_elem(map,&key,&request)){error=-errno;goto out;}
 error=request.result;
out:
 bpf_object__close(object);return error;
}
#endif
