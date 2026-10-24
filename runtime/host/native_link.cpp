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
#include <sys/ioctl.h>
#include <time.h>
#include <linux/ebpfos.h>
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
  request.operation=operation;
  if(operation==5){
   // The journal fd is shared with the BPF manager. Keep retirement's
   // stack audit outside the manager's JIT frame; never waive that audit.
   auto now=[](){timespec t{};clock_gettime(CLOCK_MONOTONIC,&t);return __u64(t.tv_sec)*1000000000+t.tv_nsec;};
   request.begin=now();
   int result=ioctl(request.descriptor,EBPFOS_IOC_FUNCTION_ENTRIES_RETIRE,&request.generation);
   request.result=result?-errno:0;request.end=now();return request.result;
  }
  unsigned key=0;
  if(bpf_map_update_elem(map,&key,&request,BPF_ANY))return -errno;
  LIBBPF_OPTS(bpf_test_run_opts,options);
  if(bpf_prog_test_run_opts(program,&options))return -errno;
  if(options.retval)return -EIO;
  if(bpf_map_lookup_elem(map,&key,&request))return -errno;
  return request.result;
 }
 ~Policy(){if(object){if(request.descriptor>=0)call(2);bpf_object__close(object);}}
};
static std::vector<std::string> names(const char *path,Policy &policy,btf *types,btf *targets=nullptr){
 if(!targets)targets=types;
 std::map<std::string,std::vector<unsigned>> ids;
 for(unsigned id=1;id<btf__type_cnt(types);++id){auto *type=btf__type_by_id(types,id);
  if(btf_kind(type)==BTF_KIND_FUNC)ids[btf__name_by_offset(types,type->name_off)].push_back(id);}
 std::map<std::string,std::vector<unsigned>> target_ids;
 for(unsigned id=1;id<btf__type_cnt(targets);++id){auto *type=btf__type_by_id(targets,id);
  if(btf_kind(type)==BTF_KIND_FUNC)target_ids[btf__name_by_offset(targets,type->name_off)].push_back(id);}
 std::ifstream in(path);if(!in)throw std::runtime_error("open native manifest");
 std::string line;std::vector<std::string> selected;
 while(std::getline(in,line)){
  if(line.empty()||line[0]=='#')continue;
  std::istringstream fields(line);std::string source,first,second,extra;
  if(!(fields>>source>>first>>second)||(fields>>extra))throw std::runtime_error("native manifest needs three names per row");
  if(selected.size()>=RT_NATIVE_CAPACITY)throw std::runtime_error("native manifest exceeds manager capacity");
  if(ids[source].size()!=1||target_ids[first].size()!=1||target_ids[second].size()!=1)
   throw std::runtime_error("missing or ambiguous native function: "+source+" -> "+first);
  policy.request.entries[selected.size()]={ids[source][0],target_ids[first][0],target_ids[second][0]};selected.push_back(source);
 }
 if(selected.empty())throw std::runtime_error("empty native manifest");
 policy.request.count=selected.size();policy.request.descriptor=-1;
 return selected;
}
static btf *module_btf(const std::string &module,btf *base,int &descriptor){
 __u32 id=0;
 while(!bpf_btf_get_next_id(id,&id)){
  int fd=bpf_btf_get_fd_by_id(id);if(fd<0)continue;
  char name[256]{};bpf_btf_info info{};__u32 size=sizeof(info);
  info.name=(__u64)(uintptr_t)name;info.name_len=sizeof(name);
  int error=bpf_obj_get_info_by_fd(fd,&info,&size);
  if(!error&&info.kernel_btf&&module==name){
   auto *types=btf__load_from_kernel_by_id_split(id,base);
   if(libbpf_get_error(types)){close(fd);throw std::runtime_error("read module BTF: "+module);}
   descriptor=fd;return types;
  }
  close(fd);
 }
 throw std::runtime_error("kernel module BTF unavailable: "+module);
}
struct NativeWorkloads {
 RtLinkWorkload jobs;
 ~NativeWorkloads(){std::ofstream("/tmp/rt-native-stop");jobs.finish();}
};
int main(int argc,char **argv){
 if(argc<7||argc>10)return 2;
 try{
  auto *types=btf__parse("/sys/kernel/btf/vmlinux",nullptr);
  if(libbpf_get_error(types))throw std::runtime_error("native BTF unavailable");
  bool source_module=argc==10&&std::string(argv[9])!="-";
  std::string initial_module;int initial_fd=-1;btf *initial_types=types;
  if(source_module){
   std::string path=argv[9];int fd=open(path.c_str(),O_RDONLY|O_CLOEXEC);
   if(fd<0)throw std::runtime_error("open source version module");
   int error=syscall(SYS_finit_module,fd,"",0);close(fd);
   if(error)throw std::runtime_error("load source version module: "+std::to_string(errno));
   auto slash=path.find_last_of('/');initial_module=path.substr(slash==std::string::npos?0:slash+1);
   if(initial_module.size()<4||initial_module.substr(initial_module.size()-3)!=".ko")throw std::runtime_error("module filename");
   initial_module.resize(initial_module.size()-3);initial_types=module_btf(initial_module,types,initial_fd);
  }
  Policy policy(argv[1]);auto selected=names(argv[2],policy,types,initial_types);
  // A containing unit cannot be published through the legacy mixed path.
  // Single ftrace entries retain the existing native-comparison operation.
  policy.request.atomic=source_module&&selected.size()==1?0:1;
  policy.request.btf_fd=initial_fd;
  unsigned open_operation=source_module?6:0;
  std::ofstream log("/output/transactions.csv");log<<"step,count,from,to,result,state,begin_ns,end_ns,clock_begin_ns,clock_end_ns,extra_stop_machine\n";
  auto record=[&](const std::string &step,int error){auto &r=policy.request;
   log<<step<<','<<r.count<<','<<r.from<<','<<r.to<<','<<error<<','<<r.state<<','<<r.begin<<','<<r.end<<','<<r.clock_begin<<','<<r.clock_end<<','<<(r.atomic==2)<<'\n';log.flush();};
  // A bad final member must refuse the entire preparation without a journal.
  auto last=policy.request.entries[policy.request.count-1];policy.request.entries[policy.request.count-1].second_function=0;
  int bad=policy.call(open_operation);record("invalid-last-member",bad);
  if(bad>=0||policy.request.descriptor>=0)throw std::runtime_error("partial native preparation");
  policy.request.entries[policy.request.count-1]=last;
  int error=policy.call(open_operation);record("prepare",error);if(error)throw std::runtime_error("native preparation refused");
  if(source_module&&selected.size()>1){
   policy.request.from=0;policy.request.to=0;
   int atomic=policy.call(1);record("unit-atomic-preflight",atomic);
   if(atomic)throw std::runtime_error("source unit requires atomic entry publication");
  }
  if(initial_fd>=0){close(initial_fd);initial_fd=-1;}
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
  std::vector<std::vector<unsigned char>> baseline;std::vector<unsigned long> sites;
  std::ofstream bytes("/output/entry-bytes.csv");bytes<<"round,generation,function,site,actual,expected_target,matched\n";
  auto readback=[&](int round,unsigned generation,unsigned index,unsigned long target,bool matched){
   bytes<<round<<','<<generation<<','<<selected[index]<<','<<std::hex<<policy.request.address<<',';
   static const char hex[]="0123456789abcdef";
   for(auto byte:policy.request.bytes)bytes<<hex[byte>>4]<<hex[byte&15];
   bytes<<','<<target<<std::dec<<','<<matched<<'\n';
  };
  for(auto &name:selected){policy.request.address=addresses.at(name);
   if(policy.call(3))throw std::runtime_error("native entry prefix readback");
   if(policy.request.bytes[0]==0xf3&&policy.request.bytes[1]==0x0f&&policy.request.bytes[2]==0x1e&&policy.request.bytes[3]==0xfa)policy.request.address+=4;
   sites.push_back(policy.request.address);
   if(policy.call(3))throw std::runtime_error("native entry readback");
   baseline.emplace_back(policy.request.bytes,policy.request.bytes+5);
   readback(-1,0,baseline.size()-1,0,true);}
  workload(0);unsigned rounds=std::stoul(argv[3]);
  for(unsigned round=0;round<rounds;++round){
   for(unsigned to:{1u,2u,1u,0u}){
    policy.request.from=policy.request.state;policy.request.to=to;
    int rc=policy.call(1);record("switch-"+std::to_string(round),rc);
    if(rc||policy.request.state!=int(to))throw std::runtime_error("native switch");
    workload(to);
    for(unsigned i=0;i<selected.size();++i){policy.request.address=sites[i];
     if(policy.call(3))throw std::runtime_error("published entry readback");
     bool matched=to||std::equal(baseline[i].begin(),baseline[i].end(),policy.request.bytes);
     unsigned long expected=0;
     if(to){
      int displacement;memcpy(&displacement,policy.request.bytes+1,4);
      auto id=to==1?policy.request.entries[i].first_function:policy.request.entries[i].second_function;
      auto *type=btf__type_by_id(initial_types,id);std::string target=btf__name_by_offset(initial_types,type->name_off);
      expected=addresses.at(target);
      matched=policy.request.bytes[0]==0xe9&&policy.request.address+5+displacement==expected;
     }
     readback(round,to,i,expected,matched);
     if(!matched)throw std::runtime_error("native entry bytes");
    }bytes.flush();
    if(to==1){
     if(source_module){policy.request.generation=1;int active=policy.call(5);record("retire-active-source",active);
      if(active!=-EBUSY)throw std::runtime_error("retired active source version");}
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
  if(argc>=8&&std::string(argv[7])!="-"){
   struct Version {std::string module,manifest;btf *types;unsigned generation;};
   std::vector<Version> versions;std::ifstream plan(argv[7]);std::string line;
   while(std::getline(plan,line)){
    if(line.empty()||line[0]=='#')continue;
    std::istringstream row(line);std::string module,manifest,extra;
    if(!(row>>module>>manifest)||(row>>extra))throw std::runtime_error("module generation needs module and manifest paths");
    int fd=open(module.c_str(),O_RDONLY|O_CLOEXEC);if(fd<0)throw std::runtime_error("open native module");
    int loaded=syscall(SYS_finit_module,fd,"",0);close(fd);
    if(loaded)throw std::runtime_error("load native module: "+std::to_string(errno));
    auto slash=module.find_last_of('/');std::string modname=module.substr(slash==std::string::npos?0:slash+1);
    if(modname.size()>3&&modname.substr(modname.size()-3)==".ko")modname.resize(modname.size()-3);
    int module_fd=-1;auto *module_types=module_btf(modname,types,module_fd);
    if(libbpf_get_error(module_types))throw std::runtime_error("load module BTF: "+modname);
    auto ordered=names(manifest.c_str(),policy,types,module_types);
    if(ordered!=selected)throw std::runtime_error("generation changed source unit");
    policy.request.btf_fd=module_fd;
    if(versions.empty()){
     auto &last=policy.request.entries[policy.request.count-1];auto saved=last.first_function;last.first_function=0;
     int invalid=policy.call(4);record("invalid-module-final-member",invalid);last.first_function=saved;
     if(invalid>=0||policy.request.state)throw std::runtime_error("partial module append");
     saved=last.first_function;last.first_function=last.native_function;
     int base=policy.call(4);record("module-base-function-id",base);last.first_function=saved;
     if(base!=-EPROTOTYPE||policy.request.state)throw std::runtime_error("module target used base BTF function");
     --policy.request.count;int partial=policy.call(4);record("partial-module-unit",partial);++policy.request.count;
     if(partial!=-EINVAL||policy.request.state)throw std::runtime_error("partial source unit appended");
    }
    int id=policy.call(4);close(module_fd);record("append-"+modname,id);
    if(id!=int(versions.size()+3))throw std::runtime_error("append native generation: "+std::to_string(id));
    versions.push_back({modname,manifest,module_types,unsigned(id)});
   }
   if(versions.size()<3)throw std::runtime_error("need at least three module generations");
   // Every module remains pinned while its journal generation can be selected.
   for(auto &v:versions){
    errno=0;int unloaded=syscall(SYS_delete_module,v.module.c_str(),O_NONBLOCK);
    record("pinned-"+v.module,unloaded?-errno:0);
    if(!unloaded||errno!=EWOULDBLOCK)throw std::runtime_error("module generation lease");
   }
   // Module kallsyms names need their owner: every version exports the same
   // source names. Never resolve a duplicate by whichever row appeared last.
   {std::ifstream symbols("/proc/kallsyms");std::string line;
    while(std::getline(symbols,line)){std::istringstream row(line);unsigned long address;char kind;std::string name,owner;
     if(row>>std::hex>>address>>kind>>name>>owner){
      if(owner.size()>2&&owner.front()=='['&&owner.back()==']')addresses[owner.substr(1,owner.size()-2)+":"+name]=address;
     }}}
   auto module_readback=[&](unsigned id){
    const Version *version=nullptr;for(auto &v:versions)if(v.generation==id)version=&v;
    std::vector<std::string> target_names;
    if(version){std::ifstream manifest(version->manifest);std::string row,source,first,second;
     while(std::getline(manifest,row)){
      if(row.empty()||row[0]=='#')continue;
      std::istringstream fields(row);if(!(fields>>source>>first>>second))throw std::runtime_error("bad generation manifest");
      target_names.push_back(first);
     }
     if(target_names.size()!=selected.size())throw std::runtime_error("short generation manifest");}
    for(unsigned i=0;i<selected.size();++i){policy.request.address=sites[i];
     if(policy.call(3))throw std::runtime_error("module entry readback");
     unsigned long expected=0;bool matched=false;
     if(!id)matched=std::equal(baseline[i].begin(),baseline[i].end(),policy.request.bytes);
     else {
      if(!version)throw std::runtime_error("unknown module generation");
      expected=addresses.at(version->module+":"+target_names[i]);
      int displacement;memcpy(&displacement,policy.request.bytes+1,4);
      matched=policy.request.bytes[0]==0xe9&&policy.request.address+5+displacement==expected;
     }
     readback(-2,id,i,expected,matched);if(!matched)throw std::runtime_error("module target bytes");
    }bytes.flush();
   };
   auto select=[&](unsigned id,const std::string &label,unsigned mode=1){
    policy.request.from=policy.request.state;policy.request.to=id;policy.request.atomic=mode;
    int error=policy.call(1);record(label,error);
    if(error||policy.request.state!=int(id))throw std::runtime_error(label+": "+std::to_string(error));
    module_readback(id);
   };
   // Use both directions and all logical IDs, not merely rotating two slots.
   for(auto &v:versions){select(v.generation,"generation-forward");workload(v.generation);}
   for(auto it=versions.rbegin();it!=versions.rend();++it){select(it->generation,"generation-rollback");workload(it->generation);}
   auto &old=versions[0];auto &next=versions[1];
   policy.request.generation=old.generation;
   int active=policy.call(5);record("retire-active",active);
   if(active!=-EBUSY)throw std::runtime_error("retired active generation");
   // The workload owns its calls and readiness condition. The linker only
   // owns the journal and RT's supervised process subtree.
   if(argc>=9&&std::string(argv[8])!="-"){
    setenv("RT_NATIVE_MODULE",old.module.c_str(),1);
    setenv("RT_NATIVE_GENERATION",std::to_string(old.generation).c_str(),1);
    unlink("/tmp/rt-native-stop");work(argv[8],"module-held",true);
    select(next.generation,"leave-sleeping-generation");
    int blocked=-EBUSY;
    for(unsigned attempt=0;attempt<10&&blocked==-EBUSY;++attempt){blocked=policy.call(5);record("retire-sleeping-attempt",blocked);}
    record("retire-sleeping",blocked);
    if(blocked!=-EADDRINUSE)throw std::runtime_error("retirement ignored live module frame");
    std::ofstream("/tmp/rt-native-stop");auto result=workloads.jobs.join();
    bool ok=!result.getInteger("errno").value_or(-EIO);
    executions<<llvm::formatv("{0}\n",llvm::json::Value(std::move(result))).str();executions.flush();
    if(!ok)throw std::runtime_error("held module workload failed");
   }
   for(unsigned round=0;round<24;++round){
    // Alternate control order to limit drift; both use exactly the same set.
    for(unsigned sample=0;sample<2;++sample){unsigned mode=1+((round+sample)&1);
     select(old.generation,"scale-module",mode);select(next.generation,"scale-module",mode);}
   }
   // Retire, really unload, and reject a stale ID before moving to the next.
   select(0,"restore-before-retirement");
   for(auto &v:versions){
    policy.request.generation=v.generation;int retired=-EBUSY;
    for(unsigned attempt=0;attempt<100&&(retired==-EBUSY||retired==-EADDRINUSE);++attempt){retired=policy.call(5);record("retire-attempt-"+v.module,retired);if(retired==-EBUSY||retired==-EADDRINUSE)usleep(10000);}
    record("retire-"+v.module,retired);if(retired)throw std::runtime_error("module retirement: "+std::to_string(retired));
    btf__free(v.types);v.types=nullptr;
    int unloaded=syscall(SYS_delete_module,v.module.c_str(),O_NONBLOCK);int error=unloaded?-errno:0;
    record("unload-"+v.module,error);if(error)throw std::runtime_error("retired module unload");
    policy.request.from=0;policy.request.to=v.generation;int stale=policy.call(1);record("retired-id",stale);
    if(stale!=-ESTALE||policy.request.state)throw std::runtime_error("retired generation selected");
   }
  }
  if(source_module){
   int pinned=syscall(SYS_delete_module,initial_module.c_str(),O_NONBLOCK);record("pinned-source",pinned?-errno:0);
   if(!pinned||errno!=EWOULDBLOCK)throw std::runtime_error("source module lost journal lease");
   for(unsigned id:{1u,2u}){
    policy.request.generation=id;int retired=-EBUSY;
    for(unsigned attempt=0;attempt<100&&(retired==-EBUSY||retired==-EADDRINUSE);++attempt){retired=policy.call(5);record("retire-source-attempt",retired);}
    if(retired)throw std::runtime_error("source version retirement: "+std::to_string(retired));
    policy.request.from=0;policy.request.to=id;int stale=policy.call(1);record("retired-source-id",stale);
    if(stale!=-ESTALE)throw std::runtime_error("retired source version selected");
   }
   int unloaded=syscall(SYS_delete_module,initial_module.c_str(),O_NONBLOCK);record("unload-source",unloaded?-errno:0);
   if(unloaded)throw std::runtime_error("retired source module unload");
   btf__free(initial_types);
  }
  int rc=policy.call(2);record("close",rc);if(rc)throw std::runtime_error("native close");
  btf__free(types);return 0;
 }catch(const std::exception &e){std::cerr<<e.what()<<'\n';return 1;}
}
