// SPDX-License-Identifier: GPL-2.0-only
/* Keep an ordinary RT entry active while process views evolve independently. */
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <sys/mman.h>
#include <unistd.h>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>
#include "../rt-live/function_entries.h"
int pp_process_control_main(int,char **);
int pp_shared_control_main(int,char **);
#ifdef PP_FILE_VIEWS
int pp_file_control_main(int,char **);
#endif
#ifdef PP_REBIND_VIEWS
int pp_rebind_control_main(int,char **);
#endif
#ifdef PP_ALIGNED_VIEWS
int pp_aligned_control_main(int,char **);
#endif
bpf_object *pp_rt_manager=nullptr;
static bpf_object *load(const char *path,bool component,const char *label)
{
 static char log[1<<20];memset(log,0,sizeof(log));
 LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2);
 auto *object=bpf_object__open_file(path,&options);int error=libbpf_get_error(object);
 if(!error){
  bpf_program *program;bpf_object__for_each_program(program,object){
   if(component){
    bpf_program__set_type(program,BPF_PROG_TYPE_TRACING);
    bpf_program__set_expected_attach_type(program,BPF_TRACE_REPLACE);
    bpf_program__set_flags(program,BPF_F_EBPFOS_COMPONENT);
    error=bpf_program__set_attach_target(program,0,"special_mapping_split");if(error)break;
   }else bpf_program__set_flags(program,BPF_F_SLEEPABLE);
  }
  if(!error)error=bpf_object__load(object);
 }
 std::ofstream(std::string("/output/")+label+".verifier")<<log;
 if(error){fprintf(stderr,"RT load %s: %d\n",label,error);return nullptr;}return object;
}
static unsigned long address(bpf_object *object,unsigned function,const char *label)
{
 int fd=bpf_program__fd(bpf_object__next_program(object,nullptr));bpf_prog_info info{};unsigned bytes=sizeof(info);
 if(bpf_obj_get_info_by_fd(fd,&info,&bytes))return 0;
 unsigned program_id=info.id,processed=info.verified_insns;
 std::vector<bpf_func_info> functions(info.nr_func_info);std::vector<__u64> addresses(info.nr_jited_ksyms);std::vector<char> jit(info.jited_prog_len);
 info={};info.nr_func_info=functions.size();info.func_info=(__u64)functions.data();info.func_info_rec_size=sizeof(bpf_func_info);info.nr_jited_ksyms=addresses.size();info.jited_ksyms=(__u64)addresses.data();info.jited_prog_len=jit.size();info.jited_prog_insns=(__u64)jit.data();
 if(bpf_obj_get_info_by_fd(fd,&info,&bytes))return 0;
 std::ofstream(std::string("/output/")+label+".jit",std::ios::binary).write(jit.data(),jit.size());
 for(unsigned i=0;i<functions.size()&&i<addresses.size();i++)if(functions[i].type_id==function){
  std::ofstream("/output/rt-source-exports.csv",std::ios::app)<<label<<','<<program_id<<','<<processed<<','<<function<<','<<addresses[i]<<'\n';return addresses[i];
 }
 return 0;
}
static unsigned long native_address()
{
 std::ifstream symbols("/proc/kallsyms");std::string line;
 while(std::getline(symbols,line)){std::istringstream fields(line);unsigned long value;std::string type,name;fields>>std::hex>>value>>type>>name;if(name=="special_mapping_split")return value;}
 return 0;
}
static int vvar()
{
 std::ifstream maps("/proc/self/maps");std::string line;
 while(std::getline(maps,line))if(line.find("[vvar]")!=std::string::npos){
  unsigned long begin,end;if(sscanf(line.c_str(),"%lx-%lx",&begin,&end)!=2||end-begin<8192)return -1;
  errno=0;int result=mprotect((void*)(begin+4096),4096,PROT_NONE),error=errno;
  if(!result){mprotect((void*)(begin+4096),4096,PROT_READ);return -1;}
  return -error;
 }
 return -1;
}
int main(int argc,char **argv)
{
 if(argc!=2)return 2;bool compiled=!strcmp(argv[1],"compiled");
 std::ofstream journal("/output/rt-integration.csv");journal<<"phase,result,state,descriptor,target,checked\n";
 bpf_object *manager=nullptr,*originals[2]={};rt_entry_request request{};
 unsigned long native=native_address(),targets[2]={};__u64 before[2]={};
 if(!native)return 3;
 auto transact=[&](const char *phase){
  unsigned key=0;int map=bpf_object__find_map_fd_by_name(manager,"requests");
  if(bpf_map_update_elem(map,&key,&request,BPF_ANY))return -1;
  LIBBPF_OPTS(bpf_test_run_opts,run);auto *program=bpf_object__find_program_by_name(manager,"manage");
  int result=bpf_prog_test_run_opts(bpf_program__fd(program),&run);if(!result)result=bpf_map_lookup_elem(map,&key,&request);
  journal<<phase<<','<<(result?result:request.result)<<','<<request.state<<','<<request.descriptor<<",0,1\n";journal.flush();return result?result:request.result;
 };
 auto inspect=[&](const char *phase,unsigned version){
  request.operation=5;request.probe_address=native;if(transact(phase)||request.probe_result)return false;
  __u64 words[]={request.probe_first,request.probe_second};bool match=!memcmp(words,before,sizeof(words));unsigned long target=0;
  if(version){match=false;auto *bytes=(unsigned char*)words;for(unsigned i=0;i+5<=sizeof(words);i++)if(bytes[i]==0xe9){int displacement;memcpy(&displacement,bytes+i+1,4);unsigned long actual=native+i+5+(long)displacement;if(actual==targets[version-1]){target=actual;match=true;}}}
  journal<<phase<<"-target,0,"<<version<<','<<request.descriptor<<','<<target<<','<<match<<'\n';journal.flush();return match;
 };
 if(compiled){
  auto *types=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(types))return 4;
  unsigned native_id=btf__find_by_name_kind(types,"special_mapping_split",BTF_KIND_FUNC),compiled_id=0;
  for(unsigned i=0;i<2;i++){
   const char *label=i?"rt-second":"rt-first";originals[i]=load("/deny.o",true,label);if(!originals[i])return 5;
   compiled_id=btf__find_by_name_kind(bpf_object__btf(originals[i]),"special_mapping_split",BTF_KIND_FUNC);targets[i]=address(originals[i],compiled_id,label);if(!targets[i])return 6;
  }
  manager=load("/view-manager.o",false,"rt-combined-manager");if(!manager)return 7;
  pp_rt_manager=manager;
  std::ofstream programs("/output/rt-manager-programs.csv");programs<<"program,id,type,processed_instructions,functions\n";
  bpf_program *member;bpf_object__for_each_program(member,manager){bpf_prog_info info{};unsigned bytes=sizeof(info);if(bpf_obj_get_info_by_fd(bpf_program__fd(member),&info,&bytes))return 24;programs<<bpf_program__name(member)<<','<<info.id<<','<<info.type<<','<<info.verified_insns<<','<<info.nr_func_info<<'\n';}
  request.first=bpf_program__fd(bpf_object__next_program(originals[0],nullptr));request.second=bpf_program__fd(bpf_object__next_program(originals[1],nullptr));request.count=1;request.entries[0]={native_id,compiled_id};
  if(transact("prepare"))return 8;
  request.operation=5;request.probe_address=native;if(transact("original-prefix")||request.probe_result)return 9;
  before[0]=request.probe_first;before[1]=request.probe_second;
  request.operation=1;request.from=0;request.to=1;if(transact("activate")||request.state!=1||!inspect("active-prefix",1))return 10;
  btf__free(types);
 }
 int result=vvar();journal<<"ordinary-vvar-before,"<<result<<",0,0,0,"<<(result==-EINVAL)<<'\n';if(result!=-EINVAL)return 11;
 int output=dup(STDOUT_FILENO);if(output<0||!freopen("/output/cases.csv","w",stdout))return 12;
 int process=pp_process_control_main(argc,argv);fflush(stdout);if(dup2(output,STDOUT_FILENO)<0)return 13;
 {std::ofstream("/output/control.rc")<<process<<'\n';}if(process)return 14;
 if(compiled){if(!inspect("after-process-views",1))return 15;request.operation=1;request.from=1;request.to=2;if(transact("switch")||request.state!=2||!inspect("second-prefix",2))return 16;}
 if(!freopen("/output/shared.csv","w",stdout))return 17;
 int sharing=pp_shared_control_main(argc,argv);fflush(stdout);if(dup2(output,STDOUT_FILENO)<0)return 18;
 {std::ofstream("/output/shared.rc")<<sharing<<'\n';}if(sharing)return 19;
#ifdef PP_FILE_VIEWS
 if(!freopen("/output/file-cases.csv","w",stdout))return 25;
 int files=pp_file_control_main(argc,argv);fflush(stdout);if(dup2(output,STDOUT_FILENO)<0)return 26;
 {std::ofstream("/output/file.rc")<<files<<'\n';}if(files)return 27;
 if(compiled&&!inspect("after-file-views",2))return 28;
#endif
#ifdef PP_REBIND_VIEWS
 if(!freopen("/output/rebind.csv","w",stdout))return 29;
 int rebound=pp_rebind_control_main(argc,argv);fflush(stdout);if(dup2(output,STDOUT_FILENO)<0)return 30;
 {std::ofstream("/output/rebind.rc")<<rebound<<'\n';}if(rebound)return 31;
 if(compiled&&!inspect("after-rebind-views",2))return 32;
#endif
#ifdef PP_ALIGNED_VIEWS
 if(!freopen("/output/aligned.csv","w",stdout))return 33;
 int aligned=pp_aligned_control_main(argc,argv);fflush(stdout);if(dup2(output,STDOUT_FILENO)<0)return 34;
 {std::ofstream("/output/aligned.rc")<<aligned<<'\n';}if(aligned)return 35;
 if(compiled&&!inspect("after-aligned-views",2))return 36;
#endif
 close(output);
 result=vvar();journal<<"ordinary-vvar-after,"<<result<<",0,0,0,"<<(result==-EINVAL)<<'\n';if(result!=-EINVAL)return 20;
 if(compiled){
  if(!inspect("after-shared-views",2))return 21;
  request.operation=4;if(transact("restore")||request.state!=0||!inspect("restored-prefix",0))return 22;
  request.operation=3;if(transact("close")||request.descriptor!=-1)return 23;
 }
 pp_rt_manager=nullptr;
 if(manager)bpf_object__close(manager);for(auto *object:originals)if(object)bpf_object__close(object);
 return 0;
}
