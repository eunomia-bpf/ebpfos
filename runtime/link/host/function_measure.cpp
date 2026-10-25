// SPDX-License-Identifier: GPL-2.0-only
// Generic measurement client of the resident named-link command interface.
#include <llvm/Support/JSON.h>
#include <llvm/Support/MemoryBuffer.h>
#include <llvm/Support/FormatVariadic.h>
#include <llvm/Support/raw_ostream.h>
#include <fstream>
#include <set>
#include <string>
#include <vector>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cerrno>
#include <cstdint>
#include <algorithm>
#include <map>
#include <fcntl.h>
#include <unistd.h>
#include <sched.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>
#include "job_counts.h"

static clockid_t timing_clock=CLOCK_MONOTONIC_RAW;
static const char *timing_name="CLOCK_MONOTONIC_RAW";
static uint64_t now(){timespec t{};if(clock_gettime(timing_clock,&t))exit(90);return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;}
static int waited(pid_t p){int s=0;pid_t rc;do{rc=waitpid(p,&s,0);}while(rc<0&&errno==EINTR);return rc==p&&WIFEXITED(s)?WEXITSTATUS(s):255;}
static std::string json(const llvm::json::Value &v){std::string s;llvm::raw_string_ostream out(s);out<<llvm::formatv("{0}",v);return s;}
static llvm::json::Value read_json(const char *path){auto b=llvm::MemoryBuffer::getFile(path);if(!b)exit(2);auto v=llvm::json::parse((*b)->getBuffer());if(!v)exit(2);return std::move(*v);}

struct Session {
 FILE *input=nullptr,*output=nullptr;pid_t pid=-1;std::ofstream commands,replies,work_replies;unsigned serial=0;
 std::map<std::string,int64_t> bindings;
 void start(char **argv,bool task=false){
  std::string directory=std::string(argv[4])+"/server";if(mkdir(directory.c_str(),0700))exit(3);
  int in[2],out[2];if(pipe2(in,O_CLOEXEC)||pipe2(out,O_CLOEXEC))exit(3);
  pid=fork();if(!pid){dup2(in[0],0);dup2(out[1],1);for(int fd:{in[0],in[1],out[0],out[1]})close(fd);
   execl(argv[1],argv[1],argv[2],argv[3],"commands","-",directory.c_str(),task?"task":"global",nullptr);_exit(127);}
  if(pid<0)exit(3);close(in[0]);close(out[1]);input=fdopen(in[1],"w");output=fdopen(out[0],"r");
  commands.open(std::string(argv[4])+"/command-times.csv");commands<<"command,operation,begin_ns,end_ns,elapsed_ns,errno,partial,recovery_pending,active_matches,clock\n";
  replies.open(std::string(argv[4])+"/command-replies.jsonl");work_replies.open(std::string(argv[4])+"/workload-replies.jsonl");
 }
 bool command(const std::string &op,const std::vector<std::string>&names,bool linked,const std::string &catalog="",const std::map<std::string,int64_t> *resident=nullptr){
  llvm::json::Array functions;for(auto &n:names)functions.push_back(n);
  llvm::json::Object request{{"op",op},{"functions",std::move(functions)}};if(!catalog.empty())request["catalog"]=catalog;
  if(resident){llvm::json::Object choices;for(auto &[name,candidate]:*resident)choices[name]=candidate;request["candidates"]=std::move(choices);}
  auto line=json(std::move(request));auto begin=now();
  if(fputs((line+"\n").c_str(),input)<0||fflush(input))return false;
  char *buffer=nullptr;size_t size=0;ssize_t count=getline(&buffer,&size,output);auto end=now();
  if(count<=0){free(buffer);return false;}replies<<buffer;replies.flush();auto parsed=llvm::json::parse(buffer);free(buffer);
  if(!parsed||!parsed->getAsObject())return false;auto &r=*parsed->getAsObject();
  auto rc=r.getInteger("errno").value_or(-999);bool partial=r.getBoolean("partial").value_or(true),pending=r.getBoolean("recovery_pending").value_or(true);
  std::set<std::string> actual,expected;if(linked)expected.insert(names.begin(),names.end());auto *a=r.getArray("active");
  if(a)for(auto &v:*a)if(auto n=v.getAsString())actual.insert(n->str());bool matches=a&&actual==expected;
  bindings.clear();if(auto *items=r.getArray("bindings"))for(auto &item:*items){auto *b=item.getAsObject();if(!b){matches=false;continue;}auto n=b->getString("function");auto c=b->getInteger("candidate");if(!n||!c||*c<0||!bindings.emplace(n->str(),*c).second)matches=false;}
  if(resident&&bindings!=*resident)matches=false;
  commands<<serial++<<','<<op<<','<<begin<<','<<end<<','<<end-begin<<','<<rc<<','<<partial<<','<<pending<<','<<matches<<','<<timing_name<<'\n';commands.flush();
  return !rc&&!partial&&!pending&&matches;
 }
 int execute(const std::vector<std::string>&args,const std::string &prefix,pid_t &child){
  llvm::json::Array arguments;for(auto &arg:args)arguments.push_back(arg);
  auto line=json(llvm::json::Object{{"op","exec"},{"argv",std::move(arguments)},{"stdout",prefix+".log"}});
  if(fputs((line+"\n").c_str(),input)<0||fflush(input))return 255;
  char *buffer=nullptr;size_t size=0;if(getline(&buffer,&size,output)<=0){free(buffer);return 255;}
  work_replies<<buffer;work_replies.flush();auto value=llvm::json::parse(buffer);free(buffer);auto *r=value?value->getAsObject():nullptr;
  if(!r||r->getInteger("errno").value_or(-1)||!r->getBoolean("children_drained").value_or(false)||r->getInteger("wait_status").value_or(-1))return 255;
  child=r->getInteger("pid").value_or(-1);return child>0?0:255;
 }
 int finish(){if(!input)return 0;fclose(input);input=nullptr;fclose(output);output=nullptr;return waited(pid);}
 ~Session(){finish();}
};

struct Phase {std::string name,catalog;};
static double median(std::vector<double> v){std::sort(v.begin(),v.end());return (v[(v.size()-1)/2]+v[v.size()/2])/2;}

int main(int argc,char **argv){
 // CONTROLLER CATALOG MANAGER OUTPUT native|resident PLAN
 if(argc!=7)return 2;bool native=!strcmp(argv[5],"native");if(!native&&strcmp(argv[5],"resident"))return 2;
 auto value=read_json(argv[6]);auto *plan=value.getAsObject();if(!plan)return 2;
 auto scope=plan->getString("scope").value_or("global");bool task=scope=="task";if(!task&&scope!="global")return 2;
 auto clock=plan->getString("clock").value_or("CLOCK_MONOTONIC_RAW");
 if(clock=="CLOCK_MONOTONIC"){timing_clock=CLOCK_MONOTONIC;timing_name="CLOCK_MONOTONIC";}else if(clock!="CLOCK_MONOTONIC_RAW")return 2;
 if(setenv("RT_MEASURE_CLOCK",timing_name,1))return 3;
 auto *selection=plan->getArray("functions"),*workloads=plan->getArray("workloads");if(!selection||!workloads||workloads->empty())return 2;
 std::vector<std::string> names;for(auto &v:*selection){auto n=v.getAsString();if(!n)return 2;names.push_back(n->str());}if(names.empty())return 2;
 int rounds=plan->getInteger("rounds").value_or(0),samples=plan->getInteger("samples").value_or(0),warmups=plan->getInteger("warmups").value_or(-1);
 if(rounds<=0||samples<=0||warmups<0)return 2;
 cpu_set_t cpu;CPU_ZERO(&cpu);CPU_SET(0,&cpu);if(sched_setaffinity(0,sizeof(cpu),&cpu))return 3;
 std::vector<Phase> phases;
 if(auto *input=plan->getArray("phases")){
  std::set<std::string> variants;
  for(auto &v:*input){auto *p=v.getAsObject();if(!p)return 2;auto name=p->getString("name");if(!name||name->contains(','))return 2;
   auto catalog=p->getString("catalog");if((*name=="native")==bool(catalog))return 2;
   phases.push_back({name->str(),catalog?catalog->str():""});if(catalog)variants.insert(name->str());}
  if(phases.size()<3||phases.front().name!="native"||phases.back().name!="native"||variants.empty())return 2;
 }else phases={{"native",""},{"compiled",argv[2]},{"native",""}};
 bool extended=plan->getArray("phases"),reverse=plan->getBoolean("reverse_rounds").value_or(false);
 auto *evolution=plan->getObject("evolution");
 // In the single-candidate task protocol, unlink saves that exact resident
 // view. Rollback can select it again without offering/loading another body.
 // Multiple offered variants need explicit version selection instead.
 bool resident_reuse=plan->getBoolean("resident_reuse").value_or(false);
 if(resident_reuse&&(!task||extended||evolution))return 2;
 bool resident_versions=plan->getBoolean("resident_versions").value_or(false);
 if(resident_versions&&(!extended||resident_reuse))return 2;
 if(evolution&&!extended)return 2;
 uint64_t known_cost=0;
 if(evolution){auto file=evolution->getString("known_cost_file");if(!file)return 2;std::ifstream in(file->str());if(!(in>>known_cost))return 2;}
 std::ofstream jobs(std::string(argv[4])+"/measurement-jobs.csv");jobs<<"job,round,phase,linked,workload,warmup,begin_ns,end_ns,elapsed_ns,exit_status,clock"<<((extended||task)?",variant":"")<<(task?",pid,scope":"")<<'\n';
 auto begin=now();
 Session server;std::map<std::string,std::map<std::string,int64_t>> resident_bindings;if(!native){server.start(argv,task);
  // Preflight every real offered body. A later catalog offer is another actual
  // verification/materialization, not a warm selection of a cached candidate.
  if(extended){for(auto &phase:phases)if(!phase.catalog.empty()){
   if(!server.command("link",names,true,phase.catalog))return 4;
   if(resident_versions){if(server.bindings.size()!=names.size())return 4;resident_bindings[phase.catalog]=server.bindings;}
   if(!server.command("unlink",names,false))return 4;
  }}
  else if(!server.command("link",names,true)||!server.command("unlink",names,false))return 4;
 }
 bool job_counts=task&&!native&&plan->getBoolean("job_counts").value_or(false)&&getenv("RT_MEASURE_OBSERVED");
 RtJobCounts counter;if(job_counts&&!counter.open(std::string(argv[4])+"/server/sample-maps.csv"))return 5;
 unsigned serial=0;int errors=0;
 // Actual paired subprocess windows, indexed by round/workload/phase/sample.
 std::map<std::string,std::map<std::string,std::vector<double>>> times;
 auto work=[&](const llvm::json::Object &w,int round,int phase,bool linked,const std::string &variant,int count,int warmups,bool retain){
  auto label=w.getString("name");auto *args=w.getArray("argv");if(!label||!args||args->empty()||label->contains(','))return false;
  for(int sample=0;sample<warmups+count;++sample){
   unsigned job=serial++;std::string prefix=std::string(argv[4])+"/job-"+std::to_string(job);std::vector<std::string> strings;
   auto arguments=[&](const llvm::json::Array &input,const std::string &output,std::vector<std::string> &result){
    for(auto &arg:input){auto value=arg.getAsString();if(!value)return false;
     result.push_back(*value=="@OUTPUT@"?output:*value=="@JOB@"?"job-"+std::to_string(job):value->str());
    }return !result.empty();
   };
   if(!arguments(*args,prefix,strings))return false;
   std::vector<std::string> peer_strings;
   if(auto *peer_args=w.getArray("peer_argv")){if(!task||!plan->getBoolean("native_peer").value_or(false)||!arguments(*peer_args,prefix+"-peer",peer_strings))return false;}
   else if(w.get("peer_argv"))return false;
   std::vector<char*> command;for(auto &s:strings)command.push_back(s.data());command.push_back(nullptr);
   // The unselected sibling is forked by this client, which never selects a
   // task view. The service alone forks selected descendants through exec.
   RtJobCounts::Snapshot counts_before,counts_after;uint64_t observation_begin=0;
   if(job_counts){observation_begin=now();if(!counter.snapshot(counts_before))return false;}
   pid_t peer=-1;
   if(task&&plan->getBoolean("native_peer").value_or(false)){
    peer=fork();if(!peer){cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(1,&affinity);if(sched_setaffinity(0,sizeof(affinity),&affinity))_exit(125);
     auto peer_prefix=prefix+"-peer";std::vector<std::string> pp=peer_strings.empty()?strings:peer_strings;
     if(peer_strings.empty())for(auto &arg:pp)if(arg==prefix)arg=peer_prefix;
     std::vector<char*> aa;for(auto &arg:pp)aa.push_back(arg.data());aa.push_back(nullptr);
     auto start=now();pid_t p=fork();if(!p){int fd=open((peer_prefix+".log").c_str(),O_WRONLY|O_CREAT|O_TRUNC,0600);if(fd<0||dup2(fd,1)<0||dup2(fd,2)<0)_exit(126);close(fd);execv(aa[0],aa.data());_exit(127);}
     int rc=p<0?255:waited(p);auto end=now();std::ofstream(peer_prefix+"-receipt.csv")<<"pid,begin_ns,end_ns,elapsed_ns,exit_status,clock\n"<<p<<','<<start<<','<<end<<','<<end-start<<','<<rc<<','<<timing_name<<'\n';_exit(rc);
    }if(peer<0)return false;
   }
   auto start=now();pid_t child=-1;int rc=0;
   if(task&&!native)rc=server.execute(strings,prefix,child);
   else{child=fork();
    if(!child){int fd=open((prefix+".log").c_str(),O_WRONLY|O_CREAT|O_TRUNC,0600);if(fd<0||dup2(fd,1)<0||dup2(fd,2)<0)_exit(126);close(fd);execv(command[0],command.data());_exit(127);}
    rc=child<0?255:waited(child);
   }
   auto end=now();int peer_rc=peer<0?0:waited(peer);
   if(job_counts&&(!counter.snapshot(counts_after)||!counter.write(prefix,job,counts_before,counts_after,observation_begin,now(),timing_name)))return false;
   jobs<<job<<','<<round<<','<<phase<<','<<linked<<','<<label->str()<<','<<(sample<warmups)<<','<<start<<','<<end<<','<<end-start<<','<<rc<<','<<timing_name;if(extended||task)jobs<<','<<variant;if(task)jobs<<','<<child<<",task";jobs<<'\n';jobs.flush();
   if(peer_rc)return false;
   if(rc)return false;
   if(retain&&sample>=warmups)times[std::to_string(round)+":"+label->str()][variant].push_back(end-start);
  }return true;
 };
 for(int round=0;round<rounds&&!errors;++round){
  auto order=phases;if(reverse&&round%2)std::reverse(order.begin(),order.end());
  for(unsigned phase=0;phase<order.size()&&!errors;++phase){
   auto &selected=order[phase];bool linked=!native&&!selected.catalog.empty();
   if(!native&&!server.command(linked?(resident_reuse?"rollback":"link"):"unlink",names,linked,linked&&extended&&!resident_versions?selected.catalog:"",linked&&resident_versions?&resident_bindings.at(selected.catalog):nullptr)){errors++;break;}
   for(auto &v:*workloads){auto *w=v.getAsObject();if(!w)return 2;if(!work(*w,round,phase,linked,selected.name,samples,warmups,true)){errors++;break;}}
  }
 }
 if(evolution&&!errors){
  auto proposal=evolution->getString("proposal"),reference=evolution->getString("reference"),workload=evolution->getString("workload");
  int future=evolution->getInteger("future_jobs").value_or(0);double threshold=evolution->getNumber("minimum_gain").value_or(.05),fraction=evolution->getNumber("minimum_win_fraction").value_or(.75);
  if(!proposal||!reference||!workload||future<=0||threshold<0||fraction<0||fraction>1)return 2;
  const Phase *choice=nullptr;const llvm::json::Object *chosen_work=nullptr;
  for(auto &p:phases)if(p.name==*proposal)choice=&p;
  for(auto &v:*workloads)if(auto *w=v.getAsObject())if(w->getString("name")==workload)chosen_work=w;
  if(!choice||!chosen_work)return 2;
  std::vector<double> gains,credits;unsigned wins=0;
  // The native phase repeats within a round. Its faster per-sample neighbor
  // is conservative; every unchanged-body sample is also a required baseline.
  for(int round=0;round<rounds;++round){
   auto &t=times[std::to_string(round)+":"+workload->str()];auto &proposed=t[proposal->str()],&original=t[reference->str()],&baseline=t["native"];
   if(proposed.size()!=unsigned(samples)||original.size()!=unsigned(samples)||baseline.size()%samples||baseline.empty())return 2;
   for(int i=0;i<samples;++i){double n=baseline[i];for(size_t k=i;k<baseline.size();k+=samples)n=std::min(n,baseline[k]);double b=std::min(n,original[i]);double gain=1-proposed[i]/b;gains.push_back(gain);credits.push_back(std::max(0.0,n-proposed[i]));wins+=gain>=threshold;}
  }
  double gain=median(gains),credit=median(credits)*future;uint64_t elapsed=now()-begin;
  bool observed=getenv("RT_MEASURE_OBSERVED"),keep=!native&&!observed&&gain>=threshold&&wins>=fraction*gains.size()&&credit>known_cost+elapsed;
  std::ofstream decision(std::string(argv[4])+"/measurement-decision.csv");decision<<"proposal,reference,workload,wins,samples,median_gain,future_jobs,projected_credit_ns,known_cost_ns,predecision_guest_ns,charged_cost_ns,keep,native,observed,clock\n"<<proposal->str()<<','<<reference->str()<<','<<workload->str()<<','<<wins<<','<<gains.size()<<','<<gain<<','<<future<<','<<credit<<','<<known_cost<<','<<elapsed<<','<<known_cost+elapsed<<','<<keep<<','<<native<<','<<observed<<','<<timing_name<<'\n';decision.flush();
  if(!native&&!server.command(keep?"link":"unlink",names,keep,keep&&!resident_versions?choice->catalog:"",keep&&resident_versions?&resident_bindings.at(choice->catalog):nullptr))errors++;
  if(!errors&&!work(*chosen_work,rounds,0,keep,keep?choice->name:"native",future,0,false))errors++;
  if(!native&&!server.command("unlink",names,false))errors++;
 }
 int rc=server.finish();errors+=rc!=0;
 std::ofstream(std::string(argv[4])+"/measurement-summary.csv")<<"errors,native,jobs,round_ns,clock\n"<<errors<<','<<native<<','<<serial<<','<<now()-begin<<','<<timing_name<<'\n';
 return errors?1:0;
}
