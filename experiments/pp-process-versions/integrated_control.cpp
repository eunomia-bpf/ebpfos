// SPDX-License-Identifier: GPL-2.0-only
// Run private process views while RT's independent global bindings stay active.
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <fstream>
#include <unistd.h>
bpf_object *pp_rt_manager=nullptr;
int pp_aligned_control_main(int,char **);
#ifdef PP_PROCESS_LAUNCH
int pp_process_launch_main(bool);
#endif
#ifdef PP_PROCESS_UPDATES
int pp_process_updates_main(bool);
#endif
#ifdef PP_COMPOSE_VIEWS
int pp_compose_main(bool);
#endif
#ifdef PP_PRIVATE_ENTER
int pp_private_enter_main(bool);
#endif
#ifdef PP_EVOLVE_VIEWS
int pp_evolve_main(bool);
#endif
#ifdef PP_CREATION_VIEWS
int pp_creation_main(bool);
#endif
#ifdef PP_RESOLVE_VIEWS
int pp_resolve_main(bool);
#endif
#ifdef PP_FACTORY_VIEWS
int pp_factory_main(bool);
#endif
static unsigned marker(const char *path)
{unsigned value=0;std::ifstream(path)>>value;return value;}
int main(int argc,char **argv)
{
 if(argc!=2)return 2;
 setvbuf(stdout,nullptr,_IOLBF,0);
 bool compiled=!strcmp(argv[1],"compiled");
 const char *count=getenv("PP_SHARED_COUNT");if(compiled&&!count)return 2;
 unsigned expected=compiled?strtoul(count,nullptr,10):1;
 unsigned active=marker("/tmp/rt-active"),linked=marker("/output/rt-linked");
 printf("integrated-context,before,%u,%u,%u,%d\n",active,linked,expected,getpid());
 if(active!=expected||(compiled&&linked!=expected))return 3;
 if(compiled){
  static char log[1<<20];
  LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2);
  pp_rt_manager=bpf_object__open_file("/pp-manager.o",&options);
  int error=libbpf_get_error(pp_rt_manager);
  if(!error){
   bpf_program *program;
   bpf_object__for_each_program(program,pp_rt_manager)bpf_program__set_flags(program,BPF_F_SLEEPABLE);
   error=bpf_object__load(pp_rt_manager);
  }
  std::ofstream("/output/pp-manager.verifier")<<log;
  if(error)return 4;
  bpf_prog_info info{};unsigned size=sizeof(info);
  if(bpf_obj_get_info_by_fd(bpf_program__fd(bpf_object__next_program(pp_rt_manager,nullptr)),&info,&size))return 5;
  printf("integrated-manager,%u,%u,%u\n",info.id,info.verified_insns,info.nr_func_info);
 }
 int result=0;
#ifndef PP_FACTORY_ONLY
 result=pp_aligned_control_main(argc,argv);
#endif
#ifdef PP_PROCESS_LAUNCH
 if(!result)result=pp_process_launch_main(compiled);
#endif
#ifdef PP_PROCESS_UPDATES
 if(!result)result=pp_process_updates_main(compiled);
#endif
#ifdef PP_COMPOSE_VIEWS
 if(!result)result=pp_compose_main(compiled);
#endif
#ifdef PP_PRIVATE_ENTER
 if(!result)result=pp_private_enter_main(compiled);
#endif
#ifdef PP_EVOLVE_VIEWS
 if(!result)result=pp_evolve_main(compiled);
#endif
#ifdef PP_CREATION_VIEWS
 if(!result)result=pp_creation_main(compiled);
#endif
#ifdef PP_RESOLVE_VIEWS
 if(!result)result=pp_resolve_main(compiled);
#endif
#ifdef PP_FACTORY_VIEWS
 if(!result)result=pp_factory_main(compiled);
#endif
 if(pp_rt_manager)bpf_object__close(pp_rt_manager);pp_rt_manager=nullptr;
 unsigned after=marker("/tmp/rt-active"),resident=marker("/output/rt-linked");
 printf("integrated-context,after,%u,%u,%u,%d\n",after,resident,expected,getpid());
 if(after!=active||resident!=linked)return 6;
 return result;
}
