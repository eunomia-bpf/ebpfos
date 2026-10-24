// SPDX-License-Identifier: GPL-2.0-only
#define main wk_archived_resident_main
#include "resident-control.cpp"
#undef main
#include <array>
#include <set>
int main(int argc,char **argv){
 if(argc!=2)return 2;unsigned copy=std::stoul(argv[1]);if(copy!=1&&copy!=2)return 2;
 cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(0,&affinity);if(sched_setaffinity(0,sizeof(affinity),&affinity))fail("controller affinity");
 {std::ofstream clock("/sys/devices/system/clocksource/clocksource0/current_clocksource");clock<<"hpet";}usleep(2000000);if(read("/sys/devices/system/clocksource/clocksource0/current_clocksource")!="hpet\n")fail("clocksource");
 if(sysconf(_SC_NPROCESSORS_ONLN)!=8)fail("eight online guest CPUs required");std::ofstream("/output/capacity.csv")<<"online_cpus,max_callers\n8,16\n";
 const std::array<std::string,3> packs={"uniform","source","delta"};std::array<std::string,3> expected_idx,expected_hash;for(unsigned i=0;i<3;++i){expected_idx[i]=read(("/"+packs[i]+".expected.idx").c_str());expected_hash[i]=read(("/"+packs[i]+".expected.hash").c_str());}
 const std::array<unsigned,4> mix={0,0,1,2};auto pack_for=[&](unsigned block,unsigned worker){return mix[(block+worker)%4];};
 std::array<std::unique_ptr<component>,16> original,selected;std::array<std::ofstream,16> transitions,checks;
 std::ofstream owners("/output/owners.csv");owners<<"worker,arm,map_id,cpu\n";std::set<unsigned> map_ids;
 for(unsigned allocation=0;allocation<16;++allocation){unsigned worker=copy==1?allocation:15-allocation;std::string id=std::to_string(worker);
  transitions[worker].open("/output/transitions-"+id+".csv");transitions[worker]<<"phase,operation,elapsed_ns,result,crc,calls\n";
  checks[worker].open("/output/checks-"+id+".csv");checks[worker]<<"phase,seed,length,expected,result,version\n";
  if(copy==2)selected[worker]=std::make_unique<component>(("selected-"+id).c_str(),true,transitions[worker]);
  original[worker]=std::make_unique<component>(("original-"+id).c_str(),false,transitions[worker]);
  if(!selected[worker])selected[worker]=std::make_unique<component>(("selected-"+id).c_str(),true,transitions[worker]);
  selected[worker]->boundaries("base",checks[worker]);selected[worker]->publish("proposal");selected[worker]->boundaries("proposal",checks[worker]);original[worker]->boundaries("base",checks[worker]);
  for(unsigned arm=0;arm<2;++arm){auto *part=arm?selected[worker].get():original[worker].get();bpf_map_info info={};unsigned size=sizeof(info);if(bpf_obj_get_info_by_fd(part->owned,&info,&size)||!map_ids.insert(info.id).second)fail("shared mutable CRC owner");owners<<worker<<','<<(arm?"selected":"original")<<','<<info.id<<','<<worker%8<<'\n';}
 }
 owners.close();std::ofstream jobs("/output/jobs.csv"),batches("/output/batches.csv");
 jobs<<"stage,workers,arm,block,replay,ordinal,worker,compiled,version,hash,index_bytes,index_match,calls,bytes,commands,pack\n";
 batches<<"stage,workers,arm,block,replay,ordinal,batch_ns,jobs\n";
 const std::array<std::string,4> arms={"original","selected","native-source","native-zlib"};
 auto batch=[&](const std::string &stage,unsigned workers,unsigned arm,unsigned block,unsigned replay,unsigned ordinal){
  std::array<unsigned,16> active={};for(unsigned slot=0;slot<workers;++slot)active[slot]=(block*4+replay+slot)%16;
  int release[2];if(pipe(release))fail("release pipe");std::array<pid_t,16> children={};auto begin=now();
  for(unsigned slot=0;slot<workers;++slot){unsigned worker=active[slot];auto *part=arm==0?original[worker].get():arm==1?selected[worker].get():nullptr;bool compiled=part!=nullptr,builtin=arm==3;unsigned version=arm==1?3:1;children[slot]=fork();if(children[slot]<0)fail("fork");
   if(!children[slot]){close(release[1]);cpu_set_t cpu;CPU_ZERO(&cpu);CPU_SET(worker%8,&cpu);if(sched_setaffinity(0,sizeof(cpu),&cpu))_exit(92);char token;if(::read(release[0],&token,1)!=1)_exit(93);close(release[0]);
    std::string path="/output/job-"+std::to_string(worker);int fd=open((path+".stdout").c_str(),O_CREAT|O_TRUNC|O_WRONLY,0600);if(fd<0||dup2(fd,1)<0)_exit(94);close(fd);
    setenv("GIT_CONFIG_NOSYSTEM","1",1);setenv("GIT_CONFIG_GLOBAL","/dev/null",1);
    if(!builtin){setenv("WK_CRC_MODE",compiled?"compiled":"native",1);setenv("WK_CRC_PROGRAM_FD",std::to_string(compiled?part->target:-1).c_str(),1);setenv("WK_CRC_MAP_FD",std::to_string(compiled?part->owned:-1).c_str(),1);setenv("WK_CRC_VERSION",std::to_string(version).c_str(),1);setenv("WK_CRC_RECEIPT",(path+".receipt").c_str(),1);}
    const std::string input="/"+packs[pack_for(block,worker)]+".pack";if(builtin)execl("/ld.so","ld.so","--library-path","/","/git","index-pack","-o",(path+".idx").c_str(),input.c_str(),nullptr);else execl("/ld.so","ld.so","--library-path","/","--preload","/wkcrc.so","/git","index-pack","-o",(path+".idx").c_str(),input.c_str(),nullptr);_exit(95);
   }
  }
  close(release[0]);std::array<char,16> tokens;tokens.fill(1);if(write(release[1],tokens.data(),workers)!=ssize_t(workers))fail("release workers");close(release[1]);
  for(unsigned worker=0;worker<workers;++worker){int status=0;if(waitpid(children[worker],&status,0)!=children[worker]||status)fail("Git worker");}
  auto elapsed=now()-begin;batches<<stage<<','<<workers<<','<<arms[arm]<<','<<block<<','<<replay<<','<<ordinal<<','<<elapsed<<','<<workers<<'\n';batches.flush();
  for(unsigned slot=0;slot<workers;++slot){unsigned worker=active[slot];std::string path="/output/job-"+std::to_string(worker);auto hash=read(path+".stdout");while(!hash.empty()&&(hash.back()=='\n'||hash.back()=='\r'))hash.pop_back();auto index=read(path+".idx");unsigned pack=pack_for(block,worker);if(hash!=expected_hash[pack]||index!=expected_idx[pack])fail("Git output differs");unsigned long long calls=0,bytes=0,commands=0;bool compiled=arm<2;unsigned version=arm==1?3:1;
   if(arm!=3){std::ifstream in(path+".receipt");std::string line;getline(in,line);getline(in,line);std::replace(line.begin(),line.end(),',',' ');std::istringstream fields(line);unsigned c=0,v=0;fields>>c>>calls>>bytes>>commands>>v;if(!fields||c!=unsigned(compiled)||v!=version||!calls||!bytes||!commands)fail("provider receipt");unlink((path+".receipt").c_str());}
   jobs<<stage<<','<<workers<<','<<arms[arm]<<','<<block<<','<<replay<<','<<ordinal<<','<<worker<<','<<compiled<<','<<version<<','<<hash<<','<<index.size()<<",1,"<<calls<<','<<bytes<<','<<commands<<','<<packs[pack]<<'\n';jobs.flush();unlink((path+".idx").c_str());unlink((path+".stdout").c_str());
  }
 };
 std::vector<std::array<unsigned,4>> orders;std::array<unsigned,4> order={0,1,2,3};do{orders.push_back(order);}while(std::next_permutation(order.begin(),order.end()));
 std::array<unsigned,5> fanouts={1,2,4,8,16};if(copy==2)std::reverse(fanouts.begin(),fanouts.end());
 for(unsigned arm=0;arm<4;++arm)batch("warmup",16,arm,0,0,arm);
 for(unsigned workers:fanouts){for(unsigned block=0;block<24;++block){auto base=orders[block];if(copy==2)std::reverse(base.begin(),base.end());for(unsigned replay=0;replay<4;++replay)for(unsigned ordinal=0;ordinal<4;++ordinal)batch("timed",workers,base[(ordinal+replay)%4],block,replay,ordinal);}}
 for(unsigned worker=0;worker<16;++worker){selected[worker].reset();original[worker].reset();}
 if(read("/sys/devices/system/clocksource/clocksource0/current_clocksource")!="hpet\n")fail("clock changed");std::ofstream("/output/clock.csv")<<"start,end\nhpet,hpet\n";std::ofstream("/output/complete.csv")<<"complete,errors\n1,0\n";return 0;
}
