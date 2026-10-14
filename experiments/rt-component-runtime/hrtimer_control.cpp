// SPDX-License-Identifier: GPL-2.0-only
// Test transport only: compiled C owns loading, entry registration and publication.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <atomic>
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
#include "hrtimer_component.h"
#include "time_transport.h"
#ifdef RT_HRTIMER_LAYOUT
#include "hrtimer_layout_types.h"
#endif
extern "C" {
int native_hrtimer_manager(rt_runtime_request *);extern struct rt_runtime_owner native_hrtimer_owner;
int native_hrtimer_entry_1(rt_hrtimer_request *);int native_hrtimer_entry_2(rt_hrtimer_request *);
#ifdef RT_HRTIMER_LAYOUT
extern rt_hrtimer_record native_hrtimer_layout_old;
extern rt_hrtimer_record_v2 native_hrtimer_layout_new;
#endif
extern rt_hrtimer_storage native_hrtimer_owned;extern volatile struct rt_hrtimer_hold native_hrtimer_hold;
long ebpfos_test_sys_bpf(unsigned cmd,void *attr,unsigned size){int r=syscall(__NR_bpf,cmd,attr,size);return r<0?-errno:r;}
long ebpfos_test_sys_close(unsigned fd){return close(fd)?-errno:0;}
long rt_hrtimer_native_loop(unsigned count,long (*callback)(unsigned,void *),void *context,unsigned long long flags){if(flags)return -EINVAL;for(unsigned i=0;i<count;++i)if(callback(i,context))return i+1;return count;}
}
static std::string hex(const void *p,size_t n){std::string result;const auto *s=(const unsigned char *)p;const char *digits="0123456789abcdef";for(size_t i=0;i<n;++i){result+=digits[s[i]>>4];result+=digits[s[i]&15];}return result;}
int main(int argc,char **argv)
{
 if(argc!=2)return 2;bool compiled=!strcmp(argv[1],"compiled");if(!compiled && strcmp(argv[1],"native"))return 2;
 unsigned failures=0,loads=0,closes=0,publications=0,calls=0,refusals=0,current=0,rollbacks=0;
 auto expect=[&](long long got,long long wanted,const char *label){if(got!=wanted){fprintf(stderr,"%s: %lld expected %lld\n",label,got,wanted);++failures;}};
 std::vector<char> log(16<<20);bpf_object *manager=nullptr,*objects[2]={};bpf_map *owned_maps[2]={},*hold_maps[2]={};int manager_fd=-1;
 Blob memory,owned[2],holds[2];struct rt_runtime_owner data={};ebpfos_link_contract contracts[2]={};
 std::ofstream states("/output/ownership.csv"),programs("/output/programs.csv"),timings("/output/timings.csv"),ordinary("/output/ordinary.csv"),held("/output/held.csv");
 states<<"trial,event,current,counter,state,"
#ifdef RT_HRTIMER_LAYOUT
 <<"whole,"
#endif
 <<"complete_control_state\n";
 programs<<"trial,variant,handle,fd,program_id,map_id,slots,functions,jit_bytes\n";
 timings<<"trial,prepare_ns,publish_ns,retire_ns,closed_to_publication_ns\n";
 ordinary<<"iteration,trial,variant,call_ns\n";held<<"trial,event,counter,holders,closed,first_member\n";
 for(unsigned v=0;v<2;++v){std::ifstream f("/contract"+std::to_string(v+1)+".bin",std::ios::binary);f.read((char *)&contracts[v],sizeof(contracts[v]));if(!f)return 3;}
 bool prepare_maps=compiled;
#ifdef RT_HRTIMER_LAYOUT
 prepare_maps=true;
#endif
 if(prepare_maps){manager=bpf_object__open_file("/manager.o",nullptr);if(libbpf_get_error(manager))return 3;auto *p=bpf_object__find_program_by_name(manager,"rt_runtime_manager");if(!p)return 3;bpf_program__set_log_level(p,1);bpf_program__set_log_buf(p,log.data(),log.size());int e=compiled?bpf_object__load(manager):bpf_object__prepare(manager);if(compiled)std::ofstream("/output/manager-verifier.log")<<log.data();bpf_program__set_log_buf(p,nullptr,0);if(e)return 4;manager_fd=bpf_program__fd(p);if(compiled)memory.locate(manager,bpf_object__find_map_by_name(manager,".bss"),".bss","rt_runtime_owner",sizeof(data));}
#ifdef RT_HRTIMER_LAYOUT
 owned_maps[0]=bpf_object__find_map_by_name(manager,".data.hrtimer.old");owned_maps[1]=bpf_object__find_map_by_name(manager,".data.hrtimer.new");auto *shared_hold=bpf_object__find_map_by_name(manager,".data.hrtimer.hold");
 if(!owned_maps[0]||!owned_maps[1]||!shared_hold)return 4;
 owned[0].locate(manager,owned_maps[0],".data.hrtimer.old","rt_hrtimer_layout_old",sizeof(rt_hrtimer_record));owned[1].locate(manager,owned_maps[1],".data.hrtimer.new","rt_hrtimer_layout_new",sizeof(rt_hrtimer_record_v2));
 holds[0].locate(manager,shared_hold,".data.hrtimer.hold","rt_hrtimer_hold",sizeof(struct rt_hrtimer_hold));holds[1]=holds[0];
 auto old_value=[&](){rt_hrtimer_record r={};if(compiled)owned[0].read(&r,sizeof(r));else return native_hrtimer_layout_old;return r;};
 auto new_value=[&](){rt_hrtimer_record_v2 r={};if(compiled)owned[1].read(&r,sizeof(r));else return native_hrtimer_layout_new;return r;};
 // Test fault injection changes only mutable bytes. Const index/clockid
 // values retain their static initialization in both allocations.
 auto put_bytes=[&](unsigned which,const void *src,void *native,unsigned size){
  std::vector<unsigned char> before(size);if(compiled)owned[which].read(before.data(),size);else memcpy(before.data(),native,size);
  unsigned offset=which?offsetof(rt_hrtimer_record_v2,state):offsetof(rt_hrtimer_record,state);
  for(unsigned i=0;i<8;++i){auto at=offset+offsetof(rt_hrtimer_storage,cpu)+offsetof(hrtimer_cpu_base,clock_base)+i*sizeof(hrtimer_clock_base)+offsetof(hrtimer_clock_base,index);if(memcmp(before.data()+at,(const unsigned char *)src+at,8))std::exit(13);}
  if(compiled)owned[which].write(src,size);
  else for(unsigned i=0;i<size;++i)if(before[i]!=((const unsigned char *)src)[i])((unsigned char *)native)[i]=((const unsigned char *)src)[i];
 };
 auto put_old=[&](const rt_hrtimer_record &r){put_bytes(0,&r,&native_hrtimer_layout_old,sizeof(r));};
 auto put_new=[&](const rt_hrtimer_record_v2 &r){put_bytes(1,&r,&native_hrtimer_layout_new,sizeof(r));};
 auto put_prefix=[&](unsigned long long prefix){auto r=new_value();r.reserved=prefix;put_new(r);};
 unsigned unchanged_checks=0;
 std::ofstream migrations("/output/migrations.csv"),copies("/output/layout-timings.csv");
 migrations<<"trial,event,token,phase,expected,completed,retiring,selected,error,old_view,new_view,reserved,old_magic,new_magic,unchanged_checks,old_storage,new_storage\n";
 copies<<"trial,cancel_copy_ns,failed_copy_ns,publish_copy_ns,closed_to_publication_ns\n";
#endif
 auto read=[&](){if(compiled)memory.read(&data,sizeof(data));else data=native_hrtimer_owner;};
 auto write=[&](){if(compiled)memory.write(&data,sizeof(data));else native_hrtimer_owner=data;};
 auto invoke=[&](unsigned operation,unsigned index=0,ebpfos_u64 expected=0,unsigned from=0,unsigned to=0){rt_runtime_request request={};request.operation=operation;request.index=index;request.expected=expected;request.from=from;request.to=to;if(compiled){bpf_test_run_opts r={};r.sz=sizeof(r);r.ctx_in=&request;r.ctx_size_in=sizeof(request);if(bpf_prog_test_run_opts(manager_fd,&r)||r.retval)std::exit(5);}else if(native_hrtimer_manager(&request))std::exit(5);read();return request.response;};
 auto value=[&](){
#ifdef RT_HRTIMER_LAYOUT
 return current?new_value().state.view:old_value().state.view;
#else
 rt_hrtimer_view r={};if(compiled)owned[current].read(&r,sizeof(r));else r=native_hrtimer_owned.view;return r;
#endif
 };
 // Normalize pointer representations only for differential reports. The
 // migration itself uses typed selectors, never these integer encodings.
 std::vector<unsigned long long> pointer_offsets;
#ifdef RT_HRTIMER_LAYOUT
 {std::ifstream f("/pointer-offsets.bin",std::ios::binary);unsigned long long n;while(f.read((char *)&n,sizeof(n)))pointer_offsets.push_back(n);if(pointer_offsets.empty())return 3;}
#endif
 auto encode=[&](const rt_hrtimer_storage &r){unsigned char bytes[sizeof(r)];memcpy(bytes,&r,sizeof(r));
  auto base=(unsigned long long)r.cpu.clock_base[0].cpu_base;
  for(auto at:pointer_offsets){unsigned long long value;memcpy(&value,bytes+at,sizeof(value));if(value)value=base && value>=base && value-base<sizeof(r)?value-base+1:~0ULL;memcpy(bytes+at,&value,sizeof(value));}
  return hex(bytes,sizeof(bytes));};
 [[maybe_unused]] auto storage=[&](){
#ifdef RT_HRTIMER_LAYOUT
 return current?new_value().state:old_value().state;
#else
 rt_hrtimer_storage r={};if(compiled){auto source=owned[current];source.offset-=offsetof(rt_hrtimer_storage,view);source.read(&r,sizeof(r));return r;}return native_hrtimer_owned;
#endif
 };
 [[maybe_unused]] auto whole=[&](){auto r=storage();failures+=r.marker!=0x4852544d;return encode(r);};
 auto observe=[&](unsigned trial,const char *event){read();auto state=value();auto normalized=data;for(auto &r:normalized.references)r.fd=0;states<<trial<<','<<event<<','<<current+1<<','<<state.calls<<','<<hex(&state,sizeof(state))<<','
#ifdef RT_HRTIMER_LAYOUT
 <<whole()<<','
#endif
 <<hex(&normalized,offsetof(struct rt_runtime_owner,description))<<'\n';states.flush();
#ifdef RT_HRTIMER_LAYOUT
 auto a=old_value();auto z=new_value();auto &c=data.migration.transaction.cursor;
 migrations<<trial<<','<<event<<','<<c.token<<','<<c.phase<<','<<c.expected<<','<<c.completed<<','<<c.retiring_version<<','<<c.selected_version<<','<<c.error<<','<<hex(&a.state.view,sizeof(a.state.view))<<','<<hex(&z.state.view,sizeof(z.state.view))<<','<<z.reserved<<','<<a.state.marker<<','<<z.state.marker<<','<<unchanged_checks<<','<<encode(a.state)<<','<<encode(z.state)<<'\n';migrations.flush();
#endif
 };
 auto prepare=[&](unsigned trial,unsigned next){auto start=std::chrono::steady_clock::now();objects[next]=bpf_object__open_file(next?"/component2.o":"/component1.o",nullptr);if(libbpf_get_error(objects[next]))std::exit(6);
#ifdef RT_HRTIMER_LAYOUT
  auto *component_owned=bpf_object__find_map_by_name(objects[next],next?".data.hrtimer.new":".data.hrtimer.old");hold_maps[next]=bpf_object__find_map_by_name(objects[next],".data.hrtimer.hold");
  if(!component_owned||!hold_maps[next]||bpf_map__reuse_fd(component_owned,bpf_map__fd(owned_maps[next]))||bpf_map__reuse_fd(hold_maps[next],bpf_map__fd(shared_hold)))std::exit(6);
#else
  owned_maps[next]=bpf_object__find_map_by_name(objects[next],".data.hrtimer");hold_maps[next]=bpf_object__find_map_by_name(objects[next],".data.hrtimer.hold");if(!owned_maps[next]||!hold_maps[next])std::exit(6);
  if(objects[current] && next!=current){if(bpf_map__reuse_fd(owned_maps[next],bpf_map__fd(owned_maps[current]))||bpf_map__reuse_fd(hold_maps[next],bpf_map__fd(hold_maps[current])))std::exit(6);}
#endif
  if(bpf_object__prepare(objects[next]))std::exit(6);auto *p=bpf_object__find_program_by_name(objects[next],"rt_hrtimer_entry");if(!p)std::exit(6);read();data.description={(unsigned)bpf_program__type(p),bpf_program__flags(p)|BPF_F_SLEEPABLE,(unsigned)bpf_program__insn_cnt(p),(unsigned)btf__fd(bpf_object__btf(objects[next])),bpf_program__func_info_cnt(p),(unsigned)log.size(),1,(unsigned long long)log.data()};
  if(data.description.instructions>RT_RUNTIME_INSTRUCTIONS || data.description.functions>64)std::exit(6);memcpy(data.instructions,bpf_program__insns(p),data.description.instructions*sizeof(bpf_insn));memcpy(data.functions,bpf_program__func_info(p),data.description.functions*sizeof(bpf_func_info));data.contracts[next]=contracts[next];write();memset(log.data(),0,log.size());expect(invoke(RT_RUNTIME_LOAD,next),0,"owned load");++loads;std::ofstream("/output/component-"+std::to_string(data.references[next].handle)+"-verifier.log")<<log.data();
  bpf_prog_info info={};unsigned n=sizeof(info);if(bpf_prog_get_info_by_fd(data.references[next].fd,&info,&n))std::exit(6);bpf_map_info mi={};n=sizeof(mi);if(bpf_map_get_info_by_fd(bpf_map__fd(owned_maps[next]),&mi,&n))std::exit(6);programs<<trial<<','<<next+1<<','<<data.references[next].handle<<','<<data.references[next].fd<<','<<info.id<<','<<mi.id<<','<<info.xlated_prog_len/8<<','<<info.nr_func_info<<','<<info.jited_prog_len<<'\n';programs.flush();
#ifdef RT_HRTIMER_LAYOUT
  data.required=contracts[next];
#else
  owned[next].locate(objects[next],owned_maps[next],".data.hrtimer","rt_hrtimer_owned",sizeof(rt_hrtimer_storage));owned[next].offset+=offsetof(rt_hrtimer_storage,view);holds[next].locate(objects[next],hold_maps[next],".data.hrtimer.hold","rt_hrtimer_hold",sizeof(struct rt_hrtimer_hold));
#endif
  data.contracts[next].layouts[0]^=1;write();expect(invoke(RT_RUNTIME_SELECT,next),-EPROTO,"wrong owned layout refuses");++refusals;data.contracts[next]=contracts[next];write();expect(invoke(RT_RUNTIME_SELECT,next),0,"typed selection");return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();};
 auto enter=[&](unsigned slot){auto ticket=invoke(RT_RUNTIME_ENTER,slot);if(ticket<=0)std::exit(7);expect(invoke(RT_RUNTIME_CHANGE,slot,ticket,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"entry executes");return ticket;};
 auto leave=[&](unsigned slot,ebpfos_u64 ticket){expect(invoke(RT_RUNTIME_CHANGE,slot,ticket,EBPFOS_EXECUTING,0),0,"call returned");};
 auto call=[&](rt_hrtimer_request &request){if(compiled){bpf_test_run_opts r={};r.sz=sizeof(r);r.ctx_in=&request;r.ctx_size_in=sizeof(request);if(bpf_prog_test_run_opts(data.references[current].fd,&r)||r.retval)std::exit(7);}else if(current?native_hrtimer_entry_2(&request):native_hrtimer_entry_1(&request))std::exit(7);};
 printf("iteration,trial,variant,base,delta,reset,pattern,mask,index,calls_before,calls_after,before,after,result,owned");
#ifdef RT_HRTIMER_LAYOUT
 printf(",whole");
#endif
 printf("\n");
 auto output=[&](unsigned iteration,unsigned trial,const rt_hrtimer_request &request,const rt_hrtimer_view &before){auto after=value();++calls;failures+=request.before!=current+1 || request.after!=current+1 || after.calls!=before.calls+2 || memcmp(&after,&request.result,sizeof(after));
  failures+=after.next>8 || after.soft_next>8 || after.null_functions!=8 || after.expires!=0x111111 || after.update_result<0 || after.query_result<0;
  for(unsigned i=0;i<8;++i){unsigned active=(after.active>>i)&1;failures+=after.first[i]!=(active?i+1:0) || after.timer_base[i]!=i+1 || after.queued[i]!=active || after.clock_expires[i]!=after.timer_expires[i];}
  printf("%u,%u,%u,%lld,%lld,%u,%u,%u,%u,%lu,%lu,%u,%u,%s,%s",iteration,trial,current+1,request.base,request.delta,request.reset,request.pattern,request.mask,request.index,before.calls,after.calls,request.before,request.after,hex(&request.result,sizeof(request.result)).c_str(),hex(&after,sizeof(after)).c_str());
#ifdef RT_HRTIMER_LAYOUT
 printf(",%s",whole().c_str());
#endif
 printf("\n");};
 auto sequence_base=[](unsigned block)->ktime_t{return block%3==0?-4096:block%3==1?0:100000+(ktime_t)block*4096;};
 auto fill=[&](rt_hrtimer_request &request,unsigned block,unsigned phase){request.base=sequence_base(block);request.reset=phase==0;request.pattern=block%8;const unsigned masks[4]={255,15,240,255};request.mask=masks[phase];request.index=(block+phase)%8;request.delta=request.pattern==5 && phase==0?0:(long long)((block+phase)%17)-8;};
 data.binding.closed=1;data.required=contracts[0];write();prepare(99,0);expect(invoke(RT_RUNTIME_SCAN),0,"initial drain");expect(invoke(RT_RUNTIME_PUBLISH),0,"initial publication");++publications;observe(99,"initial");
 for(unsigned trial=0;trial<8;++trial){
  for(unsigned j=0;j<16;++j){unsigned iteration,seed;if(scanf("%u %u",&iteration,&seed)!=2 || iteration!=trial*16+j+1)return 8;rt_hrtimer_request request={};unsigned block=(iteration-1)/4,phase=(iteration-1)%4;fill(request,block,phase);(void)seed;auto before=value();unsigned slot=iteration%2;auto ticket=enter(slot);auto start=std::chrono::steady_clock::now();call(request);ordinary<<iteration<<','<<trial<<','<<current+1<<','<<std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count()<<'\n';leave(slot,ticket);output(iteration,trial,request,before);std::ofstream("/ack")<<iteration;}
  struct rt_hrtimer_hold h={};if(compiled)holds[current].write(&h,sizeof(h));else{native_hrtimer_hold.entered=0;native_hrtimer_hold.stop=0;native_hrtimer_hold.timed_out=0;}auto before=value();auto ticket=enter(0);rt_hrtimer_request request={};fill(request,trial+32,0);request.hold=1;
#ifdef RT_HRTIMER_LAYOUT
 /* All eight clock-base masks are exercised. */
#endif
 std::atomic<bool> returned{false};std::thread worker([&](){cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(trial%4,&mask);if(pthread_setaffinity_np(pthread_self(),sizeof(mask),&mask))std::exit(9);call(request);returned=true;});
  auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(10);auto hold_read=[&](){struct rt_hrtimer_hold r={};if(compiled)holds[current].read(&r,sizeof(r));else{r.entered=__sync_val_compare_and_swap(&native_hrtimer_hold.entered,0,0);r.stop=__sync_val_compare_and_swap(&native_hrtimer_hold.stop,0,0);r.timed_out=__sync_val_compare_and_swap(&native_hrtimer_hold.timed_out,0,0);}return r;};while(!hold_read().entered){if(returned || std::chrono::steady_clock::now()>deadline)std::exit(9);std::this_thread::yield();}
  unsigned next=current^1;auto prepared_ns=prepare(trial,next);auto closed_at=std::chrono::steady_clock::now();expect(invoke(RT_RUNTIME_GATE),0,"close admission");auto old=data.references[current].handle;
  expect(invoke(RT_RUNTIME_SCAN,0,old),-EBUSY,"held group blocks drain");
#ifdef RT_HRTIMER_LAYOUT
  expect(invoke(RT_RUNTIME_MIG_BEGIN,next,0,1),-EBUSY,"held group blocks migration");
#else
  expect(invoke(RT_RUNTIME_PUBLISH,next),-EBUSY,"held group blocks publication");
#endif
expect(invoke(RT_RUNTIME_RELEASE,current,old),-EBUSY,"held group retains code");expect(invoke(RT_RUNTIME_ENTER,1),-EAGAIN,"closed entry refuses");refusals+=4;
  auto partial=value();failures+=partial.calls!=before.calls+1;held<<trial<<",between_members,"<<partial.calls<<','<<data.slots[0].record.holders<<','<<data.binding.closed<<",pending_test_run_reply\n";observe(trial,"held_refuses");h=hold_read();h.stop=1;if(compiled)holds[current].write(&h,sizeof(h));else __sync_lock_test_and_set(&native_hrtimer_hold.stop,1);worker.join();failures+=hold_read().timed_out;leave(0,ticket);output(0,trial,request,before);expect(invoke(RT_RUNTIME_SCAN,0,old),0,"actual return drains");
#ifdef RT_HRTIMER_LAYOUT
#include "hrtimer_layout_control.h"
#else
  auto retained=value();auto registry=data.registry;data.references[next].ledger.records[1].before.target^=1;write();expect(invoke(RT_RUNTIME_PUBLISH,next),-ESTALE,"second registration refuses after first applied");++refusals;++rollbacks;failures+=memcmp(&registry,&data.registry,sizeof(registry)) || data.binding.code_version!=old || !data.binding.closed || data.references[next].ledger.applied;auto after_failure=value();failures+=memcmp(&retained,&after_failure,sizeof(retained));observe(trial,"partial_rollback");expect(invoke(RT_RUNTIME_SELECT,next),0,"rebuild entry ledger");expect(invoke(RT_RUNTIME_SCAN,0,old),0,"fresh drain");
#endif
  unsigned retiring=current;auto start=std::chrono::steady_clock::now();
#ifdef RT_HRTIMER_LAYOUT
  expect(invoke(RT_RUNTIME_MIG_PUBLISH,next,publish_token),0,"group and layout publication");
#else
  expect(invoke(RT_RUNTIME_PUBLISH,next),0,"group publication");
#endif
  auto published=std::chrono::steady_clock::now();++publications;current=next;auto state=value();failures+=memcmp(&retained,&state,sizeof(state));observe(trial,"published");
#ifdef RT_HRTIMER_LAYOUT
  copies<<trial<<','<<cancel_copy_ns<<','<<failed_copy_ns<<','<<publish_copy_ns<<','<<std::chrono::duration_cast<std::chrono::nanoseconds>(published-epoch_started).count()<<'\n';
#endif
  rt_hrtimer_request continued={};continued.base=request.base;continued.mask=255;continued.index=trial;continued.delta=3;auto new_ticket=enter(1);call(continued);leave(1,new_ticket);output(1000+trial,trial,continued,state);
  expect(invoke(RT_RUNTIME_SCAN,0,old),0,"detached old drain");int old_fd=data.references[retiring].fd;auto retirement=std::chrono::steady_clock::now();expect(invoke(RT_RUNTIME_RELEASE,retiring,old),0,"old group close");auto retired=std::chrono::steady_clock::now();++closes;errno=0;failures+=fcntl(old_fd,F_GETFD)>=0 || errno!=EBADF;bpf_object__close(objects[retiring]);objects[retiring]=nullptr;observe(trial,"retired");
  timings<<trial<<','<<prepared_ns<<','<<std::chrono::duration_cast<std::chrono::nanoseconds>(published-start).count()<<','<<std::chrono::duration_cast<std::chrono::nanoseconds>(retired-retirement).count()<<','<<std::chrono::duration_cast<std::chrono::nanoseconds>(published-closed_at).count()<<'\n';
 }
 expect(invoke(RT_RUNTIME_GATE),0,"final close");auto last=data.references[current].handle;expect(invoke(RT_RUNTIME_SCAN,0,last),0,"final drain");expect(invoke(RT_RUNTIME_REMOVE,current,last),0,"final removal");++closes;observe(8,"removed");for(auto &cell:data.registry.cells)failures+=cell.owner || cell.target || cell.incarnation;
 std::ofstream("/output/verdict.csv")<<"loads,closes,publications,requests,source_update,entry_query,held_calls,refusals,rollbacks,failures\n"<<loads<<','<<closes<<','<<publications<<','<<calls<<','<<calls<<','<<calls<<",8,"<<refusals<<','<<rollbacks<<','<<failures<<'\n';
 bpf_object__close(objects[current]);if(manager)bpf_object__close(manager);return failures?12:0;
}
