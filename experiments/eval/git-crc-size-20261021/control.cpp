// SPDX-License-Identifier: GPL-2.0-only
#define main wk_archived_resident_main
#include "resident-control.cpp"
#undef main
#include <array>
int main(int argc,char **argv){
 if(argc!=2)return 2;unsigned copy=std::stoul(argv[1]);if(copy!=1&&copy!=2)return 2;
 cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(0,&affinity);if(sched_setaffinity(0,sizeof(affinity),&affinity))fail("affinity");{std::ofstream clock("/sys/devices/system/clocksource/clocksource0/current_clocksource");clock<<"hpet";}usleep(2000000);if(read("/sys/devices/system/clocksource/clocksource0/current_clocksource")!="hpet\n")fail("clocksource");
 std::ofstream transitions("/output/transitions.csv");transitions<<"phase,operation,elapsed_ns,result,crc,calls\n";std::ofstream checks("/output/checks.csv");checks<<"phase,seed,length,expected,result,version\n";
 std::unique_ptr<component> original,selected;
 if(copy==2)selected=std::make_unique<component>("selected",true,transitions);
 original=std::make_unique<component>("original",false,transitions);
 if(!selected)selected=std::make_unique<component>("selected",true,transitions);
 original->boundaries("base",checks);selected->boundaries("base",checks);selected->publish("proposal");selected->boundaries("proposal",checks);
 std::ofstream jobs("/output/jobs.csv");jobs<<"fixture,stage,arm,block,replay,ordinal,job_ns,compiled,version,hash,index_bytes,index_match,calls,bytes,commands\n";
 const std::array<std::string,4> arms={"original","selected","native-source","native-zlib"};std::vector<std::string> fixtures={"source-1","source-4","source-32","source-128","uniform-1","uniform-4","uniform-32","uniform-128"};if(copy==2)std::reverse(fixtures.begin(),fixtures.end());
 for(const auto &fixture:fixtures){
  auto expected_idx=read("/"+fixture+"-expected.idx"),expected_hash=read("/"+fixture+"-expected.hash");const auto pack="/"+fixture+"-input.pack";
  auto job=[&](const std::string &stage,unsigned arm,unsigned block,unsigned replay,unsigned ordinal){
   component *part=arm==0?original.get():arm==1?selected.get():nullptr;bool compiled=part!=nullptr;unsigned version=arm==1?3:1;auto begin=now();pid_t child=fork();if(child<0)fail("fork");
   if(!child){int fd=open("/output/job.stdout",O_CREAT|O_TRUNC|O_WRONLY,0600);if(fd<0||dup2(fd,1)<0)_exit(93);close(fd);setenv("GIT_CONFIG_NOSYSTEM","1",1);setenv("GIT_CONFIG_GLOBAL","/dev/null",1);if(arm!=3){setenv("WK_CRC_MODE",compiled?"compiled":"native",1);setenv("WK_CRC_PROGRAM_FD",std::to_string(compiled?part->target:-1).c_str(),1);setenv("WK_CRC_MAP_FD",std::to_string(compiled?part->owned:-1).c_str(),1);setenv("WK_CRC_VERSION",std::to_string(version).c_str(),1);setenv("WK_CRC_RECEIPT","/output/job.receipt",1);}
    if(arm==3)execl("/ld.so","ld.so","--library-path","/","/git","index-pack","-o","/output/job.idx",pack.c_str(),nullptr);else execl("/ld.so","ld.so","--library-path","/","--preload","/wkcrc.so","/git","index-pack","-o","/output/job.idx",pack.c_str(),nullptr);_exit(94);}
   int status=0;if(waitpid(child,&status,0)!=child||status)fail("Git job");auto elapsed=now()-begin;auto hash=read("/output/job.stdout");while(!hash.empty()&&(hash.back()=='\n'||hash.back()=='\r'))hash.pop_back();auto index=read("/output/job.idx");if(hash!=expected_hash||index!=expected_idx)fail("Git output differs");unsigned long long calls=0,bytes=0,commands=0;
   if(arm!=3){std::ifstream in("/output/job.receipt");std::string line;getline(in,line);getline(in,line);std::replace(line.begin(),line.end(),',',' ');std::istringstream fields(line);unsigned c=0,v=0;fields>>c>>calls>>bytes>>commands>>v;if(!fields||c!=unsigned(compiled)||v!=version||!calls||!bytes||!commands)fail("provider receipt");unlink("/output/job.receipt");}
   jobs<<fixture<<','<<stage<<','<<arms[arm]<<','<<block<<','<<replay<<','<<ordinal<<','<<elapsed<<','<<compiled<<','<<version<<','<<hash<<','<<index.size()<<",1,"<<calls<<','<<bytes<<','<<commands<<'\n';jobs.flush();unlink("/output/job.idx");unlink("/output/job.stdout");
  };
  for(unsigned i=0;i<4;++i)job("warmup",copy==1?i:3-i,0,0,i);
  std::array<unsigned,4> order={0,1,2,3};unsigned block=0;
  do{auto base=order;if(copy==2)std::reverse(base.begin(),base.end());for(unsigned replay=0;replay<4;++replay)for(unsigned ordinal=0;ordinal<4;++ordinal)job("timed",base[(ordinal+replay)%4],block,replay,ordinal);++block;}while(std::next_permutation(order.begin(),order.end()));
 }
 selected.reset();original.reset();if(read("/sys/devices/system/clocksource/clocksource0/current_clocksource")!="hpet\n")fail("clock changed");std::ofstream("/output/clock.csv")<<"start,end\nhpet,hpet\n";std::ofstream("/output/complete.csv")<<"complete,errors\n1,0\n";return 0;
}
