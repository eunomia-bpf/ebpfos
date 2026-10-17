// SPDX-License-Identifier: GPL-2.0-only
#define AGENT_CONTROLLER_MAIN existing_agent_main
#include "../controller.cpp"
#undef AGENT_CONTROLLER_MAIN
#include <array>
#include <sched.h>

struct Episode {
 uint64_t wall,work,setup,teardown,publication;
 unsigned pairs,completed;
 int pid,before,after,total,limit,error,bad,remaining;
};
static int horizon_maps(){FILE *f=fopen("/proc/self/maps","r");if(!f)return -1;char line[1024];int n=0;while(fgets(line,sizeof(line),f))++n;bool bad=ferror(f);fclose(f);return bad?-1:n;}
static int horizon_limit(){FILE *f=fopen("/proc/sys/vm/max_map_count","r");if(!f)return -1;int n=-1;if(fscanf(f,"%d",&n)!=1)n=-1;fclose(f);return n;}
static Episode horizon_work(unsigned pairs){
 Episode s{};s.pairs=pairs;s.pid=getpid();auto begin=ticks();auto a=arena();s.setup=ticks()-begin;
 s.before=mapping_count(a.p,a.page);s.total=horizon_maps();s.limit=horizon_limit();begin=ticks();
 for(unsigned i=0;i<pairs;++i){if(mprotect(a.p+a.page,a.page,PROT_READ)||mprotect(a.p+a.page,a.page,PROT_READ|PROT_WRITE)){s.error=errno;break;}++s.completed;}
 s.work=ticks()-begin;s.after=mapping_count(a.p,a.page);s.bad=a.p[0]!=17||a.p[a.page]!=29||a.p[2*a.page]!=43;
 begin=ticks();if(munmap(a.area,5*a.page))s.error=errno;s.teardown=ticks()-begin;s.remaining=mapping_count(a.p,a.page);return s;
}
static int experiment(bool reverse){
 alarm(180);if(getpid()!=1)return 11;int errors=0;
 std::ofstream checks("/output/checks.csv"),journal("/output/journal.csv"),bytes("/output/entry-bytes.csv"),requests("/output/requests.csv"),loads("/output/loads.csv"),samples("/output/episodes.csv"),decisions("/output/decisions.csv"),controls("/output/controls.csv");
 checks<<"check,actual,expected,passed\n";journal<<"step,transport_rc,result,state,descriptor,recovery\n";bytes<<"phase,module,function,version,address,word0,word1,target,matched,binding_dump\n";
 requests<<"copy,episode,operation,rc,begin_ns,end_ns,wall_ns\n";loads<<"copy,form,rc\n";
 samples<<"copy,phase,horizon,form,actual_version,pid,pairs,completed,error,content_errors,map_limit,total_maps_before,range_before,range_after,remaining_vmas,setup_ns,workload_ns,teardown_ns,publication_ns,episode_ns\n";
 decisions<<"copy,horizon,keep,extra_vmas,vma_budget,baseline_ns_per_pair,proposed_ns_per_pair,baseline_overhead_ns,proposed_overhead_ns,projected_saving_ns,calibration_episode_ns\n";
 controls<<"copy,episode,pid,pairs,completed,error,content_errors,range_before,range_after,remaining_vmas,workload_ns\n";
 auto check=[&](const char *label,int actual,int expected){checks<<label<<','<<actual<<','<<expected<<','<<(actual==expected)<<'\n';checks.flush();if(actual!=expected)++errors;};
 cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(0,&mask);check("pin selected CPU0",sched_setaffinity(0,sizeof(mask),&mask),0);
 struct Pair {Candidate c;Loaded manager;rt_entry_request r{};};std::array<Pair,3> pairs;
 auto *native=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(native))return 2;int nid=btf__find_by_name_kind(native,"is_mergeable_anon_vma",BTF_KIND_FUNC);btf__free(native);if(nid<=0)return 3;
 auto source=llvm::MemoryBuffer::getFile("/sites.json");if(!source)return 4;auto parsed=llvm::json::parse((*source)->getBuffer());if(!parsed)return 4;auto ip=*parsed->getAsObject()->getArray("entries")->front().getAsObject()->getInteger("trace_address");
 auto invoke=[&](Pair &p,int copy,const std::string &episode,const char *operation){auto begin=ticks();int rc=request(p.manager,p.r,journal,operation);auto end=ticks();requests<<copy<<','<<episode<<','<<operation<<','<<rc<<','<<begin<<','<<end<<','<<end-begin<<'\n';requests.flush();check("publication succeeds",rc,0);return end-begin;};
 for(int copy=0;copy<3;++copy){auto &p=pairs[copy];auto &c=p.c;c.name="is_mergeable_anon_vma";c.module="mm";c.ip=ip;std::string prefix="/output/copy"+std::to_string(copy);
  c.first=load("/inactive.o",c.name.c_str(),"/fields.tsv",prefix+"-original");c.second=load("/active.o",c.name.c_str(),"/fields.tsv",prefix+"-proposed");loads<<copy<<",original,"<<c.first.rc<<'\n'<<copy<<",proposed,"<<c.second.rc<<'\n';check("original admitted",c.first.rc,0);check("proposal admitted",c.second.rc,0);if(c.first.fd<0||c.second.fd<0)return 5;
  int a=btf__find_by_name_kind(bpf_object__btf(c.first.object),c.name.c_str(),BTF_KIND_FUNC),b=btf__find_by_name_kind(bpf_object__btf(c.second.object),c.name.c_str(),BTF_KIND_FUNC);check("same compiled ID",a,b);if(a<=0||errors)return 6;
  c.entry={unsigned(nid),unsigned(a),unsigned(c.first.fd),unsigned(c.second.fd)};c.first_target=target(c.first,a,prefix+"-original");c.second_target=target(c.second,b,prefix+"-proposed");
  p.manager=load("/manager.o",nullptr,nullptr,prefix+"-manager");if(p.manager.fd<0)return 7;p.r.count=1;p.r.entries[0]=c.entry;invoke(p,copy,"prepare","open");p.r.operation=5;p.r.probe_address=c.ip;invoke(p,copy,"prepare","read-native");c.before[0]=p.r.probe_first;c.before[1]=p.r.probe_second;
 }
 // Hold the unselected PID for the entire experiment. Its fresh-mapping work
 // is outside selected episode timers and is behavioral, not a noise correction.
 int commands[2],reports[2];if(pipe(commands)||pipe(reports))return 8;pid_t control=fork();
 if(!control){::close(commands[1]);::close(reports[0]);CPU_ZERO(&mask);CPU_SET(1,&mask);if(sched_setaffinity(0,sizeof(mask),&mask))_exit(40);char command;while(read(commands[0],&command,1)==1&&command!='X'){auto s=horizon_work(64);if(write(reports[1],&s,sizeof(s))!=sizeof(s))_exit(41);}_exit(0);}
 check("held control",control>1,1);::close(commands[0]);::close(reports[1]);
 auto measure=[&](int copy,const std::string &phase,unsigned horizon,const std::string &form,bool proposed){auto &p=pairs[copy];std::string label=phase+"-"+std::to_string(horizon)+"-"+form;uint64_t publication=0;auto start=ticks();
  if(proposed){p.r.operation=1;p.r.from=p.r.state;p.r.to=2;publication+=invoke(p,copy,label,"cold-link");}
  check("actual entry before work",code(p.manager,p.r,journal,bytes,p.c,proposed?2:0,label+"-begin"),1);
  auto s=horizon_work(horizon);check("all pairs complete",s.completed,horizon);check("no syscall error",s.error,0);check("sentinels preserved",s.bad,0);check("initial one VMA",s.before,1);check("version behavior",s.after,proposed?3:1);check("arena released",s.remaining,0);
  if(proposed){p.r.operation=4;p.r.from=p.r.state;p.r.to=0;publication+=invoke(p,copy,label,"restore-native");}
  check("actual native entry after work",code(p.manager,p.r,journal,bytes,p.c,0,label+"-end"),1);s.wall=ticks()-start;s.publication=publication;
  samples<<copy<<','<<phase<<','<<horizon<<','<<form<<','<<(proposed?2:0)<<','<<s.pid<<','<<s.pairs<<','<<s.completed<<','<<s.error<<','<<s.bad<<','<<s.limit<<','<<s.total<<','<<s.before<<','<<s.after<<','<<s.remaining<<','<<s.setup<<','<<s.work<<','<<s.teardown<<','<<s.publication<<','<<s.wall<<'\n';samples.flush();
  char command='M';check("send control",write(commands[1],&command,1),1);Episode t{};check("read control",read(reports[0],&t,sizeof(t)),sizeof(t));check("same unselected PID",t.pid,control);check("control completes",t.completed,64);check("control error",t.error,0);check("control content",t.bad,0);check("control original behavior",t.after,1);check("control released",t.remaining,0);
  controls<<copy<<','<<label<<','<<t.pid<<','<<t.pairs<<','<<t.completed<<','<<t.error<<','<<t.bad<<','<<t.before<<','<<t.after<<','<<t.remaining<<','<<t.work<<'\n';controls.flush();return s;
 };
 auto experiment_start=ticks();
 for(int copy=0;copy<3&&!errors;++copy){
  auto b=measure(copy,"calibration",20000,"native-before",false);auto p=measure(copy,"calibration",20000,"proposal",true);auto a=measure(copy,"calibration",20000,"native-after",false);
  double baseline=(double(b.work)+a.work)/40000,proposed=double(p.work)/20000;
  double base_overhead=(double(b.wall-b.work)+a.wall-a.work)/2,proposal_overhead=p.wall-p.work;
  auto horizons=reverse?std::array<unsigned,3>{262144,8192,32}:std::array<unsigned,3>{32,8192,262144};
  for(unsigned horizon:horizons){double saving=(baseline-proposed)*horizon+base_overhead-proposal_overhead;int extra=p.after-b.after;bool keep=!errors&&extra<=2&&saving>0;
   decisions<<copy<<','<<horizon<<','<<keep<<','<<extra<<",2,"<<baseline<<','<<proposed<<','<<base_overhead<<','<<proposal_overhead<<','<<saving<<','<<b.wall+p.wall+a.wall<<'\n';decisions.flush();
   measure(copy,"evaluation",horizon,"native-before",false);
   if(bool(copy%2)^reverse){measure(copy,"evaluation",horizon,"agent",keep);measure(copy,"evaluation",horizon,"forced-proposal",true);}
   else{measure(copy,"evaluation",horizon,"forced-proposal",true);measure(copy,"evaluation",horizon,"agent",keep);}
   measure(copy,"evaluation",horizon,"native-after",false);
  }
 }
 auto experiment_end=ticks();char stop='X';write(commands[1],&stop,1);int status=0;check("wait control",waitpid(control,&status,0),control);check("control exit",status,0);::close(commands[1]);::close(reports[0]);
 for(int copy=0;copy<3;++copy){auto &p=pairs[copy];p.r.operation=3;invoke(p,copy,"cleanup","release");close(p.c.first);close(p.c.second);close(p.manager);}
 std::ofstream("/output/summary.json")<<"{\"errors\":"<<errors<<",\"reverse\":"<<reverse<<",\"selected_pid\":1,\"control_pid\":"<<control<<",\"experiment_ns\":"<<experiment_end-experiment_start<<",\"clock\":\"CLOCK_MONOTONIC\"}";return errors?10:0;
}
int main(int argc,char **argv){if(argc!=2||(strcmp(argv[1],"forward")&&strcmp(argv[1],"reverse")))return 2;int rc=experiment(!strcmp(argv[1],"reverse"));{std::ofstream result("/output/controller.rc");result<<rc<<'\n';}if(getpid()==1){int fd=open("/dev/console",O_WRONLY);if(fd>=0){dup2(fd,1);dup2(fd,2);::close(fd);}execl("/bin/busybox","busybox","sh","/export-results",(char*)nullptr);}return rc;}
