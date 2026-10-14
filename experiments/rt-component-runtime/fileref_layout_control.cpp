// SPDX-License-Identifier: GPL-2.0-only
// Test transport only: compiled C owns loading, entry registration and publication.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <atomic>
#include <array>
#include <chrono>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <thread>
#include <vector>
#include <fcntl.h>
#include <unistd.h>
#include <sys/syscall.h>
#include "entry_set_runtime.h"
#include "fileref_layout_types.h"
#include "time_transport.h"
extern "C" {
int native_fileref_manager(rt_runtime_request *);extern struct rt_runtime_owner native_fileref_owner;
int native_fileref_entry_1(rt_fileref_request *);int native_fileref_entry_2(rt_fileref_request *);
int native_fileref_inspect(rt_fileref_inspection *);
extern rt_fileref_storage native_fileref_owned;
extern rt_fileref_record native_fileref_layout_old;extern rt_fileref_record_v2 native_fileref_layout_new;extern volatile struct rt_fileref_hold native_fileref_hold;
long ebpfos_test_sys_bpf(unsigned cmd,void *attr,unsigned size){int r=syscall(__NR_bpf,cmd,attr,size);return r<0?-errno:r;}
long ebpfos_test_sys_close(unsigned fd){return close(fd)?-errno:0;}
long rt_fileref_native_loop(unsigned count,long (*callback)(unsigned,void *),void *context,unsigned long long flags){if(flags)return -EINVAL;for(unsigned i=0;i<count;++i)if(callback(i,context))return i+1;return count;}
}
static std::string hex(const void *p,size_t n){std::string result;const auto *s=(const unsigned char *)p;const char *digits="0123456789abcdef";for(size_t i=0;i<n;++i){result+=digits[s[i]>>4];result+=digits[s[i]&15];}return result;}
int main(int argc,char **argv)
{
 if(argc!=2)return 2;bool compiled=!strcmp(argv[1],"compiled");if(!compiled && strcmp(argv[1],"native"))return 2;
 unsigned failures=0,loads=0,closes=0,publications=0,calls=0,refusals=0,current=0,rollbacks=0,alias_probes=0,stale_aliases=0;
 auto expect=[&](long long got,long long wanted,const char *label){if(got!=wanted){fprintf(stderr,"%s: %lld expected %lld\n",label,got,wanted);++failures;}};
 std::vector<char> log(16<<20),inspection_log(1<<20);bpf_object *manager=nullptr,*objects[2]={};bpf_map *owned_maps[2]={},*hold_maps[2]={};int manager_fd=-1,inspection_fd=-1;
 Blob memory,owned[2],holds[2],stable;struct rt_runtime_owner data={};ebpfos_link_contract contracts[2]={};
 std::ofstream layout("/output/layout.csv");layout<<"type,field,offset,size\n";
#define RT_LAYOUT(type,field) layout<<#type<<','<<#field<<','<<offsetof(type,field)<<','<<sizeof(((type *)0)->field)<<'\n'
#define RT_SIZE(type) layout<<#type<<",*,0,"<<sizeof(type)<<'\n'
 RT_SIZE(rt_fileref_storage); RT_SIZE(rt_fileref_view); RT_SIZE(file); RT_SIZE(cred); RT_SIZE(file_ra_state); RT_SIZE(mutex); RT_SIZE(path); RT_SIZE(callback_head);
 RT_LAYOUT(rt_fileref_storage,file); RT_LAYOUT(rt_fileref_storage,creds); RT_LAYOUT(rt_fileref_storage,anchor); RT_LAYOUT(rt_fileref_storage,view); RT_LAYOUT(rt_fileref_storage,marker); RT_LAYOUT(file,f_flags); RT_LAYOUT(file,f_mode); RT_LAYOUT(file,f_cred); RT_LAYOUT(file,f_ref); RT_LAYOUT(file,f_pos_lock); RT_LAYOUT(file,f_ra); RT_LAYOUT(cred,usage); RT_LAYOUT(cred,non_rcu); RT_SIZE(rt_fileref_live); RT_SIZE(rt_fileref_record); RT_SIZE(rt_fileref_record_v2);
 RT_LAYOUT(rt_fileref_live,reference); RT_LAYOUT(rt_fileref_live,target); RT_LAYOUT(rt_fileref_live,const_target); RT_LAYOUT(rt_fileref_live,opaque_target); RT_LAYOUT(rt_fileref_live,anchor); RT_LAYOUT(rt_fileref_live,view); RT_LAYOUT(rt_fileref_live,marker); RT_LAYOUT(rt_fileref_record,state); RT_LAYOUT(rt_fileref_record_v2,reserved); RT_LAYOUT(rt_fileref_record_v2,state);layout.flush();
#undef RT_LAYOUT
#undef RT_SIZE
 std::ofstream maps("/output/shared-maps.csv");maps<<"trial,variant,section,map_id,bytes\n";
 std::ofstream states("/output/ownership.csv"),programs("/output/programs.csv"),timings("/output/timings.csv"),ordinary("/output/ordinary.csv"),held("/output/held.csv");
 states<<"trial,event,current,counter,state,whole,complete_control_state\n";
 programs<<"trial,variant,handle,fd,program_id,map_id,slots,functions,jit_bytes\n";
 timings<<"trial,prepare_ns,publish_ns,retire_ns,closed_to_publication_ns\n";
 ordinary<<"iteration,trial,variant,call_ns\n";held<<"trial,event,counter,holders,closed,first_member\n";
 for(unsigned v=0;v<2;++v){std::ifstream f("/contract"+std::to_string(v+1)+".bin",std::ios::binary);f.read((char *)&contracts[v],sizeof(contracts[v]));if(!f)return 3;}
 {manager=bpf_object__open_file("/manager.o",nullptr);if(libbpf_get_error(manager))return 3;auto *p=bpf_object__find_program_by_name(manager,"rt_runtime_manager");if(!p)return 3;bpf_program__set_log_level(p,4);bpf_program__set_log_buf(p,log.data(),log.size());auto *inspection=bpf_object__find_program_by_name(manager,"rt_fileref_inspect");if(!inspection)return 3;bpf_program__set_log_level(inspection,2);bpf_program__set_log_buf(inspection,inspection_log.data(),inspection_log.size());int e=compiled?bpf_object__load(manager):bpf_object__prepare(manager);if(compiled)std::ofstream("/output/inspection-verifier.log")<<inspection_log.data();bpf_program__set_log_buf(inspection,nullptr,0);inspection_fd=bpf_program__fd(inspection);if(compiled)std::ofstream("/output/manager-verifier.log")<<log.data();bpf_program__set_log_buf(p,nullptr,0);if(e)return 4;manager_fd=bpf_program__fd(p);if(compiled)memory.locate(manager,bpf_object__find_map_by_name(manager,".bss"),".bss","rt_runtime_owner",sizeof(data));}
 auto read=[&](){if(compiled)memory.read(&data,sizeof(data));else data=native_fileref_owner;};
 auto write=[&](){if(compiled)memory.write(&data,sizeof(data));else native_fileref_owner=data;};
 auto invoke=[&](unsigned operation,unsigned index=0,ebpfos_u64 expected=0,unsigned from=0,unsigned to=0){rt_runtime_request request={};request.operation=operation;request.index=index;request.expected=expected;request.from=from;request.to=to;if(compiled){bpf_test_run_opts r={};r.sz=sizeof(r);r.ctx_in=&request;r.ctx_size_in=sizeof(request);if(bpf_prog_test_run_opts(manager_fd,&r)||r.retval)std::exit(5);}else if(native_fileref_manager(&request))std::exit(5);read();return request.response;};
 auto inspect=[&](unsigned index){rt_fileref_inspection request={index,0};if(compiled){bpf_test_run_opts r={};r.sz=sizeof(r);r.ctx_in=&request;r.ctx_size_in=sizeof(request);if(bpf_prog_test_run_opts(inspection_fd,&r)||r.retval)std::exit(5);}else if(native_fileref_inspect(&request))std::exit(5);++alias_probes;return request.flags;};
 std::ofstream aliases("/output/alias-checks.csv");aliases<<"trial,active,source_flags,stale_flags,restored_flags,normalized_equal\n";
 owned_maps[0]=bpf_object__find_map_by_name(manager,".data.fileref.old");owned_maps[1]=bpf_object__find_map_by_name(manager,".data.fileref.new");auto *shared_hold=bpf_object__find_map_by_name(manager,".data.fileref.hold");
 if(!owned_maps[0]||!owned_maps[1]||!shared_hold)return 4;
 owned[0].locate(manager,owned_maps[0],".data.fileref.old","rt_fileref_layout_old",sizeof(rt_fileref_record));owned[1].locate(manager,owned_maps[1],".data.fileref.new","rt_fileref_layout_new",sizeof(rt_fileref_record_v2));
 holds[0].locate(manager,shared_hold,".data.fileref.hold","rt_fileref_hold",sizeof(struct rt_fileref_hold));holds[1]=holds[0];
 auto old_value=[&](){rt_fileref_record r={};if(compiled)owned[0].read(&r,sizeof(r));else memcpy(&r,&native_fileref_layout_old,sizeof(r));return r;};
 auto new_value=[&](){rt_fileref_record_v2 r={};if(compiled)owned[1].read(&r,sizeof(r));else memcpy(&r,&native_fileref_layout_new,sizeof(r));return r;};
 auto put_old=[&](const rt_fileref_record &r){if(compiled)owned[0].write(&r,sizeof(r));else memcpy(&native_fileref_layout_old,&r,sizeof(r));};
 auto put_new=[&](const rt_fileref_record_v2 &r){if(compiled)owned[1].write(&r,sizeof(r));else memcpy(&native_fileref_layout_new,&r,sizeof(r));};
 auto put_prefix=[&](unsigned long long prefix){auto r=new_value();r.reserved=prefix;put_new(r);};
 unsigned unchanged_checks=0;
 std::ofstream migrations("/output/migrations.csv"),copies("/output/layout-timings.csv");
 migrations<<"trial,event,token,phase,expected,completed,retiring,selected,error,old_view,new_view,reserved,old_magic,new_magic,unchanged_checks,old_storage,new_storage,stable_storage\n";
 copies<<"trial,cancel_copy_ns,failed_copy_ns,publish_copy_ns,closed_to_publication_ns\n";
 auto storage=[&](){return current?new_value().state:old_value().state;};
 auto value=[&](){return storage().view;};
 auto encode=[&](const rt_fileref_live &r){unsigned char bytes[sizeof(r)];memcpy(bytes,&r,sizeof(r));
  unsigned long long base=r.anchor?((unsigned long long)r.anchor-off_t(offsetof(rt_fileref_live,reference))):0;
  auto pointer=[&](size_t offset,const void *value){unsigned long long address=(unsigned long long)value,selector=address?(address==base+offsetof(rt_fileref_live,reference)?offsetof(rt_fileref_live,reference)+1:~0ULL):0;memcpy(bytes+offset,&selector,8);};
  pointer(offsetof(rt_fileref_live,target),r.target);pointer(offsetof(rt_fileref_live,const_target),r.const_target);pointer(offsetof(rt_fileref_live,opaque_target),r.opaque_target);pointer(offsetof(rt_fileref_live,anchor),r.anchor);
  return hex(bytes,sizeof(bytes));};
 auto stable_value=[&](){rt_fileref_storage r={};if(compiled)stable.read(&r,sizeof(r));else memcpy(&r,&native_fileref_owned,sizeof(r));return r;};
 auto encode_stable=[&](const rt_fileref_storage &r){unsigned char bytes[sizeof(r)];memcpy(bytes,&r,sizeof(r));
  unsigned long long base=compiled?(r.anchor?((unsigned long long)r.anchor-off_t(offsetof(rt_fileref_storage,creds))):0):(unsigned long long)&native_fileref_owned;
  auto pointer=[&](size_t offset,const void *value,std::initializer_list<size_t> targets){unsigned long long address=(unsigned long long)value,selector=address?~0ULL:0;if(address)for(auto target:targets)if(address==base+target)selector=target+1;memcpy(bytes+offset,&selector,8);};
  pointer(offsetof(rt_fileref_storage,anchor),r.anchor,{offsetof(rt_fileref_storage,creds)});
  pointer(offsetof(rt_fileref_storage,file)+offsetof(file,f_cred),r.file.f_cred,{offsetof(rt_fileref_storage,creds),offsetof(rt_fileref_storage,creds)+sizeof(cred)});
  return hex(bytes,sizeof(bytes));};
 auto whole=[&](){auto r=storage();auto pinned=stable_value();failures+=r.marker!=0x52454632 || pinned.marker!=0x46494c32;return encode_stable(pinned)+encode(r);};
 auto observe=[&](unsigned trial,const char *event){read();auto state=value();auto normalized=data;for(auto &r:normalized.references)r.fd=0;states<<trial<<','<<event<<','<<current+1<<','<<state.calls<<','<<hex(&state,sizeof(state))<<','<<whole()<<','<<hex(&normalized,offsetof(struct rt_runtime_owner,description))<<'\n';states.flush();
 auto a=old_value();auto z=new_value();auto &c=data.migration.transaction.cursor;
 migrations<<trial<<','<<event<<','<<c.token<<','<<c.phase<<','<<c.expected<<','<<c.completed<<','<<c.retiring_version<<','<<c.selected_version<<','<<c.error<<','<<hex(&a.state.view,sizeof(a.state.view))<<','<<hex(&z.state.view,sizeof(z.state.view))<<','<<z.reserved<<','<<a.state.marker<<','<<z.state.marker<<','<<unchanged_checks<<','<<encode(a.state)<<','<<encode(z.state)<<','<<encode_stable(stable_value())<<'\n';migrations.flush();
 };
 auto prepare=[&](unsigned trial,unsigned next){auto start=std::chrono::steady_clock::now();objects[next]=bpf_object__open_file(next?"/component2.o":"/component1.o",nullptr);if(libbpf_get_error(objects[next]))std::exit(6);auto *component_owned=bpf_object__find_map_by_name(objects[next],next?".data.fileref.new":".data.fileref.old");hold_maps[next]=bpf_object__find_map_by_name(objects[next],".data.fileref.hold");
  if(!component_owned||!hold_maps[next]||bpf_map__reuse_fd(component_owned,bpf_map__fd(owned_maps[next]))||bpf_map__reuse_fd(hold_maps[next],bpf_map__fd(shared_hold)))std::exit(6);
  std::vector<std::string> shared_sections;auto *btf=bpf_object__btf(objects[next]);
  for(unsigned id=1;id<btf__type_cnt(btf);++id){auto *t=btf__type_by_id(btf,id);if(!btf_is_datasec(t))continue;std::string name=btf__name_by_offset(btf,t->name_off);if(name==".data" || name==".bss" || name.rfind(".data.",0)==0 || name.rfind(".bss.",0)==0)shared_sections.push_back(name);}
  if(objects[current] && next!=current)for(auto &name:shared_sections){auto *m=bpf_object__find_map_by_name(objects[next],name.c_str());if(m==hold_maps[next] || m==component_owned)continue;auto *old_map=bpf_object__find_map_by_name(objects[current],name.c_str());if(!m||!old_map||bpf_map__reuse_fd(m,bpf_map__fd(old_map)))std::exit(6);}
  auto *stable_map=bpf_object__find_map_by_name(objects[next],".data.fileref");if(!stable_map)std::exit(6);
  if(bpf_object__prepare(objects[next]))std::exit(6);auto *p=bpf_object__find_program_by_name(objects[next],"rt_fileref_entry");if(!p)std::exit(6);read();data.description={(unsigned)bpf_program__type(p),bpf_program__flags(p)|BPF_F_SLEEPABLE,(unsigned)bpf_program__insn_cnt(p),(unsigned)btf__fd(bpf_object__btf(objects[next])),bpf_program__func_info_cnt(p),(unsigned)log.size(),2,(unsigned long long)log.data()};
  if(data.description.instructions>RT_RUNTIME_INSTRUCTIONS || data.description.functions>64)std::exit(6);memcpy(data.instructions,bpf_program__insns(p),data.description.instructions*sizeof(bpf_insn));memcpy(data.functions,bpf_program__func_info(p),data.description.functions*sizeof(bpf_func_info));data.contracts[next]=contracts[next];write();memset(log.data(),0,log.size());expect(invoke(RT_RUNTIME_LOAD,next),0,"owned load");++loads;std::ofstream("/output/component-"+std::to_string(data.references[next].handle)+"-verifier.log")<<log.data();
  bpf_prog_info info={};unsigned n=sizeof(info);if(bpf_prog_get_info_by_fd(data.references[next].fd,&info,&n))std::exit(6);bpf_map_info mi={};n=sizeof(mi);if(bpf_map_get_info_by_fd(bpf_map__fd(owned_maps[next]),&mi,&n))std::exit(6);programs<<trial<<','<<next+1<<','<<data.references[next].handle<<','<<data.references[next].fd<<','<<info.id<<','<<mi.id<<','<<info.xlated_prog_len/8<<','<<info.nr_func_info<<','<<info.jited_prog_len<<'\n';programs.flush();
  for(auto &name:shared_sections){auto *m=bpf_object__find_map_by_name(objects[next],name.c_str());bpf_map_info info={};unsigned n=sizeof(info);if(!m||bpf_map_get_info_by_fd(bpf_map__fd(m),&info,&n))std::exit(6);maps<<trial<<','<<next+1<<','<<name<<','<<info.id<<','<<info.value_size<<'\n';}maps.flush();
  stable.locate(objects[next],stable_map,".data.fileref","rt_fileref_owned",sizeof(rt_fileref_storage));
  data.required=contracts[next];
  data.contracts[next].layouts[0]^=1;write();expect(invoke(RT_RUNTIME_SELECT,next),-EPROTO,"wrong owned layout refuses");++refusals;data.contracts[next]=contracts[next];write();expect(invoke(RT_RUNTIME_SELECT,next),0,"typed selection");return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();};
 auto enter=[&](unsigned slot){auto ticket=invoke(RT_RUNTIME_ENTER,slot);if(ticket<=0)std::exit(7);expect(invoke(RT_RUNTIME_CHANGE,slot,ticket,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"entry executes");return ticket;};
 auto leave=[&](unsigned slot,ebpfos_u64 ticket){expect(invoke(RT_RUNTIME_CHANGE,slot,ticket,EBPFOS_EXECUTING,0),0,"call returned");};
 auto call=[&](rt_fileref_request &request){if(compiled){bpf_test_run_opts r={};r.sz=sizeof(r);r.ctx_in=&request;r.ctx_size_in=sizeof(request);if(bpf_prog_test_run_opts(data.references[current].fd,&r)||r.retval)std::exit(7);}else if(current?native_fileref_entry_2(&request):native_fileref_entry_1(&request))std::exit(7);};
 printf("iteration,trial,variant,base,probe,feed,reset,pattern,calls_before,calls_after,before,after,first,result,owned,whole\n");
 auto output=[&](unsigned iteration,unsigned trial,const rt_fileref_request &request,const rt_fileref_view &before){auto after=value();++calls;failures+=request.before!=current+1 || request.after!=current+1 || after.calls!=before.calls+3 || memcmp(&after,&request.result,sizeof(after));
  printf("%u,%u,%u,%llu,%llu,%lld,%u,%u,%lu,%lu,%u,%u,%u,%s,%s,%s\n",iteration,trial,current+1,request.base,request.probe,request.feed,request.reset,request.pattern,before.calls,after.calls,request.before,request.after,(unsigned)after.first,hex(&request.result,sizeof(request.result)).c_str(),hex(&after,sizeof(after)).c_str(),whole().c_str());};
 auto sequence_base=[](unsigned block)->unsigned long long{return block%3==0?~0ULL-3:block%3==1?2ULL:100000ULL+block*4096;};
 auto fill=[&](rt_fileref_request &request,unsigned block,unsigned phase){request.base=sequence_base(block);request.reset=phase==0;request.pattern=block%32;request.probe=(block+phase)%5;request.feed=(long long)((block+phase)%17)-8;};
 data.binding.closed=1;data.required=contracts[0];write();prepare(99,0);expect(invoke(RT_RUNTIME_SCAN),0,"initial drain");expect(invoke(RT_RUNTIME_PUBLISH),0,"initial publication");++publications;observe(99,"initial");
 for(unsigned trial=0;trial<8;++trial){
  for(unsigned j=0;j<16;++j){unsigned iteration,seed;if(scanf("%u %u",&iteration,&seed)!=2 || iteration!=trial*16+j+1)return 8;rt_fileref_request request={};unsigned block=(iteration-1)/4,phase=(iteration-1)%4;fill(request,block,phase);(void)seed;auto before=value();unsigned slot=iteration%2;auto ticket=enter(slot);auto start=std::chrono::steady_clock::now();call(request);ordinary<<iteration<<','<<trial<<','<<current+1<<','<<std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count()<<'\n';leave(slot,ticket);output(iteration,trial,request,before);std::ofstream("/ack")<<iteration;}
  struct rt_fileref_hold h={};if(compiled)holds[current].write(&h,sizeof(h));else{native_fileref_hold.entered=0;native_fileref_hold.stop=0;native_fileref_hold.timed_out=0;}auto before=value();auto ticket=enter(0);rt_fileref_request request={};fill(request,trial+32,0);request.hold=1;std::atomic<bool> returned{false};std::thread worker([&](){cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(trial%4,&mask);if(pthread_setaffinity_np(pthread_self(),sizeof(mask),&mask))std::exit(9);call(request);returned=true;});
  auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(10);auto hold_read=[&](){struct rt_fileref_hold r={};if(compiled)holds[current].read(&r,sizeof(r));else{r.entered=__sync_val_compare_and_swap(&native_fileref_hold.entered,0,0);r.stop=__sync_val_compare_and_swap(&native_fileref_hold.stop,0,0);r.timed_out=__sync_val_compare_and_swap(&native_fileref_hold.timed_out,0,0);}return r;};while(!hold_read().entered){if(returned || std::chrono::steady_clock::now()>deadline)std::exit(9);std::this_thread::yield();}
  unsigned next=current^1;auto prepared_ns=prepare(trial,next);auto closed_at=std::chrono::steady_clock::now();expect(invoke(RT_RUNTIME_GATE),0,"close admission");auto old=data.references[current].handle;
  expect(invoke(RT_RUNTIME_SCAN,0,old),-EBUSY,"held group blocks drain");expect(invoke(RT_RUNTIME_MIG_BEGIN,next,0,1),-EBUSY,"held group blocks migration");expect(invoke(RT_RUNTIME_RELEASE,current,old),-EBUSY,"held group retains code");expect(invoke(RT_RUNTIME_ENTER,1),-EAGAIN,"closed entry refuses");refusals+=4;
  auto partial=value();failures+=partial.calls!=before.calls+1;held<<trial<<",between_members,"<<partial.calls<<','<<data.slots[0].record.holders<<','<<data.binding.closed<<",pending_test_run_reply\n";observe(trial,"held_refuses");h=hold_read();h.stop=1;if(compiled)holds[current].write(&h,sizeof(h));else __sync_lock_test_and_set(&native_fileref_hold.stop,1);worker.join();failures+=hold_read().timed_out;leave(0,ticket);output(0,trial,request,before);expect(invoke(RT_RUNTIME_SCAN,0,old),0,"actual return drains");
#include "fileref_layout_control.h"
  unsigned retiring=current;auto start=std::chrono::steady_clock::now();expect(invoke(RT_RUNTIME_MIG_PUBLISH,next,publish_token),0,"group and layout publication");auto published=std::chrono::steady_clock::now();++publications;current=next;auto state=value();failures+=memcmp(&retained,&state,sizeof(state));observe(trial,"published");
  copies<<trial<<','<<cancel_copy_ns<<','<<failed_copy_ns<<','<<publish_copy_ns<<','<<std::chrono::duration_cast<std::chrono::nanoseconds>(published-epoch_started).count()<<'\n';
  rt_fileref_request continued={};continued.base=request.base;continued.probe=trial%5;continued.feed=3;auto new_ticket=enter(1);call(continued);leave(1,new_ticket);output(1000+trial,trial,continued,state);
  expect(invoke(RT_RUNTIME_SCAN,0,old),0,"detached old drain");int old_fd=data.references[retiring].fd;auto retirement=std::chrono::steady_clock::now();expect(invoke(RT_RUNTIME_RELEASE,retiring,old),0,"old group close");auto retired=std::chrono::steady_clock::now();++closes;errno=0;failures+=fcntl(old_fd,F_GETFD)>=0 || errno!=EBADF;bpf_object__close(objects[retiring]);objects[retiring]=nullptr;observe(trial,"retired");
  timings<<trial<<','<<prepared_ns<<','<<std::chrono::duration_cast<std::chrono::nanoseconds>(published-start).count()<<','<<std::chrono::duration_cast<std::chrono::nanoseconds>(retired-retirement).count()<<','<<std::chrono::duration_cast<std::chrono::nanoseconds>(published-closed_at).count()<<'\n';
 }
 expect(invoke(RT_RUNTIME_GATE),0,"final close");auto last=data.references[current].handle;expect(invoke(RT_RUNTIME_SCAN,0,last),0,"final drain");expect(invoke(RT_RUNTIME_REMOVE,current,last),0,"final removal");++closes;observe(8,"removed");for(auto &cell:data.registry.cells)failures+=cell.owner || cell.target || cell.incarnation;
 std::ofstream("/output/verdict.csv")<<"loads,closes,publications,requests,source_put,source_init,held_calls,refusals,rollbacks,alias_probes,stale_aliases,failures\n"<<loads<<','<<closes<<','<<publications<<','<<calls<<','<<2*calls<<','<<calls<<",8,"<<refusals<<','<<rollbacks<<','<<alias_probes<<','<<stale_aliases<<','<<failures<<'\n';
 bpf_object__close(objects[current]);if(manager)bpf_object__close(manager);return failures?12:0;
}
