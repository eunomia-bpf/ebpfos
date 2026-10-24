// SPDX-License-Identifier: GPL-2.0-only
#include <llvm/Support/JSON.h>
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
 int writer=-1,reader=-1;pid_t pid=-1;std::ofstream records;std::string pending;
public:
 Service() {
  int input[2],output[2];check(pipe(input)==0&&pipe(output)==0,"pipes");pid=fork();check(pid>=0,"fork service");
  if(!pid){check(dup2(input[0],0)==0&&dup2(output[1],1)==1,"service stdio");for(int fd:{input[0],input[1],output[0],output[1]})if(fd>2)close(fd);execl("/controller","controller","/directory-catalog.json","/manager.o","commands","-","/output/objects",nullptr);_exit(2);}
  close(input[0]);close(output[1]);writer=input[1];reader=output[0];records.open("/output/objects/bench-replies.jsonl");check(bool(records),"record file");
 }
 ~Service(){if(writer>=0)close(writer);if(pid>0){int status;waitpid(pid,&status,0);}if(reader>=0)close(reader);}
 unsigned target_loads() {
  DIR *directory=opendir("/output/objects");check(directory,"target directory");unsigned count=0;while(auto *entry=readdir(directory)){std::string name=entry->d_name;if(name.rfind("candidate",0)==0&&name.find(".exports.csv")!=std::string::npos)++count;}closedir(directory);return count;
 }
 unsigned manager_loads() {
  DIR *directory=opendir("/output/objects");check(directory,"load directory");unsigned count=0;while(auto *entry=readdir(directory)){std::string name=entry->d_name;if(name.rfind("journal",0)==0&&name.find(".load-attempts.csv")!=std::string::npos)++count;}closedir(directory);return count;
 }
 unsigned descriptor_count() {
  std::string path="/proc/"+std::to_string(pid)+"/fd";DIR *directory=opendir(path.c_str());check(directory,"descriptor directory");unsigned count=0;while(auto *entry=readdir(directory))if(entry->d_name[0]!='.')++count;closedir(directory);return count;
 }
 std::string request(json::Object object,const std::string &label,int round,bool priced,unsigned order,int expected=0) {
  std::string wire=encode(json::Value(std::move(object)))+"\n";int console=getenv("RT_BENCH_TRACE")?open("/dev/console",O_WRONLY|O_CLOEXEC):-1;if(console>=0)dprintf(console,"RT_BENCH_BEGIN %s %d %s",label.c_str(),round,wire.c_str());uint64_t begin=now();size_t done=0;
  while(done<wire.size()){ssize_t size=write(writer,wire.data()+done,wire.size()-done);check(size>0,"write command");done+=size;}
  size_t newline;while((newline=pending.find('\n'))==std::string::npos){char buffer[4096];pollfd event{reader,POLLIN,0};check(poll(&event,1,30000)>0,"reply timeout");ssize_t size=read(reader,buffer,sizeof(buffer));check(size>0,"read reply");pending.append(buffer,size);}std::string reply=pending.substr(0,newline);pending.erase(0,newline+1);
  uint64_t end=now();auto value=json::parse(reply);check(bool(value)&&value->getAsObject(),"parse reply");auto *response=value->getAsObject();bool okay=response->getInteger("errno")==expected;if(console>=0){dprintf(console,"RT_BENCH_END %s %d %s\n",label.c_str(),round,reply.c_str());close(console);}
  if(priced)check(end>begin&&sched_getcpu()==2,"measured clock/cpu");
  auto request=json::parse(wire);check(bool(request),"record request");records<<encode(json::Object{{"label",label},{"round",round},{"priced",priced},{"expected_errno",expected},{"order",order},{"begin_ns",begin},{"end_ns",end},{"cpu",sched_getcpu()},{"controller_fds",descriptor_count()},{"manager_loads",manager_loads()},{"target_loads",target_loads()},{"request",std::move(*request)},{"reply",std::move(*value)}})<<'\n';records.flush();check(bool(records),"write record");check(okay,"unexpected framework result");return reply;
 }
 void finish(){close(writer);writer=-1;int status;check(waitpid(pid,&status,0)==pid&&WIFEXITED(status)&&WEXITSTATUS(status)==0,"finish service");pid=-1;}
};
int main(int argc,char **argv) {
 try {
  check(argc==4,"arguments");unsigned blocks=std::stoul(argv[1]),warmup=std::stoul(argv[2]),offset=std::stoul(argv[3]);check(blocks&&warmup,"block counts");
  cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(2,&cpus);check(sched_setaffinity(0,sizeof(cpus),&cpus)==0,"control cpu");Service service;
  for(unsigned version=1;version<=3;++version)service.request(fresh(),"seed",-1,false,version-1);
  const unsigned permutations[6][3]={{0,1,2},{1,2,0},{2,0,1},{2,1,0},{1,0,2},{0,2,1}};
  unsigned next=3,last_selected=0;
  for(unsigned block=0;block<warmup+blocks;++block){bool measured=block>=warmup;int round=measured?int(block-warmup):-1-int(block);
   for(unsigned order=0;order<3;++order){unsigned arm=permutations[(block+offset)%6][order];
    // Each trial starts with the same amount of untimed preparation. A fresh
    // version releases older unused journals. Two active selections then
    // remove version 2 from the current slots without executing callbacks.
    service.request(fresh(),"normalize",round,false,order);unsigned normalized=++next;
    service.request(select(1),"reset",round,false,order);service.request(select(3),"erase-slot",round,false,order);
    // Both paths make two active selections. Only the cached path leaves a
    // slot for version 2 before returning the batch to native execution.
    service.request(select(arm==1?2:normalized),"prime",round,false,order);
    service.request(select(1),"reset",round,false,order);service.request(unlink_all(),"native",round,false,order);
    std::string tag=std::to_string(block)+"-"+std::to_string(order);
    std::string native_before=service.request(json::Object{{"op","status"},{"counts",true}},"before-native",round,false,order);
    service.request(probe("/output/probe-native-"+tag+".csv"),"native-probe",round,false,order);
    std::string native_after=service.request(json::Object{{"op","status"},{"counts",true}},"after-native",round,false,order);check_delta(native_before,native_after,0);
    service.request(arm==0?fresh():select(2),arm==0?"fresh":arm==1?"cached":"rebuilt",round,measured,order);if(arm==0)++next;
    unsigned published=arm==0?next:2;last_selected=published;
    std::string published_before=service.request(json::Object{{"op","status"},{"counts",true}},"before-published",round,false,order);
    service.request(probe("/output/probe-published-"+tag+".csv"),"published-probe",round,false,order);
    std::string published_after=service.request(json::Object{{"op","status"},{"counts",true}},"after-published",round,false,order);check_delta(published_before,published_after,published);
    std::string before_refusal=service.request(json::Object{{"op","status"},{"counts",true}},"before-refusal",round,false,order);
    std::string rejected=service.request(refused(),"refused",round,false,order,-ECANCELED);unsigned staged=++next;
    check(bindings(rejected)==bindings(published_after),"refusal preserved bindings");
    std::string after_refusal=service.request(json::Object{{"op","status"},{"counts",true}},"after-refusal",round,false,order);check_delta(before_refusal,after_refusal,0);check(bindings(after_refusal)==bindings(published_after),"refusal readback");
    service.request(probe("/output/probe-refused-"+tag+".csv"),"refused-probe",round,false,order);
    std::string after_held=service.request(json::Object{{"op","status"},{"counts",true}},"after-held",round,false,order);check_delta(after_refusal,after_held,published);
    service.request(select(staged),"resident-retry",round,false,order);
    std::string before_retry=service.request(json::Object{{"op","status"},{"counts",true}},"before-retry",round,false,order);check_extension(after_held,before_retry,staged);
    service.request(probe("/output/probe-retried-"+tag+".csv"),"retried-probe",round,false,order);
    std::string after_retry=service.request(json::Object{{"op","status"},{"counts",true}},"after-retry",round,false,order);check_delta(before_retry,after_retry,staged);
    std::string restored=service.request(json::Object{{"op","rollback"}},"retry-rollback",round,false,order);check(bindings(restored)==bindings(published_after),"retry rollback bindings");
    std::string before_restore=service.request(json::Object{{"op","status"},{"counts",true}},"before-restored",round,false,order);check_delta(after_retry,before_restore,0);
    service.request(probe("/output/probe-restored-"+tag+".csv"),"restored-probe",round,false,order);
    std::string after_restore=service.request(json::Object{{"op","status"},{"counts",true}},"after-restored",round,false,order);check_delta(before_restore,after_restore,published);
   }
  }
  std::string historical=service.request(json::Object{{"op","rollback"}},"history-unpublish",-1,false,0);auto historical_value=json::parse(historical);check(historical_value&&historical_value->getAsObject()->getArray("bindings")->empty(),"refused transaction absent from history");
  std::string native_before=service.request(json::Object{{"op","status"},{"counts",true}},"history-before-native",-1,false,0);
  service.request(probe("/output/probe-history-native.csv"),"history-native-probe",-1,false,0);
  std::string native_after=service.request(json::Object{{"op","status"},{"counts",true}},"history-after-native",-1,false,0);check_delta(native_before,native_after,0);
  service.request(select(last_selected),"history-republish",-1,false,0);
  std::string before=service.request(json::Object{{"op","status"},{"counts",true}},"history-before-published",-1,false,0);
  service.request(probe("/output/probe-history-published.csv"),"history-published-probe",-1,false,0);
  std::string after=service.request(json::Object{{"op","status"},{"counts",true}},"history-after-published",-1,false,0);check_delta(before,after,last_selected);
  service.request(select(1),"restore",-1,false,0);
  std::ifstream commands("/directory-commands.jsonl");check(bool(commands),"stage commands");std::string line;while(std::getline(commands,line)){auto value=json::parse(line);check(bool(value)&&value->getAsObject(),"stage request");if(value->getAsObject()->getString("op")=="status")(*value->getAsObject())["counts"]=true;std::cout<<service.request(std::move(*value->getAsObject()),"stage",-1,false,0)<<'\n';std::cout.flush();}
  service.finish();return 0;
 }catch(const std::exception &error){std::cerr<<"bridge: "<<error.what()<<" errno="<<errno<<'\n';return 2;}
}
