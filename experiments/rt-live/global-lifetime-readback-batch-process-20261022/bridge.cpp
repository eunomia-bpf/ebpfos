// SPDX-License-Identifier: GPL-2.0-only
#include <llvm/Support/JSON.h>
#include <bpf/bpf.h>
#include <llvm/Support/FormatVariadic.h>
#include <sched.h>
#include <sys/wait.h>
#include <unistd.h>
#include <time.h>
#include <errno.h>
#include <fcntl.h>
#include <cstdlib>
#include <poll.h>
#include <dirent.h>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
#include <map>
using namespace llvm;
static void check(bool value,const char *what) {if(!value)throw std::runtime_error(what);}
static uint64_t now() {timespec t{};check(clock_gettime(CLOCK_MONOTONIC,&t)==0,"clock");return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;}
static std::string encode(const json::Value &value) {return formatv("{0}",value).str();}
static const std::vector<std::string> names={"empty_dir_setattr","empty_dir_listxattr","offset_dir_llseek","generic_read_dir"};
static json::Object select(unsigned version) {
 json::Array functions;json::Object candidates;for(auto &name:names){functions.push_back(name);candidates[name]=version;}
 return json::Object{{"op","link"},{"functions",std::move(functions)},{"candidates",std::move(candidates)},{"require_all",true}};
}
static json::Object fresh() {
 json::Array functions;for(auto &name:names)functions.push_back(name);
 return json::Object{{"op","link"},{"functions",std::move(functions)},{"catalog","/directory-catalog.json"},{"require_all",true}};
}
static json::Object refused() {
 json::Array functions;for(auto &name:names)functions.push_back(name);functions.push_back("proc_apply_options");
 return json::Object{{"op","link"},{"functions",std::move(functions)},{"catalog","/refused-catalog.json"},{"require_all",true}};
}
static json::Object unlink_all() {json::Array functions;for(auto &name:names)functions.push_back(name);return json::Object{{"op","unlink"},{"functions",std::move(functions)},{"require_all",true}};}
static json::Object probe(const std::string &path) {return json::Object{{"op","exec"},{"argv",json::Array{"/directory","--probe"}},{"stdout",path}};}
using CounterKey=std::pair<std::string,unsigned>;
static std::map<CounterKey,uint64_t> counters(const std::string &reply) {
 auto value=json::parse(reply);check(bool(value)&&value->getAsObject(),"snapshot reply");auto *rows=value->getAsObject()->getArray("counts");check(rows,"snapshot counts");std::map<CounterKey,uint64_t> result;
 for(auto &item:*rows){auto *row=item.getAsObject();check(row,"counter row");auto name=row->getString("function");auto version=row->getInteger("version"),calls=row->getInteger("calls");check(name&&version&&calls&&*version>0&&*calls>=0,"counter values");check(result.emplace(CounterKey{name->str(),unsigned(*version)},uint64_t(*calls)).second,"unique counter label");}return result;
}
static void check_delta(const std::string &before,const std::string &after,unsigned version) {
 auto first=counters(before),second=counters(after);check(first.size()==second.size(),"counter label count");unsigned total=0;
 for(auto &item:first){auto found=second.find(item.first);check(found!=second.end()&&found->second>=item.second,"monotonic counter");uint64_t expected=0;if(item.first.second==version){auto &name=item.first.first;expected=name=="offset_dir_llseek"?4:name=="generic_read_dir"?2:1;}uint64_t delta=found->second-item.second;check(delta==expected,"callback delta");total+=delta;}check(total==(version?8u:0u),"complete callback delta");
}
static std::string bindings(const std::string &reply) {
 auto value=json::parse(reply);check(bool(value)&&value->getAsObject(),"binding reply");auto *rows=value->getAsObject()->getArray("bindings");check(rows,"binding rows");return encode(json::Value(std::move(*rows)));
}
static void check_extension(const std::string &before,const std::string &after,unsigned version) {
 auto first=counters(before),second=counters(after);check(second.size()==first.size()+names.size(),"new counter labels");
 for(auto &item:first){auto found=second.find(item.first);check(found!=second.end()&&found->second==item.second,"retained counter values");}
 for(auto &item:second)if(!first.count(item.first))check(item.first.second==version&&item.second==0,"new cold counter baseline");
}
class Service {
 int writer=-1,reader=-1;pid_t pid=-1;std::ofstream records;std::string pending,output;unsigned first_retired=0;
public:
 Service(const std::string &folder="objects"):output("/output/"+folder) {
  int input[2],reply_pipe[2];check(pipe(input)==0&&pipe(reply_pipe)==0,"pipes");pid=fork();check(pid>=0,"fork service");
  if(!pid){check(dup2(input[0],0)==0&&dup2(reply_pipe[1],1)==1,"service stdio");for(int fd:{input[0],input[1],reply_pipe[0],reply_pipe[1]})if(fd>2)close(fd);execl("/controller","controller","/directory-catalog.json","/manager.o","commands","-",output.c_str(),nullptr);_exit(2);}
  close(input[0]);close(reply_pipe[1]);writer=input[1];reader=reply_pipe[0];records.open(output+"/bench-replies.jsonl");check(bool(records),"record file");
 }
 ~Service(){if(writer>=0)close(writer);if(pid>0){int status;waitpid(pid,&status,0);}if(reader>=0)close(reader);}
 unsigned target_loads() {
  DIR *directory=opendir(output.c_str());check(directory,"target directory");unsigned count=0;while(auto *entry=readdir(directory)){std::string name=entry->d_name;if(name.rfind("candidate",0)==0&&name.find(".exports.csv")!=std::string::npos)++count;}closedir(directory);return count;
 }
 unsigned manager_loads() {
  DIR *directory=opendir(output.c_str());check(directory,"load directory");unsigned count=0;while(auto *entry=readdir(directory)){std::string name=entry->d_name;if(name.rfind("journal",0)==0&&name.find(".load-attempts.csv")!=std::string::npos)++count;}closedir(directory);return count;
 }
 unsigned descriptor_count() {
  std::string path="/proc/"+std::to_string(pid)+"/fd";DIR *directory=opendir(path.c_str());check(directory,"descriptor directory");unsigned count=0;while(auto *entry=readdir(directory))if(entry->d_name[0]!='.')++count;closedir(directory);return count;
 }
 struct Exchange {std::string wire,reply;uint64_t begin,end;};
 Exchange exchange(json::Object object) {
  std::string wire=encode(json::Value(std::move(object)))+"\n";uint64_t begin=now();size_t done=0;
  while(done<wire.size()){ssize_t size=write(writer,wire.data()+done,wire.size()-done);check(size>0,"write command");done+=size;}
  size_t newline;while((newline=pending.find('\n'))==std::string::npos){char buffer[4096];pollfd event{reader,POLLIN,0};check(poll(&event,1,30000)>0,"reply timeout");ssize_t size=read(reader,buffer,sizeof(buffer));check(size>0,"read reply");pending.append(buffer,size);}std::string reply=pending.substr(0,newline);pending.erase(0,newline+1);
  return {std::move(wire),std::move(reply),begin,now()};
 }
 void record(const Exchange &e,const std::string &label,int round,bool priced,unsigned order,int expected=0,const std::string &arm="",uint64_t workflow_begin=0,uint64_t workflow_end=0) {
  auto value=json::parse(e.reply),request=json::parse(e.wire);check(bool(value)&&value->getAsObject()&&bool(request),"record JSON");if(value->getAsObject()->getInteger("errno")!=expected){int console=open("/dev/console",O_WRONLY|O_CLOEXEC);if(console>=0){dprintf(console,"RT_RETIRE_BAD_REPLY %s %s\n",label.c_str(),e.reply.c_str());close(console);}throw std::runtime_error("unexpected framework result");}
  if(priced)check(e.end>e.begin&&sched_getcpu()==2,"measured clock/cpu");
  records<<encode(json::Object{{"label",label},{"round",round},{"priced",priced},{"expected_errno",expected},{"order",order},{"arm",arm},{"begin_ns",e.begin},{"end_ns",e.end},{"workflow_begin_ns",workflow_begin},{"workflow_end_ns",workflow_end},{"cpu",sched_getcpu()},{"controller_fds",descriptor_count()},{"manager_loads",manager_loads()},{"target_loads",target_loads()},{"request",std::move(*request)},{"reply",std::move(*value)}})<<'\n';records.flush();check(bool(records),"write record");if(getenv("RT_BENCH_TRACE")){int console=open("/dev/console",O_WRONLY|O_CLOEXEC);if(console>=0){dprintf(console,"RT_RETIRE_TRACE %s errno=%d\n",label.c_str(),expected);close(console);}}
 }
 std::string request(json::Object object,const std::string &label,int round,bool priced,unsigned order,int expected=0) {
  auto e=exchange(std::move(object));record(e,label,round,priced,order,expected);return e.reply;
 }
 void reclaimed(const std::string &reply,unsigned candidate,bool absent=true) {
  auto parsed=json::parse(reply);auto *ids=parsed->getAsObject()->getArray("retired");check(ids&&ids->size()==4,"retired target IDs");
  std::ofstream receipt(output+"/retire-lifetimes.csv",std::ios::app);check(bool(receipt),"lifetime receipt");
  for(auto &row:*ids){auto *item=row.getAsObject();auto id=item->getInteger("program_id");check(id&&*id>0,"retired program ID");uint64_t begin=now();unsigned polls=0;int error=0;
   do{++polls;int fd=bpf_prog_get_fd_by_id(*id);error=fd<0?-errno:0;if(fd>=0)close(fd);if(!absent||error||now()-begin>=5000000000ULL)break;usleep(10000);}while(true);
   receipt<<item->getString("function")->str()<<','<<candidate<<','<<*id<<','<<polls<<','<<error<<'\n';check(error==(absent?-ENOENT:0),"retired loader versus retained code");}
  check(bool(receipt),"lifetime receipt write");
 }
 void reject_retired(){if(first_retired)request(select(first_retired),"retired-select-reused-fds",-1,false,0,-ECANCELED);}
 void cold_start(){
  auto retirement=[](unsigned version){auto command=select(version);command["op"]="retire";command.erase("require_all");return command;};
  std::ofstream(output+"/retire-lifetimes.csv")<<"function,candidate,program_id,polls,lookup_errno\n";
  request(refused(),"cold-refused",-1,false,0,-ECANCELED);
  auto retired=request(retirement(1),"cold-retire",-1,false,0);reclaimed(retired,1);
  request(json::Object{{"op","status"},{"lifetimes",true}},"cold-empty-status",-1,false,0);
  request(select(1),"cold-retired-select",-1,false,0,-ECANCELED);
  request(retirement(1),"cold-retire-again",-1,false,0);
  auto published=request(fresh(),"cold-fresh",-1,false,0);
  auto invalid=unlink_all();invalid["lifetimes"]=true;invalid["lifetime_candidates"]=json::Array{json::Object{{"function",names.front()},{"candidate",2}}};
  auto refused_options=request(std::move(invalid),"cold-invalid-unlink-options",-1,false,0,-EINVAL);check(bindings(refused_options)==bindings(published),"invalid options changed bindings");
  auto before=request(json::Object{{"op","status"},{"counts",true},{"lifetimes",true}},"cold-before-probe",-1,false,0);
  request(probe("/output/cold/probe-v2.csv"),"cold-probe",-1,false,0);
  auto after=request(json::Object{{"op","status"},{"counts",true}},"cold-after-probe",-1,false,0);check_delta(before,after,2);
  request(json::Object{{"op","rollback"}},"cold-rollback",-1,false,0);
  retired=request(retirement(2),"cold-retire-published",-1,false,0);reclaimed(retired,2,false);
  request(json::Object{{"op","status"},{"lifetimes",true}},"cold-held-status",-1,false,0);
  auto command=select(1);command.erase("candidates");request(std::move(command),"cold-default-link",-1,false,0);
  before=request(json::Object{{"op","status"},{"counts",true}},"cold-before-default-probe",-1,false,0);
  request(probe("/output/cold/probe-v3.csv"),"cold-default-probe",-1,false,0);
  after=request(json::Object{{"op","status"},{"counts",true}},"cold-after-default-probe",-1,false,0);check_delta(before,after,3);
  request(json::Object{{"op","rollback"}},"cold-default-rollback",-1,false,0);
  retired=request(retirement(3),"cold-default-retire",-1,false,0);reclaimed(retired,3,false);
  request(json::Object{{"op","status"},{"counts",true},{"lifetimes",true}},"cold-final-status",-1,false,0);
  json::Array choices;for(auto &name:names)choices.push_back(json::Object{{"function",name},{"candidate",1}});
  request(json::Object{{"op","status"},{"lifetimes",true},{"lifetime_wait_ms",5000},{"lifetime_candidates",std::move(choices)}},"cold-targeted-wait",-1,false,0);
  request(json::Object{{"op","status"},{"lifetimes",true},{"lifetime_wait_ms",20}},"cold-held-wait",-1,false,0);
 }
 unsigned recover(bool reuse,int round,bool priced,unsigned order,const std::string &old_bindings,bool baseline) {
  // Both complete requests are charged. No record writes, descriptor/file
  // scans, status queries or probes occur between the two exchanges.
  auto rejected=exchange(refused());auto value=json::parse(rejected.reply);check(value&&value->getAsObject(),"refusal JSON");auto *response=value->getAsObject();check(response->getInteger("errno")==-ECANCELED,"required refusal");
  auto *members=response->getArray("functions");check(members,"refused members");unsigned candidate=0,valid=0;
  for(auto &member:*members){auto *item=member.getAsObject();check(item,"refused member");auto name=item->getString("function");check(bool(name),"refused name");if(*name=="proc_apply_options")continue;auto selected=item->getInteger("candidate");check(selected&&*selected>0,"prepared candidate");if(!candidate)candidate=*selected;check(candidate==*selected,"uniform prepared batch");++valid;}check(valid==4,"prepared batch size");
  auto recovered=exchange(reuse?select(candidate):fresh());
  // The workflow clock stops at the complete recovery reply. Validation and
  // all reporting below are outside this interval.
  std::string arm=reuse?"reuse":"reload";record(rejected,"refused",round,priced,order,-ECANCELED,arm,rejected.begin,recovered.end);record(recovered,"recovered",round,priced,order,0,arm,rejected.begin,recovered.end);
  check(bindings(rejected.reply)==old_bindings,"refusal preserved bindings");
  auto result=json::parse(recovered.reply);check(result&&result->getAsObject(),"recovered JSON");auto *active=result->getAsObject()->getArray("bindings");check(active&&active->size()==4,"recovered bindings");unsigned selected=0;for(auto &v:*active){auto n=v.getAsObject()->getInteger("candidate");check(n&&*n>0,"recovered candidate");if(!selected)selected=*n;check(selected==*n,"recovered uniform batch");}check(selected==candidate+(reuse?0:1),"recovery selection");
  if(!reuse){
   auto retirement=[&](bool mixed){auto command=select(candidate);command["op"]="retire";command.erase("require_all");if(mixed)(*command.getObject("candidates"))[names.back()]=1;return command;};
   auto refused_retire=request(retirement(true),"retire-mixed",round,false,order,baseline?-EOPNOTSUPP:-ECANCELED);if(!baseline)check(bindings(refused_retire)==bindings(recovered.reply),"retirement refusal bindings");
   auto retired=request(retirement(false),"retire-cold",round,false,order,baseline?-EOPNOTSUPP:0);if(!baseline)check(bindings(retired)==bindings(recovered.reply),"retirement bindings");
   if(!baseline){
    reclaimed(retired,candidate);if(!first_retired)first_retired=candidate;
    json::Array choices;for(auto &name:names)choices.push_back(json::Object{{"function",name},{"candidate",candidate}});
    request(json::Object{{"op","status"},{"lifetimes",true},{"lifetime_wait_ms",5000},{"lifetime_candidates",std::move(choices)}},"retire-lifetime-status",round,false,order);
    auto stale=request(select(candidate),"retired-select",round,false,order,-ECANCELED);check(bindings(stale)==bindings(recovered.reply),"retired selection preserved bindings");
    auto again=request(retirement(false),"retire-again",round,false,order);auto repeat=json::parse(again);check(repeat->getAsObject()->getArray("retired")->empty(),"idempotent retirement");
   }
  }
  return selected;
 }
 void finish(){close(writer);writer=-1;int status;check(waitpid(pid,&status,0)==pid&&WIFEXITED(status)&&WEXITSTATUS(status)==0,"finish service");pid=-1;}
};
int main(int argc,char **argv) {
 try {
  check(argc==5,"arguments");bool baseline=std::string(argv[4])=="baseline";unsigned blocks=std::stoul(argv[1]),warmup=std::stoul(argv[2]),offset=std::stoul(argv[3]);check(blocks&&warmup,"block counts");
  cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(2,&cpus);check(sched_setaffinity(0,sizeof(cpus),&cpus)==0,"control cpu");if(!baseline){Service cold("cold");cold.cold_start();cold.finish();}Service service;std::ofstream("/output/objects/retire-lifetimes.csv")<<"function,candidate,program_id,polls,lookup_errno\n";
  bool observed=getenv("RT_LINK_COUNT_PLAN");
  auto status=[&](){json::Object command{{"op","status"}};if(observed)command["counts"]=true;command["lifetimes"]=true;return command;};
  for(unsigned version=1;version<=2;++version)service.request(fresh(),"seed",-1,false,version-1);
  service.request(unlink_all(),"native",-1,false,0);service.request(probe("/output/probe-native.csv"),"native-probe",-1,false,0);
  for(unsigned block=0;block<warmup+blocks;++block){bool measured=block>=warmup;int round=measured?int(block-warmup):-1-int(block);
   for(unsigned order=0;order<2;++order){bool reuse=((block+offset+order)%2)==0;
    service.request(select(1),"reset",round,false,order);
    std::string before=service.request(status(),"before",round,false,order);
    unsigned selected=service.recover(reuse,round,measured,order,bindings(before),baseline);
    std::string first=service.request(status(),"before-published",round,false,order);if(observed)check_extension(before,first,selected);
    std::string tag=std::to_string(block)+"-"+std::to_string(order);
    service.request(probe("/output/probe-published-"+tag+".csv"),"published-probe",round,false,order);
    std::string after=service.request(status(),"after-published",round,false,order);if(observed)check_delta(first,after,selected);
    std::string restored=service.request(json::Object{{"op","rollback"}},"rollback",round,false,order);check(bindings(restored)==bindings(before),"workflow rollback bindings");
    std::string first_old=service.request(status(),"before-restored",round,false,order);if(observed)check_delta(after,first_old,0);
    service.request(probe("/output/probe-restored-"+tag+".csv"),"restored-probe",round,false,order);
    std::string after_old=service.request(status(),"after-restored",round,false,order);if(observed)check_delta(first_old,after_old,1);
   }
  }
  if(!baseline)service.reject_retired();
  service.request(select(1),"restore",-1,false,0);
  std::ifstream commands("/directory-commands.jsonl");check(bool(commands),"stage commands");std::string line;while(std::getline(commands,line)){auto value=json::parse(line);check(bool(value)&&value->getAsObject(),"stage request");if(observed&&value->getAsObject()->getString("op")=="status")(*value->getAsObject())["counts"]=true;if(value->getAsObject()->getString("op")=="status")(*value->getAsObject())["lifetimes"]=true;std::cout<<service.request(std::move(*value->getAsObject()),"stage",-1,false,0)<<'\n';std::cout.flush();}
  service.finish();return 0;
 }catch(const std::exception &error){int console=open("/dev/console",O_WRONLY|O_CLOEXEC);if(console>=0){dprintf(console,"RT_RETIRE_FAILURE %s errno=%d\n",error.what(),errno);close(console);}std::system("/directory --abort");std::cerr<<"bridge: "<<error.what()<<" errno="<<errno<<'\n';return 2;}
}
