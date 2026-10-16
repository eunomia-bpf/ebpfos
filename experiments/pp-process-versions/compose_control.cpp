// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <sys/ioctl.h>
#include <sys/wait.h>
#include <fcntl.h>
#include <grp.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
#include <utility>
#include "abi.h"
#include "../rt-live/function_views_client.h"
#include "../rt-live/function_view_process.h"
#include "../rt-live/function_view_compose_client.h"
extern bpf_object *pp_rt_manager;
#define REQUIRE(value) do{if(!(value)){printf("compose-error,%d,%d\n",__LINE__,errno);return 100;}}while(0)
static int token(int fd,char value,bool sending)
{char actual=value;return (sending?write(fd,&actual,1):read(fd,&actual,1))==1&&actual==value;}
static bpf_object *load(const char *path,const std::string &label)
{
 static char log[1<<20];memset(log,0,sizeof(log));
 LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2);
 bpf_object *object=bpf_object__open_file(path,&options);
 int error=libbpf_get_error(object);
 if(!error){bpf_program *p;bpf_object__for_each_program(p,object)if(!strcmp(label.c_str(),"manager"))bpf_program__set_flags(p,BPF_F_SLEEPABLE);error=bpf_object__load(object);}
 std::ofstream("/output/compose-"+label+".verifier")<<log;
 if(error)return nullptr;
 bpf_prog_info info{};unsigned size=sizeof(info);
 if(bpf_obj_get_info_by_fd(bpf_program__fd(bpf_object__next_program(object,nullptr)),&info,&size)){bpf_object__close(object);return nullptr;}
 printf("compose-loaded,%s,%u,%u,%u\n",label.c_str(),info.id,info.verified_insns,info.nr_func_info);
 return object;
}
static unsigned program_id(bpf_object *object)
{bpf_prog_info info{};unsigned size=sizeof(info);if(bpf_obj_get_info_by_fd(bpf_program__fd(bpf_object__next_program(object,nullptr)),&info,&size))return 0;return info.id;}
struct description {
 unsigned long long generation=0;unsigned count=0;
 std::vector<std::pair<unsigned,unsigned>> members;
 bool operator==(const description &other)const{return generation==other.generation&&count==other.count&&members==other.members;}
};
static description describe(int descriptor,const char *stage)
{
 description value;std::ifstream input("/proc/self/fdinfo/"+std::to_string(descriptor));std::string line;
 while(std::getline(input,line)){
  unsigned native,program;
  if(sscanf(line.c_str(),"generation: %llu",&value.generation)==1)continue;
  if(sscanf(line.c_str(),"functions: %u",&value.count)==1)continue;
  if(sscanf(line.c_str(),"function: %u %u",&native,&program)==2)value.members.emplace_back(native,program);
 }
 if(stage){
  printf("compose-view,%s,%llu,%u\n",stage,value.generation,value.count);
  for(auto member:value.members)printf("compose-member,%s,%u,%u\n",stage,member.first,member.second);
 }
 return value;
}
static int publish(const std::vector<pp_select> &sources,unsigned generation)
{
 rt_function_view_request request{};request.generation=generation;
 request.program_type=BPF_PROG_TYPE_RAW_TRACEPOINT;request.source_bytes=sources.size()*sizeof(request.sources[0]);
 for(unsigned i=0;i<sources.size();i++)request.sources[i]={(unsigned)sources[i].program,sources[i].native_function,sources[i].compiled_function};
 if(rt_function_view_publish(pp_rt_manager,&request))return -1;return request.result;
}
static int compose(bpf_object *manager,int base,const std::vector<rt_function_view_import> &imports,unsigned generation)
{
 rt_function_view_composition request{};request.base=base;request.generation=generation;
 request.import_bytes=imports.size()*sizeof(request.imports[0]);
 for(unsigned i=0;i<imports.size();i++)request.imports[i]=imports[i];
 if(rt_function_view_compose(manager,&request))return -1000;return request.result;
}
static int lifetime(unsigned id,bool expected,const char *stage)
{
 unsigned attempts=0;bool present;
 do{int fd=bpf_prog_get_fd_by_id(id);present=fd>=0;if(present)close(fd);if(present==expected)break;usleep(1000);}while(++attempts<2000);
 printf("compose-lifetime,%s,%u,%u,%u\n",stage,id,present,present==expected);return present==expected;
}
int pp_compose_main(bool compiled)
{
 alarm(60);
 auto *types=btf__parse("/sys/kernel/btf/vmlinux",nullptr);REQUIRE(!libbpf_get_error(types));
 unsigned native=btf__find_by_name_kind(types,"special_mapping_split",BTF_KIND_FUNC);
 unsigned scheduler=btf__find_by_name_kind(types,"to_ratio",BTF_KIND_FUNC);REQUIRE(native&&scheduler);
 auto *manager=load("/compose-manager.o","manager");REQUIRE(manager);
 int device=open("/dev/pp-versions",O_RDWR),file=open("/file-store/launch-policy",O_CREAT|O_TRUNC|O_RDWR,0600);
 REQUIRE(device>=0&&file>=0&&!ftruncate(file,2*1024*1024)&&!fchown(file,1000,1000));
 int views[3];bpf_object *objects[4]={};unsigned ids[4]={};pp_select sources[4];
 for(unsigned version=0;version<3;version++){
  sources[version]={-1,native,0,version};
  if(compiled){
   objects[version]=load(version==2?"/aligned.o":version?"/allow.o":"/deny.o",std::to_string(version));REQUIRE(objects[version]);ids[version]=program_id(objects[version]);
   sources[version].program=bpf_program__fd(bpf_object__next_program(objects[version],nullptr));
   sources[version].compiled_function=btf__find_by_name_kind(bpf_object__btf(objects[version]),"special_mapping_split",BTF_KIND_FUNC);
   if(version)views[version]=publish({sources[version]},version);
  }else{pp_view_create request{};request.source=sources[version];REQUIRE(!ioctl(device,PP_VIEW_CREATE,&request));views[version]=request.descriptor;}
 }
 if(compiled){
  objects[3]=load("/shared-export.o","shared");REQUIRE(objects[3]);ids[3]=program_id(objects[3]);
  sources[3]={bpf_program__fd(bpf_object__next_program(objects[3],nullptr)),scheduler,
   unsigned(btf__find_by_name_kind(bpf_object__btf(objects[3]),"to_ratio",BTF_KIND_FUNC)),0};
  views[0]=publish({sources[0],sources[3]},0);
 }
 REQUIRE(views[0]>=0&&views[1]>=0&&views[2]>=0);
 auto original=describe(views[0],"base");REQUIRE(original.members.size()==(compiled?2:1));
 for(unsigned version=1;version<3;version++)describe(views[version],version==1?"source1":"source2");
 int derived1=compose(manager,views[0],{{unsigned(views[1]),native}},101);REQUIRE(derived1>=0);
 int derived2=compose(manager,derived1,{{unsigned(views[2]),native}},102);REQUIRE(derived2>=0);
 describe(derived1,"derived1");describe(derived2,"derived2");REQUIRE(describe(views[0],nullptr)==original);
 struct refusal {const char *name;int base;std::vector<rt_function_view_import> imports;int error;};
 std::vector<refusal> refusals={
  {"missing-base",-1,{{unsigned(views[1]),native}},-EBADF},
  {"unrelated-base",file,{{unsigned(views[1]),native}},-EINVAL},
  {"missing-source",views[0],{{unsigned(-1),native}},-EBADF},
  {"missing-export",views[0],{{unsigned(views[1]),0}},-ENOENT},
  {"duplicate-export",views[0],{{unsigned(views[1]),native},{unsigned(views[2]),native}},-ENOTUNIQ},
  {"last-import-missing",views[0],{{unsigned(views[1]),native},{unsigned(views[2]),0}},-ENOENT}};
 for(auto &r:refusals){
  int result=compose(manager,r.base,r.imports,999);REQUIRE(result==r.error&&describe(views[0],nullptr)==original);
  REQUIRE(dup2(views[0],PP_PROCESS_VIEW_FD)==PP_PROCESS_VIEW_FD);pp_measure sample{};
  REQUIRE(!ioctl(device,PP_MEASURE,&sample)&&sample.calls==1024&&sample.sum==-22*1024);
  printf("compose-refusal,%s,%d,1024,%lld,1\n",r.name,result,(long long)sample.sum);
 }
 REQUIRE(!close(PP_PROCESS_VIEW_FD));
 for(int view:views)close(view);
 for(auto *object:objects)if(object)bpf_object__close(object);
 bpf_object__close(manager);if(pp_rt_manager)bpf_object__close(pp_rt_manager);pp_rt_manager=nullptr;
 printf("compose-managers-closed,1\n");
 if(compiled)for(unsigned i=0;i<4;i++)REQUIRE(lifetime(ids[i],i!=0,"derived-only"));
 int pipes[2][2][2];pid_t children[2];int derived[2]={derived1,derived2};
 for(unsigned group=0;group<2;group++)REQUIRE(!pipe(pipes[group][0])&&!pipe(pipes[group][1]));
 for(unsigned group=0;group<2;group++){
  children[group]=fork();REQUIRE(children[group]>=0);
  if(!children[group]){
   if(setpgid(0,0)||setgroups(0,nullptr)||setresgid(1000,1000,1000)||setresuid(1000,1000,1000)||
      rt_function_view_enter(derived[group],PP_PROCESS_VIEW_FD)!=PP_PROCESS_VIEW_FD)_exit(2);
   char command[256];snprintf(command,sizeof(command),"exec /process-launch-worker 1 0 %u %u %u 0 %d %d %d",group,group+1,group+1,device,pipes[group][0][0],pipes[group][1][1]);
   execl("/bin/busybox","busybox","sh","-c",command,(char*)nullptr);_exit(127);
  }
  setpgid(children[group],children[group]);printf("compose-spawn,%u,%d\n",group,children[group]);
 }
 for(unsigned group=0;group<2;group++)REQUIRE(token(pipes[group][1][0],'t',false));
 for(unsigned group=0;group<2;group++)REQUIRE(token(pipes[group][0][1],'g',true));
 for(unsigned mapping=0;mapping<4;mapping++)for(char stage:std::string("ac")){
  for(unsigned group=0;group<2;group++)REQUIRE(token(pipes[group][1][0],stage,false));
  for(unsigned group=0;group<2;group++)REQUIRE(token(pipes[group][0][1],stage+1,true));
 }
 for(unsigned group=0;group<2;group++){
  int status=0;REQUIRE(waitpid(children[group],&status,0)==children[group]&&WIFEXITED(status)&&!WEXITSTATUS(status));
  for(auto &direction:pipes[group])for(int endpoint:direction)close(endpoint);
 }
 close(derived1);close(derived2);
 if(compiled)for(unsigned id:ids)REQUIRE(lifetime(id,false,"retired"));
 close(file);close(device);btf__free(types);alarm(0);
 printf("compose-summary,%s,2,8,6,0\n",compiled?"compiled":"native");return 0;
}
