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
#include "vma_layout_types.h"
#include "time_transport.h"
extern "C" {
int native_vma_manager(rt_runtime_request *);extern struct rt_runtime_owner native_vma_owner;
int native_vma_entry_1(rt_vma_request *);int native_vma_entry_2(rt_vma_request *);
extern rt_vma_record native_vma_layout_old;extern rt_vma_record_v2 native_vma_layout_new;extern volatile struct rt_vma_hold native_vma_hold;
long ebpfos_test_sys_bpf(unsigned cmd,void *attr,unsigned size){int r=syscall(__NR_bpf,cmd,attr,size);return r<0?-errno:r;}
long ebpfos_test_sys_close(unsigned fd){return close(fd)?-errno:0;}
long rt_vma_native_loop(unsigned count,long (*callback)(unsigned,void *),void *context,unsigned long long flags){if(flags)return -EINVAL;for(unsigned i=0;i<count;++i)if(callback(i,context))return i+1;return count;}
}
static std::string hex(const void *p,size_t n){std::string result;const auto *s=(const unsigned char *)p;const char *digits="0123456789abcdef";for(size_t i=0;i<n;++i){result+=digits[s[i]>>4];result+=digits[s[i]&15];}return result;}
int main(int argc,char **argv)
{
 if(argc!=2)return 2;bool compiled=!strcmp(argv[1],"compiled");if(!compiled && strcmp(argv[1],"native"))return 2;
 unsigned failures=0,loads=0,closes=0,publications=0,calls=0,refusals=0,current=0,rollbacks=0;
 auto expect=[&](long long got,long long wanted,const char *label){if(got!=wanted){fprintf(stderr,"%s: %lld expected %lld\n",label,got,wanted);++failures;}};
 std::vector<char> log(16<<20);bpf_object *manager=nullptr,*objects[2]={};bpf_map *owned_maps[2]={},*hold_maps[2]={};int manager_fd=-1;
 Blob memory,owned[2],holds[2];struct rt_runtime_owner data={};ebpfos_link_contract contracts[2]={};
 std::ofstream layout("/output/layout.csv");layout<<"type,field,offset,size\n";
#define RT_LAYOUT(type,field) layout<<#type<<','<<#field<<','<<offsetof(type,field)<<','<<sizeof(((type *)0)->field)<<'\n'
#define RT_SIZE(type) layout<<#type<<",*,0,"<<sizeof(type)<<'\n'
 RT_SIZE(rt_vma_storage);RT_SIZE(rt_vma_view);RT_SIZE(mm_struct);RT_SIZE(vma_merge_struct);RT_SIZE(vm_area_struct);RT_SIZE(anon_vma);RT_SIZE(anon_vma_chain);RT_SIZE(list_head);
 RT_LAYOUT(rt_vma_storage,mm);RT_LAYOUT(rt_vma_storage,merge);RT_LAYOUT(rt_vma_storage,vmas);RT_LAYOUT(rt_vma_storage,anon);RT_LAYOUT(rt_vma_storage,chains);RT_LAYOUT(rt_vma_storage,view);RT_LAYOUT(rt_vma_storage,marker);
 RT_LAYOUT(mm_struct,total_vm);RT_LAYOUT(mm_struct,data_vm);RT_LAYOUT(mm_struct,exec_vm);RT_LAYOUT(mm_struct,stack_vm);
 RT_LAYOUT(vma_merge_struct,mm);RT_LAYOUT(vma_merge_struct,prev);RT_LAYOUT(vma_merge_struct,next);RT_LAYOUT(vma_merge_struct,middle);RT_LAYOUT(vma_merge_struct,copied_from);RT_LAYOUT(vma_merge_struct,start);RT_LAYOUT(vma_merge_struct,end);RT_LAYOUT(vma_merge_struct,pgoff);RT_LAYOUT(vma_merge_struct,vm_flags);RT_LAYOUT(vma_merge_struct,anon_vma);
 RT_LAYOUT(vm_area_struct,vm_start);RT_LAYOUT(vm_area_struct,vm_end);RT_LAYOUT(vm_area_struct,vm_mm);RT_LAYOUT(vm_area_struct,vm_flags);RT_LAYOUT(vm_area_struct,anon_vma_chain);RT_LAYOUT(vm_area_struct,anon_vma);RT_LAYOUT(vm_area_struct,vm_pgoff);
 RT_LAYOUT(anon_vma_chain,vma);RT_LAYOUT(anon_vma_chain,anon_vma);RT_LAYOUT(anon_vma_chain,same_vma);RT_LAYOUT(list_head,next);RT_LAYOUT(list_head,prev);layout.flush();
#undef RT_LAYOUT
#undef RT_SIZE
 std::ofstream states("/output/ownership.csv"),programs("/output/programs.csv"),timings("/output/timings.csv"),ordinary("/output/ordinary.csv"),held("/output/held.csv");
 states<<"trial,event,current,counter,state,whole,complete_control_state\n";
 programs<<"trial,variant,handle,fd,program_id,map_id,slots,functions,jit_bytes\n";
 timings<<"trial,prepare_ns,publish_ns,retire_ns,closed_to_publication_ns\n";
 ordinary<<"iteration,trial,variant,call_ns\n";held<<"trial,event,counter,holders,closed,first_member\n";
 for(unsigned v=0;v<2;++v){std::ifstream f("/contract"+std::to_string(v+1)+".bin",std::ios::binary);f.read((char *)&contracts[v],sizeof(contracts[v]));if(!f)return 3;}
 {manager=bpf_object__open_file("/manager.o",nullptr);if(libbpf_get_error(manager))return 3;auto *p=bpf_object__find_program_by_name(manager,"rt_runtime_manager");if(!p)return 3;bpf_program__set_log_level(p,1);bpf_program__set_log_buf(p,log.data(),log.size());int e=compiled?bpf_object__load(manager):bpf_object__prepare(manager);if(compiled)std::ofstream("/output/manager-verifier.log")<<log.data();bpf_program__set_log_buf(p,nullptr,0);if(e)return 4;manager_fd=bpf_program__fd(p);if(compiled)memory.locate(manager,bpf_object__find_map_by_name(manager,".bss"),".bss","rt_runtime_owner",sizeof(data));}
 owned_maps[0]=bpf_object__find_map_by_name(manager,".data.vma.old");owned_maps[1]=bpf_object__find_map_by_name(manager,".data.vma.new");auto *shared_hold=bpf_object__find_map_by_name(manager,".data.vma.hold");
 if(!owned_maps[0]||!owned_maps[1]||!shared_hold)return 4;
 owned[0].locate(manager,owned_maps[0],".data.vma.old","rt_vma_layout_old",sizeof(rt_vma_record));owned[1].locate(manager,owned_maps[1],".data.vma.new","rt_vma_layout_new",sizeof(rt_vma_record_v2));
 holds[0].locate(manager,shared_hold,".data.vma.hold","rt_vma_hold",sizeof(struct rt_vma_hold));holds[1]=holds[0];
 auto old_value=[&](){rt_vma_record r={};if(compiled)owned[0].read(&r,sizeof(r));else memcpy(&r,&native_vma_layout_old,sizeof(r));return r;};
 auto new_value=[&](){rt_vma_record_v2 r={};if(compiled)owned[1].read(&r,sizeof(r));else memcpy(&r,&native_vma_layout_new,sizeof(r));return r;};
 auto put_old=[&](const rt_vma_record &r){if(compiled)owned[0].write(&r,sizeof(r));else {native_vma_layout_old.state.view=r.state.view;native_vma_layout_old.state.marker=r.state.marker;native_vma_layout_old.state.merge.prev=r.state.merge.prev;native_vma_layout_old.state.vmas[0].vm_ops=r.state.vmas[0].vm_ops;}};
 auto put_new=[&](const rt_vma_record_v2 &r){if(compiled)owned[1].write(&r,sizeof(r));else {native_vma_layout_new.state.view=r.state.view;native_vma_layout_new.state.marker=r.state.marker;native_vma_layout_new.state.merge.prev=r.state.merge.prev;native_vma_layout_new.state.vmas[0].vm_ops=r.state.vmas[0].vm_ops;native_vma_layout_new.reserved=r.reserved;}};
 auto put_prefix=[&](unsigned long long prefix){auto r=new_value();r.reserved=prefix;put_new(r);};
 unsigned unchanged_checks=0;
 std::ofstream migrations("/output/migrations.csv"),copies("/output/layout-timings.csv");
 migrations<<"trial,event,token,phase,expected,completed,retiring,selected,error,old_view,new_view,reserved,old_magic,new_magic,unchanged_checks,old_storage,new_storage\n";
 copies<<"trial,cancel_copy_ns,failed_copy_ns,publish_copy_ns,closed_to_publication_ns\n";
 auto read=[&](){if(compiled)memory.read(&data,sizeof(data));else data=native_vma_owner;};
 auto write=[&](){if(compiled)memory.write(&data,sizeof(data));else native_vma_owner=data;};
 auto invoke=[&](unsigned operation,unsigned index=0,ebpfos_u64 expected=0,unsigned from=0,unsigned to=0){rt_runtime_request request={};request.operation=operation;request.index=index;request.expected=expected;request.from=from;request.to=to;if(compiled){bpf_test_run_opts r={};r.sz=sizeof(r);r.ctx_in=&request;r.ctx_size_in=sizeof(request);if(bpf_prog_test_run_opts(manager_fd,&r)||r.retval)std::exit(5);}else if(native_vma_manager(&request))std::exit(5);read();return request.response;};
 auto storage=[&](){return current?new_value().state:old_value().state;};
 auto value=[&](){return storage().view;};
 auto encode=[&](const rt_vma_storage &r,unsigned which){unsigned char bytes[sizeof(r)];memcpy(bytes,&r,sizeof(r));
 unsigned long long base=compiled?(unsigned long long)r.merge.mm:which?(unsigned long long)&native_vma_layout_new.state:(unsigned long long)&native_vma_layout_old.state;
 std::vector<size_t> areas,anons,lists;
 for(unsigned i=0;i<4;++i){areas.push_back(offsetof(rt_vma_storage,vmas)+i*sizeof(vm_area_struct));lists.push_back(areas.back()+offsetof(vm_area_struct,anon_vma_chain));
  for(unsigned j=0;j<2;++j)lists.push_back(offsetof(rt_vma_storage,chains)+(i*2+j)*sizeof(anon_vma_chain)+offsetof(anon_vma_chain,same_vma));}
 for(unsigned i=0;i<2;++i)anons.push_back(offsetof(rt_vma_storage,anon)+i*sizeof(anon_vma));
 auto pointer=[&](size_t offset,const void *value,const std::vector<size_t> &targets){unsigned long long address=(unsigned long long)value,selector=address?~0ULL:0;
  if(address)for(auto target:targets)if(address==base+target)selector=target+1;
  memcpy(bytes+offset,&selector,sizeof(selector));};
 pointer(offsetof(rt_vma_storage,merge)+offsetof(vma_merge_struct,mm),r.merge.mm,{offsetof(rt_vma_storage,mm)});
 pointer(offsetof(rt_vma_storage,merge)+offsetof(vma_merge_struct,prev),r.merge.prev,areas);
 pointer(offsetof(rt_vma_storage,merge)+offsetof(vma_merge_struct,next),r.merge.next,areas);
 pointer(offsetof(rt_vma_storage,merge)+offsetof(vma_merge_struct,middle),r.merge.middle,areas);
 pointer(offsetof(rt_vma_storage,merge)+offsetof(vma_merge_struct,copied_from),r.merge.copied_from,areas);
 pointer(offsetof(rt_vma_storage,merge)+offsetof(vma_merge_struct,anon_vma),r.merge.anon_vma,anons);
 for(unsigned i=0;i<4;++i){auto &v=r.vmas[i];auto off=offsetof(rt_vma_storage,vmas)+i*sizeof(vm_area_struct);
  pointer(off+offsetof(vm_area_struct,vm_mm),v.vm_mm,{offsetof(rt_vma_storage,mm)});pointer(off+offsetof(vm_area_struct,anon_vma),v.anon_vma,anons);
  pointer(off+offsetof(vm_area_struct,anon_vma_chain)+offsetof(list_head,next),v.anon_vma_chain.next,lists);pointer(off+offsetof(vm_area_struct,anon_vma_chain)+offsetof(list_head,prev),v.anon_vma_chain.prev,lists);
  for(unsigned j=0;j<2;++j){auto &c=r.chains[i][j];off=offsetof(rt_vma_storage,chains)+(i*2+j)*sizeof(anon_vma_chain);
   pointer(off+offsetof(anon_vma_chain,vma),c.vma,areas);pointer(off+offsetof(anon_vma_chain,anon_vma),c.anon_vma,anons);
   pointer(off+offsetof(anon_vma_chain,same_vma)+offsetof(list_head,next),c.same_vma.next,lists);pointer(off+offsetof(anon_vma_chain,same_vma)+offsetof(list_head,prev),c.same_vma.prev,lists);}}
 // The fault test deliberately supplies the other version's object.
 if(r.merge.prev && (unsigned long long)r.merge.prev!=base+areas[0]){auto other=which?old_value().state:new_value().state;unsigned long long selector=r.merge.prev==other.merge.prev?0xfffffffffffffff0ULL:~0ULL;memcpy(bytes+offsetof(rt_vma_storage,merge)+offsetof(vma_merge_struct,prev),&selector,8);}
 if(r.vmas[0].vm_ops){auto other=which?old_value().state:new_value().state;unsigned long long selector=(const void *)r.vmas[0].vm_ops==(const void *)other.merge.prev?0xfffffffffffffff1ULL:~0ULL;memcpy(bytes+offsetof(rt_vma_storage,vmas)+offsetof(vm_area_struct,vm_ops),&selector,8);}
 return hex(bytes,sizeof(bytes));};
 auto whole=[&](){auto r=storage();failures+=r.marker!=0x564d4134;return encode(r,current);};
 auto observe=[&](unsigned trial,const char *event){read();auto state=value();auto normalized=data;for(auto &r:normalized.references)r.fd=0;states<<trial<<','<<event<<','<<current+1<<','<<state.calls<<','<<hex(&state,sizeof(state))<<','<<whole()<<','<<hex(&normalized,offsetof(struct rt_runtime_owner,description))<<'\n';states.flush();
 auto a=old_value();auto z=new_value();auto &c=data.migration.transaction.cursor;
 migrations<<trial<<','<<event<<','<<c.token<<','<<c.phase<<','<<c.expected<<','<<c.completed<<','<<c.retiring_version<<','<<c.selected_version<<','<<c.error<<','<<hex(&a.state.view,sizeof(a.state.view))<<','<<hex(&z.state.view,sizeof(z.state.view))<<','<<z.reserved<<','<<a.state.marker<<','<<z.state.marker<<','<<unchanged_checks<<','<<encode(a.state,0)<<','<<encode(z.state,1)<<'\n';migrations.flush();
 };
 auto prepare=[&](unsigned trial,unsigned next){auto start=std::chrono::steady_clock::now();objects[next]=bpf_object__open_file(next?"/component2.o":"/component1.o",nullptr);if(libbpf_get_error(objects[next]))std::exit(6);auto *component_owned=bpf_object__find_map_by_name(objects[next],next?".data.vma.new":".data.vma.old");hold_maps[next]=bpf_object__find_map_by_name(objects[next],".data.vma.hold");
  if(!component_owned||!hold_maps[next]||bpf_map__reuse_fd(component_owned,bpf_map__fd(owned_maps[next]))||bpf_map__reuse_fd(hold_maps[next],bpf_map__fd(shared_hold)))std::exit(6);
  if(bpf_object__prepare(objects[next]))std::exit(6);auto *p=bpf_object__find_program_by_name(objects[next],"rt_vma_entry");if(!p)std::exit(6);read();data.description={(unsigned)bpf_program__type(p),bpf_program__flags(p)|BPF_F_SLEEPABLE,(unsigned)bpf_program__insn_cnt(p),(unsigned)btf__fd(bpf_object__btf(objects[next])),bpf_program__func_info_cnt(p),(unsigned)log.size(),2,(unsigned long long)log.data()};
  if(data.description.instructions>RT_RUNTIME_INSTRUCTIONS || data.description.functions>64)std::exit(6);memcpy(data.instructions,bpf_program__insns(p),data.description.instructions*sizeof(bpf_insn));memcpy(data.functions,bpf_program__func_info(p),data.description.functions*sizeof(bpf_func_info));data.contracts[next]=contracts[next];write();memset(log.data(),0,log.size());expect(invoke(RT_RUNTIME_LOAD,next),0,"owned load");++loads;std::ofstream("/output/component-"+std::to_string(data.references[next].handle)+"-verifier.log")<<log.data();
  bpf_prog_info info={};unsigned n=sizeof(info);if(bpf_prog_get_info_by_fd(data.references[next].fd,&info,&n))std::exit(6);bpf_map_info mi={};n=sizeof(mi);if(bpf_map_get_info_by_fd(bpf_map__fd(owned_maps[next]),&mi,&n))std::exit(6);programs<<trial<<','<<next+1<<','<<data.references[next].handle<<','<<data.references[next].fd<<','<<info.id<<','<<mi.id<<','<<info.xlated_prog_len/8<<','<<info.nr_func_info<<','<<info.jited_prog_len<<'\n';programs.flush();
  data.required=contracts[next];
  data.contracts[next].layouts[0]^=1;write();expect(invoke(RT_RUNTIME_SELECT,next),-EPROTO,"wrong owned layout refuses");++refusals;data.contracts[next]=contracts[next];write();expect(invoke(RT_RUNTIME_SELECT,next),0,"typed selection");return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();};
 auto enter=[&](unsigned slot){auto ticket=invoke(RT_RUNTIME_ENTER,slot);if(ticket<=0)std::exit(7);expect(invoke(RT_RUNTIME_CHANGE,slot,ticket,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"entry executes");return ticket;};
 auto leave=[&](unsigned slot,ebpfos_u64 ticket){expect(invoke(RT_RUNTIME_CHANGE,slot,ticket,EBPFOS_EXECUTING,0),0,"call returned");};
 auto call=[&](rt_vma_request &request){if(compiled){bpf_test_run_opts r={};r.sz=sizeof(r);r.ctx_in=&request;r.ctx_size_in=sizeof(request);if(bpf_prog_test_run_opts(data.references[current].fd,&r)||r.retval)std::exit(7);}else if(current?native_vma_entry_2(&request):native_vma_entry_1(&request))std::exit(7);};
 printf("iteration,trial,variant,base,probe,feed,reset,pattern,calls_before,calls_after,before,after,left,result,owned,whole\n");
 auto output=[&](unsigned iteration,unsigned trial,const rt_vma_request &request,const rt_vma_view &before){auto after=value();++calls;failures+=request.before!=current+1 || request.after!=current+1 || after.calls!=before.calls+5 || memcmp(&after,&request.result,sizeof(after));
  failures+=after.left>1 || after.right>1 || after.anon_left>1 || after.anon_right>1;
  printf("%u,%u,%u,%llu,%llu,%lld,%u,%u,%lu,%lu,%u,%u,%u,%s,%s,%s\n",iteration,trial,current+1,request.base,request.probe,request.feed,request.reset,request.pattern,before.calls,after.calls,request.before,request.after,after.left,hex(&request.result,sizeof(request.result)).c_str(),hex(&after,sizeof(after)).c_str(),whole().c_str());};
 auto sequence_base=[](unsigned block)->unsigned long long{return block%3==0?~0ULL-3:block%3==1?2ULL:100000ULL+block*4096;};
 auto fill=[&](rt_vma_request &request,unsigned block,unsigned phase){request.base=sequence_base(block);request.reset=phase==0;request.pattern=block%16;request.probe=(block+phase)%8;request.feed=(long long)((block+phase)%17)-8;};
 data.binding.closed=1;data.required=contracts[0];write();prepare(99,0);expect(invoke(RT_RUNTIME_SCAN),0,"initial drain");expect(invoke(RT_RUNTIME_PUBLISH),0,"initial publication");++publications;observe(99,"initial");
 for(unsigned trial=0;trial<8;++trial){
  for(unsigned j=0;j<16;++j){unsigned iteration,seed;if(scanf("%u %u",&iteration,&seed)!=2 || iteration!=trial*16+j+1)return 8;rt_vma_request request={};unsigned block=(iteration-1)/4,phase=(iteration-1)%4;fill(request,block,phase);(void)seed;auto before=value();unsigned slot=iteration%2;auto ticket=enter(slot);auto start=std::chrono::steady_clock::now();call(request);ordinary<<iteration<<','<<trial<<','<<current+1<<','<<std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count()<<'\n';leave(slot,ticket);output(iteration,trial,request,before);std::ofstream("/ack")<<iteration;}
  struct rt_vma_hold h={};if(compiled)holds[current].write(&h,sizeof(h));else{native_vma_hold.entered=0;native_vma_hold.stop=0;native_vma_hold.timed_out=0;}auto before=value();auto ticket=enter(0);rt_vma_request request={};fill(request,trial+32,0);request.hold=1;std::atomic<bool> returned{false};std::thread worker([&](){cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(trial%4,&mask);if(pthread_setaffinity_np(pthread_self(),sizeof(mask),&mask))std::exit(9);call(request);returned=true;});
  auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(10);auto hold_read=[&](){struct rt_vma_hold r={};if(compiled)holds[current].read(&r,sizeof(r));else{r.entered=__sync_val_compare_and_swap(&native_vma_hold.entered,0,0);r.stop=__sync_val_compare_and_swap(&native_vma_hold.stop,0,0);r.timed_out=__sync_val_compare_and_swap(&native_vma_hold.timed_out,0,0);}return r;};while(!hold_read().entered){if(returned || std::chrono::steady_clock::now()>deadline)std::exit(9);std::this_thread::yield();}
  unsigned next=current^1;auto prepared_ns=prepare(trial,next);auto closed_at=std::chrono::steady_clock::now();expect(invoke(RT_RUNTIME_GATE),0,"close admission");auto old=data.references[current].handle;
  expect(invoke(RT_RUNTIME_SCAN,0,old),-EBUSY,"held group blocks drain");expect(invoke(RT_RUNTIME_MIG_BEGIN,next,0,1),-EBUSY,"held group blocks migration");expect(invoke(RT_RUNTIME_RELEASE,current,old),-EBUSY,"held group retains code");expect(invoke(RT_RUNTIME_ENTER,1),-EAGAIN,"closed entry refuses");refusals+=4;
  auto partial=value();failures+=partial.calls!=before.calls+2;held<<trial<<",between_members,"<<partial.calls<<','<<data.slots[0].record.holders<<','<<data.binding.closed<<",pending_test_run_reply\n";observe(trial,"held_refuses");h=hold_read();h.stop=1;if(compiled)holds[current].write(&h,sizeof(h));else __sync_lock_test_and_set(&native_vma_hold.stop,1);worker.join();failures+=hold_read().timed_out;leave(0,ticket);output(0,trial,request,before);expect(invoke(RT_RUNTIME_SCAN,0,old),0,"actual return drains");
#include "vma_layout_control.h"
  unsigned retiring=current;auto start=std::chrono::steady_clock::now();expect(invoke(RT_RUNTIME_MIG_PUBLISH,next,publish_token),0,"group and layout publication");auto published=std::chrono::steady_clock::now();++publications;current=next;auto state=value();failures+=memcmp(&retained,&state,sizeof(state));observe(trial,"published");
  copies<<trial<<','<<cancel_copy_ns<<','<<failed_copy_ns<<','<<publish_copy_ns<<','<<std::chrono::duration_cast<std::chrono::nanoseconds>(published-epoch_started).count()<<'\n';
  rt_vma_request continued={};continued.base=request.base;continued.probe=trial%4;continued.feed=3;auto new_ticket=enter(1);call(continued);leave(1,new_ticket);output(1000+trial,trial,continued,state);
  expect(invoke(RT_RUNTIME_SCAN,0,old),0,"detached old drain");int old_fd=data.references[retiring].fd;auto retirement=std::chrono::steady_clock::now();expect(invoke(RT_RUNTIME_RELEASE,retiring,old),0,"old group close");auto retired=std::chrono::steady_clock::now();++closes;errno=0;failures+=fcntl(old_fd,F_GETFD)>=0 || errno!=EBADF;bpf_object__close(objects[retiring]);objects[retiring]=nullptr;observe(trial,"retired");
  timings<<trial<<','<<prepared_ns<<','<<std::chrono::duration_cast<std::chrono::nanoseconds>(published-start).count()<<','<<std::chrono::duration_cast<std::chrono::nanoseconds>(retired-retirement).count()<<','<<std::chrono::duration_cast<std::chrono::nanoseconds>(published-closed_at).count()<<'\n';
 }
 expect(invoke(RT_RUNTIME_GATE),0,"final close");auto last=data.references[current].handle;expect(invoke(RT_RUNTIME_SCAN,0,last),0,"final drain");expect(invoke(RT_RUNTIME_REMOVE,current,last),0,"final removal");++closes;observe(8,"removed");for(auto &cell:data.registry.cells)failures+=cell.owner || cell.target || cell.incarnation;
 std::ofstream("/output/verdict.csv")<<"loads,closes,publications,requests,source_account,source_left,source_right,source_anon,held_calls,refusals,rollbacks,failures\n"<<loads<<','<<closes<<','<<publications<<','<<calls<<','<<calls<<','<<calls<<','<<calls<<','<<2*calls<<",8,"<<refusals<<','<<rollbacks<<','<<failures<<'\n';
 bpf_object__close(objects[current]);if(manager)bpf_object__close(manager);return failures?12:0;
}
