// SPDX-License-Identifier: GPL-2.0-only
// Cold on-demand symbol linking. Ordinary source calls execute no controller.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/MemoryBuffer.h>
#include <fstream>
#include <vector>
#include <string>
#include <cstring>
#include <unistd.h>
#include <sys/wait.h>
#include <signal.h>
#include "entry_readback.h"
#include "tools/componentizer/idioms/field_authority.h"
static std::ofstream entry_bytes;
struct Fields {const btf *types;ebpfos_field_authority *authority;};
static int fields(bpf_program *,bpf_prog_load_opts *opts,long cookie){
 auto &f=*reinterpret_cast<Fields*>(cookie);opts->prog_flags&=~BPF_F_SLEEPABLE;
 return ebpfos_field_authority_prepare(f.types,opts,f.authority);
}
struct Loaded {bpf_object *object=nullptr;int fd=-1,rc=-1;};
static Loaded load(const char *path,const char *target,const char *table,const std::string &prefix){
 Fields f{};Loaded out;int handler=-1;std::vector<char> log(16<<20);
 if(table){out.rc=ebpfos_field_authority_open(table,&f.authority);if(out.rc)return out;
  LIBBPF_OPTS(libbpf_prog_handler_opts,h,.cookie=reinterpret_cast<long>(&f),.prog_prepare_load_fn=fields);
  handler=libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_TRACING,BPF_TRACE_REPLACE,&h);
  if(handler<0){out.rc=handler;ebpfos_field_authority_close(f.authority);return out;}}
 LIBBPF_OPTS(bpf_object_open_opts,o,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=2);
 out.object=bpf_object__open_file(path,&o);out.rc=libbpf_get_error(out.object);
 if(!out.rc){f.types=bpf_object__btf(out.object);bpf_program *p;bpf_map *m;
  bpf_object__for_each_map(m,out.object)if(bpf_map__is_internal(m))bpf_map__set_map_flags(m,bpf_map__map_flags(m)&~BPF_F_MMAPABLE);
  bpf_object__for_each_program(p,out.object){if(target)out.rc=bpf_program__set_attach_target(p,0,target);else bpf_program__set_flags(p,BPF_F_SLEEPABLE);if(out.rc)break;}
  if(!out.rc)out.rc=bpf_object__load(out.object);
  if(!out.rc)out.fd=bpf_program__fd(bpf_object__next_program(out.object,nullptr));
 }
 std::ofstream(prefix+".verifier")<<log.data();if(handler>=0)libbpf_unregister_prog_handler(handler);ebpfos_field_authority_close(f.authority);return out;
}
static void close(Loaded &p){if(p.object&&!libbpf_get_error(p.object))bpf_object__close(p.object);p={};}
static int request(Loaded &manager,rt_entry_request &r,std::ofstream &journal,const std::string &step){
 unsigned key=0;int map=bpf_object__find_map_fd_by_name(manager.object,"requests");
 if(bpf_map_update_elem(map,&key,&r,BPF_ANY))return -1;
 LIBBPF_OPTS(bpf_test_run_opts,o);int rc=bpf_prog_test_run_opts(manager.fd,&o);
 if(!rc)rc=bpf_map_lookup_elem(map,&key,&r);
 journal<<step<<','<<rc<<','<<r.result<<','<<r.state<<','<<r.descriptor<<','<<r.recovery<<'\n';journal.flush();return rc?rc:r.result;
}
static unsigned long long target(Loaded &p,unsigned id,const std::string &prefix){
 bpf_prog_info counts{};unsigned size=sizeof(counts);if(bpf_obj_get_info_by_fd(p.fd,&counts,&size))return 0;
 std::vector<bpf_func_info> functions(counts.nr_func_info);std::vector<__u64> addresses(counts.nr_jited_ksyms);std::vector<char> jit(counts.jited_prog_len);
 bpf_prog_info info{};info.nr_func_info=functions.size();info.func_info_rec_size=sizeof(bpf_func_info);info.func_info=(__u64)functions.data();info.nr_jited_ksyms=addresses.size();info.jited_ksyms=(__u64)addresses.data();info.jited_prog_len=jit.size();info.jited_prog_insns=(__u64)jit.data();size=sizeof(info);
 if(bpf_obj_get_info_by_fd(p.fd,&info,&size))return 0;
 std::ofstream(prefix+".jit",std::ios::binary).write(jit.data(),jit.size());
 for(unsigned i=0;i<functions.size()&&i<addresses.size();++i)if(functions[i].type_id==id)return addresses[i];return 0;
}
struct Candidate {std::string name,module;Loaded first,second;ebpfos_function_entry entry;unsigned long long ip,first_target,second_target,before[2];bool linked=false;};
static bool code(Loaded &manager,rt_entry_request &r,std::ofstream &journal,Candidate &c,int version){
 r.operation=5;r.probe_address=c.ip;if(request(manager,r,journal,"code-"+c.name)||r.probe_result)return false;
 unsigned long long words[]={r.probe_first,r.probe_second};bool matched;unsigned long long target=0;
 if(!version)matched=!memcmp(words,c.before,sizeof(words));
 else {auto *bytes=reinterpret_cast<unsigned char*>(words);int displacement;memcpy(&displacement,bytes+1,4);target=version==1?c.first_target:c.second_target;matched=bytes[0]==0xe9&&c.ip+5+(long long)displacement==target;}
 entry_bytes<<c.name<<','<<version<<','<<c.ip<<','<<words[0]<<','<<words[1]<<','<<target<<','<<matched<<'\n';entry_bytes.flush();return matched;
}
int main(int argc,char **argv){
 entry_bytes.open("/output/entry-bytes.csv");entry_bytes<<"function,version,trace_address,word0,word1,target,matched\n";
 if(argc!=4)return 2;bool native=!strcmp(argv[3],"native"),failure=!strcmp(argv[3],"failure");
 auto input=llvm::MemoryBuffer::getFile(argv[1]);if(!input)return 2;auto parsed=llvm::json::parse((*input)->getBuffer());if(!parsed||!parsed->getAsArray())return 2;
 auto *types=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(types))return 2;
 std::ofstream journal("/output/journal.csv");journal<<"step,transport_rc,result,active_version,descriptor,recovery\n";
 std::ofstream outcomes("/output/functions.csv");outcomes<<"module,function,load_first,load_second,cold_link,eligible,linked,per_call_median_ns,per_call_tail_ns\n";
 Loaded manager;rt_entry_request r{};std::vector<Candidate> ready;int errors=0;
 if(!native){manager=load(argv[2],nullptr,nullptr,"/output/manager");if(manager.fd<0)return 3;
  for(auto &item:*parsed->getAsArray()){
   auto *row=item.getAsObject();if(!row||row->getString("status")!="emitted")continue;
   Candidate c{};c.name=row->getString("function")->str();c.module=row->getString("module")->str();auto object=row->getString("object")->str(),table=row->getString("fields")->str();std::string prefix="/output/"+c.name;
   c.first=load(object.c_str(),c.name.c_str(),table.c_str(),prefix+"-first");c.second=load(object.c_str(),c.name.c_str(),table.c_str(),prefix+"-second");
   int rc=c.first.rc?c.first.rc:c.second.rc;
   if(!rc){int nid=btf__find_by_name_kind(types,c.name.c_str(),BTF_KIND_FUNC),id=btf__find_by_name_kind(bpf_object__btf(c.first.object),c.name.c_str(),BTF_KIND_FUNC);
    if(nid<=0||id<=0)rc=-2;else{c.entry={unsigned(nid),unsigned(id),unsigned(c.first.fd),unsigned(c.second.fd)};r={};r.count=1;r.entries[0]=c.entry;
     rc=request(manager,r,journal,"resolve-"+c.name);
     if(!rc){c.first_target=target(c.first,id,prefix+"-first");c.second_target=target(c.second,id,prefix+"-second");r.operation=3;rc=request(manager,r,journal,"release-cold-"+c.name);if(!c.first_target||!c.second_target)rc=-2;}
    }
   }
   outcomes<<c.module<<','<<c.name<<','<<c.first.rc<<','<<c.second.rc<<','<<rc<<','<<(!rc)<<",0,,\n";outcomes.flush();
   if(rc){close(c.first);close(c.second);continue;}
   auto *site=row->getObject("site");if(!site||!site->getInteger("trace_address"))return 3;c.ip=*site->getInteger("trace_address");ready.push_back(c);
  }
  if(ready.empty()||ready.size()>RT_ENTRY_CAPACITY)return 4;
  r={};r.count=ready.size();for(unsigned i=0;i<ready.size();++i)r.entries[i]=ready[i].entry;
  // A malformed last export must publish nothing, including earlier exports.
  unsigned saved=r.entries[r.count-1].compiled_function;r.entries[r.count-1].compiled_function=0;
  if(request(manager,r,journal,"invalid-wave")>=0||r.state!=-1||r.descriptor>=0)return 5;r.entries[r.count-1].compiled_function=saved;
  if(request(manager,r,journal,"open-wave"))return 5;
  for(auto &c:ready){r.operation=5;r.probe_address=c.ip;if(request(manager,r,journal,"before-"+c.name)||r.probe_result)return 5;c.before[0]=r.probe_first;c.before[1]=r.probe_second;}
 }
 btf__free(types);
 pid_t child=fork();if(!child){setpgid(0,0);execl("/bin/busybox","busybox","sh","-c","/bin/busybox sh /workload > /output/workload.log 2>&1",(char*)nullptr);_exit(127);}
 auto switch_to=[&](unsigned from,unsigned to,const char *step){r.operation=1;r.from=from;r.to=to;int rc=request(manager,r,journal,step);errors+=rc!=0;return rc;};
 if(!native){if(switch_to(0,1,"link-new-symbols")){r.operation=4;request(manager,r,journal,"activation-failure-rollback");kill(-child,SIGTERM);}else for(auto &c:ready){c.linked=code(manager,r,journal,c,1);errors+=!c.linked;}}
 // Existing Linux callers run the workload; no diagnostic function root runs.
 // The second version and rollback use the same cold direct-binding protocol.
 if(!native&&!errors){if(!switch_to(1,2,"update-wave"))for(auto &c:ready)errors+=!code(manager,r,journal,c,2);}
 if(failure)kill(-child,SIGTERM);
 int status=0;waitpid(child,&status,0);bool workload_ok=WIFEXITED(status)&&!WEXITSTATUS(status);
 if(!native){r.operation=4;errors+=request(manager,r,journal,workload_ok?"restore-native":"workload-failure-rollback")!=0;
  for(auto &c:ready)errors+=!code(manager,r,journal,c,0);
  r.operation=3;errors+=request(manager,r,journal,"close-wave")!=0;
 }
 std::ofstream linked("/output/linked.csv");linked<<"module,function,linked,first_target,second_target,trace_address\n";
 unsigned linked_count=0;for(auto &c:ready)linked_count+=c.linked;
 for(auto &c:ready)linked<<c.module<<','<<c.name<<','<<c.linked<<','<<c.first_target<<','<<c.second_target<<','<<c.ip<<'\n';
 std::ofstream("/output/summary.json")<<"{\"linked_in_place\":"<<linked_count<<",\"kernel_sched\":"<<linked_count<<",\"errors\":"<<errors<<",\"workload_ok\":"<<(workload_ok?"true":"false")<<",\"injected_failure\":"<<(failure?"true":"false")<<",\"new_timing_samples\":0}\n";
 for(auto &c:ready){close(c.first);close(c.second);}close(manager);return errors||(!failure&&!workload_ok)?1:0;
}
