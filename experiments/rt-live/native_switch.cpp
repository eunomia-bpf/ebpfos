// SPDX-License-Identifier: GPL-2.0-only
// Transport only: discover program indexes, submit one compiled-policy request.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/MemoryBuffer.h>
#include <fstream>
#include <cstdio>
#include <cstring>
#include <vector>
#include <string>
#include <algorithm>
#include <map>
#include <unistd.h>
#include <sched.h>
#include <time.h>
#include <signal.h>
#include <sys/wait.h>
#include "function_entries.h"
#include "function_entries_observe.h"
#include "../../tools/componentizer/idioms/field_authority.h"
struct Fields{const btf *types;ebpfos_field_authority *authority;};
static int fields(bpf_program*,bpf_prog_load_opts *options,long cookie){
 auto &f=*reinterpret_cast<Fields*>(cookie);options->prog_flags&=~BPF_F_SLEEPABLE;
 int rc=ebpfos_field_authority_prepare(f.types,options,f.authority);
 fprintf(stderr,"field-authority rc=%d functions=%u records=%u\n",rc,options->func_info_cnt,rc?0:options->ebpfos_field_access_cnt);
 std::ofstream out("/output/field-authority.csv",std::ios::app);
 for(unsigned i=0;!rc&&i<options->ebpfos_field_access_cnt;++i){auto &row=options->ebpfos_field_accesses[i];out<<row.func_info_idx<<','<<row.btf_id<<','<<row.offset<<','<<row.size<<'\n';}
 return rc;
}
struct Loaded{bpf_object *object=nullptr;int fd=-1;};
static std::vector<char> verifier(16<<20);
static Loaded open(const char *path,const char *target,Fields *f,const std::string &label){
 std::fill(verifier.begin(),verifier.end(),0);LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=verifier.data(),.kernel_log_size=verifier.size(),.kernel_log_level=4);
 Loaded out;out.object=bpf_object__open_file(path,&options);int rc=libbpf_get_error(out.object);
 if(!rc){if(f)f->types=bpf_object__btf(out.object);bpf_program *p;bpf_map *m;
  bpf_object__for_each_map(m,out.object)if(bpf_map__is_internal(m))bpf_map__set_map_flags(m,bpf_map__map_flags(m)&~BPF_F_MMAPABLE);
  bpf_object__for_each_program(p,out.object){if(target)rc=bpf_program__set_attach_target(p,0,target);else bpf_program__set_flags(p,BPF_F_SLEEPABLE);if(rc)break;}
  if(!rc)rc=bpf_object__load(out.object);
  if(!rc)out.fd=bpf_program__fd(bpf_object__next_program(out.object,nullptr));
 }
 std::ofstream("/output/"+label+".verifier")<<verifier.data();std::ofstream("/output/"+label+".json")<<"{\"rc\":"<<rc<<"}\n";fprintf(stderr,"%s load %d\n",label.c_str(),rc);return out;
}
static std::map<std::pair<unsigned,std::string>,__u64> resolved;
static int shared_starts=-1,shared_records=-1;
static void exports(Loaded &loaded,const char *label,std::ofstream &out){
 bpf_prog_info counts{};unsigned size=sizeof(counts);
 if(bpf_obj_get_info_by_fd(loaded.fd,&counts,&size))return;
 std::vector<bpf_func_info> functions(counts.nr_func_info);
 std::vector<__u64> addresses(counts.nr_jited_ksyms);
 std::vector<unsigned> lengths(counts.nr_jited_func_lens);
 std::vector<char> instructions(counts.xlated_prog_len);
 std::vector<char> machine(counts.jited_prog_len);
 bpf_prog_info info{};info.nr_func_info=functions.size();info.func_info=(__u64)functions.data();info.func_info_rec_size=sizeof(bpf_func_info);
 info.nr_jited_ksyms=addresses.size();info.jited_ksyms=(__u64)addresses.data();info.nr_jited_func_lens=lengths.size();info.jited_func_lens=(__u64)lengths.data();size=sizeof(info);
 info.xlated_prog_len=instructions.size();info.xlated_prog_insns=(__u64)instructions.data();
 info.jited_prog_len=machine.size();info.jited_prog_insns=(__u64)machine.data();
 if(bpf_obj_get_info_by_fd(loaded.fd,&info,&size))return;
 std::ofstream("/output/"+std::string(label)+".xlated",std::ios::binary).write(instructions.data(),std::min(size_t(info.xlated_prog_len),instructions.size()));
 std::ofstream("/output/"+std::string(label)+".jited",std::ios::binary).write(machine.data(),std::min(size_t(info.jited_prog_len),machine.size()));
 for(unsigned i=0;i<functions.size()&&i<addresses.size()&&i<lengths.size();++i){
  auto *type=btf__type_by_id(bpf_object__btf(loaded.object),functions[i].type_id);
  if(type)resolved[{unsigned(atoi(label)),btf__name_by_offset(bpf_object__btf(loaded.object),type->name_off)}]=addresses[i];
  if(type)out<<label<<','<<btf__name_by_offset(bpf_object__btf(loaded.object),type->name_off)<<','<<functions[i].type_id<<','<<addresses[i]<<','<<lengths[i]<<'\n';
 }
}
struct Observer{std::vector<bpf_link*> links;std::vector<std::pair<std::string,unsigned>> programs;std::string name;unsigned slot;};
static std::vector<Observer> observers;
static int observe(const char *path,int target,const std::string &name,unsigned slot,int &shared,bool differential,unsigned result_bits){
 std::fill(verifier.begin(),verifier.end(),0);LIBBPF_OPTS(bpf_object_open_opts,o,.kernel_log_buf=verifier.data(),.kernel_log_size=verifier.size(),.kernel_log_level=1);
 auto *object=bpf_object__open_file(path,&o);int rc=libbpf_get_error(object);if(rc)return rc;
 auto *samples=bpf_object__find_map_by_name(object,"samples");if(shared>=0)rc=bpf_map__reuse_fd(samples,shared);
 auto *starts=bpf_object__find_map_by_name(object,"starts");if(starts && shared_starts>=0)rc=bpf_map__reuse_fd(starts,shared_starts);
 auto *records=bpf_object__find_map_by_name(object,"records");if(records && shared_records>=0)rc=bpf_map__reuse_fd(records,shared_records);
 rt_observer_config config{slot,result_bits,unsigned(differential)};bool configured=false;
 bpf_map *m;bpf_object__for_each_map(m,object){size_t size=0;auto *data=bpf_map__initial_value(m,&size);
  if(bpf_map__is_internal(m)&&data&&size==sizeof(config)){rc=bpf_map__set_initial_value(m,&config,size);configured=true;}}
 if(!configured)rc=-22;
 bpf_program *p;bpf_object__for_each_program(p,object){rc=bpf_program__set_attach_target(p,target,name.c_str());if(rc)break;}
 if(!rc)rc=bpf_object__load(object);
 Observer saved{{},{},name,slot};
 if(!rc)bpf_object__for_each_program(p,object){auto *link=bpf_program__attach(p);rc=libbpf_get_error(link);if(rc)break;saved.links.push_back(link);}
 std::ofstream("/output/observe-"+std::to_string(slot)+".verifier")<<verifier.data();fprintf(stderr,"observe %u %s %d\n",slot,name.c_str(),rc);
 if(rc){for(auto *link:saved.links)bpf_link__destroy(link);bpf_object__close(object);return rc;}
 if(shared<0)shared=dup(bpf_map__fd(samples));if(starts && shared_starts<0)shared_starts=dup(bpf_map__fd(starts));if(records && shared_records<0)shared_records=dup(bpf_map__fd(records));
 bpf_object__for_each_program(p,object){bpf_prog_info info{};unsigned size=sizeof(info);if(!bpf_obj_get_info_by_fd(bpf_program__fd(p),&info,&size))saved.programs.push_back({bpf_program__name(p),info.id});}
 // Kernel links own the observer programs and their maps. Keep the links,
 // not every userspace object/map/BTF descriptor, across the workload.
 bpf_object__close(object);observers.push_back(std::move(saved));return 0;
}
static void detach(){
 std::ofstream misses("/output/observer-misses.csv");misses<<"function,slot,program,recursion_misses\n";
 for(auto &o:observers){
  for(auto &program:o.programs){int fd=bpf_prog_get_fd_by_id(program.second);if(fd<0)continue;
   bpf_prog_info info{};unsigned size=sizeof(info);if(!bpf_obj_get_info_by_fd(fd,&info,&size))misses<<o.name<<','<<o.slot<<','<<program.first<<','<<info.recursion_misses<<'\n';close(fd);}
  for(auto *link:o.links)bpf_link__destroy(link);
 }
 observers.clear();if(shared_starts>=0){close(shared_starts);shared_starts=-1;}
}
static int request(Loaded &manager,rt_entry_request &r,std::ofstream &journal,const char *label){
 unsigned key=0;int map=bpf_object__find_map_fd_by_name(manager.object,"requests");
 if(bpf_map_update_elem(map,&key,&r,BPF_ANY))return -1;
 LIBBPF_OPTS(bpf_test_run_opts,options);int rc=bpf_prog_test_run_opts(manager.fd,&options);
 if(!rc)rc=bpf_map_lookup_elem(map,&key,&r);
 journal<<label<<','<<rc<<','<<r.result<<','<<r.state<<','<<r.recovery<<','<<r.descriptor<<'\n';journal.flush();
 if(!rc&&!r.result&&(r.operation==1||r.operation==4)){
  std::ofstream("/output/active-count.next")<<(r.state>0?r.count:0)<<'\n';
  if(rename("/output/active-count.next","/output/active-count"))return -1;
 }
 return rc?rc:r.result;
}
static pid_t workload_child=-1;
static bool workload_reaped=false;
static int workload_status=0;
static int workload(unsigned rounds,std::ofstream &output){
 int failures=0;for(unsigned i=0;i<rounds;++i){
  if(workload_child>0 && !workload_reaped && waitpid(workload_child,&workload_status,WNOHANG)==workload_child){workload_reaped=true;return failures+1;}
  if(workload_reaped)return failures+1;
  timespec value{};int rc=sched_rr_get_interval(0,&value);output<<i<<','<<rc<<','<<value.tv_sec<<','<<value.tv_nsec<<'\n';failures+=rc!=0;usleep(1000);}return failures;
}
int main(int argc,char **argv){
 // Observation is optional instrumentation, outside the direct binding.
 const char *observe_setting=std::getenv("RT_OBSERVE_CALLS");
 const bool observe_calls=observe_setting && !std::strcmp(observe_setting,"1");
 if(argc!=7)return 2;bool native=!strcmp(argv[6],"native"),inject_failure=!strcmp(argv[6],"failure"),prepare_only=!strcmp(argv[6],"prepare"),dump_only=!strcmp(argv[6],"dump"),inspect_only=!strcmp(argv[6],"inspect");
 auto input=llvm::MemoryBuffer::getFile(argv[3]);if(!input)return 3;auto parsed=llvm::json::parse((*input)->getBuffer());if(!parsed)return 3;
 auto *root=parsed->getAsObject();auto *cells=root?root->getArray("entries"):nullptr;if(!cells||cells->empty()||cells->size()>RT_ENTRY_CAPACITY)return 3;
 std::vector<std::string> names;for(auto &row:*cells){auto *o=row.getAsObject();if(!o||!o->getString("function"))return 3;names.push_back(o->getString("function")->str());}
 Loaded first,second,manager;Fields f{};rt_entry_request r{};r.count=cells->size();int handler=-1,errors=0;
 std::ofstream journal("/output/journal.csv");journal<<"step,transport_rc,result,active_version,recovery,descriptor\n";
 if(!native){
  if(ebpfos_field_authority_open(argv[2],&f.authority))return 4;
  LIBBPF_OPTS(libbpf_prog_handler_opts,h,.cookie=reinterpret_cast<long>(&f),.prog_prepare_load_fn=fields);
  handler=libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_TRACING,BPF_TRACE_REPLACE,&h);if(handler<0)return 4;
  first=open(argv[1],names[0].c_str(),&f,"first");second=open(argv[1],names[0].c_str(),&f,"second");libbpf_unregister_prog_handler(handler);
  if(first.fd<0||second.fd<0)return 5;
  std::ofstream exported("/output/exports.csv");exported<<"version,function,btf_id,address,jit_bytes\n";
  exports(first,"1",exported);exports(second,"2",exported);exported.close();
  if(dump_only){
   bpf_object__close(second.object);bpf_object__close(first.object);
   ebpfos_field_authority_close(f.authority);return 0;
  }
  manager=open(argv[4],nullptr,nullptr,"manager");if(manager.fd<0)return 6;
  r.first=first.fd;r.second=second.fd;
  btf *running_types=prepare_only?btf__parse("/sys/kernel/btf/vmlinux",nullptr):nullptr;
  if(prepare_only&&libbpf_get_error(running_types))return 6;
  for(unsigned i=0;i<cells->size();++i){auto *row=(*cells)[i].getAsObject();
   int id=prepare_only?btf__find_by_name_kind(running_types,names[i].c_str(),BTF_KIND_FUNC):*row->getInteger("native_btf_id");
   if(id<=0){btf__free(running_types);return 6;}
   r.entries[i].native_function=id;r.entries[i].compiled_function=btf__find_by_name_kind(bpf_object__btf(first.object),names[i].c_str(),BTF_KIND_FUNC);}
  btf__free(running_types);
  if(inspect_only){
   // Report the existing cold contract for every requested export. These
   // unpublished journals never switch an entry; the caller can submit the
   // complete eligible selection through the normal atomic batch afterwards.
   std::ofstream eligibility("/output/entry-eligibility.csv");
   eligibility<<"function,cold_rc,state,descriptor,close_rc,closed\n";
   const auto requested=r;
   for(unsigned i=0;i<names.size();++i){
    r=requested;r.count=1;r.entries[0]=requested.entries[i];r.operation=0;
    int cold=request(manager,r,journal,"inspect-open");
    int state=r.state,descriptor=r.descriptor,closed=-1;
    if(!cold){
     errors+=state!=0||descriptor<0;
     r.operation=3;closed=request(manager,r,journal,"inspect-close");
     errors+=closed!=0||r.state!=-1||r.descriptor!=-1;
    }else errors+=state!=-1||descriptor!=-1;
    eligibility<<names[i]<<','<<cold<<','<<state<<','<<descriptor<<','<<closed<<','
               <<(!cold&&!closed&&r.state==-1&&r.descriptor==-1)<<'\n';
    if(errors)break;
   }
   bpf_object__close(manager.object);bpf_object__close(second.object);bpf_object__close(first.object);
   ebpfos_field_authority_close(f.authority);return errors?9:0;
  }
  // Failed preparation must leave the entire original set untouched.
  auto last=r.count-1;auto saved=r.entries[last].compiled_function;r.entries[last].compiled_function=0;
  int bad=request(manager,r,journal,"invalid-function");if(bad>=0||r.state!=-1||r.descriptor>=0)return 7;r.entries[last].compiled_function=saved;
  // Publication is set-wide. A cold refusal leaves every native entry
  // untouched; eligibility reporting never publishes a smaller hidden set.
  if(request(manager,r,journal,"open")){
   fprintf(stderr,"component-open-refused count=%u; no entries published\n",r.count);
   return 8;
  }
  if(prepare_only){
   /* Check the ordinary journal and ABI/context contracts without publishing
    * any entry, attaching observers or executing a source replacement. */
   if(r.state!=0)return 8;
   r.operation=3;int rc=request(manager,r,journal,"close-prepared-set");
   bpf_object__close(manager.object);bpf_object__close(second.object);bpf_object__close(first.object);
   ebpfos_field_authority_close(f.authority);return rc?8:0;
  }
 }
 int samples=-1;unsigned observed=0;
 if(observe_calls)for(unsigned i=0;i<names.size();++i){bool differential=false;unsigned bits=0;
  for(auto &item:*cells){auto *row=item.getAsObject();if(row->getString("function")==names[i]){
   differential=row->getBoolean("scalar_differential").value_or(false);bits=row->getInteger("result_bits").value_or(0);break;}}
  if(!observe(argv[5],native?0:first.fd,names[i],i,samples,differential,bits))++observed;
  if(!native && !observe(argv[5],second.fd,names[i],RT_ENTRY_CAPACITY+i,samples,differential,bits))++observed;
 }
 std::ofstream values("/output/interval.csv");values<<"call,rc,seconds,nanoseconds\n";
 pid_t child=fork();workload_child=child;if(!child){setpgid(0,0);execl("/bin/busybox","busybox","sh","-c","while [ ! -e /output/rt-stop ]; do /bin/busybox sh /workload || exit $?; done",(char*)nullptr);_exit(127);}
 bool failed=false,failure_requested=false,expected_failure=false;
 std::ofstream entry_code("/output/entry-code.csv");entry_code<<"version,function,kind,rc,address,first,second\n";
 auto snapshot=[&](unsigned version,bool include_jit){
  for(auto &item:*cells){auto *row=item.getAsObject();auto name=row->getString("function")->str();
   r.operation=5;r.probe_address=*row->getInteger("trace_address");
   int rc=request(manager,r,journal,"entry-bytes");errors+=rc!=0;
   entry_code<<version<<','<<name<<",native,"<<rc<<','<<r.probe_address<<','<<r.probe_first<<','<<r.probe_second<<'\n';
   if(include_jit){r.probe_address=resolved[{version,name}];rc=request(manager,r,journal,"jit-bytes");errors+=rc!=0;
    entry_code<<version<<','<<name<<",jit,"<<rc<<','<<r.probe_address<<','<<r.probe_first<<','<<r.probe_second<<'\n';}
  }
 };
 if(!native)snapshot(0,false);
 auto cancel=[&](const char *label){if(!native){r.operation=4;errors+=request(manager,r,journal,label)!=0;}};
 auto phase=[&](){int status=workload(2000,values);if(status){
  expected_failure=failure_requested&&workload_reaped&&WIFSIGNALED(workload_status)&&WTERMSIG(workload_status)==SIGTERM;
  if(!expected_failure)errors+=status;failed=true;cancel("workload-failed-rollback");}};
 if(!native){r.operation=1;r.from=0;r.to=1;
  if(request(manager,r,journal,"native-to-first")){++errors;failed=true;cancel("activation-failed-rollback");}
  bpf_object__close(first.object);first.object=nullptr;bpf_object__close(second.object);second.object=nullptr;
 }
 if(!failed&&!native)snapshot(1,true);
 if(!failed)phase();
 if(!failed && !native){r.operation=1;r.from=0;r.to=2;errors+=request(manager,r,journal,"stale-from")!=-116;
  r.from=1;r.to=2;if(request(manager,r,journal,"first-to-second")){++errors;failed=true;cancel("activation-failed-rollback");}}
 if(!failed&&!native)snapshot(2,true);
 if(!failed && inject_failure){int rc=kill(-child,SIGTERM);errors+=rc!=0;failure_requested=!rc;}
 if(!failed)phase();
 if(!failed && !native){cancel("cancel-whole-set");r.operation=1;r.from=0;r.to=1;
  if(request(manager,r,journal,"reactivate-first")){++errors;failed=true;cancel("activation-failed-rollback");}}
 if(!failed)phase();
 if(!native){r.operation=1;r.from=r.state;r.to=0;errors+=request(manager,r,journal,"rollback-native")!=0;}
 // Snapshot after detaching observers. Ordinary bindings add no counter.
 detach();std::ofstream timings("/output/timing.csv");timings<<"function,version,cpu,entries,exits,total,unpaired,migrated,switched,entry_lost,omitted,recorded,record_omitted,sample,ns\n";
 if(samples>=0){
  int cpus=libbpf_num_possible_cpus();std::vector<rt_cell_samples> data(cpus);
  for(unsigned version=0;version<(native?1u:2u);++version)for(unsigned i=0;i<names.size();++i){
   unsigned key=version*RT_ENTRY_CAPACITY+i;
   if(bpf_map_lookup_elem(samples,&key,data.data()))continue;
   for(int cpu=0;cpu<cpus;++cpu){auto &d=data[cpu];
    auto prefix=[&](){timings<<names[i]<<','<<(native?0:version+1)<<','<<cpu<<','<<d.entries<<','<<d.exits<<','<<d.total<<','<<d.unpaired<<','<<d.migrated<<','<<d.switched<<','<<d.entry_lost<<','<<d.omitted<<','<<d.recorded<<','<<d.record_omitted<<',';};
    if(!d.count){prefix();timings<<",\n";}
    for(unsigned j=0;j<std::min(d.count,unsigned(RT_CELL_TIMING_SAMPLES));++j){prefix();timings<<j<<','<<d.duration[j]<<'\n';}
   }
  }close(samples);
 }
 if(shared_records>=0){
  std::ofstream record_file("/output/records.csv");record_file<<"slot,cpu,arguments_count,result_status,arg0,arg1,arg2,arg3,arg4,result,duration,argument_status\n";
  rt_record_key previous{},next{};bool have=false;rt_scalar_event event{};
  while(!bpf_map_get_next_key(shared_records,have?&previous:nullptr,&next)){
   if(!bpf_map_lookup_elem(shared_records,&next,&event)){
    record_file<<event.slot<<','<<event.cpu<<','<<event.arguments_count<<','<<event.result_status;
    for(auto value:event.arguments)record_file<<','<<value;
    record_file<<','<<event.result<<','<<event.duration<<','<<event.argument_status<<'\n';
   }previous=next;have=true;
  }
  close(shared_records);shared_records=-1;
 }
 // Inspect the unobserved direct entries through the stock nofault read
 // helper, not a second kernel text interface. Source observers are gone.
 if(!native && !failed){
  for(unsigned version: {1u,2u}){
   r.operation=1;r.from=version==1?0:1;r.to=version;
   errors+=request(manager,r,journal,"unobserved-switch")!=0;
   snapshot(version,true);
  }
  r.operation=1;r.from=2;r.to=0;errors+=request(manager,r,journal,"unobserved-rollback")!=0;
 }
 if(!native){snapshot(0,false);r.operation=3;errors+=request(manager,r,journal,"close")!=0;}
 std::ofstream("/output/rt-stop")<<"stop\n";
 if(!workload_reaped){waitpid(child,&workload_status,0);workload_reaped=true;}errors+=workload_status!=0&&!expected_failure;
 if(inject_failure)errors+=!expected_failure;
 std::ofstream("/output/summary.json")<<"{\"native\":"<<(native?"true":"false")<<",\"injected_failure\":"<<(inject_failure?"true":"false")<<",\"cells\":"<<names.size()<<",\"observers\":"<<observed<<",\"expected_failure\":"<<(expected_failure?"true":"false")<<",\"errors\":"<<errors<<"}\n";
 if(manager.object)bpf_object__close(manager.object);if(first.object)bpf_object__close(first.object);if(second.object)bpf_object__close(second.object);if(f.authority)ebpfos_field_authority_close(f.authority);return errors?1:0;
}
