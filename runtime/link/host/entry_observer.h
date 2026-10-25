/* SPDX-License-Identifier: GPL-2.0-only */
// Removable measurement only. Resolved source calls do not enter this controller.
#ifndef RT_ONDEMAND_OBSERVE_H
#define RT_ONDEMAND_OBSERVE_H
#include <map>
#include "../../../experiments/rt-live/function_entries_observe.h"
struct RtSample {std::string name;unsigned slot,bits;bool scalar;};
class RtObserver {
 struct Watch {bpf_object *object;std::vector<bpf_link *> links;std::string name;unsigned version;};
 struct Slot {std::string name;unsigned key,version,bank;};
 struct CounterBank {int entries=-1,pids=-1,objects=-1,parents=-1;};
 std::vector<CounterBank> banks;
 std::vector<RtSample> plan;std::vector<Watch> watches;std::vector<Slot> slots;
 int samples=-1,starts=-1,records=-1;std::string path,directory="/output";bool countOnly=false;unsigned versionSlots=16;
public:
 unsigned long long count=0,calls=0;
 bool open(const std::string &file,const std::string &object,bool countsOnly=false,const std::string &out="/output"){
  directory=out;path=object;countOnly=countsOnly;
  std::ofstream(directory+"/sample-misses.csv")<<"program_id,recursion_misses\n";
  if(countOnly)std::ofstream(directory+"/sample-maps.csv")<<"name,id,type,key_bytes,value_bytes,max_entries\n";if(file.empty())return true;auto input=llvm::MemoryBuffer::getFile(file);if(!input)return false;
  auto parsed=llvm::json::parse((*input)->getBuffer());if(!parsed||!parsed->getAsArray())return false;
  for(auto &item:*parsed->getAsArray()){
   auto *r=item.getAsObject();if(!r)return false;auto name=r->getString("function");auto bits=r->getInteger("result_bits"),slot=r->getInteger("slot");auto scalar=r->getBoolean("scalar_differential");
   if(!name||!bits||!slot||!scalar||*slot<0||*slot>=(countOnly?32:16))return false;
   if(countOnly&&*slot>=16)versionSlots=32;
   plan.push_back({name->str(),unsigned(*slot),unsigned(*bits),*scalar});
  }
  if(countOnly&&versionSlots>16){
   auto *obj=bpf_object__open_file(path.c_str(),nullptr);if(libbpf_get_error(obj))return false;
   auto *map=bpf_object__find_map_by_name(obj,"calls");bool fits=map&&bpf_map__max_entries(map)>=2*versionSlots;
   bpf_object__close(obj);if(!fits)return false;
  }return true;
 }
 void attach(int fd,const std::string &name,unsigned version){
  for(auto &cfg:plan)if(cfg.name==name){
   unsigned slot=cfg.slot+(version==2?versionSlots:0),bank=0;auto *obj=bpf_object__open_file(path.c_str(),nullptr);int rc=libbpf_get_error(obj);Watch watch{obj,{},name,version};
   if(!rc){
    // A third resident copy (or native+compiled observation) must not alias
    // another version's counter. Resolve constant probe slots once, here.
    auto known=std::find_if(slots.begin(),slots.end(),[&](auto &s){return s.name==name&&s.version==version;});
    if(countOnly&&banks.empty())banks.emplace_back();
    if(known!=slots.end()){slot=known->key;bank=known->bank;}
    else{
     auto *map=bpf_object__find_map_by_name(obj,countOnly?"calls":"samples");
     unsigned capacity=map?bpf_map__max_entries(map):0;
     if(countOnly)bank=banks.size()-1;
     auto occupied=[&](unsigned key){return std::any_of(slots.begin(),slots.end(),[&](auto &s){return s.bank==bank&&s.key==key;});};
     if(slot>=capacity||occupied(slot)){slot=0;while(slot<capacity&&occupied(slot))++slot;}
     if(slot>=capacity){
      // Count-only observers have fixed-size maps. Start another bank rather
      // than silently lose later versions or enlarge a running map. Each
      // bank keeps its own slot/PID keys; labels remain unique across banks.
      if(countOnly&&capacity){bank=banks.size();banks.emplace_back();slot=0;}
      else rc=-ENOSPC;
     }
    }
   }
   if(!rc){
    if(countOnly){auto &counters=banks[bank];if(counters.entries>=0)rc=bpf_map__reuse_fd(bpf_object__find_map_by_name(obj,"calls"),counters.entries);
     auto *pid_map=bpf_object__find_map_by_name(obj,"pid_calls");if(!rc&&pid_map&&counters.pids>=0)rc=bpf_map__reuse_fd(pid_map,counters.pids);
     auto *objects=bpf_object__find_map_by_name(obj,"object_ids");if(!rc&&objects&&counters.objects>=0)rc=bpf_map__reuse_fd(objects,counters.objects);
     auto *parents=bpf_object__find_map_by_name(obj,"pid_parents");
     if(!rc&&parents&&(bpf_map__type(parents)!=BPF_MAP_TYPE_HASH||bpf_map__key_size(parents)!=sizeof(unsigned)||bpf_map__value_size(parents)!=sizeof(unsigned)))rc=-EPROTOTYPE;
     if(!rc&&parents&&counters.parents>=0)rc=bpf_map__reuse_fd(parents,counters.parents);}
    else for(auto pair:{std::make_pair("samples",samples),std::make_pair("starts",starts),std::make_pair("records",records)})if(!rc&&pair.second>=0)rc=bpf_map__reuse_fd(bpf_object__find_map_by_name(obj,pair.first),pair.second);
    rt_observer_config config{slot,cfg.bits,cfg.scalar};bpf_map *map;
    bpf_object__for_each_map(map,obj){size_t size=0;auto *data=bpf_map__initial_value(map,&size);if(!rc&&data&&bpf_map__is_internal(map)&&size==sizeof(config))rc=bpf_map__set_initial_value(map,&config,size);}
    bpf_program *p;bpf_object__for_each_program(p,obj)if(!rc)rc=bpf_program__set_attach_target(p,fd,name.c_str());
    if(!rc)rc=bpf_object__load(obj);
    if(!rc)bpf_object__for_each_program(p,obj){auto *link=bpf_program__attach(p);rc=libbpf_get_error(link);if(rc)break;watch.links.push_back(link);}
   }
   std::ofstream report(directory+"/sample-attachments.csv",std::ios::app);report<<name<<','<<version<<','<<slot<<','<<rc<<'\n';
   if(rc){for(auto *link:watch.links)bpf_link__destroy(link);if(obj&&!libbpf_get_error(obj))bpf_object__close(obj);continue;}
   if(countOnly){auto &counters=banks[bank];if(counters.entries<0)counters.entries=dup(bpf_map__fd(bpf_object__find_map_by_name(obj,"calls")));
    auto *pid_map=bpf_object__find_map_by_name(obj,"pid_calls");if(pid_map&&counters.pids<0)counters.pids=dup(bpf_map__fd(pid_map));
    auto *objects=bpf_object__find_map_by_name(obj,"object_ids");if(objects&&counters.objects<0)counters.objects=dup(bpf_map__fd(objects));
    auto *parents=bpf_object__find_map_by_name(obj,"pid_parents");if(parents&&counters.parents<0)counters.parents=dup(bpf_map__fd(parents));}
   else {
    if(samples<0)samples=dup(bpf_map__fd(bpf_object__find_map_by_name(obj,"samples")));
    if(starts<0)starts=dup(bpf_map__fd(bpf_object__find_map_by_name(obj,"starts")));
    if(records<0)records=dup(bpf_map__fd(bpf_object__find_map_by_name(obj,"records")));
   }
   if(countOnly){
    std::ofstream maps(directory+"/sample-maps.csv",std::ios::app);bpf_map *map;
    bpf_object__for_each_map(map,obj){std::string name=bpf_map__name(map);
     if(name!="calls"&&name!="pid_calls")continue;
     bpf_map_info info{};unsigned size=sizeof(info);int fd=bpf_map__fd(map);
     if(fd>=0&&!bpf_obj_get_info_by_fd(fd,&info,&size))maps<<name<<','<<info.id<<','<<info.type<<','<<info.key_size<<','<<info.value_size<<','<<info.max_entries<<'\n';
    }
   }
   watches.push_back(watch);
   // Copies of one compiled name intentionally share an aggregate counter.
   // Keep every attachment, but emit/read that map key only once per label.
   if(std::none_of(slots.begin(),slots.end(),[&](auto &s){return s.name==name&&s.key==slot&&s.version==version&&s.bank==bank;}))slots.push_back({name,slot,version,bank});
  }
 }
 bool attached(const std::string &name,unsigned version)const{
  return std::any_of(watches.begin(),watches.end(),[&](auto &w){return w.object&&w.name==name&&w.version==version;});
 }
 void native(){for(auto &cfg:plan)attach(0,cfg.name,0);}
 // Cold measurement readback only. It neither resets counters nor adds any
 // operation to ordinary component calls. Callers keep timing spans separate.
 bool count_snapshot(unsigned version,unsigned long long &value){
  value=0;if(!countOnly||banks.empty()||banks.front().entries<0)return false;
  int cpus=libbpf_num_possible_cpus();if(cpus<=0)return false;
  std::vector<unsigned long long> values(cpus);bool found=false;
  for(auto &slot:slots)if(slot.version==version){
   if(bpf_map_lookup_elem(banks[slot.bank].entries,&slot.key,values.data()))return false;
   for(auto count:values)value+=count;found=true;
  }return found;
 }
 // Sequential, non-resetting reads of the existing removable counters. This
 // is not an atomic snapshot or a quiescence detector; use a workload's idle
 // boundary when attributing a delta to a particular phase.
 int counts_snapshot(llvm::json::Array &rows){
  if(!countOnly||banks.empty()||banks.front().entries<0)return -EOPNOTSUPP;
  int cpus=libbpf_num_possible_cpus();if(cpus<=0)return cpus?cpus:-EINVAL;
  std::vector<unsigned long long> values(cpus);
  for(auto &slot:slots){
   if(bpf_map_lookup_elem(banks[slot.bank].entries,&slot.key,values.data()))return -errno;
   unsigned long long total=0;for(auto value:values)total+=value;
   rows.push_back(llvm::json::Object{{"function",slot.name},{"version",int64_t(slot.version)},{"calls",int64_t(total)}});
  }return 0;
 }
 void release_watch(Watch &w){
  if(!w.object)return;
  std::ofstream misses(directory+"/sample-misses.csv",std::ios::app);
  bpf_program *p;bpf_object__for_each_program(p,w.object){bpf_prog_info info{};unsigned size=sizeof(info);if(!bpf_obj_get_info_by_fd(bpf_program__fd(p),&info,&size))misses<<info.id<<','<<info.recursion_misses<<'\n';}
  for(auto *link:w.links)bpf_link__destroy(link);w.links.clear();
  bpf_object__close(w.object);w.object=nullptr;
 }
 unsigned detach(const std::string &name,unsigned version){
  unsigned count=0;for(auto &w:watches)if(w.object&&w.name==name&&w.version==version){release_watch(w);++count;}
  return count; // Cumulative counter maps/labels remain readable, with no reset.
 }
 void finish(){
  for(auto &w:watches)release_watch(w);
  watches.clear();std::ofstream spans(directory+"/sampled-spans.csv");spans<<"function,version,cpu,entries,total,omitted,unpaired,migrated,switched,entry_lost,sample,ns\n";
  std::ofstream entries(directory+"/call-counts.csv");entries<<"function,version,cpu,calls\n";
  if(!banks.empty()){
   std::vector<unsigned long long> values(libbpf_num_possible_cpus());
   for(auto &slot:slots){if(bpf_map_lookup_elem(banks[slot.bank].entries,&slot.key,values.data()))continue;
    for(unsigned cpu=0;cpu<values.size();++cpu){entries<<slot.name<<','<<slot.version<<','<<cpu<<','<<values[cpu]<<'\n';calls+=values[cpu];}}
   std::ofstream pids;if(std::any_of(banks.begin(),banks.end(),[](auto &c){return c.pids>=0;})){pids.open(directory+"/call-counts-pid.csv");pids<<"function,version,tgid,pid,calls\n";}
   std::ofstream objects;if(std::any_of(banks.begin(),banks.end(),[](auto &c){return c.objects>=0;})){objects.open(directory+"/object-identities.csv");objects<<"function,version,tgid,pid,tag,address\n";}
   std::map<unsigned,unsigned> parentValues;
   for(unsigned bank=0;bank<banks.size();++bank){auto &counters=banks[bank];
    if(counters.pids>=0){rt_pid_count_key key{},next{};bool first=true;
     while(!bpf_map_get_next_key(counters.pids,first?nullptr:&key,&next)){key=next;first=false;unsigned long long value=0;if(bpf_map_lookup_elem(counters.pids,&key,&value))continue;
      for(auto &slot:slots)if(slot.bank==bank&&slot.key==key.slot)pids<<slot.name<<','<<slot.version<<','<<(key.pid_tgid>>32)<<','<<unsigned(key.pid_tgid)<<','<<value<<'\n';}
    }
    // Object tags belong to the removable observer, not runtime authority.
    if(counters.objects>=0){rt_pid_count_key key{},next{};bool first=true;
     while(!bpf_map_get_next_key(counters.objects,first?nullptr:&key,&next)){key=next;first=false;unsigned long long value=0;if(bpf_map_lookup_elem(counters.objects,&key,&value))continue;
      for(auto &slot:slots)if(slot.bank==bank&&slot.key==key.slot)objects<<slot.name<<','<<slot.version<<','<<(key.pid_tgid>>32)<<','<<unsigned(key.pid_tgid)<<','<<key.reserved<<','<<value<<'\n';}
    }
    if(counters.parents>=0){unsigned key=0,next=0;bool first=true;
     while(!bpf_map_get_next_key(counters.parents,first?nullptr:&key,&next)){key=next;first=false;unsigned parent=0;if(bpf_map_lookup_elem(counters.parents,&key,&parent))continue;
      auto inserted=parentValues.emplace(key,parent);if(!inserted.second&&inserted.first->second!=parent)inserted.first->second=0;}
    }
    for(int fd:{counters.entries,counters.pids,counters.objects,counters.parents})if(fd>=0)::close(fd);
   }
   if(std::any_of(banks.begin(),banks.end(),[](auto &c){return c.parents>=0;})){std::ofstream parents(directory+"/process-parents.csv");parents<<"pid,parent\n";for(auto &pair:parentValues)parents<<pair.first<<','<<pair.second<<'\n';}banks.clear();
  }
  if(samples>=0){std::vector<rt_cell_samples> values(libbpf_num_possible_cpus());for(auto &slot:slots){if(bpf_map_lookup_elem(samples,&slot.key,values.data()))continue;
   for(unsigned cpu=0;cpu<values.size();++cpu){auto &v=values[cpu];entries<<slot.name<<','<<slot.version<<','<<cpu<<','<<v.entries<<'\n';calls+=v.entries;for(unsigned i=0;i<std::max(1u,std::min(v.count,unsigned(RT_CELL_TIMING_SAMPLES)));++i){spans<<slot.name<<','<<slot.version<<','<<cpu<<','<<v.entries<<','<<v.total<<','<<v.omitted<<','<<v.unpaired<<','<<v.migrated<<','<<v.switched<<','<<v.entry_lost<<',';if(v.count){spans<<i<<','<<v.duration[i];++count;}else spans<<',';spans<<'\n';}}}::close(samples);}
  std::ofstream events(directory+"/scalar-observations.csv");events<<"function,version,cpu,index,argc,arg0,arg1,arg2,arg3,arg4,result,argument_status,result_status\n";
  if(records>=0){rt_record_key key{},next{};bool first=true;while(!bpf_map_get_next_key(records,first?nullptr:&key,&next)){rt_scalar_event event{};key=next;first=false;if(bpf_map_lookup_elem(records,&key,&event))continue;
    for(auto &slot:slots)if(slot.key==key.slot){events<<slot.name<<','<<slot.version<<','<<key.cpu<<','<<key.index<<','<<event.arguments_count;for(auto a:event.arguments)events<<','<<a;events<<','<<event.result<<','<<event.argument_status<<','<<event.result_status<<'\n';}}
   ::close(records);}
  if(starts>=0)::close(starts);
 }
};
#endif
