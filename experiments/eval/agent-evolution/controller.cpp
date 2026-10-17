// SPDX-License-Identifier: GPL-2.0-only
// Evaluation uses RT's frozen native-entry loader and journal. No direct call
// to the selected kernel predicate substitutes for ordinary mprotect work.
#define main existing_rt_main
#include "../rt-live/ondemand_switch.cpp"
#undef main
#include <sys/mman.h>
#include <fcntl.h>
#include <time.h>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <climits>
static uint64_t ticks(){timespec t{};clock_gettime(CLOCK_MONOTONIC,&t);return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;}
struct Sample {int pid,phase,rc,before,after;uint64_t elapsed,rounds;};
static int mapping_count(unsigned char *p,size_t page){FILE *f=fopen("/proc/self/maps","r");if(!f)return -1;char line[1024];unsigned long low,high;int n=0;while(fgets(line,sizeof(line),f))if(sscanf(line,"%lx-%lx",&low,&high)==2&&low<(uintptr_t)(p+3*page)&&high>(uintptr_t)p)++n;fclose(f);return n;}
struct Arena {size_t page;unsigned char *area,*p;};
static Arena arena(){Arena a{};a.page=sysconf(_SC_PAGESIZE);a.area=(unsigned char*)mmap(nullptr,5*a.page,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(a.area==MAP_FAILED)_exit(30);a.p=a.area+a.page;if(mprotect(a.p,3*a.page,PROT_READ|PROT_WRITE))_exit(31);a.p[0]=17;a.p[a.page]=29;a.p[2*a.page]=43;return a;}
static Sample measure_arena(Arena &a,char phase){
 auto *p=a.p;size_t page=a.page;Sample s{};s.pid=getpid();s.phase=phase;s.rounds=20000;s.before=mapping_count(p,page);auto begin=ticks();
 for(unsigned i=0;i<s.rounds;++i)if(mprotect(p+page,page,PROT_READ)||mprotect(p+page,page,PROT_READ|PROT_WRITE)||p[0]!=17||p[page]!=29||p[2*page]!=43){s.rc=1;break;}
 s.elapsed=ticks()-begin;s.after=mapping_count(p,page);
 pid_t child=fork();if(!child){p[0]=99;_exit(0);}int status=0;if(child<0||waitpid(child,&status,0)!=child||status||p[0]!=17)s.rc=2;
 return s;
}
static void worker(int commands,int reports){
 auto a=arena();char phase;
 while(read(commands,&phase,1)==1&&phase!='x'){auto s=measure_arena(a,phase);if(write(reports,&s,sizeof(s))!=sizeof(s))_exit(32);}
 if(munmap(a.area,5*a.page))_exit(33);_exit(0);
}
static int run_experiment(bool oracle,unsigned vma_budget,const std::string &order,unsigned rounds){

 alarm(180);if(getpid()!=1)return 11;int errors=0;std::ofstream checks("/output/checks.csv"),journal("/output/journal.csv"),bytes("/output/entry-bytes.csv"),samples("/output/samples.csv"),loads("/output/loads.csv");
 checks<<"check,actual,expected,passed\n";journal<<"step,transport_rc,result,state,descriptor,recovery\n";bytes<<"phase,module,function,version,address,word0,word1,target,matched,binding_dump\n";samples<<"phase,pid,rc,vmas_before,vmas_after,rounds,duration_ns\n";loads<<"body,rc\n";
 auto check=[&](const char *name,int actual,int expected){checks<<name<<','<<actual<<','<<expected<<','<<(actual==expected)<<'\n';checks.flush();if(actual!=expected)++errors;};
 const char *name="is_mergeable_anon_vma";Candidate c{};c.name=name;c.module="mm";Loaded manager;rt_entry_request r{};
 if(!oracle){
 auto *native=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(native))return 2;
 manager=load("/manager.o",nullptr,nullptr,"/output/manager");loads<<"manager,"<<manager.rc<<'\n';if(manager.fd<0)return 3;
 c.first=load("/inactive.o",name,"/fields.tsv","/output/inactive");c.second=load("/active.o",name,"/fields.tsv","/output/active");loads<<"inactive,"<<c.first.rc<<"\nactive,"<<c.second.rc<<'\n';loads.flush();
 if(c.first.fd<0||c.second.fd<0){close(c.first);close(c.second);close(manager);return 4;}
 int nid=btf__find_by_name_kind(native,name,BTF_KIND_FUNC),a=btf__find_by_name_kind(bpf_object__btf(c.first.object),name,BTF_KIND_FUNC),b=btf__find_by_name_kind(bpf_object__btf(c.second.object),name,BTF_KIND_FUNC);check("same compiled export ID",a,b);if(nid<=0||a<=0||errors)return 5;
 c.entry={unsigned(nid),unsigned(a),unsigned(c.first.fd),unsigned(c.second.fd)};c.first_target=target(c.first,a,"/output/inactive");c.second_target=target(c.second,b,"/output/active");
 auto input=llvm::MemoryBuffer::getFile("/sites.json");if(!input)return 6;auto parsed=llvm::json::parse((*input)->getBuffer());if(!parsed)return 6;c.ip=*parsed->getAsObject()->getArray("entries")->front().getAsObject()->getInteger("trace_address");
 r.count=1;r.entries[0]=c.entry;int opened=request(manager,r,journal,"open");check("open checked component",opened,0);if(opened)return 7;
 r.operation=5;r.probe_address=c.ip;check("read native entry",request(manager,r,journal,"native"),0);c.before[0]=r.probe_first;c.before[1]=r.probe_second;
 auto faulty=load("/faulty.o",name,"/faulty-fields.tsv","/output/faulty");loads<<"faulty,"<<faulty.rc<<'\n';check("actual faulty body refuses",faulty.rc<0,1);close(faulty);btf__free(native);
 }
 int commands[2][2],reports[2][2];pid_t children[2]={-1,-1};
 children[0]=getpid();auto selected_arena=arena();
 if(pipe(commands[1])||pipe(reports[1]))return 8;
 children[1]=fork();if(!children[1]){setpgid(0,0);::close(commands[1][1]);::close(reports[1][0]);worker(commands[1][0],reports[1][1]);}
 check("separate control process",children[1]>1,1);::close(commands[1][0]);::close(reports[1][1]);
 auto measure=[&](char phase){
  Sample result[2]{};check("send measurement",write(commands[1][1],&phase,1),1);result[0]=measure_arena(selected_arena,phase);
  for(unsigned i=0;i<2;++i){if(i)check("read measurement",read(reports[i][0],&result[i],sizeof(Sample)),sizeof(Sample));auto &s=result[i];check("worker output",s.rc,0);check("same held process",s.pid,children[i]);samples<<phase<<','<<s.pid<<','<<s.rc<<','<<s.before<<','<<s.after<<','<<s.rounds<<','<<s.elapsed<<'\n';}
  if(!oracle&&(phase=='P'||phase=='K'))check("selected process candidate layout",result[0].after,3);
  if(oracle||phase=='N'||phase=='B'||phase=='R')check("selected process baseline layout",result[0].after,1);
  check("untargeted process remains baseline",result[1].after,1);
  samples.flush();return result[0];
 };
 auto select=[&](unsigned version,const char *label){if(oracle)return;r.operation=1;r.from=r.state;r.to=version;check(label,request(manager,r,journal,label),0);check("entry target",code(manager,r,journal,bytes,c,version,label),1);};
 if(!errors){
  measure('N');std::vector<uint64_t> base,candidate;unsigned maximum_vmas=0;
  for(unsigned round=0;round<rounds;++round)for(char phase:order){
   if(phase=='B'){select(1,"unchanged routed body");base.push_back(measure('B').elapsed);}
   else{select(2,"candidate for selected process");auto proposed=measure('P');candidate.push_back(proposed.elapsed);maximum_vmas=std::max(maximum_vmas,unsigned(proposed.after));}
  }
  std::sort(base.begin(),base.end());std::sort(candidate.begin(),candidate.end());
  auto middle=rounds/2;
  bool keep=!oracle&&!errors&&maximum_vmas<=vma_budget&&candidate[middle]*100<base[middle]*95;
  std::ofstream decision("/output/decision.csv");decision<<"selected_pid,baseline_median_ns,candidate_median_ns,keep,vma_budget,observed_vmas,reason,order,rounds\n1,"<<base[middle]<<','<<candidate[middle]<<','<<keep<<','<<vma_budget<<','<<maximum_vmas<<",bounded mprotect objective; unchanged output,"<<order<<','<<rounds<<'\n';
  // A candidate-first round ends on the original. A keep must publish the
  // measured candidate again before the held-process observation window.
  if(!oracle&&r.state!=(keep?2U:1U))select(keep?2:1,keep?"keep measured candidate":"rollback measured candidate");measure(keep?'K':'R');
 }
 // Always restore native before held PIDs can exit or be reused.
 if(!oracle){r.operation=4;check("restore native before process exit",request(manager,r,journal,"restore"),0);check("restored entry bytes",code(manager,r,journal,bytes,c,0,"restore"),1);}
 check("selected mapping released",munmap(selected_arena.area,5*selected_arena.page),0);
 for(unsigned i=1;i<2;++i){char stop='x';if(children[i]>0){write(commands[i][1],&stop,1);int status;waitpid(children[i],&status,0);check("worker clean exit",status,0);}::close(commands[i][1]);::close(reports[i][0]);}
 close(c.first);close(c.second);close(manager);std::ofstream("/output/summary.json")<<"{\"errors\":"<<errors<<",\"held_processes\":2}";return errors?10:0;
}

#ifndef AGENT_CONTROLLER_MAIN
#define AGENT_CONTROLLER_MAIN main
#endif
int AGENT_CONTROLLER_MAIN(int argc,char **argv){
 bool oracle=false;unsigned budget=4,rounds=3;std::string order="BP";
 auto number=[](const char *text,unsigned &out){char *end=nullptr;errno=0;auto value=strtoul(text,&end,10);if(errno||!*text||*end||value>UINT_MAX)return false;out=value;return true;};
 for(int i=1;i<argc;++i){if(!strcmp(argv[i],"native"))oracle=true;else if(!strncmp(argv[i],"--vma-budget=",13)){if(!number(argv[i]+13,budget))return 2;}else if(!strncmp(argv[i],"--rounds=",9)){if(!number(argv[i]+9,rounds))return 2;}else if(!strncmp(argv[i],"--order=",8))order=argv[i]+8;else return 2;}
 if(!budget||budget>128||rounds<3||rounds>31||!(rounds&1)||(order!="BP"&&order!="PB"))return 2;
 int rc=run_experiment(oracle,budget,order,rounds);{std::ofstream result("/output/controller.rc");result<<rc<<'\n';}
 if(getpid()==1){int console=open("/dev/console",O_WRONLY);if(console>=0){dup2(console,1);dup2(console,2);::close(console);}execl("/bin/busybox","busybox","sh","/export-results",(char*)nullptr);}
 return rc;
}
