// SPDX-License-Identifier: GPL-2.0-only
#include <algorithm>
#include <array>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iterator>
#include <sstream>
#include <string>
#include <vector>
#include <fcntl.h>
#include <sched.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
static unsigned long long now(){timespec t={};if(clock_gettime(CLOCK_MONOTONIC,&t))_exit(90);return t.tv_sec*1000000000ULL+t.tv_nsec;}
[[noreturn]] static void fail(const char *s){perror(s);_exit(91);}
static std::string read(const std::string &path){std::ifstream in(path,std::ios::binary);if(!in)fail("read file");return {std::istreambuf_iterator<char>(in),{}};}
int main(int argc,char **argv){
 if(argc!=3)return 2;unsigned copy=std::stoul(argv[1]),arm=std::stoul(argv[2]);if((copy!=1&&copy!=2)||arm>1)return 2;
 rlimit files={};if(getrlimit(RLIMIT_NOFILE,&files))fail("fd limit read");auto inherited=files;if(files.rlim_cur<4096){if(files.rlim_max<4096)fail("fd hard limit");files.rlim_cur=4096;if(setrlimit(RLIMIT_NOFILE,&files))fail("fd soft limit");}if(getrlimit(RLIMIT_NOFILE,&files))fail("fd limit readback");std::ofstream("/output/fd-limit.csv")<<"inherited_soft,inherited_hard,actual_soft,actual_hard\n"<<inherited.rlim_cur<<','<<inherited.rlim_max<<','<<files.rlim_cur<<','<<files.rlim_max<<'\n';
 cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(0,&affinity);if(sched_setaffinity(0,sizeof(affinity),&affinity))fail("controller affinity");
 {std::ofstream clock("/sys/devices/system/clocksource/clocksource0/current_clocksource");clock<<"hpet";}usleep(2000000);if(read("/sys/devices/system/clocksource/clocksource0/current_clocksource")!="hpet\n")fail("clocksource");
 if(sysconf(_SC_NPROCESSORS_ONLN)!=8)fail("eight online guest CPUs required");std::ofstream("/output/capacity.csv")<<"online_cpus,callers\n8,32\n";
 std::ofstream("/output/instrumentation.csv")<<"task_clock_counters,inheritance_probe\n0,0\n";
 const std::array<std::string,1> packs={"heldout"};std::array<std::string,1> expected_idx,expected_hash;expected_idx[0]=read("/heldout.expected.idx");expected_hash[0]=read("/heldout.expected.hash");auto pack_for=[](unsigned,unsigned){return 0U;};
 std::ofstream("/output/algorithm.csv")<<"copy,algorithm,callers,future_jobs,batches\n"<<copy<<','<<(arm?"native-candidate":"native-original")<<",32,16384,512\n";
std::ofstream jobs("/output/jobs.csv"),batches("/output/batches.csv");
 jobs<<"stage,workers,arm,block,replay,ordinal,worker,compiled,version,hash,index_bytes,index_match,calls,bytes,commands,pack\n";
 batches<<"stage,workers,arm,block,replay,ordinal,batch_ns,jobs\n";
 const std::array<std::string,2> arms={"native-original","native-candidate"};
 auto batch=[&](unsigned block){const std::string stage="timed";const unsigned workers=32,replay=0,ordinal=0;
  std::array<unsigned,32> active={};for(unsigned slot=0;slot<workers;++slot)active[slot]=copy==1?slot:31-slot;
  int release[2];if(pipe(release))fail("release pipe");std::array<pid_t,32> children={};auto begin=now();
  for(unsigned slot=0;slot<workers;++slot){unsigned worker=active[slot];bool compiled=false;unsigned version=1;children[slot]=fork();if(children[slot]<0)fail("fork");
   if(!children[slot]){close(release[1]);cpu_set_t cpu;CPU_ZERO(&cpu);CPU_SET(worker%8,&cpu);if(sched_setaffinity(0,sizeof(cpu),&cpu))_exit(92);char token;if(::read(release[0],&token,1)!=1)_exit(93);close(release[0]);
    std::string path="/output/job-"+std::to_string(worker);int fd=open((path+".stdout").c_str(),O_CREAT|O_TRUNC|O_WRONLY,0600);if(fd<0||dup2(fd,1)<0)_exit(94);close(fd);
    setenv("GIT_CONFIG_NOSYSTEM","1",1);setenv("GIT_CONFIG_GLOBAL","/dev/null",1);
    {setenv("WK_CRC_MODE",compiled?"compiled":"native",1);setenv("WK_CRC_PROGRAM_FD",std::to_string(-1).c_str(),1);setenv("WK_CRC_MAP_FD",std::to_string(-1).c_str(),1);setenv("WK_CRC_VERSION",std::to_string(version).c_str(),1);setenv("WK_CRC_RECEIPT",(path+".receipt").c_str(),1);}
    const std::string input="/"+packs[pack_for(block,worker)]+".pack";execl("/ld.so","ld.so","--library-path","/","--preload",arm==0?"/wkcrc-original.so":"/wkcrc.so","/git","index-pack","-o",(path+".idx").c_str(),input.c_str(),nullptr);_exit(95);
   }
  }
  close(release[0]);std::array<char,32> tokens;tokens.fill(1);if(write(release[1],tokens.data(),workers)!=ssize_t(workers))fail("release workers");close(release[1]);
  for(unsigned worker=0;worker<workers;++worker){int status=0;if(waitpid(children[worker],&status,0)!=children[worker]||status)fail("Git worker");}
  auto elapsed=now()-begin;batches<<stage<<','<<workers<<','<<arms[arm]<<','<<block<<','<<replay<<','<<ordinal<<','<<elapsed<<','<<workers<<'\n';batches.flush();
  for(unsigned slot=0;slot<workers;++slot){unsigned worker=active[slot];std::string path="/output/job-"+std::to_string(worker);auto hash=read(path+".stdout");while(!hash.empty()&&(hash.back()=='\n'||hash.back()=='\r'))hash.pop_back();auto index=read(path+".idx");unsigned pack=pack_for(block,worker);if(hash!=expected_hash[pack]||index!=expected_idx[pack])fail("Git output differs");unsigned long long calls=0,bytes=0,commands=0;bool compiled=false;unsigned version=1;
   {std::ifstream in(path+".receipt");std::string line;getline(in,line);getline(in,line);std::replace(line.begin(),line.end(),',',' ');std::istringstream fields(line);unsigned c=0,v=0;fields>>c>>calls>>bytes>>commands>>v;if(!fields||c!=unsigned(compiled)||v!=version||!calls||!bytes||!commands)fail("provider receipt");unlink((path+".receipt").c_str());}
   jobs<<stage<<','<<workers<<','<<arms[arm]<<','<<block<<','<<replay<<','<<ordinal<<','<<worker<<','<<compiled<<','<<version<<','<<hash<<','<<index.size()<<",1,"<<calls<<','<<bytes<<','<<commands<<','<<packs[pack]<<'\n';jobs.flush();unlink((path+".idx").c_str());unlink((path+".stdout").c_str());
  }
 };
 for(unsigned block=0;block<512;++block)batch(block);
 if(read("/sys/devices/system/clocksource/clocksource0/current_clocksource")!="hpet\n")fail("clock changed");std::ofstream("/output/clock.csv")<<"start,end\nhpet,hpet\n";std::ofstream("/output/complete.csv")<<"complete,errors\n1,0\n";return 0;
}
