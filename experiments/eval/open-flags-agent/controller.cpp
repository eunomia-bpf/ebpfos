// SPDX-License-Identifier: GPL-2.0-only
#define main rt_retained_main
#include "ondemand_switch.cpp"
#undef main
#include <sched.h>
#include <sys/prctl.h>
#include <sys/stat.h>
#include <time.h>
static uint64_t ns(){timespec t{};if(clock_gettime(CLOCK_MONOTONIC_RAW,&t))_exit(90);return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;}
static int waited(pid_t pid){int status=0;if(pid<=0||waitpid(pid,&status,0)!=pid)return -1;return WIFEXITED(status)?WEXITSTATUS(status):128+WTERMSIG(status);}
static bool fixture(){
 if(mkdir("/tmp/input",0700)&&errno!=EEXIST)return false;
 for(unsigned i=0;i<16;++i){std::string name="/tmp/input/f"+std::to_string(i);int fd=open(name.c_str(),O_CREAT|O_TRUNC|O_WRONLY,0600);if(fd<0)return false;unsigned char data[16384];for(unsigned j=0;j<sizeof(data);++j)data[j]=(i*17+j)%251;bool ok=write(fd,data,sizeof(data))==sizeof(data);::close(fd);if(!ok)return false;}
 return true;
}
static bool extracted(const std::string &directory){
 for(unsigned i=0;i<16;++i){std::string name=directory+"/f"+std::to_string(i);int fd=open(name.c_str(),O_RDONLY);if(fd<0)return false;unsigned char data[16384],extra;ssize_t n=read(fd,data,sizeof(data));bool ok=n==sizeof(data)&&read(fd,&extra,1)==0;::close(fd);for(unsigned j=0;ok&&j<sizeof(data);++j)ok=data[j]==(i*17+j)%251;unlink(name.c_str());if(!ok)return false;}return rmdir(directory.c_str())==0;
}
// Both processes are the installed unmodified BusyBox tar. The launcher sets
// the declared pipe size and validates every extracted file outside pricing.
#ifdef WK_APPLICATION_COUNTS
static RtObserver *timed_observer=nullptr;
static std::ofstream *timed_counts=nullptr;
static unsigned timed_version=0;
#endif
static int tar_job(unsigned job,uint64_t &elapsed){
 std::string directory="/tmp/out"+std::to_string(job);if(mkdir(directory.c_str(),0700))return 10;
#ifdef WK_APPLICATION_COUNTS
 unsigned long long before[2]{},after[2]{};
 if(!timed_observer||!timed_observer->count_snapshot(1,before[0])||!timed_observer->count_snapshot(2,before[1]))return 40;
#endif
 auto begin=ns();int pipes[2];if(pipe(pipes)||fcntl(pipes[0],F_SETPIPE_SZ,65536)!=65536)return 11;
 pid_t producer=fork();if(!producer){if(dup2(pipes[1],1)<0)_exit(12);::close(pipes[0]);::close(pipes[1]);execl("/bin/busybox","busybox","tar","-cf","-","-C","/tmp/input",".",nullptr);_exit(13);}
 pid_t consumer=fork();if(!consumer){if(dup2(pipes[0],0)<0)_exit(14);::close(pipes[0]);::close(pipes[1]);execl("/bin/busybox","busybox","tar","-xf","-","-C",directory.c_str(),nullptr);_exit(15);}
 ::close(pipes[0]);::close(pipes[1]);int a=waited(producer),b=waited(consumer);elapsed=ns()-begin;
#ifdef WK_APPLICATION_COUNTS
 if(!timed_observer->count_snapshot(1,after[0])||!timed_observer->count_snapshot(2,after[1])||after[0]<before[0]||after[1]<before[1])return 41;
 *timed_counts<<job<<','<<timed_version<<','<<after[0]-before[0]<<','<<after[1]-before[1]<<'\n';timed_counts->flush();
#endif
 return a||b||!extracted(directory)?16:0;
}
static int exec_job(uint64_t &elapsed){
 auto begin=ns();pid_t child=fork();if(!child){execl("/bin/busybox","busybox","sh","-c","i=0; while [ $i -lt 100 ]; do /bin/busybox true || exit 1; i=$((i+1)); done",nullptr);_exit(17);}int rc=waited(child);elapsed=ns()-begin;return rc;
}
static bool call_check(bool,int,uint64_t value){
 int flags=value==0?O_RDONLY:value==1?O_RDONLY|O_CLOEXEC:value==2?O_DIRECTORY:value==3?O_PATH:O_WRONLY;
 errno=0;int fd=open("/tmp/input/f0",flags);int error=errno;
 if(value==2)return fd<0&&error==ENOTDIR;
 if(fd<0)return false;struct stat st{};bool pass=fstat(fd,&st)==0&&st.st_size==16384;
 if(value==1)pass=pass&&(fcntl(fd,F_GETFD)&FD_CLOEXEC);
 if(value==0){unsigned char byte=255;pass=pass&&read(fd,&byte,1)==1&&byte==0;}
 return ::close(fd)==0&&pass;
}
int main(int argc,char **argv){
 if(argc!=4)return 2;bool pipe_target=true,native=!strcmp(argv[2],"native"),counted=!strcmp(argv[2],"counted"),reverse=!strcmp(argv[3],"reverse");
 if(strcmp(argv[1],"open"))return 2;
 const unsigned samples=counted?2:12,cost_samples=counted?2:21,cost_units=counted?64:4096,future=counted?2:100;
 cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(0,&affinity);if(sched_setaffinity(0,sizeof(affinity),&affinity)||!fixture())return 3;
 auto round_begin=ns();int errors=0;std::string name="build_open_flags";
 std::ofstream journal("/output/journal.csv"),patches("/output/entry-bytes.csv"),requests("/output/requests.csv"),jobs("/output/jobs.csv"),calls("/output/calls.csv"),checks("/output/checks.csv");
 journal<<"step,transport_rc,result,active_version,descriptor,recovery\n";patches<<"phase,module,function,version,trace_address,word0,word1,target,matched,dump_prefix\n";requests<<"phase,from,to,elapsed_ns,rc,scope\n";jobs<<"phase,version,repeat,elapsed_ns,result,confirmed\n";calls<<"phase,version,repeat,units,elapsed_ns,errors\n";checks<<"phase,version,input,passed\n";
 Candidate c{};c.name=name;c.module=pipe_target?"fs":"kernel";Loaded manager{};rt_entry_request r{};btf *types=nullptr;RtObserver observer;unsigned active=0;
 if(!native){
  manager=load("/manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 4;
  c.first=load("/v0.o",name.c_str(),"/fields.tsv","/output/original");c.second=load("/v1.o",name.c_str(),"/fields.tsv","/output/proposed");if(c.first.rc||c.second.rc)return 5;
  types=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(types))return 6;
  int nid=btf__find_by_name_kind(types,name.c_str(),BTF_KIND_FUNC),id=btf__find_by_name_kind(bpf_object__btf(c.first.object),name.c_str(),BTF_KIND_FUNC),second=btf__find_by_name_kind(bpf_object__btf(c.second.object),name.c_str(),BTF_KIND_FUNC);if(nid<=0||id<=0||second!=id)return 7;
  auto file=llvm::MemoryBuffer::getFile("/site.json");if(!file)return 8;auto parsed=llvm::json::parse((*file)->getBuffer());auto *entries=parsed?parsed->getAsObject()->getArray("entries"):nullptr;if(!entries||entries->size()!=1)return 8;auto ip=(*entries)[0].getAsObject()->getInteger("trace_address");if(!ip)return 8;c.ip=*ip;
  c.first_target=target(c.first,id,"/output/original");c.second_target=target(c.second,id,"/output/proposed");if(!c.first_target||!c.second_target)return 9;c.bindings[0].dump="original";c.bindings[1].dump="proposed";c.entry={unsigned(nid),unsigned(id),unsigned(c.first.fd),unsigned(c.second.fd)};r.count=1;r.entries[0]=c.entry;
  r.entries[0].compiled_function=0;if(request(manager,r,journal,"invalid-cold-open")>=0||r.descriptor>=0)return 18;r.entries[0]=c.entry;if(request(manager,r,journal,"open"))return 19;
  r.operation=5;r.probe_address=c.ip;if(request(manager,r,journal,"native-before")||r.probe_result)return 20;c.before[0]=r.probe_first;c.before[1]=r.probe_second;
  if(counted){std::ofstream("/output/sample-attachments.csv")<<"function,version,slot,rc\n";if(!observer.open("/sample-plan.json","/observer.o",true))return 21;observer.attach(c.first.fd,name,1);observer.attach(c.second.fd,name,2);std::ifstream report("/output/sample-attachments.csv");std::string line;unsigned attached=0;std::getline(report,line);while(std::getline(report,line)){if(line.size()<2||line.substr(line.size()-2)!=",0")return 21;++attached;}if(attached!=2)return 21;}
 }
 auto qualified=ns();std::ofstream("/output/qualification.csv")<<"elapsed_ns\n"<<qualified-round_begin<<'\n';
#ifdef WK_APPLICATION_COUNTS
 std::ofstream timed("/output/timed-application-counts.csv");timed<<"job,active_version,original_calls,proposed_calls\n";timed_observer=&observer;timed_counts=&timed;
 std::ofstream application_counts("/output/application-counts.csv");application_counts<<"phase,active_version,repeat,original_calls,proposed_calls\n";
#endif
 auto select=[&](unsigned phase,unsigned desired){
  if(native)desired=0;
  if(!native&&!code(manager,r,journal,patches,c,active,"before-"+std::to_string(phase)))return false;
  r.operation=1;r.from=active;r.to=desired;auto begin=ns();int rc=native?0:request(manager,r,journal,"select-"+std::to_string(phase));auto end=ns();requests<<phase<<','<<active<<','<<desired<<','<<end-begin<<','<<rc<<",global API plus journal receipt wall\n";requests.flush();if(rc)return false;active=desired;
#ifdef WK_APPLICATION_COUNTS
  timed_version=active;
#endif
  return native||code(manager,r,journal,patches,c,active,"after-"+std::to_string(phase));
 };
 std::vector<uint64_t> times[5];unsigned sequence=0;int fds[2];if(pipe(fds))return 22;
 const unsigned order[]={0,reverse?2u:1u,0,reverse?1u:2u,0};
 for(unsigned phase=0;phase<5;++phase){if(!select(phase,order[phase]))return 23;
  std::vector<uint64_t> inputs{0,1,2,3,4};
  for(auto input:inputs){bool pass=call_check(pipe_target,fds[0],input);checks<<phase<<','<<active<<','<<input<<','<<pass<<'\n';errors+=!pass;}checks.flush();
  for(unsigned repeat=0;repeat<cost_samples;++repeat){unsigned bad=0;auto begin=ns();for(unsigned n=0;n<cost_units;++n){int fd=open("/tmp/input/f0",O_RDONLY);if(fd<0)++bad;else bad+=::close(fd)!=0;}auto end=ns();calls<<phase<<','<<active<<','<<repeat<<','<<cost_units<<','<<end-begin<<','<<bad<<'\n';errors+=bad;}calls.flush();
  for(unsigned repeat=0;repeat<samples;++repeat){
#ifdef WK_APPLICATION_COUNTS
   unsigned long long before[2]{},after[2]{};if(!observer.count_snapshot(1,before[0])||!observer.count_snapshot(2,before[1]))return 26;
#endif
   uint64_t elapsed=0;int rc=pipe_target?tar_job(sequence++,elapsed):exec_job(elapsed);errors+=rc!=0;times[phase].push_back(elapsed);jobs<<phase<<','<<active<<','<<repeat<<','<<elapsed<<','<<rc<<",0\n";jobs.flush();
#ifdef WK_APPLICATION_COUNTS
   if(!observer.count_snapshot(1,after[0])||!observer.count_snapshot(2,after[1]))return 27;
   if(after[0]<before[0]||after[1]<before[1])return 28;
   application_counts<<phase<<','<<active<<','<<repeat<<','<<after[0]-before[0]<<','<<after[1]-before[1]<<'\n';application_counts.flush();
#endif
  }
 }
 unsigned proposed_phase=reverse?1:3,original_phase=reverse?3:1;std::vector<double> gains;unsigned wins=0;
 for(unsigned i=0;i<samples;++i){uint64_t baseline=std::min({times[proposed_phase-1][i],times[proposed_phase+1][i],times[original_phase][i]});double gain=1.0-double(times[proposed_phase][i])/baseline;gains.push_back(gain);wins+=gain>=.05;}
 std::sort(gains.begin(),gains.end());double median=(gains[(samples-1)/2]+gains[samples/2])/2;
 std::vector<uint64_t> native_times=times[proposed_phase-1];std::sort(native_times.begin(),native_times.end());double credit=std::max(0.0,median)*native_times[native_times.size()/2]*future;
 bool keep=!native&&!counted&&!errors&&wins*4>=samples*3&&median>=.05&&credit>qualified-round_begin;
 std::ofstream("/output/decision.csv")<<"wins,samples,median_gain,projected_credit_ns,qualification_ns,future_jobs,keep,errors,scope\n"<<wins<<','<<samples<<','<<median<<','<<credit<<','<<qualified-round_begin<<','<<future<<','<<keep<<','<<errors<<",global trial; per-process binding unavailable\n";
 if(!select(5,keep?2:0))return 24;
 for(unsigned repeat=0;repeat<future;++repeat){uint64_t elapsed=0;int rc=pipe_target?tar_job(sequence++,elapsed):exec_job(elapsed);errors+=rc!=0;jobs<<5<<','<<active<<','<<repeat<<','<<elapsed<<','<<rc<<",1\n";jobs.flush();}
 // This is a real restoration if a proposal was kept, otherwise a sham.
 if(!select(6,0))return 25;
 if(!native){r.operation=4;if(request(manager,r,journal,"rollback"))++errors;if(!code(manager,r,journal,patches,c,0,"restored"))++errors;if(counted)observer.finish();r.operation=3;if(request(manager,r,journal,"release"))++errors;btf__free(types);close(c.first);close(c.second);close(manager);}
 ::close(fds[0]);::close(fds[1]);std::ofstream("/output/summary.csv")<<"errors,native,counted,reverse,samples,future_jobs,keep,round_ns,clock\n"<<errors<<','<<native<<','<<counted<<','<<reverse<<','<<samples<<','<<future<<','<<keep<<','<<ns()-round_begin<<",CLOCK_MONOTONIC_RAW\n";return errors?1:0;
}
