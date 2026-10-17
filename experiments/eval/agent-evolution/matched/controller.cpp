// SPDX-License-Identifier: GPL-2.0-only
#define AGENT_CONTROLLER_MAIN existing_agent_main
#include "../controller.cpp"
#undef AGENT_CONTROLLER_MAIN
#include <array>

static int total_maps(){FILE *f=fopen("/proc/self/maps","r");if(!f)return -1;char line[1024];int n=0;while(fgets(line,sizeof(line),f))++n;bool bad=ferror(f);fclose(f);return bad?-1:n;}
static int read_map_limit(){FILE *f=fopen("/proc/sys/vm/max_map_count","r");if(!f)return -1;int value=-1;if(fscanf(f,"%d",&value)!=1)value=-1;fclose(f);return value;}
static int matched_experiment(bool oracle){
 alarm(180);if(getpid()!=1)return 11;int errors=0;
 std::ofstream checks("/output/checks.csv"),journal("/output/journal.csv"),bytes("/output/entry-bytes.csv"),requests("/output/requests.csv"),loads("/output/loads.csv"),samples("/output/samples.csv");
 checks<<"check,actual,expected,passed\n";journal<<"step,transport_rc,result,state,descriptor,recovery\n";bytes<<"phase,module,function,version,address,word0,word1,target,matched,binding_dump\n";loads<<"copy,original_rc,proposed_rc\n";requests<<"copy,operation,opcode,from,to,rc,begin_ns,end_ns,wall_ns\n";
 samples<<"kind,form,copy,trial,actual_version,requested_calls,completed_calls,map_limit,total_maps_before,range_before,range_after,setup_ns,ordinary_call_ns,workload_ns,teardown_ns,content_errors,first_errno,remaining_vmas\n";
 auto check=[&](const char *label,int actual,int expected){checks<<label<<','<<actual<<','<<expected<<','<<(actual==expected)<<'\n';checks.flush();if(actual!=expected)++errors;};
 struct Pair {Candidate c;Loaded manager;rt_entry_request r{};};std::array<Pair,3> pairs;
 auto timed_request=[&](Pair &p,int copy,const std::string &label){unsigned from=p.r.from,to=p.r.to,operation=p.r.operation;auto start=ticks();int rc=request(p.manager,p.r,journal,label);auto end=ticks();requests<<copy<<','<<label<<','<<operation<<','<<from<<','<<to<<','<<rc<<','<<start<<','<<end<<','<<end-start<<'\n';requests.flush();check("publication request",rc,0);return rc;};
 if(!oracle){
  auto *native=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(native))return 2;int nid=btf__find_by_name_kind(native,"is_mergeable_anon_vma",BTF_KIND_FUNC);btf__free(native);if(nid<=0)return 3;
  auto source=llvm::MemoryBuffer::getFile("/sites.json");if(!source)return 4;auto parsed=llvm::json::parse((*source)->getBuffer());if(!parsed)return 4;auto ip=*parsed->getAsObject()->getArray("entries")->front().getAsObject()->getInteger("trace_address");
  for(int copy=0;copy<3;++copy){auto &p=pairs[copy];auto &c=p.c;c.name="is_mergeable_anon_vma";c.module="mm";c.ip=ip;std::string prefix="/output/copy"+std::to_string(copy);
   c.first=load("/inactive.o",c.name.c_str(),"/fields.tsv",prefix+"-original");c.second=load("/active.o",c.name.c_str(),"/fields.tsv",prefix+"-proposed");loads<<copy<<','<<c.first.rc<<','<<c.second.rc<<'\n';check("original admits",c.first.rc,0);check("proposed admits",c.second.rc,0);if(c.first.fd<0||c.second.fd<0)return 5;
   int a=btf__find_by_name_kind(bpf_object__btf(c.first.object),c.name.c_str(),BTF_KIND_FUNC),b=btf__find_by_name_kind(bpf_object__btf(c.second.object),c.name.c_str(),BTF_KIND_FUNC);check("same export ID",a,b);if(a<=0||errors)return 6;
   c.entry={unsigned(nid),unsigned(a),unsigned(c.first.fd),unsigned(c.second.fd)};c.first_target=target(c.first,a,prefix+"-original");c.second_target=target(c.second,b,prefix+"-proposed");
   p.manager=load("/manager.o",nullptr,nullptr,prefix+"-manager");if(p.manager.fd<0)return 7;p.r.count=1;p.r.entries[0]=c.entry;p.r.operation=0;if(timed_request(p,copy,"open"))return 8;
   p.r.operation=5;p.r.probe_address=c.ip;if(timed_request(p,copy,"read-native"))return 9;c.before[0]=p.r.probe_first;c.before[1]=p.r.probe_second;
  }
 }
 // All program pairs stay resident before any timing window begins.
 const int limit=read_map_limit();check("mapping limit available",limit>0,1);
 auto measure=[&](const std::string &form,int copy,unsigned version){
  for(unsigned kind=0;kind<2;++kind)for(unsigned trial=0;trial<(kind?3U:31U);++trial){
   unsigned calls=kind?20000:1,complete=0;int err=0,bad=0;auto start=ticks();auto a=arena();
   if(!kind&&mprotect(a.p+a.page,a.page,PROT_READ))return false;
   auto setup=ticks()-start;int range_before=mapping_count(a.p,a.page),maps_before=total_maps();check("matched initial range",range_before,kind?1:3);
   auto begin=ticks();
   if(!kind){if(mprotect(a.p+a.page,a.page,PROT_READ|PROT_WRITE))err=errno;else ++complete;}
   else for(unsigned i=0;i<calls;++i){if(mprotect(a.p+a.page,a.page,PROT_READ)||mprotect(a.p+a.page,a.page,PROT_READ|PROT_WRITE)){err=errno;break;}++complete;}
   auto elapsed=ticks()-begin;bad=a.p[0]!=17||a.p[a.page]!=29||a.p[2*a.page]!=43;
   int range_after=mapping_count(a.p,a.page);auto teardown_begin=ticks();int unmap=munmap(a.area,5*a.page);auto teardown=ticks()-teardown_begin;int remaining=mapping_count(a.p,a.page);
   check("all ordinary calls complete",complete,calls);check("no syscall error",err,0);check("content preserved",bad,0);check("unmap succeeds",unmap,0);check("arena released",remaining,0);check("version effect",range_after,!oracle&&version==2?3:1);
   samples<<(kind?"steady-pairs":"fresh-call")<<','<<form<<','<<copy<<','<<trial<<','<<(oracle?0:version)<<','<<calls<<','<<complete<<','<<limit<<','<<maps_before<<','<<range_before<<','<<range_after<<','<<setup<<','<<(!kind?elapsed:0)<<','<<(kind?elapsed:0)<<','<<teardown<<','<<bad<<','<<err<<','<<remaining<<'\n';
  }
  samples.flush();return true;
 };
 measure("native",-1,0);
 for(int copy=0;copy<3;++copy){auto &p=pairs[copy];
  for(unsigned version:(copy%2?std::array<unsigned,2>{2,1}:std::array<unsigned,2>{1,2})){
   if(!oracle){p.r.operation=1;p.r.from=p.r.state;p.r.to=version;timed_request(p,copy,p.r.from?"hot-switch":"cold-link");check("actual JIT entry",code(p.manager,p.r,journal,bytes,p.c,version,"selected"),1);}
   if(!errors)measure(version==1?"unchanged-compiled":"changed-compiled",copy,version);
  }
  if(!oracle){p.r.operation=4;p.r.from=p.r.state;p.r.to=0;timed_request(p,copy,"restore-native");check("native bytes restored",code(p.manager,p.r,journal,bytes,p.c,0,"restored"),1);}
  measure("native",copy,0);
 }
 if(!oracle)for(int copy=0;copy<3;++copy){auto &p=pairs[copy];p.r.operation=3;timed_request(p,copy,"release");close(p.c.first);close(p.c.second);close(p.manager);}
 std::ofstream("/output/summary.json")<<"{\"errors\":"<<errors<<",\"native_oracle\":"<<oracle<<",\"clock\":\"CLOCK_MONOTONIC\"}";return errors?10:0;
}
int main(int argc,char **argv){bool native=argc==2&&!strcmp(argv[1],"native");if(argc>2||(argc==2&&!native))return 2;int rc=matched_experiment(native);{std::ofstream result("/output/controller.rc");result<<rc<<'\n';}if(getpid()==1){int fd=open("/dev/console",O_WRONLY);if(fd>=0){dup2(fd,1);dup2(fd,2);::close(fd);}execl("/bin/busybox","busybox","sh","/export-results",(char*)nullptr);}return rc;}
