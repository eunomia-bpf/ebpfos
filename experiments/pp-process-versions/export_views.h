/* SPDX-License-Identifier: GPL-2.0-only */
#pragma once
/* Two exports, deliberately varying their order. The unchanged scheduler
 * arithmetic graph is shared by all three process-policy views. */
static bpf_object *pp_export_graph;
static pp_select pp_export_source;
static unsigned pp_export_id;
static int pp_export_initialize(btf *native)
{
 static char log[1<<20];
 LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2);
 pp_export_graph=bpf_object__open_file("/shared-export.o",&options);
 int error=libbpf_get_error(pp_export_graph);
 if(!error)error=bpf_object__load(pp_export_graph);
 std::ofstream("/output/export.verifier")<<log;
 if(error)return error;
 pp_export_source={bpf_program__fd(bpf_object__next_program(pp_export_graph,nullptr)),
  unsigned(btf__find_by_name_kind(native,"to_ratio",BTF_KIND_FUNC)),
  unsigned(btf__find_by_name_kind(bpf_object__btf(pp_export_graph),"to_ratio",BTF_KIND_FUNC)),0};
 bpf_prog_info info{};unsigned size=sizeof(info);
 if(!pp_export_source.native_function||!pp_export_source.compiled_function||
    bpf_obj_get_info_by_fd(pp_export_source.program,&info,&size))return -EINVAL;
 pp_export_id=info.id;
 printf("export-loaded,%u,%u,%u,%u,%u\n",info.id,info.verified_insns,info.nr_func_info,
        pp_export_source.native_function,pp_export_source.compiled_function);
 return 0;
}
static void pp_export_close()
{if(pp_export_graph)bpf_object__close(pp_export_graph);pp_export_graph=nullptr;}
static int pp_export_publish(const pp_select *policy)
{
 unsigned slot=policy->version==1?0:1;
 pp_select sources[2]={pp_export_source,pp_export_source};sources[slot]=*policy;
 int descriptor=pp_manager_publish(sources,2);
 if(descriptor>=0)printf("export-table,%u,2,%u,%u,%u,%u\n",policy->version,slot,
  policy->native_function,pp_export_source.native_function,pp_export_id);
 return descriptor;
}
static int pp_export_lifetime(char stage)
{
 bool expected=stage=='m';unsigned attempt=0;
 while(alive(pp_export_id)!=expected&&attempt++<2000)usleep(1000);
 if(attempt>2000||(!expected&&errno!=ENOENT))return 1;
 printf("export-lifetime,%u,%c,%u,1\n",pp_export_id,stage,expected);return 0;
}
