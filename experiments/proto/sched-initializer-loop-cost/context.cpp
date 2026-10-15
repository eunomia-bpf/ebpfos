// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <fstream>
#include <string>
#include <vector>
#include "tools/componentizer/idioms/field_authority.h"
static bpf_object *loading;static ebpfos_field_authority *authority;static unsigned rows;
static int prepare(bpf_program *,bpf_prog_load_opts *opts,long){opts->prog_flags&=~BPF_F_SLEEPABLE;int rc=ebpfos_field_authority_prepare(bpf_object__btf(loading),opts,authority);rows=opts->ebpfos_field_access_cnt;return rc;}
int main(int argc,char **argv){
 if(argc!=2||ebpfos_field_authority_open("/fields.tsv",&authority))return 2;
 LIBBPF_OPTS(libbpf_prog_handler_opts,handler,.prog_prepare_load_fn=prepare);if(libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_TRACING,BPF_TRACE_REPLACE,&handler)<0)return 3;
 std::ofstream table("/output/admissions.csv");table<<"form,result,writer_rows,functions,slots,verified,jit_bytes\n";unsigned failures=0;
 ebpfos_field_authority *base=authority,*combined=nullptr;if(ebpfos_field_authority_open("/combined.fields.tsv",&combined))return 5;
 for(auto form:{"base","unroll4","full","combined"}){
  authority=std::string(form)=="combined"?combined:base;std::vector<char> log(16<<20);LIBBPF_OPTS(bpf_object_open_opts,opts,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=4);auto *object=bpf_object__open_file((std::string("/")+form+".o").c_str(),&opts);int rc=libbpf_get_error(object);bpf_prog_info info{};
  if(!rc){loading=object;bpf_map *map;bpf_program *program;bpf_object__for_each_map(map,object)if(bpf_map__is_internal(map))bpf_map__set_map_flags(map,bpf_map__map_flags(map)&~BPF_F_MMAPABLE);bpf_object__for_each_program(program,object){rc=bpf_program__set_attach_target(program,0,argv[1]);if(rc)break;}if(!rc)rc=bpf_object__load(object);if(!rc){unsigned size=sizeof(info);rc=bpf_obj_get_info_by_fd(bpf_program__fd(bpf_object__next_program(object,nullptr)),&info,&size);}}
  table<<form<<','<<rc<<','<<rows<<','<<info.nr_func_info<<','<<info.xlated_prog_len/8<<','<<info.verified_insns<<','<<info.jited_prog_len<<'\n';table.flush();std::ofstream(std::string("/output/")+form+".verifier")<<log.data();if(object&&!libbpf_get_error(object))bpf_object__close(object);failures+=rc!=0;
 }ebpfos_field_authority_close(base);ebpfos_field_authority_close(combined);return failures?4:0;
}
