/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_MEASURE_JOB_COUNTS_H
#define RT_MEASURE_JOB_COUNTS_H
#include <linux/bpf.h>
#include <sys/syscall.h>
#include <sstream>
// Removable diagnostics on the control side of one serial exec interval.
// Deltas distinguish process lifetimes even after Linux recycles a PID.
class RtJobCounts {
 using Pair=std::pair<unsigned,uint64_t>;
 struct Key {uint64_t pid_tgid;uint32_t slot,reserved;};
 int total=-1,pids=-1;unsigned capacity=0,cpus=0;
 static int call(bpf_cmd command,bpf_attr &attributes){return syscall(SYS_bpf,command,&attributes,sizeof(attributes));}
 static uint64_t address(const void *p){return reinterpret_cast<uintptr_t>(p);}
 static int lookup(int fd,const void *key,void *value){bpf_attr a{};a.map_fd=fd;a.key=address(key);a.value=address(value);return call(BPF_MAP_LOOKUP_ELEM,a);}
public:
 struct Snapshot {std::map<unsigned,uint64_t> total;std::map<Pair,uint64_t> pids;};
 ~RtJobCounts(){if(total>=0)close(total);if(pids>=0)close(pids);}
 bool open(const std::string &source){
  std::ifstream possible("/sys/devices/system/cpu/possible");std::string range,line;if(!std::getline(possible,line)){fprintf(stderr,"job-counts: CPU list unavailable errno=%d\n",errno);return false;}std::istringstream ranges(line);
  while(std::getline(ranges,range,',')){unsigned first,last;char extra;auto dash=range.find('-');std::istringstream a(range.substr(0,dash));if(!(a>>first)||a>>extra)return false;last=first;
   if(dash!=std::string::npos){std::istringstream b(range.substr(dash+1));if(!(b>>last)||b>>extra||last<first)return false;}cpus+=last-first+1;
  }if(!cpus)return false;fprintf(stderr,"job-counts: CPU list=%s count=%u\n",line.c_str(),cpus);
  std::ifstream metadata(source);std::string row;if(!std::getline(metadata,row))return false;
  std::map<std::string,unsigned> identities;
  while(std::getline(metadata,row)){std::istringstream fields(row);std::string name,number;
   if(!std::getline(fields,name,',')||!std::getline(fields,number,','))return false;
   if(name!="calls"&&name!="pid_calls")continue;unsigned id;char extra;std::istringstream parsed(number);if(!(parsed>>id)||parsed>>extra||!id)return false;
   auto prior=identities.find(name);if(prior!=identities.end()){if(prior->second!=id)return false;continue;}identities[name]=id;
   bpf_attr a{};a.map_id=id;a.open_flags=BPF_F_RDONLY;int fd=call(BPF_MAP_GET_FD_BY_ID,a);if(fd<0){fprintf(stderr,"job-counts: map id=%u open errno=%d\n",id,errno);return false;}
   bpf_map_info info{};a={};a.info.bpf_fd=fd;a.info.info_len=sizeof(info);a.info.info=address(&info);if(call(BPF_OBJ_GET_INFO_BY_FD,a)){close(fd);return false;}
   if(name=="calls"){
    if(info.type!=BPF_MAP_TYPE_PERCPU_ARRAY||info.key_size!=4||info.value_size!=8){close(fd);return false;}total=fd;capacity=info.max_entries;
   }else{
    if(info.type!=BPF_MAP_TYPE_HASH||info.key_size!=sizeof(Key)||info.value_size!=8){close(fd);return false;}pids=fd;
   }
  }return total>=0&&pids>=0&&capacity;
 }
 bool snapshot(Snapshot &out){
  out={};std::vector<uint64_t> values(cpus);
  for(unsigned key=0;key<capacity;++key){if(lookup(total,&key,values.data()))return false;uint64_t sum=0;for(auto value:values)sum+=value;if(sum)out.total[key]=sum;}
  Key key{},next{};bool first=true;
  while(true){bpf_attr a{};a.map_fd=pids;a.key=first?0:address(&key);a.next_key=address(&next);
   if(call(BPF_MAP_GET_NEXT_KEY,a)){if(errno!=ENOENT)return false;break;}key=next;first=false;uint64_t value=0;
   if(key.reserved||key.slot>=capacity||!key.pid_tgid||lookup(pids,&key,&value)||!out.pids.emplace(Pair{key.slot,key.pid_tgid},value).second)return false;
  }return true;
 }
 bool write(const std::string &prefix,unsigned job,const Snapshot &before,const Snapshot &after,uint64_t begin,uint64_t end,const char *clock){
  std::map<unsigned,uint64_t> cpu_delta,pid_delta;llvm::json::Array calls,processes;
  for(auto &[key,value]:before.total){auto i=after.total.find(key);if(i==after.total.end()||i->second<value)return false;}
  for(auto &[key,value]:before.pids){auto i=after.pids.find(key);if(i==after.pids.end()||i->second<value)return false;}
  for(auto &[key,value]:after.total){auto i=before.total.find(key);uint64_t delta=value-(i==before.total.end()?0:i->second);if(delta){cpu_delta[key]=delta;calls.push_back(llvm::json::Object{{"slot",key},{"calls",delta}});}}
  for(auto &[key,value]:after.pids){auto i=before.pids.find(key);uint64_t delta=value-(i==before.pids.end()?0:i->second);if(delta){pid_delta[key.first]+=delta;processes.push_back(llvm::json::Object{{"slot",key.first},{"tgid",key.second>>32},{"pid",unsigned(key.second)},{"calls",delta}});}}
  if(cpu_delta!=pid_delta)return false;
  std::ofstream out(prefix+"-counts.json");out<<llvm::formatv("{0}",llvm::json::Value(llvm::json::Object{{"job",job},{"clock",clock},{"begin_ns",begin},{"end_ns",end},{"complete",true},{"calls",std::move(calls)},{"pids",std::move(processes)}})).str();out.flush();return bool(out);
 }
};
#endif
