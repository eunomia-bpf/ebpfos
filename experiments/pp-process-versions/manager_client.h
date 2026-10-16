/* SPDX-License-Identifier: GPL-2.0-only */
#pragma once
/* libbpf C API transports a cold request. Each request closes its manager
 * before returning, so only the published table can retain the policy graph.
 */
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <unistd.h>
#include <string>
#include "abi.h"
#include "view_manager.h"
static int pp_manager_publish(const pp_select *sources,unsigned count,
                             unsigned bytes=0,unsigned program_type=BPF_PROG_TYPE_RAW_TRACEPOINT)
{
 static unsigned sequence=0;static char log[1<<20];memset(log,0,sizeof(log));
 unsigned call=sequence++;
 LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2);
 auto *object=bpf_object__open_file("/view-manager.o",&options);int error=libbpf_get_error(object),descriptor=-1;
 pp_view_request request{};request.result=-1;
 if(!error){
  bpf_program *program=bpf_object__next_program(object,nullptr);bpf_program__set_flags(program,BPF_F_SLEEPABLE);
  error=bpf_object__load(object);
  if(!error){
   pp_view_request request_input{};request_input.source_bytes=bytes?bytes:count*sizeof(pp_view_source);request_input.program_type=program_type;
   request_input.generation=sources[0].version;
   for(unsigned i=0;i<count&&i<PP_VIEW_SOURCE_CAPACITY;i++)request_input.sources[i]={unsigned(sources[i].program),sources[i].native_function,sources[i].compiled_function};
   unsigned key=0;int map=bpf_object__find_map_fd_by_name(object,"requests");
   error=bpf_map_update_elem(map,&key,&request_input,BPF_ANY);
   LIBBPF_OPTS(bpf_test_run_opts,run);
   if(!error)error=bpf_prog_test_run_opts(bpf_program__fd(program),&run);
   if(!error&&run.retval)error=-EIO;
   if(!error)error=bpf_map_lookup_elem(map,&key,&request);
   bpf_prog_info info{};unsigned length=sizeof(info);
   if(!error)error=bpf_obj_get_info_by_fd(bpf_program__fd(program),&info,&length);
   if(!error){
    std::ofstream journal("/output/manager-"+std::to_string(getpid())+".csv",std::ios::app);
    journal<<call<<','<<info.id<<','<<info.verified_insns<<','<<count<<','<<request_input.source_bytes<<','<<request_input.generation<<','<<request.result<<'\n';
    descriptor=request.result;
   }
  }
 }
 std::ofstream("/output/manager-"+std::to_string(getpid())+"-"+std::to_string(call)+".verifier")<<log;
 if(!libbpf_get_error(object))bpf_object__close(object);
 if(error){fprintf(stderr,"verified view manager: %d\n",error);errno=error<0?-error:error;return -1;}
 if(descriptor<0){errno=-descriptor;return -1;}
 return descriptor;
}
