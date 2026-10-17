// SPDX-License-Identifier: GPL-2.0-only
#define AGENT_CONTROLLER_MAIN existing_agent_main
#include "../controller.cpp"
#undef AGENT_CONTROLLER_MAIN
#include "observe.h"
struct SpanWatch {bpf_object *object=nullptr;std::vector<bpf_link*> links;};
static int span_attach(SpanWatch &w,int fd,const std::string &name){
 w.object=bpf_object__open_file("/observe.o",nullptr);int rc=libbpf_get_error(w.object);if(rc){w.object=nullptr;return rc;}
 bpf_program *p;bpf_object__for_each_program(p,w.object)if(!rc)rc=bpf_program__set_attach_target(p,fd,name.c_str());if(!rc)rc=bpf_object__load(w.object);
 if(!rc)bpf_object__for_each_program(p,w.object){auto *link=bpf_program__attach(p);rc=libbpf_get_error(link);if(rc)break;w.links.push_back(link);}return rc;
}
static void span_enable(SpanWatch &w,unsigned value){if(!w.object)return;unsigned zero=0;bpf_map_update_elem(bpf_object__find_map_fd_by_name(w.object,"enabled"),&zero,&value,BPF_ANY);}
static void span_dump(SpanWatch &w,std::ofstream &values,std::ofstream &counts,const std::string &form,int copy,unsigned window){
 if(!w.object)return;unsigned cpus=libbpf_num_possible_cpus();std::vector<span_bucket> b(cpus);std::vector<span_counters> c(cpus);unsigned zero=0;
 if(bpf_map_lookup_elem(bpf_object__find_map_fd_by_name(w.object,"counters"),&zero,c.data()))_exit(61);
 for(unsigned cpu=0;cpu<cpus;++cpu)counts<<form<<','<<copy<<','<<window<<','<<cpu<<','<<c[cpu].entries<<','<<c[cpu].exits<<','<<c[cpu].entry_lost<<','<<c[cpu].unpaired<<','<<c[cpu].migrated<<','<<c[cpu].switched<<'\n';
 std::fill(c.begin(),c.end(),span_counters{});if(bpf_map_update_elem(bpf_object__find_map_fd_by_name(w.object,"counters"),&zero,c.data(),BPF_ANY))_exit(62);
 for(unsigned state=0;state<SPAN_STATES;++state){
  if(bpf_map_lookup_elem(bpf_object__find_map_fd_by_name(w.object,"buckets"),&state,b.data()))_exit(63);
  for(unsigned cpu=0;cpu<cpus;++cpu)for(unsigned i=0;i<b[cpu].count;++i)values<<form<<','<<copy<<','<<window<<','<<state<<','<<cpu<<','<<i<<','<<b[cpu].total<<','<<b[cpu].omitted<<','<<b[cpu].ns[i]<<'\n';
  std::fill(b.begin(),b.end(),span_bucket{});if(bpf_map_update_elem(bpf_object__find_map_fd_by_name(w.object,"buckets"),&state,b.data(),BPF_ANY))_exit(64);
 }
}
static void span_detach(SpanWatch &w,std::ofstream &misses,const std::string &form,int copy){
 if(!w.object)return;bpf_program *p;bpf_object__for_each_program(p,w.object){bpf_prog_info i{};unsigned size=sizeof(i);if(!bpf_obj_get_info_by_fd(bpf_program__fd(p),&i,&size))misses<<form<<','<<copy<<','<<i.id<<','<<i.recursion_misses<<'\n';}
 for(auto *link:w.links)bpf_link__destroy(link);bpf_object__close(w.object);w={};
}
static int spans_experiment(bool observed){
 alarm(180);if(getpid()!=1)return 11;int errors=0;
 std::ofstream checks("/output/checks.csv"),journal("/output/journal.csv"),bytes("/output/entry-bytes.csv"),samples("/output/workload.csv"),values("/output/spans.csv"),counts("/output/exclusions.csv"),loads("/output/loads.csv"),misses("/output/observer-misses.csv");
 checks<<"check,actual,expected,passed\n";journal<<"step,transport_rc,result,state,descriptor,recovery\n";bytes<<"phase,module,function,version,address,word0,word1,target,matched,binding_dump\n";loads<<"form,copy,load_rc,watch_rc\n";samples<<"form,copy,window,pairs,duration_ns,content_errors,vmas\n";values<<"form,copy,window,state,cpu,sample,total,omitted,duration_ns\n";counts<<"form,copy,window,cpu,entries,exits,entry_lost,unpaired,migrated,switched\n";misses<<"form,copy,program_id,recursion_misses\n";
 auto check=[&](const char *name,int actual,int expected){checks<<name<<','<<actual<<','<<expected<<','<<(actual==expected)<<'\n';checks.flush();if(actual!=expected)++errors;};
 const std::string name="is_mergeable_anon_vma";SpanWatch native_watch;if(observed){int rc=span_attach(native_watch,0,name);check("native observer attaches",rc,0);if(rc)return 2;}
 auto arena=::arena();
 auto measure=[&](SpanWatch &watch,const std::string &form,int copy){
  for(unsigned window=0;window<5;++window){unsigned pairs=2000;int bad=0;
   span_enable(watch,1);auto begin=ticks();for(unsigned i=0;i<pairs;++i)if(mprotect(arena.p+arena.page,arena.page,PROT_READ)||mprotect(arena.p+arena.page,arena.page,PROT_READ|PROT_WRITE)||arena.p[0]!=17||arena.p[arena.page]!=29||arena.p[2*arena.page]!=43){bad=1;break;}auto elapsed=ticks()-begin;span_enable(watch,0);
   check("ordinary pair and content",bad,0);int vmas=mapping_count(arena.p,arena.page);check("original behavior retained",vmas,1);samples<<form<<','<<copy<<','<<window<<','<<pairs<<','<<elapsed<<','<<bad<<','<<vmas<<'\n';span_dump(watch,values,counts,form,copy,window);
  }
 };
 auto *native=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(native))return 3;
 int nid=btf__find_by_name_kind(native,name.c_str(),BTF_KIND_FUNC);if(nid<=0)return 4;btf__free(native);
 unsigned native_epoch=0;std::vector<Loaded> retained;
 measure(native_watch,"native",-1);
 // A native fentry link occupies the same ordinary-entry patch site. Remove
 // it before publishing compiled code; compiled probes attach to the JIT.
 span_detach(native_watch,misses,"native",-1);
 for(int copy=0;copy<3;++copy)for(const std::string form:(copy%2?std::vector<std::string>{"routed-original","plain-compiled"}:std::vector<std::string>{"plain-compiled","routed-original"})){
  Candidate c{};c.name=name;c.module="mm";c.first=load(form=="plain-compiled"?"/original-component.o":"/inactive.o",name.c_str(),"/fields.tsv","/output/"+form+std::to_string(copy));
  int watch_rc=0;SpanWatch watch;if(observed&&c.first.fd>=0)watch_rc=span_attach(watch,c.first.fd,name);
  loads<<form<<','<<copy<<','<<c.first.rc<<','<<watch_rc<<'\n';check("real body admits",c.first.rc,0);check("compiled observer attaches",watch_rc,0);if(c.first.fd<0||watch_rc)return 5;
  int id=btf__find_by_name_kind(bpf_object__btf(c.first.object),name.c_str(),BTF_KIND_FUNC);if(id<=0)return 6;
  c.first_target=target(c.first,id,"/output/"+form+std::to_string(copy));c.second_target=c.first_target;
  auto input=llvm::MemoryBuffer::getFile("/sites.json");if(!input)return 7;auto parsed=llvm::json::parse((*input)->getBuffer());if(!parsed)return 7;c.ip=*parsed->getAsObject()->getArray("entries")->front().getAsObject()->getInteger("trace_address");
  auto manager=load("/manager.o",nullptr,nullptr,"/output/manager"+form+std::to_string(copy));if(manager.fd<0)return 8;rt_entry_request r{};r.count=1;r.entries[0]={unsigned(nid),unsigned(id),unsigned(c.first.fd),unsigned(c.first.fd)};
  check("open actual compiled entry",request(manager,r,journal,form+"-open"),0);r.operation=5;r.probe_address=c.ip;check("read original entry",request(manager,r,journal,form+"-read"),0);c.before[0]=r.probe_first;c.before[1]=r.probe_second;
  r.operation=1;r.from=r.state;r.to=1;check("link actual compiled entry",request(manager,r,journal,form+"-link"),0);check("actual entry points to JIT",code(manager,r,journal,bytes,c,1,form),1);
  if(!errors)measure(watch,form,copy);
  r.operation=4;check("restore original entry",request(manager,r,journal,form+"-restore"),0);check("native entry bytes restored",code(manager,r,journal,bytes,c,0,form+"-restore"),1);r.operation=3;check("release entry journal",request(manager,r,journal,form+"-release"),0);
  span_detach(watch,misses,form,copy);retained.push_back(c.first);close(manager);
  if(observed)check("native observer reattaches",span_attach(native_watch,0,name),0);
  measure(native_watch,"native",native_epoch);span_detach(native_watch,misses,"native",native_epoch++);
 }
 check("arena released",munmap(arena.area,5*arena.page),0);span_detach(native_watch,misses,"native",-1);for(auto &body:retained)close(body);std::ofstream("/output/summary.json")<<"{\"errors\":"<<errors<<",\"observed\":"<<observed<<"}";return errors?10:0;
}
int main(int argc,char **argv){bool observed=argc==2&&!strcmp(argv[1],"observed");if(argc>2||(argc==2&&!observed))return 2;int rc=spans_experiment(observed);{std::ofstream result("/output/controller.rc");result<<rc<<'\n';}if(getpid()==1){int fd=open("/dev/console",O_WRONLY);if(fd>=0){dup2(fd,1);dup2(fd,2);::close(fd);}execl("/bin/busybox","busybox","sh","/export-results",(char*)nullptr);}return rc;}
