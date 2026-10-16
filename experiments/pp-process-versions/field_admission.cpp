// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <fstream>
#include "manager_client.h"
static int check(const char *name,int expected_load,int expected_publish)
{
 static char log[1<<20];
 memset(log,0,sizeof(log));
 LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2);
 bpf_object *object=bpf_object__open_file((std::string("/")+name+".o").c_str(),&options);
 int error=libbpf_get_error(object);if(!error)error=bpf_object__load(object);
 std::ofstream(std::string("/output/")+name+".verifier")<<log;
 printf("field-load,%s,%d\n",name,error);
 if(error){if(!libbpf_get_error(object))bpf_object__close(object);return expected_load?0:3;}
 if(expected_load){bpf_object__close(object);return 8;}
 bpf_prog_info info{};unsigned bytes=sizeof(info);
 int fd=bpf_program__fd(bpf_object__next_program(object,nullptr));
 if(bpf_obj_get_info_by_fd(fd,&info,&bytes))return 4;
 printf("field-program,%s,%u,%u,%u\n",name,info.id,info.verified_insns,info.nr_func_info);
 auto *native=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(native))return 5;
 int n=btf__find_by_name_kind(native,"special_mapping_split",BTF_KIND_FUNC);
 int c=btf__find_by_name_kind(bpf_object__btf(object),"special_mapping_split",BTF_KIND_FUNC);
 if(n<0||c<0)return 6;
 pp_select source{fd,(unsigned)n,(unsigned)c,3};
 errno=0;int view=pp_manager_publish(&source,1),saved=errno;
 printf("field-publish,%s,%d,%d\n",name,view,view<0?saved:0);
 if(view>=0)close(view);
 btf__free(native);bpf_object__close(object);
 return expected_publish?view!=-1||saved!=expected_publish:view<0?7:0;
}
int main()
{
 setvbuf(stdout,nullptr,_IOLBF,0);
 if(check("field",0,0)||check("short-layout",0,EPROTOTYPE)||
    check("forged-pointer",1,0)||check("unchecked-null",1,0))return 1;
 printf("field-controls,4,0\n");return 0;
}
