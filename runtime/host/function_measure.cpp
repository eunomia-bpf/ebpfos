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
#include <fcntl.h>
#include <unistd.h>
#include <sched.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>

static clockid_t timing_clock=CLOCK_MONOTONIC_RAW;
static const char *timing_name="CLOCK_MONOTONIC_RAW";
static uint64_t now(){timespec t{};if(clock_gettime(timing_clock,&t))exit(90);return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;}
static int waited(pid_t p){int s=0;pid_t rc;do{rc=waitpid(p,&s,0);}while(rc<0&&errno==EINTR);return rc==p&&WIFEXITED(s)?WEXITSTATUS(s):255;}
static std::string json(const llvm::json::Value &v){std::string s;llvm::raw_string_ostream out(s);out<<llvm::formatv("{0}",v);return s;}
static llvm::json::Value read_json(const char *path){auto b=llvm::MemoryBuffer::getFile(path);if(!b)exit(2);auto v=llvm::json::parse((*b)->getBuffer());if(!v)exit(2);return std::move(*v);}

struct Session {
 FILE *input=nullptr,*output=nullptr;pid_t pid=-1;std::ofstream commands,replies;unsigned serial=0;
 void start(char **argv){
  std::string directory=std::string(argv[4])+"/server";if(mkdir(directory.c_str(),0700))exit(3);
  int in[2],out[2];if(pipe2(in,O_CLOEXEC)||pipe2(out,O_CLOEXEC))exit(3);
  pid=fork();if(!pid){dup2(in[0],0);dup2(out[1],1);for(int fd:{in[0],in[1],out[0],out[1]})close(fd);
   execl(argv[1],argv[1],argv[2],argv[3],"commands","-",directory.c_str(),nullptr);_exit(127);}
  if(pid<0)exit(3);close(in[0]);close(out[1]);input=fdopen(in[1],"w");output=fdopen(out[0],"r");
  commands.open(std::string(argv[4])+"/command-times.csv");commands<<"command,operation,begin_ns,end_ns,elapsed_ns,errno,partial,recovery_pending,active_matches,clock\n";
  replies.open(std::string(argv[4])+"/command-replies.jsonl");
 }
 bool command(const std::string &op,const std::vector<std::string>&names,bool linked){
  llvm::json::Array functions;for(auto &n:names)functions.push_back(n);
  auto line=json(llvm::json::Object{{"op",op},{"functions",std::move(functions)}});auto begin=now();
  if(fputs((line+"\n").c_str(),input)<0||fflush(input))return false;
  char *buffer=nullptr;size_t size=0;ssize_t count=getline(&buffer,&size,output);auto end=now();
  if(count<=0){free(buffer);return false;}replies<<buffer;replies.flush();auto parsed=llvm::json::parse(buffer);free(buffer);
  if(!parsed||!parsed->getAsObject())return false;auto &r=*parsed->getAsObject();
  auto rc=r.getInteger("errno").value_or(-999);bool partial=r.getBoolean("partial").value_or(true),pending=r.getBoolean("recovery_pending").value_or(true);
  std::set<std::string> actual,expected;if(linked)expected.insert(names.begin(),names.end());auto *a=r.getArray("active");
  if(a)for(auto &v:*a)if(auto n=v.getAsString())actual.insert(n->str());bool matches=a&&actual==expected;
  commands<<serial++<<','<<op<<','<<begin<<','<<end<<','<<end-begin<<','<<rc<<','<<partial<<','<<pending<<','<<matches<<','<<timing_name<<'\n';commands.flush();
  return !rc&&!partial&&!pending&&matches;
 }
 int finish(){if(!input)return 0;fclose(input);input=nullptr;fclose(output);output=nullptr;return waited(pid);}
 ~Session(){finish();}
};

int main(int argc,char **argv){
 // CONTROLLER CATALOG MANAGER OUTPUT native|resident PLAN
 if(argc!=7)return 2;bool native=!strcmp(argv[5],"native");if(!native&&strcmp(argv[5],"resident"))return 2;
 auto value=read_json(argv[6]);auto *plan=value.getAsObject();if(!plan)return 2;
 auto clock=plan->getString("clock").value_or("CLOCK_MONOTONIC_RAW");
 if(clock=="CLOCK_MONOTONIC"){timing_clock=CLOCK_MONOTONIC;timing_name="CLOCK_MONOTONIC";}else if(clock!="CLOCK_MONOTONIC_RAW")return 2;
 auto *selection=plan->getArray("functions"),*workloads=plan->getArray("workloads");if(!selection||!workloads||workloads->empty())return 2;
 std::vector<std::string> names;for(auto &v:*selection){auto n=v.getAsString();if(!n)return 2;names.push_back(n->str());}if(names.empty())return 2;
 int rounds=plan->getInteger("rounds").value_or(0),samples=plan->getInteger("samples").value_or(0),warmups=plan->getInteger("warmups").value_or(-1);
 if(rounds<=0||samples<=0||warmups<0)return 2;
 cpu_set_t cpu;CPU_ZERO(&cpu);CPU_SET(0,&cpu);if(sched_setaffinity(0,sizeof(cpu),&cpu))return 3;
 std::ofstream jobs(std::string(argv[4])+"/measurement-jobs.csv");jobs<<"job,round,phase,linked,workload,warmup,begin_ns,end_ns,elapsed_ns,exit_status,clock\n";
 Session server;if(!native){server.start(argv);
  // Price steady workloads only after the actual cold verification/link and
  // restoration. Both native neighbors retain the same loaded server/code.
  if(!server.command("link",names,true)||!server.command("unlink",names,false))return 4;
 }
 unsigned serial=0;int errors=0;
 auto begin=now();
 for(int round=0;round<rounds&&!errors;++round)for(int phase=0;phase<3&&!errors;++phase){
  bool linked=!native&&phase==1;
  if(!native&&!server.command(linked?"link":"unlink",names,linked)){errors++;break;}
  for(auto &w:*workloads){
   auto *work=w.getAsObject();if(!work)return 2;auto label=work->getString("name");auto *args=work->getArray("argv");
   if(!label||!args||args->empty()||label->contains(','))return 2;
   for(int sample=0;sample<warmups+samples;++sample){
    unsigned job=serial++;std::string prefix=std::string(argv[4])+"/job-"+std::to_string(job);std::vector<std::string> strings;
    for(auto &arg:*args){auto s=arg.getAsString();if(!s)return 2;strings.push_back(s->str()=="@OUTPUT@"?prefix:s->str());}
    std::vector<char*> command;for(auto &s:strings)command.push_back(s.data());command.push_back(nullptr);
    auto start=now();pid_t child=fork();
    if(!child){int fd=open((prefix+".log").c_str(),O_WRONLY|O_CREAT|O_TRUNC,0600);if(fd<0||dup2(fd,1)<0||dup2(fd,2)<0)_exit(126);close(fd);execv(command[0],command.data());_exit(127);}
    int rc=child<0?255:waited(child);auto end=now();errors+=rc!=0;
    jobs<<job<<','<<round<<','<<phase<<','<<linked<<','<<label->str()<<','<<(sample<warmups)<<','<<start<<','<<end<<','<<end-start<<','<<rc<<','<<timing_name<<'\n';jobs.flush();
    if(errors)break;
   }
   if(errors)break;
  }
 }
 int rc=server.finish();errors+=rc!=0;
 std::ofstream(std::string(argv[4])+"/measurement-summary.csv")<<"errors,native,jobs,round_ns,clock\n"<<errors<<','<<native<<','<<serial<<','<<now()-begin<<','<<timing_name<<'\n';
 return errors?1:0;
}
