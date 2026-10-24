// SPDX-License-Identifier: GPL-2.0-only
// One prepared native set, one publication, reversible without per-call policy.
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <linux/btf.h>
#include <sys/wait.h>
#include <unistd.h>
#include <fcntl.h>
#include <sys/syscall.h>
#include <cerrno>
#include <algorithm>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <map>
#include <memory>
#include <stdexcept>
#include <sstream>
#include <string>
#include <vector>
#include <llvm/Support/JSON.h>
#include "../../experiments/rt-live/workload_processes.h"
#include "workload.h"
#include "../include/native_entries.h"
struct Policy {
 bpf_object *object=nullptr;int program=-1,map=-1;rt_native_request request{};
 explicit Policy(const char *path){
  object=bpf_object__open_file(path,nullptr);
  if(libbpf_get_error(object))throw std::runtime_error("open native manager");
  auto *p=bpf_object__find_program_by_name(object,"manage");
  if(!p)throw std::runtime_error("missing native manager");
  bpf_program__set_flags(p,BPF_F_SLEEPABLE);
  if(bpf_object__load(object))throw std::runtime_error("load native manager");
  program=bpf_program__fd(p);map=bpf_object__find_map_fd_by_name(object,"requests");
 }
 int call(unsigned operation){
  request.operation=operation;unsigned key=0;
  if(bpf_map_update_elem(map,&key,&request,BPF_ANY))return -errno;
  LIBBPF_OPTS(bpf_test_run_opts,options);
  if(bpf_prog_test_run_opts(program,&options))return -errno;
  if(options.retval)return -EIO;
  if(bpf_map_lookup_elem(map,&key,&request))return -errno;
  return request.result;
 }
 ~Policy(){if(object){if(request.descriptor>=0)call(2);bpf_object__close(object);}}
};
static std::vector<std::string> names(const char *path,Policy &policy,btf *types){
 std::map<std::string,std::vector<unsigned>> ids;
 for(unsigned id=1;id<btf__type_cnt(types);++id){auto *type=btf__type_by_id(types,id);
  if(btf_kind(type)==BTF_KIND_FUNC)ids[btf__name_by_offset(types,type->name_off)].push_back(id);}
 std::ifstream in(path);if(!in)throw std::runtime_error("open native manifest");
 std::string line;std::vector<std::string> selected;
 while(std::getline(in,line)){
  if(line.empty()||line[0]=='#')continue;
  std::istringstream fields(line);std::string source,first,second,extra;
  if(!(fields>>source>>first>>second)||(fields>>extra))throw std::runtime_error("native manifest needs three names per row");
  if(selected.size()>=RT_NATIVE_CAPACITY)throw std::runtime_error("native manifest exceeds manager capacity");
  for(auto &name:{source,first,second})if(ids[name].size()!=1)throw std::runtime_error("missing or ambiguous native function: "+name);
  policy.request.entries[selected.size()]={ids[source][0],ids[first][0],ids[second][0]};selected.push_back(source);
 }
 if(selected.empty())throw std::runtime_error("empty native manifest");
 policy.request.count=selected.size();policy.request.descriptor=-1;
 return selected;
}
struct NativeWorkloads {
 RtLinkWorkload jobs;
 ~NativeWorkloads(){std::ofstream("/tmp/rt-native-stop");jobs.finish();}
};
int main(int argc,char **argv){
 if(argc!=7)return 2;
 try{
  auto *types=btf__parse("/sys/kernel/btf/vmlinux",nullptr);
  if(libbpf_get_error(types))throw std::runtime_error("native BTF unavailable");
  Policy policy(argv[1]);auto selected=names(argv[2],policy,types);policy.request.atomic=1;
  std::ofstream log("/output/transactions.csv");log<<"step,count,from,to,result,state,begin_ns,end_ns,clock_begin_ns,clock_end_ns\n";
  auto record=[&](const std::string &step,int error){auto &r=policy.request;
   log<<step<<','<<r.count<<','<<r.from<<','<<r.to<<','<<error<<','<<r.state<<','<<r.begin<<','<<r.end<<','<<r.clock_begin<<','<<r.clock_end<<'\n';log.flush();};
  // A bad final member must refuse the entire preparation without a journal.
  auto last=policy.request.entries[policy.request.count-1];policy.request.entries[policy.request.count-1].second_function=0;
  int bad=policy.call(0);record("invalid-last-member",bad);
  if(bad>=0||policy.request.descriptor>=0)throw std::runtime_error("partial native preparation");
  policy.request.entries[policy.request.count-1]=last;
  int error=policy.call(0);record("prepare",error);if(error)throw std::runtime_error("native preparation refused");
  // Optional independently owned setup (e.g. a diagnostic workload entry).
  // It is outside the measured transaction and retains its own journal.
  std::unique_ptr<Policy> setup;
  if(std::string(argv[4])!="-"){
   setup=std::make_unique<Policy>(argv[1]);names(argv[4],*setup,types);
   if(setup->call(0))throw std::runtime_error("setup preparation refused");
   setup->request.from=0;setup->request.to=1;setup->request.atomic=0;
   if(setup->call(1))throw std::runtime_error("setup binding refused");
  }
  NativeWorkloads workloads;unsigned window=0;
  std::ofstream executions("/output/workloads.jsonl");
  auto work=[&](const char *script,const std::string &label,bool background){
   llvm::json::Object command{{"argv",llvm::json::Array{"/bin/busybox","sh",script}},
    {"stdout","/output/"+label+".stdout"},{"ready",background}};
   auto result=workloads.jobs.start(command,"/output",background);
   bool ok=!result.getInteger("errno").value_or(-EIO);
   executions<<llvm::formatv("{0}\n",llvm::json::Value(std::move(result))).str();executions.flush();
   if(!ok)throw std::runtime_error("native workload failed");
  };
  if(std::string(argv[6])!="-"){unlink("/tmp/rt-native-stop");work(argv[6],"background",true);}
  auto workload=[&](unsigned generation){
   std::string version=std::to_string(generation);setenv("RT_NATIVE_GENERATION",version.c_str(),1);
   work(argv[5],"workload"+std::to_string(window++),false);
  };
  std::map<std::string,unsigned long> addresses;
  {std::ifstream kallsyms("/proc/kallsyms");std::string line;
   while(std::getline(kallsyms,line)){std::istringstream row(line);unsigned long address;char kind;std::string name;
    if(row>>std::hex>>address>>kind>>name)addresses[name]=address;}}
  std::vector<std::vector<unsigned char>> baseline;
  std::ofstream bytes("/output/entry-bytes.csv");bytes<<"round,generation,function,site,actual,expected_target,matched\n";
  auto readback=[&](int round,unsigned generation,unsigned index,unsigned long target,bool matched){
   bytes<<round<<','<<generation<<','<<selected[index]<<','<<std::hex<<policy.request.address<<',';
   static const char hex[]="0123456789abcdef";
   for(auto byte:policy.request.bytes)bytes<<hex[byte>>4]<<hex[byte&15];
   bytes<<','<<target<<std::dec<<','<<matched<<'\n';
  };
  for(auto &name:selected){policy.request.address=addresses.at(name)+4;
   if(policy.call(3))throw std::runtime_error("native entry readback");
   baseline.emplace_back(policy.request.bytes,policy.request.bytes+5);
   readback(-1,0,baseline.size()-1,0,true);}
  workload(0);unsigned rounds=std::stoul(argv[3]);
  for(unsigned round=0;round<rounds;++round){
   for(unsigned to:{1u,2u,1u,0u}){
    policy.request.from=policy.request.state;policy.request.to=to;
    int rc=policy.call(1);record("switch-"+std::to_string(round),rc);
    if(rc||policy.request.state!=int(to))throw std::runtime_error("atomic native switch");
    workload(to);
    for(unsigned i=0;i<selected.size();++i){policy.request.address=addresses.at(selected[i])+4;
     if(policy.call(3))throw std::runtime_error("published entry readback");
     bool matched=to||std::equal(baseline[i].begin(),baseline[i].end(),policy.request.bytes);
     unsigned long expected=0;
     if(to){
      int displacement;memcpy(&displacement,policy.request.bytes+1,4);
      auto id=to==1?policy.request.entries[i].first_function:policy.request.entries[i].second_function;
      auto *type=btf__type_by_id(types,id);std::string target=btf__name_by_offset(types,type->name_off);
      expected=addresses.at(target);
      matched=policy.request.bytes[0]==0xe9&&policy.request.address+5+displacement==expected;
     }
     readback(round,to,i,expected,matched);
     if(!matched)throw std::runtime_error("native entry bytes");
    }bytes.flush();
    if(to==1){
     policy.request.from=0;policy.request.to=2;int stale=policy.call(1);record("stale-from",stale);
     if(stale!=-ESTALE||policy.request.state!=1)throw std::runtime_error("stale transaction changed state");
    }
   }
  }
  if(workloads.jobs.active()){
   std::ofstream("/tmp/rt-native-stop");auto result=workloads.jobs.join();
   bool ok=!result.getInteger("errno").value_or(-EIO);
   executions<<llvm::formatv("{0}\n",llvm::json::Value(std::move(result))).str();executions.flush();
   if(!ok)throw std::runtime_error("native background workload failed");
  }
  int rc=policy.call(2);record("close",rc);if(rc)throw std::runtime_error("native close");
  btf__free(types);return 0;
 }catch(const std::exception &e){std::cerr<<e.what()<<'\n';return 1;}
}
