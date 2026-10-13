// SPDX-License-Identifier: GPL-2.0-only
// Bootstrap and observations. Compiled C owns publication and descriptors.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <chrono>
#include <atomic>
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
#include "reference_fixture.h"
#ifdef RT_RUNTIME_PARKING
#include "reference_parking.h"
#endif
#ifdef RT_STORAGE_WRITER_HOLD
#include "reference_storage_hold.h"
#endif
extern "C" {
int native_reference_manager(rt_reference_request *);
#ifdef RT_RUNTIME_PARKING
int native_reference_park(rt_parking_request *);
#endif
#ifdef RT_STORAGE_WRITER_HOLD
extern volatile struct rt_storage_hold native_storage_hold;
#endif
extern struct rt_reference_data native_reference_data;
#if defined(RT_REGISTERED_ENTRY) && !defined(RT_REGISTERED_DIRECT)
extern volatile struct rt_program_hold native_registered_hold;
#endif
#ifdef RT_PROGRAM_RETENTION
extern volatile struct rt_program_hold native_program_hold;
#endif
volatile struct rt_reference_hold native_reference_hold;
#ifdef RT_REFERENCE_VM
unsigned int rt_vm_reference_extent(void);
void rt_vm_reference_snapshot(void *);
#else
struct pcpu_block_md native_reference_owned;
#endif
#ifdef RT_REFERENCE_LAYOUT
struct pcpu_block_md_v2 native_reference_owned_v2;
#endif
int native_reference_worker_1(rt_reference_call *);
int native_reference_worker_2(rt_reference_call *);
long ebpfos_test_sys_bpf(unsigned cmd,void *attr,unsigned size)
{int result=syscall(__NR_bpf,cmd,attr,size);return result<0?-errno:result;}
long ebpfos_test_sys_close(unsigned fd){return close(fd)?-errno:0;}
long rt_reference_native_loop(unsigned count,long (*callback)(unsigned,void *),void *context,unsigned long long)
{for(unsigned i=0;i<count;++i){if(callback(i,context))return i+1;if(!(i%4096))std::this_thread::yield();}return count;}
}
struct Blob {
 int fd=-1;unsigned size=0,offset=0;std::vector<unsigned char> bytes;
 void locate(bpf_object *object,bpf_map *map,const char *section,const char *variable,unsigned extent){
  if(!map)std::exit(3);fd=bpf_map__fd(map);size=bpf_map__value_size(map);
  auto *btf=bpf_object__btf(object);int id=btf__find_by_name_kind(btf,section,BTF_KIND_DATASEC);bool found=false;
  if(id>=0){auto *type=btf__type_by_id(btf,id);for(unsigned i=0;i<btf_vlen(type);++i){auto &info=btf_var_secinfos(type)[i];auto *var=btf__type_by_id(btf,info.type);
   if(!strcmp(btf__name_by_offset(btf,var->name_off),variable)){if(info.size!=extent){fprintf(stderr,"extent %s: %u expected %u\n",variable,info.size,extent);std::exit(3);}offset=info.offset;found=true;}}}
  if(fd<0 || !found || offset+extent>size){fprintf(stderr,"locate %s: fd %d found %d offset %u extent %u size %u\n",variable,fd,found,offset,extent,size);std::exit(3);}bytes.resize(size);
 }
 void read(void *target,unsigned extent){unsigned key=0;int error=bpf_map_lookup_elem(fd,&key,bytes.data());if(error){fprintf(stderr,"map read fd %d error %d errno %d\n",fd,error,errno);std::exit(3);}memcpy(target,bytes.data()+offset,extent);}
 void write(const void *source,unsigned extent){unsigned key=0;int error=bpf_map_lookup_elem(fd,&key,bytes.data());if(error){fprintf(stderr,"map write lookup fd %d error %d errno %d\n",fd,error,errno);std::exit(3);}memcpy(bytes.data()+offset,source,extent);error=bpf_map_update_elem(fd,&key,bytes.data(),BPF_ANY);if(error){fprintf(stderr,"map write fd %d error %d errno %d\n",fd,error,errno);std::exit(3);}}
};
#ifndef RT_VM_MANAGER_HANDOVER
static bpf_map *source_bss(bpf_object *object)
{bpf_map *map;bpf_object__for_each_map(map,object)if(strstr(bpf_map__name(map),".bss"))return map;return nullptr;}
#endif
#ifdef RT_VM_MANAGER_HANDOVER
#include "entry_set_runtime_control.h"
#endif
#ifdef RT_PARKING_HANDOVER
#include "parking_owner_control.h"
#endif
int main(int argc,char **argv)
{
 if(argc!=2)return 2;bool compiled=!strcmp(argv[1],"compiled");if(!compiled && strcmp(argv[1],"native"))return 2;
 std::atomic<unsigned> failures{0};
#ifdef RT_VM_MANAGER_HANDOVER
 RuntimeOwner runtime(compiled,&failures);runtime.bootstrap();
#endif
 bpf_object *manager_object=nullptr;int manager_fd=-1;Blob manager_memory;struct rt_reference_data data={};
#if defined(RT_REGISTERED_ENTRY) && !defined(RT_REGISTERED_DIRECT)
 Blob registered_memory;
#endif
#ifdef RT_REFERENCE_LAYOUT
 Blob layout_memory[2];
#ifdef RT_PROGRAM_RETENTION
 Blob retention_memory;
#endif
#endif
 if(compiled){
#ifdef RT_VM_MANAGER_HANDOVER
  manager_object=runtime.object();manager_fd=runtime.fd();
  manager_memory.locate(manager_object,runtime.map(0),".bss","rt_reference_data",sizeof(data));
#else
  manager_object=bpf_object__open_file("/manager.o",nullptr);if(libbpf_get_error(manager_object))return 3;
  auto *program=bpf_object__find_program_by_name(manager_object,"rt_reference_manager");if(!program)return 3;
  std::vector<char> log(32<<20);bpf_program__set_log_level(program,2);bpf_program__set_log_buf(program,log.data(),log.size());
  auto *map=source_bss(manager_object);
  int error=bpf_object__load(manager_object);std::ofstream("/output/manager-admission.csv")<<"error\n"<<error<<'\n';std::ofstream("/output/manager-verifier.log")<<log.data();bpf_program__set_log_buf(program,nullptr,0);if(error)return 4;
  manager_fd=bpf_program__fd(program);manager_memory.locate(manager_object,map,".bss","rt_reference_data",sizeof(data));
#endif
#if defined(RT_REGISTERED_ENTRY) && !defined(RT_REGISTERED_DIRECT)
  registered_memory.locate(manager_object,bpf_object__find_map_by_name(manager_object,".data.registered.hold"),".data.registered.hold","rt_registered_hold",sizeof(struct rt_program_hold));
#endif
#ifdef RT_REFERENCE_LAYOUT
#ifdef RT_PROGRAM_RETENTION
  retention_memory.locate(manager_object,bpf_object__find_map_by_name(manager_object,".data.mig.result"),".data.mig.result","rt_program_hold",sizeof(rt_program_hold));
#endif
  layout_memory[0].locate(manager_object,bpf_object__find_map_by_name(manager_object,".data.layout.old"),".data.layout.old","rt_reference_owned",sizeof(pcpu_block_md));
  layout_memory[1].locate(manager_object,bpf_object__find_map_by_name(manager_object,".data.layout.new"),".data.layout.new","rt_reference_owned_v2",sizeof(pcpu_block_md_v2));
#endif
 }
 auto read=[&](){if(compiled)manager_memory.read(&data,sizeof(data));else data=native_reference_data;};
 auto write=[&](){if(compiled)manager_memory.write(&data,sizeof(data));else native_reference_data=data;};
 auto invoke_raw=[&](unsigned operation,unsigned index,ebpfos_u64 expected,unsigned from,unsigned to
#ifdef RT_REGISTERED_ARRIVALS
 ,struct ebpfos_registered_arrival_entry *selection=nullptr
#endif
 ){
  rt_reference_request request={};
#ifdef RT_REGISTERED_ARRIVALS
  if(selection)request.dispatch=*selection;
#endif
  request.operation=operation;request.index=index;request.from=from;request.to=to;request.expected=expected;
 #ifdef RT_VM_MANAGER_HANDOVER
  runtime.enter();manager_fd=runtime.fd();
 #endif
  if(compiled){bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&request;run.ctx_size_in=sizeof(request);if(bpf_prog_test_run_opts(manager_fd,&run) || run.retval)std::exit(5);}
#ifdef RT_VM_MANAGER_HANDOVER
  else if(runtime.current?native_reference_manager_2(&request):native_reference_manager(&request))std::exit(5);
  failures+=request.runtime_before!=runtime.current+1 || request.runtime_after!=runtime.current+1;
  runtime.leave(0);
#else
  else if(native_reference_manager(&request))std::exit(5);
#endif
#ifdef RT_REGISTERED_ARRIVALS
  if(selection)*selection=request.dispatch;
#endif
#if defined(RT_PROGRAM_RETENTION) || defined(RT_REGISTERED_ENTRY)
  return request.response;
#else
  read();return data.result;
#endif
 };
 auto invoke=[&](unsigned operation,unsigned index=0,ebpfos_u64 expected=0,unsigned from=0,unsigned to=0
#ifdef RT_REGISTERED_ARRIVALS
 ,struct ebpfos_registered_arrival_entry *selection=nullptr
#endif
 ){
  auto result=invoke_raw(operation,index,expected,from,to
#ifdef RT_REGISTERED_ARRIVALS
   ,selection
#endif
   );read();return result;
 };
 unsigned calls=0,publications=0,closed=0,stale=0,reused=0,blocked=0,failed_loads=0,loads=0;
#ifdef RT_REFERENCE_STORAGE
 rt_vm_reference_state expected_accounting={101,13,17,19};
 unsigned reactivations=0,storage_acquisitions=0,storage_releases=0,stale_storage=0,storage_fd_reuse=0,unowned_losses=0;
#endif
 auto expect=[&](long long actual,long long required,const char *label){if(actual!=required){fprintf(stderr,"%s: %lld expected %lld\n",label,actual,required);++failures;}};
#ifdef RT_REFERENCE_LAYOUT
 unsigned cancelled_copies=0,reverse_refusals=0,stale_migrations=0;
 std::ofstream migrations("/output/migrations.csv");migrations<<"trial,event,generation,binding,closed,token,retiring,selected,expected,completed,phase,error,reference0,reference1,old_storage,new_storage,transaction_storage\n";
 auto storage=[&](unsigned variant){std::vector<unsigned char> bytes(variant==1?sizeof(pcpu_block_md):sizeof(pcpu_block_md_v2));
  if(compiled)layout_memory[variant-1].read(bytes.data(),bytes.size());
  else memcpy(bytes.data(),variant==1?(const void *)&native_reference_owned:(const void *)&native_reference_owned_v2,bytes.size());return bytes;};
 auto observe_migration=[&](unsigned trial,const char *event){read();auto &cursor=data.migration.transaction.cursor;
  migrations<<trial<<','<<event<<','<<data.domain.inventory.generation<<','<<data.domain.binding.code_version<<','<<data.domain.binding.closed<<','<<cursor.token<<','<<cursor.retiring_version<<','<<cursor.selected_version<<','<<cursor.expected<<','<<cursor.completed<<','<<cursor.phase<<','<<cursor.error<<','<<rt_reference_program(&data,0)->state<<','<<rt_reference_program(&data,1)->state;
  auto hex=[&](const void *pointer,unsigned count){auto *bytes=(const unsigned char *)pointer;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<count;++i)migrations<<digits[bytes[i]>>4]<<digits[bytes[i]&15];};
  for(unsigned variant=1;variant<=2;++variant){auto bytes=storage(variant);migrations<<',';hex(bytes.data(),bytes.size());}
  migrations<<',';hex(&data.migration,sizeof(data.migration));migrations<<'\n';migrations.flush();};
#endif
#ifdef RT_REFERENCE_EFFECTS
 unsigned rollbacks=0,removed_ledgers=0,inverse_refusals=0;
 std::ofstream effects("/output/effects.csv");effects<<"trial,event,owner0,state0,inc0,applied0,owner1,state1,inc1,applied1,cell0_owner,cell0_target,cell0_inc,cell1_owner,cell1_target,cell1_inc,complete_storage\n";
 auto observe_effects=[&](unsigned trial,const char *event){read();effects<<trial<<','<<event;
  for(auto &entry:data.registrations)effects<<','<<entry.ledger.owner<<','<<entry.ledger.state<<','<<entry.ledger.incarnation<<','<<entry.ledger.applied;
  for(unsigned i=0;i<2;++i){auto &cell=(*rt_reference_registry(&data)).cells[i];effects<<','<<cell.owner<<','<<cell.target<<','<<cell.incarnation;}
  effects<<',';auto dump=[&](const void *pointer,unsigned size){auto *bytes=(const unsigned char *)pointer;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<size;++i)effects<<digits[bytes[i]>>4]<<digits[bytes[i]&15];};
  dump(&(*rt_reference_registry(&data)),sizeof((*rt_reference_registry(&data))));for(auto &entry:data.registrations)dump(&entry.ledger,sizeof(entry.ledger));effects<<'\n';effects.flush();};
#endif
 std::ofstream policy("/output/policy.csv");policy<<"trial,event,generation,binding,closed,binding_incarnation,owner,ref0,state0,ref1,state1,slot0,holders0,kind0,inc0,slot1,holders1,kind1,inc1,scan_version,scan_generation,remaining,blockers,finished,error,selected,matches,selection_finished,selection_error\n";
 auto observe=[&](unsigned trial,const char *event){read();policy<<trial<<','<<event<<','<<(*rt_reference_inventory(&data)).generation<<','<<(*rt_reference_binding(&data)).code_version<<','<<(*rt_reference_binding(&data)).closed<<','<<(*rt_reference_binding(&data)).incarnation<<','<<data.owner.next_handle;
  for(unsigned j=0;j<2;++j){auto &ref=*rt_reference_program(&data,j);policy<<','<<ref.handle<<','<<ref.state;}
  for(auto &slot:data.slots)policy<<','<<slot.record.code_version<<','<<slot.record.holders<<','<<slot.record.kind<<','<<slot.incarnation;
  policy<<','<<data.scan.retiring_version<<','<<data.scan.inventory_generation<<','<<data.scan.remaining<<','<<data.scan.blockers<<','<<data.scan.finished<<','<<data.scan.error<<','<<data.selection.selected<<','<<data.selection.matches<<','<<data.selection.finished<<','<<data.selection.error<<'\n';policy.flush();};
#ifdef RT_REFERENCE_LAYOUT
 ebpfos_link_contract contracts[2];for(unsigned variant=1;variant<=2;++variant){std::ifstream contract("/contract"+std::to_string(variant)+".bin",std::ios::binary);contract.read((char *)&contracts[variant-1],sizeof(data.contract));if(!contract)return 6;}data.contract=contracts[0];write();
#else
 std::ifstream contract("/contract.bin",std::ios::binary);contract.read((char *)&data.contract,sizeof(data.contract));if(!contract)return 6;write();
#endif
 bpf_object *objects[2]={};Blob holds[2],owned[2];int fds[2]={-1,-1},previous_fds[2]={-1,-1};unsigned variants[2]={};ebpfos_u64 previous_handles[2]={};
#ifdef RT_REFERENCE_VM
 const unsigned owned_extent=rt_vm_reference_extent();
 auto owned_snapshot=[&](unsigned index){std::vector<unsigned char> bytes(owned_extent);if(compiled)owned[index].read(bytes.data(),owned_extent);else rt_vm_reference_snapshot(bytes.data());return bytes;};
#ifdef RT_REGISTERED_ENTRY
 auto storage=[&](unsigned variant){for(unsigned index=0;index<2;++index)if(objects[index] && variants[index]==variant)return owned_snapshot(index);for(unsigned index=0;index<2;++index)if(objects[index])return owned_snapshot(index);std::exit(3);};
#endif
 std::ofstream held_state("/output/held-state.csv");held_state<<"trial,event,flags,pages,complete_mm_storage\n";
 auto observe_owned=[&](unsigned trial,const char *event,unsigned index,const rt_reference_call &request){auto bytes=owned_snapshot(index);held_state<<trial<<','<<event<<','<<request.flags<<','<<request.pages<<',';static const char digits[]="0123456789abcdef";for(auto byte:bytes)held_state<<digits[byte>>4]<<digits[byte&15];held_state<<'\n';held_state.flush();};
#endif
 std::vector<char> child_log(8192);std::ofstream programs("/output/programs.csv"),timings("/output/timings.csv"),ordinary("/output/ordinary.csv"),inflight("/output/inflight.csv");
 programs<<"load,index,variant,fd,program_id,btf_id,slots,jit_bytes,functions\n";timings<<"trial,load_ns,publication_ns,retirement_ns,close_to_publication_ns,release_to_join_ns\n";ordinary<<"iteration,entry_and_call_ns\n";
 inflight<<"trial,event,old_handle,syscall_returned,entered,stop,timed_out\n";
 auto alive=[&](int fd){bpf_prog_info info={};unsigned size=sizeof(info);return !bpf_prog_get_info_by_fd(fd,&info,&size);};
 auto load=[&](unsigned index,unsigned variant,unsigned load_number){
  objects[index]=bpf_object__open_file(variant==1?"/component1.o":"/component2.o",nullptr);if(libbpf_get_error(objects[index]))std::exit(7);
  int other=index^1;
  // reuse_fd adopts the kernel's short display name. Retain the source map
  // object rather than searching its possibly renamed display name later.
#ifdef RT_REFERENCE_VM
  auto *map=bpf_object__find_map_by_name(objects[index],".data.vmowned");auto *control_map=bpf_object__find_map_by_name(objects[index],".data.reference");if(!map || !control_map)std::exit(7);
#ifdef RT_REFERENCE_STORAGE
  if(data.storage.handle){if(bpf_map__reuse_fd(map,data.storage.fd))std::exit(7);
   if(objects[other] && bpf_map__reuse_fd(control_map,holds[other].fd))std::exit(7);}
  else
#endif
  if(objects[other] && (bpf_map__reuse_fd(map,owned[other].fd) || bpf_map__reuse_fd(control_map,holds[other].fd)))std::exit(7);
#elif defined(RT_REFERENCE_LAYOUT)
  const char *section=variant==1?".data.layout.old":".data.layout.new";
  auto *map=bpf_object__find_map_by_name(objects[index],section);auto *control_map=bpf_object__find_map_by_name(objects[index],".data.reference");if(!map || !control_map)std::exit(7);
  if(compiled && bpf_map__reuse_fd(map,layout_memory[variant-1].fd))std::exit(7);
  if(objects[other] && bpf_map__reuse_fd(control_map,holds[other].fd))std::exit(7);
#else
  auto *map=source_bss(objects[index]);auto *control_map=bpf_object__find_map_by_name(objects[index],".data.reference");if(!map || !control_map)std::exit(7);
  if(objects[other] && (bpf_map__reuse_fd(map,owned[other].fd) || bpf_map__reuse_fd(control_map,holds[other].fd)))std::exit(7);
#endif
  if(bpf_object__prepare(objects[index]))std::exit(7);
  holds[index].locate(objects[index],control_map,".data.reference","rt_reference_hold",sizeof(rt_reference_hold));
#ifdef RT_REFERENCE_VM
  owned[index].locate(objects[index],map,".data.vmowned","rt_vm_reference_owned",owned_extent);
#elif defined(RT_REFERENCE_LAYOUT)
  owned[index].locate(objects[index],map,section,variant==1?"rt_reference_owned":"rt_reference_owned_v2",variant==1?sizeof(pcpu_block_md):sizeof(pcpu_block_md_v2));
#else
  owned[index].locate(objects[index],map,".bss","rt_reference_owned",sizeof(rt_reference_owned));
#endif
  if(objects[other] && (holds[index].size!=holds[other].size || holds[index].offset!=holds[other].offset || owned[index].offset!=owned[other].offset))std::exit(7);
#ifndef RT_REFERENCE_VM
  if(!load_number){pcpu_block_md initial={};initial.first_free=128;initial.nr_bits=128;owned[index].write(&initial,sizeof(initial));native_reference_owned=initial;}
#endif
#ifdef RT_REFERENCE_VM
  auto *program=bpf_object__find_program_by_name(objects[index],"rt_vm_reference");
#else
  auto *program=bpf_object__find_program_by_name(objects[index],"rt_pcpu_reference");
#endif
  if(!program)std::exit(7);read();data.load={};
#ifdef RT_REFERENCE_LAYOUT
  data.contract=contracts[variant-1];
#endif
  data.load.description={(unsigned)bpf_program__type(program),bpf_program__flags(program)|BPF_F_SLEEPABLE,(unsigned)bpf_program__insn_cnt(program),(unsigned)btf__fd(bpf_object__btf(objects[index])),bpf_program__func_info_cnt(program),(unsigned)child_log.size(),4,(unsigned long long)child_log.data()};
  if(data.load.description.instructions>1024 || data.load.description.functions>32)std::exit(7);
  memcpy(data.load.instructions,bpf_program__insns(program),data.load.description.instructions*sizeof(bpf_insn));memcpy(data.load.functions,bpf_program__func_info(program),data.load.description.functions*sizeof(bpf_func_info));
  auto before_owner=data.owner;auto before_reference=(*rt_reference_program(&data,index));auto before_binding=(*rt_reference_binding(&data));auto before_inventory=(*rt_reference_inventory(&data));
  unsigned valid_btf=data.load.description.btf_fd;data.load.description.btf_fd=~0U;write();expect(invoke(RT_REF_LOAD,index),-9,"failed candidate load");++failed_loads;
  failures+=memcmp(&before_owner,&data.owner,sizeof(before_owner))!=0 || memcmp(&before_reference,&(*rt_reference_program(&data,index)),sizeof(before_reference))!=0 ||
   memcmp(&before_binding,rt_reference_binding(&data),sizeof(before_binding))!=0 || memcmp(&before_inventory,rt_reference_inventory(&data),sizeof(before_inventory))!=0;
  data.load.description.btf_fd=valid_btf;memset(child_log.data(),0,child_log.size());write();auto start=std::chrono::steady_clock::now();auto result=invoke(RT_REF_LOAD,index);
  auto elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();
  std::ofstream("/output/child-"+std::to_string(load_number)+"-verifier.log")<<child_log.data();if(result){fprintf(stderr,"load %u failed %lld\n",load_number,result);std::exit(8);}
  fds[index]=(*rt_reference_program(&data,index)).fd;variants[index]=variant;bpf_prog_info info={};unsigned size=sizeof(info);if(bpf_prog_get_info_by_fd(fds[index],&info,&size))std::exit(8);
  programs<<load_number<<','<<index<<','<<variant<<','<<fds[index]<<','<<info.id<<','<<info.btf_id<<','<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<info.nr_func_info<<'\n';programs.flush();++loads;return elapsed;
 };
 auto call=[&](unsigned index,rt_reference_call &request){
  if(!compiled)return variants[index]==1?native_reference_worker_1(&request):native_reference_worker_2(&request);
  bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&request;run.ctx_size_in=sizeof(request);int result=bpf_prog_test_run_opts(fds[index],&run);return result?result:(int)run.retval;
 };
 auto output=[&](const std::string &event,unsigned trial,unsigned index,const rt_reference_call &request){
#ifdef RT_REFERENCE_VM
  printf("%s,%u,%u,%u,%u,%llu,%lld,%llu,%llu,%llu,%llu\n",event.c_str(),trial,variants[index],request.before,request.after,request.flags,request.pages,request.block.total,request.block.exec,request.block.stack,request.block.data);
#ifdef RT_REFERENCE_STORAGE
  failures+=memcmp(&request.block,&expected_accounting,sizeof(expected_accounting))!=0;
#else
  failures+=request.block.total!=101 || request.block.exec!=13 || request.block.stack!=17 || request.block.data!=19;
#endif
#else
  printf("%s,%u,%u,%u,%u,%d,%d,%d,%d,%d,%d,%d,%d\n",event.c_str(),trial,variants[index],request.before,request.after,request.block.scan_hint,request.block.scan_hint_start,request.block.contig_hint,request.block.contig_hint_start,request.block.left_free,request.block.right_free,request.block.first_free,request.block.nr_bits);
#endif
  failures+=request.before!=variants[index] || request.after!=variants[index];calls+=(request.before!=0)+(request.after!=0);
 };
#ifdef RT_REGISTERED_ENTRY
#ifdef RT_REGISTERED_ARRIVALS
 struct ebpfos_registered_arrival_entry queued_dispatch={};
 ebpfos_u64 queued_acceptance=0;
#ifndef RT_UNSAFE_REGISTERED_ARRIVALS
 ebpfos_u64 old_queued_acceptance=0;
#endif
 unsigned registered_accepted=0,registered_completed=0,registered_input_refusals=0,registered_deferred=0;
#if defined(RT_REGISTERED_DIRECT) && defined(RT_REFERENCE_VM)
 unsigned registered_workload_calls=0;
 std::ofstream ordinary_registered("/output/ordinary-registered.csv");
 ordinary_registered<<"iteration,flags,pages,acceptance,ticket,target,registration,before,after,source_calls,input_accepted,input_claimed,input_completed,execution_claimed,execution_completed,dispatch,complete_mm_storage\n";
#endif
 struct ebpfos_arrival_record queued_initial_input={};
 std::ofstream registered_inputs("/output/registered-inputs.csv");
 registered_inputs<<"trial,event,acceptance,claimant,state,ticket,holder,target,registration,result,source_calls,input_storage,execution_storage,selection_storage,old_storage,new_storage\n";
#endif
 auto registered_selected=[&]()->const ebpfos_registered_entry &{
#ifdef RT_REGISTERED_ARRIVALS
  return queued_dispatch.selection;
#else
  return data.registered_entries[1];
#endif
 };
 unsigned registered_calls=0,registered_closed=0,registered_busy=0,registered_blockers=0,registered_stale=0,registered_removals=0;
 #ifndef RT_UNSAFE_REGISTERED_ENTRY
 ebpfos_u64 previous_registered=0;
 #endif
 std::ofstream registered("/output/registered.csv"),registered_times("/output/registered-timings.csv");
 registered<<"trial,event,binding,closed,generation,target,registration,source_version,holder,ticket,result,source_calls,registry_storage,execution_storage,entry_storage,old_storage,new_storage\n";
 registered_times<<"trial,wait_to_admission_ns,registered_source_ns\n";
 auto observe_registered=[&](unsigned trial,const char *event,long long result){
  read();auto &entry=registered_selected();auto &slot=data.slots[1];
  registered<<trial<<','<<event<<','<<data.domain.binding.code_version<<','<<data.domain.binding.closed<<','<<data.domain.inventory.generation<<','<<entry.target<<','<<entry.registration<<','<<slot.record.code_version<<','<<slot.record.holders<<','<<slot.incarnation<<','<<result<<','<<calls;
  auto hex=[&](const void *pointer,unsigned count){registered<<',';static const char digits[]="0123456789abcdef";auto *bytes=(const unsigned char *)pointer;for(unsigned i=0;i<count;++i)registered<<digits[bytes[i]>>4]<<digits[bytes[i]&15];};
  hex(rt_reference_registry(&data),sizeof(ebpfos_effect_registry));hex(&slot,sizeof(slot));hex(&entry,sizeof(entry));
  for(unsigned variant=1;variant<=2;++variant){auto bytes=storage(variant);hex(bytes.data(),bytes.size());}registered<<'\n';registered.flush();
 };
#ifdef RT_REGISTERED_ARRIVALS
 auto observe_registered_input=[&](unsigned trial,const char *event,long long result){
  read();auto &input=data.arrivals[1];auto &slot=data.slots[1];auto &selection=registered_selected();
  registered_inputs<<trial<<','<<event<<','<<input.acceptance<<','<<input.claimant<<','<<input.state<<','<<slot.incarnation<<','<<slot.record.holders<<','<<selection.target<<','<<selection.registration<<','<<result<<','<<calls;
  auto hex=[&](const void *pointer,unsigned count){registered_inputs<<',';static const char digits[]="0123456789abcdef";auto *bytes=(const unsigned char *)pointer;for(unsigned i=0;i<count;++i)registered_inputs<<digits[bytes[i]>>4]<<digits[bytes[i]&15];};
  hex(&input,sizeof(input));hex(&slot,sizeof(slot));hex(&queued_dispatch,sizeof(queued_dispatch));for(unsigned variant=1;variant<=2;++variant){auto bytes=storage(variant);hex(bytes.data(),bytes.size());}registered_inputs<<'\n';registered_inputs.flush();
 };
#endif
#ifndef RT_REGISTERED_DIRECT
 auto registered_hold_read=[&](){struct rt_program_hold value={};if(compiled)registered_memory.read(&value,sizeof(value));else{
  value.armed=__sync_val_compare_and_swap(&native_registered_hold.armed,0,0);value.entered=__sync_val_compare_and_swap(&native_registered_hold.entered,0,0);
  value.stop=__sync_val_compare_and_swap(&native_registered_hold.stop,0,0);value.timed_out=__sync_val_compare_and_swap(&native_registered_hold.timed_out,0,0);}return value;};
 auto release_registered=[&](){if(compiled){auto value=registered_hold_read();value.stop=1;registered_memory.write(&value,sizeof(value));}else __sync_val_compare_and_swap(&native_registered_hold.stop,0,1);};
#endif
#endif
#ifdef RT_PROGRAM_RETENTION
 unsigned retained_aborts=0,retained_publications=0,command_refusals=0;
 std::ofstream retention("/output/retention.csv"),retention_times("/output/retention-timings.csv");
 retention<<"trial,event,token,generation,binding,closed,phase,error,completed,reference_state,handle,result,transaction_storage,ledger_storage,old_storage,new_storage\n";
 retention_times<<"trial,publishing,held_command_ns\n";
 auto record_retention=[&](unsigned trial,const char *event,unsigned index,long long result){
  read();auto &c=data.migration.transaction.cursor;auto &reg=data.registrations[index];
  retention<<trial<<','<<event<<','<<c.token<<','<<data.domain.inventory.generation<<','<<data.domain.binding.code_version<<','<<data.domain.binding.closed<<','<<c.phase<<','<<c.error<<','<<c.completed<<','<<reg.reference.state<<','<<reg.reference.handle<<','<<result;
  auto hex=[&](const void *pointer,unsigned extent){static const char digits[]="0123456789abcdef";auto *bytes=(const unsigned char *)pointer;for(unsigned i=0;i<extent;++i)retention<<digits[bytes[i]>>4]<<digits[bytes[i]&15];};
  retention<<',';hex(&data.migration.transaction,sizeof(data.migration.transaction));retention<<',';hex(&reg.ledger,sizeof(reg.ledger));
  for(unsigned variant=1;variant<=2;++variant){auto bytes=storage(variant);retention<<',';hex(bytes.data(),bytes.size());}retention<<'\n';retention.flush();
 };
 auto hold_read=[&](){struct rt_program_hold value={};if(compiled)retention_memory.read(&value,sizeof(value));else{
  value.armed=__sync_val_compare_and_swap(&native_program_hold.armed,0,0);value.entered=__sync_val_compare_and_swap(&native_program_hold.entered,0,0);
  value.stop=__sync_val_compare_and_swap(&native_program_hold.stop,0,0);value.timed_out=__sync_val_compare_and_swap(&native_program_hold.timed_out,0,0);}return value;};
 auto release_retention=[&](){if(compiled){auto value=hold_read();value.stop=1;retention_memory.write(&value,sizeof(value));}else __sync_val_compare_and_swap(&native_program_hold.stop,0,1);};
 auto retain_owned=[&](unsigned trial,unsigned index,ebpfos_u64 token,bool publishing){
  struct rt_program_hold hold={token,0,0,0};if(compiled)retention_memory.write(&hold,sizeof(hold));else{
   native_program_hold.entered=0;native_program_hold.stop=0;native_program_hold.timed_out=0;__sync_lock_test_and_set(&native_program_hold.armed,token);}
  long long result=0;std::atomic<bool> done{false};auto started=std::chrono::steady_clock::now();
  std::thread worker([&](){result=invoke_raw(publishing?RT_REF_MIG_PUBLISH:RT_REF_MIG_ABORT,index,token,0,0);done.store(true);});
  auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(2);
  while(!hold_read().entered){if(done.load() || std::chrono::steady_clock::now()>deadline){release_retention();worker.join();std::exit(20);}std::this_thread::yield();}
  record_retention(trial,publishing?"publication_held":"abort_held",index,0);
#ifdef RT_PROGRAM_UNSAFE_RETENTION
  if(publishing)std::exit(21);
  expect(invoke(RT_REF_MIG_ABORT,index,token),-116,"peer observes completed old abort");record_retention(trial,"peer_retained",index,-116);
  expect(invoke(RT_REF_LEDGER_PREPARE,index),0,"prepare a fresh journal");
  expect(invoke(RT_REF_SCAN,0,data.domain.binding.code_version),0,"fresh drain after early release");
  auto next=invoke(RT_REF_PUBLISH,index);if(next<=0)std::exit(21);record_retention(trial,"new_transaction",index,next);
  release_retention();worker.join();record_retention(trial,"old_retention_overwrites_new",index,result);
  retention_times<<trial<<",0,"<<std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count()<<'\n';retention_times.flush();
  auto copy=invoke(RT_REF_MIG_COPY,index,next);record_retention(trial,"new_copy_refused",index,copy);
  expect(result,-5,"held old abort returns");expect(copy,-116,"new copy loses migrating reference");
  failures+=data.migration.transaction.cursor.token!=(ebpfos_u64)next || data.migration.transaction.cursor.phase!=EBPFOS_MIGRATION_COPYING || data.registrations[index].reference.state!=EBPFOS_PROGRAM_PREPARED || !(data.domain.inventory.generation&1);
  std::ofstream("/output/retention-verdict.csv")<<"old_token,new_token,old_result,new_copy,phase,reference_state,writer_odd,source_calls,failures\n"<<token<<','<<next<<','<<result<<','<<copy<<','<<data.migration.transaction.cursor.phase<<','<<data.registrations[index].reference.state<<','<<(data.domain.inventory.generation&1)<<','<<calls<<','<<failures<<'\n';
  std::exit(failures?21:12);
#else
  read();auto transaction=data.migration.transaction;auto registration=data.registrations[index];auto binding=data.domain.binding;auto generation=data.domain.inventory.generation;
  auto old_bytes=storage(1),new_bytes=storage(2);auto h=hold_read();
  failures+=done.load() || !h.entered || h.stop || h.timed_out || generation!=token || !binding.closed || registration.reference.state!=EBPFOS_PROGRAM_MIGRATING || transaction.cursor.phase!=(publishing?EBPFOS_MIGRATION_PUBLISHING:EBPFOS_MIGRATION_ABORTING);
  for(unsigned operation:{RT_REF_MIG_ABORT,RT_REF_MIG_PUBLISH,RT_REF_MIG_COPY}){
   expect(invoke(operation,index,token),-16,"owned command refuses a competitor");++command_refusals;
   failures+=memcmp(&transaction,&data.migration.transaction,sizeof(transaction)) || memcmp(&registration,&data.registrations[index],sizeof(registration)) || memcmp(&binding,&data.domain.binding,sizeof(binding)) || data.domain.inventory.generation!=generation || storage(1)!=old_bytes || storage(2)!=new_bytes;
   record_retention(trial,operation==RT_REF_MIG_ABORT?"peer_abort_refused":operation==RT_REF_MIG_PUBLISH?"peer_publish_refused":"peer_copy_refused",index,-16);
  }
  expect(invoke(RT_REF_PUBLISH,index),-22,"new transaction refuses a migrating reference");++command_refusals;
  failures+=memcmp(&transaction,&data.migration.transaction,sizeof(transaction)) || memcmp(&registration,&data.registrations[index],sizeof(registration)) || data.domain.inventory.generation!=generation;
  record_retention(trial,"restart_refused",index,-22);release_retention();worker.join();read();
  expect(result,publishing?0:-5,"retained command completes");h=hold_read();
  failures+=h.timed_out || data.domain.inventory.generation!=token+1 || data.registrations[index].reference.state!=(publishing?EBPFOS_PROGRAM_PUBLISHED:EBPFOS_PROGRAM_PREPARED) || data.migration.transaction.cursor.phase!=(publishing?EBPFOS_MIGRATION_PUBLISHED:EBPFOS_MIGRATION_ABORTED) || memcmp(&data.registrations[index].ledger,&data.migration.transaction.journal,sizeof(ebpfos_effect_ledger)) || storage(1)!=old_bytes || storage(2)!=new_bytes || !alive(fds[index]);
  if(publishing)++retained_publications;else ++retained_aborts;
  record_retention(trial,publishing?"publication_retained":"abort_retained",index,result);
  retention_times<<trial<<','<<publishing<<','<<std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count()<<'\n';retention_times.flush();
#endif
 };
#endif
#ifdef RT_REFERENCE_ARRIVALS
 unsigned accepted=0,completed_operations=0,occupied_refusals=0,stale_entries=0,stale_completions=0,deferred=0,parked=0,closed_entry_refusals=0;
 ebpfos_u64 acceptance[2]={},claimant[2]={},previous_acceptance[2]={},previous_claimant[2]={},operation[2]={};
 unsigned first[2]={},second[2]={};
 std::ofstream arrivals("/output/arrivals.csv");arrivals<<"trial,event,index,expected_operation,expected_first,expected_second,operation,first,second,acceptance,claimant,state,binding,closed,slot_version,holders,slot_incarnation,source_calls,complete_record\n";
 auto observe_arrival=[&](unsigned trial,const char *event,unsigned index){read();auto &record=data.arrivals[index];auto &slot=data.slots[index];
  arrivals<<trial<<','<<event<<','<<index<<','<<operation[index]<<','<<first[index]<<','<<second[index]<<','<<record.operation<<','<<record.arguments.first<<','<<record.arguments.second<<','<<record.acceptance<<','<<record.claimant<<','<<record.state<<','<<rt_reference_binding(&data)->code_version<<','<<rt_reference_binding(&data)->closed<<','<<slot.record.code_version<<','<<slot.record.holders<<','<<slot.incarnation<<','<<calls<<',';
  auto *bytes=(const unsigned char *)&record;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<sizeof(record);++i)arrivals<<digits[bytes[i]>>4]<<digits[bytes[i]&15];arrivals<<'\n';arrivals.flush();
  failures+=record.operation!=operation[index] || record.arguments.first!=first[index] || record.arguments.second!=second[index];};
 auto accept_operation=[&](unsigned trial,unsigned index,ebpfos_u64 number,unsigned begin,unsigned end){
  previous_acceptance[index]=acceptance[index];previous_claimant[index]=claimant[index];operation[index]=number;first[index]=begin;second[index]=end;
  auto result=invoke(RT_REF_ARRIVAL_ACCEPT,index,number,begin,end);if(result<=0)std::exit(15);acceptance[index]=result;++accepted;
  failures+=data.arrivals[index].acceptance!=acceptance[index] || data.arrivals[index].state!=EBPFOS_ARRIVAL_WAITING;
  auto conserved=data.arrivals[index];expect(invoke(RT_REF_ARRIVAL_ACCEPT,index,number+10000,begin+1,end+1),-16,"occupied input refuses");++occupied_refusals;
  failures+=memcmp(&conserved,&data.arrivals[index],sizeof(conserved))!=0;observe_arrival(trial,"accepted",index);};
 auto stale_operation=[&](unsigned trial,unsigned index){auto conserved=data.arrivals[index];auto slot=data.slots[index];unsigned source_count=calls;
  if(previous_acceptance[index]){expect(invoke(RT_REF_ARRIVAL_BEGIN,index,previous_acceptance[index]),-116,"delayed old acceptance refuses");++stale_entries;}
  if(previous_claimant[index]){expect(invoke(RT_REF_ARRIVAL_COMPLETE,index,previous_claimant[index]),-116,"delayed old completion refuses");++stale_completions;}
  failures+=memcmp(&conserved,&data.arrivals[index],sizeof(conserved))!=0 || memcmp(&slot,&data.slots[index],sizeof(slot))!=0 || source_count!=calls;
  observe_arrival(trial,"stale_commands_preserved_input",index);};
 auto begin_operation=[&](unsigned trial,unsigned index){stale_operation(trial,index);auto result=invoke(RT_REF_ARRIVAL_BEGIN,index,acceptance[index]);if(result<=0)std::exit(15);claimant[index]=result;
  failures+=data.arrivals[index].state!=EBPFOS_ARRIVAL_CLAIMED || data.arrivals[index].claimant!=claimant[index] || data.slots[index].record.code_version!=rt_reference_binding(&data)->code_version;
  auto conserved=data.arrivals[index];auto slot=data.slots[index];expect(invoke(RT_REF_ARRIVAL_BEGIN,index,acceptance[index]),-16,"claimed operation refuses duplicate entry");++occupied_refusals;
  failures+=memcmp(&conserved,&data.arrivals[index],sizeof(conserved))!=0 || memcmp(&slot,&data.slots[index],sizeof(slot))!=0;
  observe_arrival(trial,"claimed_in_published_version",index);return data.slots[index].incarnation;};
 auto finish_operation=[&](unsigned trial,unsigned index,unsigned component,ebpfos_u64 incarnation,const std::string &event){
  expect(invoke(RT_REF_CHANGE,index,incarnation,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"execute accepted operation");
  observe_arrival(trial,"executing",index);auto conserved=data.arrivals[index];auto slot=data.slots[index];
  if(previous_claimant[index]){expect(invoke(RT_REF_ARRIVAL_COMPLETE,index,previous_claimant[index]),-116,"old completion cannot finish executing successor");++stale_completions;}
  failures+=memcmp(&conserved,&data.arrivals[index],sizeof(conserved))!=0 || memcmp(&slot,&data.slots[index],sizeof(slot))!=0;
  rt_reference_call input={};
#ifdef RT_REFERENCE_VM
  input.flags=data.arrivals[index].arguments.first;input.pages=data.arrivals[index].arguments.second;input.retain=1;
  failures+=input.flags!=first[index] || input.pages!=second[index];expected_accounting.total+=input.pages;expected_accounting.data+=input.pages;
#else
  input.start=data.arrivals[index].arguments.first;input.end=data.arrivals[index].arguments.second;
  failures+=input.start!=first[index] || input.end!=second[index];
#endif
  failures+=rt_reference_program(&data,component)->handle!=data.slots[index].record.code_version;
  expect(call(component,input),0,"accepted original Linux source call");output(event,trial,component,input);
  expect(invoke(RT_REF_ARRIVAL_COMPLETE,index,claimant[index]),0,"complete accepted operation");++completed_operations;
  expect(invoke(RT_REF_ARRIVAL_COMPLETE,index,claimant[index]),-114,"duplicate completion refuses");++occupied_refusals;
  expect(invoke(RT_REF_CHANGE,index,incarnation,EBPFOS_EXECUTING,0),0,"release accepted execution");observe_arrival(trial,"completed_once",index);};
#endif
 load(0,1,0);expect(invoke(RT_REF_INITIALIZE,0),0,"bootstrap");unsigned current=0;
#ifdef RT_REFERENCE_STORAGE
 std::ofstream storage_states("/output/storage.csv"),storage_meta("/output/storage-meta.csv"),storage_times("/output/storage-timings.csv");
 storage_states<<"trial,event,owner,storage_handle,storage_live,binding,closed,reference_handle,reference_state,expected_total,expected_exec,expected_stack,expected_data,source_calls,complete_mm_storage\n";
 storage_meta<<"trial,event,map_id,map_fd,program_fd,stored_map_id,storage_fd\n";
 storage_times<<"trial,remove_ns,load_ns,activation_ns,absent_ns,storage_reacquire_ns\n";
 auto map_id=[&](int fd){bpf_map_info info={};unsigned size=sizeof(info);if(bpf_map_get_info_by_fd(fd,&info,&size)){fprintf(stderr,"map metadata fd %d errno %d\n",fd,errno);std::exit(16);}return info.id;};
 auto observe_storage=[&](unsigned trial,const char *event){read();std::vector<unsigned char> bytes;
  if(objects[current])bytes=owned_snapshot(current);
  else if(data.storage.handle){bytes.resize(owned_extent);if(compiled){Blob retained=owned[current];retained.fd=data.storage.fd;retained.read(bytes.data(),owned_extent);}else rt_vm_reference_snapshot(bytes.data());}
  auto &reference=*rt_reference_program(&data,current);auto &binding=*rt_reference_binding(&data);
  storage_states<<trial<<','<<event<<','<<data.storage_owner.next_handle<<','<<data.storage.handle<<','<<(data.storage.handle && fcntl(data.storage.fd,F_GETFD)>=0)<<','<<binding.code_version<<','<<binding.closed<<','<<reference.handle<<','<<reference.state<<','<<expected_accounting.total<<','<<expected_accounting.exec<<','<<expected_accounting.stack<<','<<expected_accounting.data<<','<<calls<<',';
  static const char digits[]="0123456789abcdef";for(auto byte:bytes)storage_states<<digits[byte>>4]<<digits[byte&15];storage_states<<'\n';storage_states.flush();
  int map_fd=objects[current]?owned[current].fd:(data.storage.handle?(int)data.storage.fd:-1);
  storage_meta<<trial<<','<<event<<','<<(map_fd>=0?map_id(map_fd):0)<<','<<map_fd<<','<<(reference.handle?(int)reference.fd:-1)<<','<<data.storage.map_id<<','<<(data.storage.handle?(int)data.storage.fd:-1)<<'\n';storage_meta.flush();};
 auto await_map_removal=[&](unsigned id){auto until=std::chrono::steady_clock::now()+std::chrono::seconds(2);
  for(;;){int fd=bpf_map_get_fd_by_id(id);if(fd<0){if(errno==ENOENT)return true;return false;}close(fd);if(std::chrono::steady_clock::now()>until)return false;std::this_thread::yield();}};
 auto acquire_storage=[&](unsigned id){auto owner=data.storage_owner;auto empty=data.storage;
  expect(invoke(RT_REF_STORAGE_ACQUIRE,0,0,~0U),-2,"missing storage refuses acquisition");
  failures+=memcmp(&owner,&data.storage_owner,sizeof(owner))!=0 || memcmp(&empty,&data.storage,sizeof(empty))!=0;
  expect(invoke(RT_REF_STORAGE_ACQUIRE,0,0,id),0,"compiled runtime retains owned storage");++storage_acquisitions;
  failures+=data.storage.map_id!=id || map_id(data.storage.fd)!=id;
  auto conserved=data.storage;owner=data.storage_owner;expect(invoke(RT_REF_STORAGE_ACQUIRE,0,0,id),-16,"occupied storage refuses acquisition");
  failures+=memcmp(&conserved,&data.storage,sizeof(conserved))!=0 || memcmp(&owner,&data.storage_owner,sizeof(owner))!=0;};
#ifndef RT_REFERENCE_UNPINNED
 acquire_storage(map_id(owned[current].fd));
#else
 (void)acquire_storage;
#endif
 observe_storage(0,"initial_storage");
#endif
#ifdef RT_REGISTERED_STORAGE
#ifdef RT_STORAGE_ROTATION
#include "storage_rotation.h"
#endif
#ifdef RT_VM_MANAGER_HANDOVER
#ifdef RT_RUNTIME_PARKING
#include "reference_parking_control.h"
#endif
#include "reference_handover.h"
#endif
#include "registered_storage.h"
#endif
#ifdef RT_REFERENCE_DATA_ARRIVALS
 unsigned pending_data_refusals=0,stale_data_scans=0,stale_data_handles=0,ended_input_refusals=0;
 std::ofstream data_scans("/output/data-scan.csv");data_scans<<"trial,event,generation,storage_handle,scan_handle,execution_generation,execution_remaining,execution_blockers,arrival_remaining,pending,finished,error,binding,closed,source_calls,complete_scan\n";
 auto observe_data_scan=[&](unsigned trial,const char *event){read();auto &scan=data.data_scan;
  data_scans<<trial<<','<<event<<','<<rt_reference_inventory(&data)->generation<<','<<data.storage.handle<<','<<scan.storage_handle<<','<<scan.executions.inventory_generation<<','<<scan.executions.remaining<<','<<scan.executions.blockers<<','<<scan.remaining<<','<<scan.pending<<','<<scan.finished<<','<<scan.error<<','<<rt_reference_binding(&data)->code_version<<','<<rt_reference_binding(&data)->closed<<','<<calls<<',';
  auto *bytes=(const unsigned char *)&scan;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<sizeof(scan);++i)data_scans<<digits[bytes[i]>>4]<<digits[bytes[i]&15];data_scans<<'\n';data_scans.flush();};
#endif
#ifdef RT_REFERENCE_VM
 printf("event,trial,variant,before,after,flags,pages,total,exec,stack,data\n");
#else
 printf("event,trial,variant,before,after,scan,scan_start,contig,contig_start,left,right,first,bits\n");
#endif
 for(unsigned trial=0;trial<8;++trial){unsigned candidate=current^1;ebpfos_u64 old_handle=(*rt_reference_program(&data,current)).handle;int old_fd=fds[current];
  auto incarnation=invoke(RT_REF_BEGIN,0);if(incarnation<=0)return 9;expect(invoke(RT_REF_CHANGE,0,incarnation,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"execute old");
  struct rt_reference_hold hold={};if(compiled)holds[current].write(&hold,sizeof(hold));else {native_reference_hold.entered=0;native_reference_hold.stop=0;native_reference_hold.turns=0;native_reference_hold.timed_out=0;}
#ifdef RT_REGISTERED_ENTRY
#ifdef RT_REGISTERED_ARRIVALS
  queued_dispatch={};
#ifndef RT_UNSAFE_REGISTERED_ARRIVALS
  old_queued_acceptance=queued_acceptance;
#endif
#ifdef RT_REFERENCE_VM
  const ebpfos_u64 queued_flags[4]={4,256,2,0};auto queued_first=queued_flags[trial%4],queued_second=(ebpfos_u64)trial+1;
#else
  auto queued_first=(ebpfos_u64)32+trial,queued_second=(ebpfos_u64)96+trial;
#endif
  queued_acceptance=invoke(RT_REF_ARRIVAL_ACCEPT,1,9000+trial,queued_first,queued_second);if((long long)queued_acceptance<=0)std::exit(23);++registered_accepted;
  queued_initial_input=data.arrivals[1];observe_registered_input(trial,"accepted_before_switch",queued_acceptance);
#else
  read();data.registered_entries[1]={};write();
#endif
  long long registered_ticket=0;auto registered_start=std::chrono::steady_clock::now();
#ifndef RT_REGISTERED_DIRECT
  struct rt_program_hold registered_hold={1,0,0,0};
  if(compiled)registered_memory.write(&registered_hold,sizeof(registered_hold));else{
   native_registered_hold.entered=0;native_registered_hold.stop=0;native_registered_hold.timed_out=0;__sync_lock_test_and_set(&native_registered_hold.armed,1);}
  std::atomic<bool> registered_done{false};
  std::thread registered_worker([&](){registered_ticket=invoke_raw(RT_REF_REGISTERED_BEGIN,1,
#ifdef RT_REGISTERED_ARRIVALS
    queued_acceptance,
#else
    0,
#endif
    trial%2,EBPFOS_TASK_SEGMENT
#ifdef RT_REGISTERED_ARRIVALS
    ,&queued_dispatch
#endif
    );registered_done.store(true);});
  auto registered_deadline=std::chrono::steady_clock::now()+std::chrono::seconds(2);
  while(!registered_hold_read().entered){if(registered_done.load() || std::chrono::steady_clock::now()>registered_deadline){release_registered();registered_worker.join();std::exit(20);}std::this_thread::yield();}
  observe_registered(trial,"entry_waits_before_switch",0);
#ifdef RT_REGISTERED_ARRIVALS
  observe_registered_input(trial,"held_before_registered_reservation",0);
#endif
#else
  observe_registered(trial,"input_waiting_outside_target",0);observe_registered_input(trial,"input_waiting_outside_target",0);
#endif
#endif
  rt_reference_call request={};
#ifdef RT_REFERENCE_VM
  unsigned long long classes[4]={4,256,2,0};request.flags=classes[trial%4];request.pages=trial+1;
#else
  request.start=trial*8;request.end=request.start+8;
#endif
  request.hold=1;int worker_result=-1;
  std::atomic<bool> worker_done{false};std::thread worker([&](){worker_result=call(current,request);worker_done.store(true);});
  auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(2);
  for(;;){if(compiled)holds[current].read(&hold,sizeof(hold));else hold.entered=__sync_val_compare_and_swap(&native_reference_hold.entered,0,0);
   if(hold.entered)break;if(std::chrono::steady_clock::now()>deadline)std::exit(10);std::this_thread::yield();}
  auto held=[&](const char *event){if(compiled)holds[current].read(&hold,sizeof(hold));else {hold.entered=__sync_val_compare_and_swap(&native_reference_hold.entered,0,0);hold.stop=__sync_val_compare_and_swap(&native_reference_hold.stop,0,0);hold.timed_out=native_reference_hold.timed_out;}
   bool done=worker_done.load();inflight<<trial<<','<<event<<','<<old_handle<<','<<done<<','<<hold.entered<<','<<hold.stop<<','<<hold.timed_out<<'\n';inflight.flush();failures+=done || !hold.entered || hold.stop || hold.timed_out;};
  held("before_load");
#ifdef RT_REFERENCE_ARRIVALS
#ifdef RT_REFERENCE_DATA_ARRIVALS
  accept_operation(trial,0,1000+trial*2,2,trial+1);auto conserved_input=data.arrivals[0];
#else
  accept_operation(trial,0,1000+trial*2,trial*8,trial*8+8);auto conserved_input=data.arrivals[0];
#endif
#endif
#ifdef RT_REFERENCE_VM
  auto active_mm=owned_snapshot(current);observe_owned(trial,"before_load",current,request);
#endif
  auto loaded_ns=load(candidate,3-variants[current],trial+1);observe(trial,"loaded_during_old_call");
#ifdef RT_REFERENCE_EFFECTS
  expect(invoke(RT_REF_LEDGER_PREPARE,candidate),0,"prepare candidate exports");observe_effects(trial,"prepared");
#endif
  held("after_load");
#ifdef RT_REFERENCE_ARRIVALS
  failures+=memcmp(&conserved_input,&data.arrivals[0],sizeof(conserved_input))!=0;observe_arrival(trial,"preserved_across_independent_load",0);
#endif
#ifdef RT_REFERENCE_VM
  failures+=owned_snapshot(current)!=active_mm;observe_owned(trial,"after_load",current,request);
#endif
  if(previous_handles[candidate]){expect(invoke(RT_REF_RELEASE,candidate,previous_handles[candidate]),-116,"stale release after reuse");++stale;reused+=fds[candidate]==previous_fds[candidate];failures+=!alive(fds[candidate]);observe(trial,"stale_release_preserved_candidate");}
  expect(invoke(RT_REF_RELEASE,current,old_handle),-16,"current reference release");++blocked;failures+=!alive(old_fd);
  auto switch_started=std::chrono::steady_clock::now();expect(invoke(RT_REF_CLOSE),0,"close entries");expect(invoke(RT_REF_BEGIN,1),-11,"park new entry");
#ifdef RT_REGISTERED_ENTRY
  auto before_entry=registered_selected();auto before_slot=data.slots[1];
#ifdef RT_REGISTERED_ARRIVALS
  auto parked_input=data.arrivals[1];
  auto closed_registered=invoke(RT_REF_REGISTERED_BEGIN,1,queued_acceptance,trial%2,EBPFOS_TASK_SEGMENT);
  expect(closed_registered,-11,"closed registered input defers without claiming");
  failures+=memcmp(&parked_input,&data.arrivals[1],sizeof(parked_input));observe_registered_input(trial,"closed_input_preserved",closed_registered);
#else
  auto closed_registered=invoke(RT_REF_REGISTERED_BEGIN,1,0,trial%2,EBPFOS_TASK_SEGMENT);expect(closed_registered,-11,"closed registered entry defers");
#endif
  ++registered_closed;failures+=memcmp(&before_entry,&registered_selected(),sizeof(before_entry)) || memcmp(&before_slot,&data.slots[1],sizeof(before_slot));observe_registered(trial,"closed_entry_refused",closed_registered);
#endif
  expect(invoke(RT_REF_SCAN,0,old_handle),-16,"live old drain");expect(invoke(RT_REF_SELECT,candidate),0,"select candidate");
  expect(invoke(RT_REF_PUBLISH,candidate),-16,"publish during old call");++blocked;observe(trial,"publication_refused_with_old_stack");
  held("after_publication_refusal");
#ifdef RT_REFERENCE_ARRIVALS
  expect(invoke(RT_REF_ARRIVAL_BEGIN,0,acceptance[0]),-11,"accepted operation parks with old call active");++closed_entry_refusals;
  failures+=memcmp(&conserved_input,&data.arrivals[0],sizeof(conserved_input))!=0;observe_arrival(trial,"parked_with_old_call",0);
#endif
#ifdef RT_REFERENCE_VM
  failures+=owned_snapshot(current)!=active_mm;observe_owned(trial,"after_publication_refusal",current,request);
#endif
  auto release_started=std::chrono::steady_clock::now();
  if(compiled){holds[current].read(&hold,sizeof(hold));hold.stop=1;holds[current].write(&hold,sizeof(hold));}else __sync_val_compare_and_swap(&native_reference_hold.stop,0,1);
  worker.join();auto release_to_join_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-release_started).count();expect(worker_result,0,"old source return");output("held",trial,current,request);
  expect(invoke(RT_REF_CHANGE,0,incarnation,EBPFOS_EXECUTING,0),0,"complete old");
  expect(invoke(RT_REF_SCAN,0,old_handle),0,"drain old");expect(invoke(RT_REF_SELECT,current),0,"wrong selected reference");
  expect(invoke(RT_REF_PUBLISH,candidate),-116,"selection/reference mismatch");observe(trial,"wrong_reference_refused");
  expect(invoke(RT_REF_SELECT,candidate),0,"reselect candidate");
#ifdef RT_REFERENCE_LAYOUT
  auto completed=storage(variants[current]);auto before_registry=(*rt_reference_registry(&data));
  auto cancelled_token=invoke(RT_REF_PUBLISH,candidate);if(cancelled_token<=0)return 14;
  expect(invoke(RT_REF_RELEASE,candidate,rt_reference_program(&data,candidate)->handle),-11,"migration pins loaded candidate");
  expect(invoke(RT_REF_BEGIN,1),-11,"migration keeps arrivals closed");
  expect(invoke(RT_REF_MIG_COPY,candidate,cancelled_token),0,"copy actual owned object before cancellation");observe_migration(trial,"copied_before_cancel");
#ifdef RT_REGISTERED_ARRIVALS
  failures+=memcmp(&queued_initial_input,&data.arrivals[1],sizeof(queued_initial_input));observe_registered_input(trial,"input_survives_copied_cancellation_preparation",0);
#endif
#ifdef RT_REFERENCE_ARRIVALS
  auto unaccepted=data.arrivals[1];expect(invoke(RT_REF_ARRIVAL_ACCEPT,1,1001+trial*2,64+trial*4,72+trial*4),-11,"input defers while copier owns writer");++deferred;
  failures+=memcmp(&unaccepted,&data.arrivals[1],sizeof(unaccepted))!=0;observe_arrival(trial,"preserved_during_reserved_copy",0);
#endif
#ifdef RT_PROGRAM_RETENTION
  retain_owned(trial,candidate,cancelled_token,false);
#else
  expect(invoke(RT_REF_MIG_ABORT,candidate,cancelled_token),-5,"cancel copied candidate");
#endif
  ++cancelled_copies;
  failures+=storage(variants[current])!=completed || memcmp(&before_registry,rt_reference_registry(&data),sizeof(before_registry))!=0 ||
   rt_reference_program(&data,candidate)->state!=EBPFOS_PROGRAM_PREPARED || !alive(fds[candidate]);observe_migration(trial,"cancel_preserved_completed_old_state");
#ifdef RT_REGISTERED_ARRIVALS
  failures+=memcmp(&queued_initial_input,&data.arrivals[1],sizeof(queued_initial_input));observe_registered_input(trial,"input_survives_cancellation",0);
#endif
#ifdef RT_REFERENCE_ARRIVALS
  failures+=memcmp(&conserved_input,&data.arrivals[0],sizeof(conserved_input))!=0;observe_arrival(trial,"preserved_after_copy_cancel",0);
  accept_operation(trial,1,1001+trial*2,64+trial*4,72+trial*4);auto second_input=data.arrivals[1];
#endif
  expect(invoke(RT_REF_LEDGER_PREPARE,candidate),0,"prepare after cancellation");expect(invoke(RT_REF_SCAN,0,old_handle),0,"fresh cancelled scan");
  if(variants[current]==2){
   expect(invoke(RT_REF_MIG_PREFIX),0,"set unsupported added field");auto unsupported=storage(2);
   auto inverse_token=invoke(RT_REF_PUBLISH,candidate);if(inverse_token<=0)return 14;
   expect(invoke(RT_REF_MIG_COPY,candidate,inverse_token),-34,"generated inverse refusal");++reverse_refusals;
   expect(invoke(RT_REF_MIG_ABORT,candidate,inverse_token,34),-34,"abort refused inverse with its actual error");
   failures+=storage(2)!=unsupported || !alive(fds[candidate]) || rt_reference_program(&data,candidate)->state!=EBPFOS_PROGRAM_PREPARED || data.migration.transaction.cursor.error!=-34;
   observe_migration(trial,"unsupported_inverse_preserved_current_state");expect(invoke(RT_REF_MIG_PREFIX),0,"repair current added field");
#ifdef RT_REFERENCE_ARRIVALS
   failures+=memcmp(&conserved_input,&data.arrivals[0],sizeof(conserved_input))!=0 || memcmp(&second_input,&data.arrivals[1],sizeof(second_input))!=0;
   observe_arrival(trial,"preserved_after_inverse_refusal",0);observe_arrival(trial,"preserved_after_inverse_refusal",1);
#endif
   expect(invoke(RT_REF_LEDGER_PREPARE,candidate),0,"prepare repaired inverse");expect(invoke(RT_REF_SCAN,0,old_handle),0,"fresh repaired inverse scan");
  }
  expect(invoke(RT_REF_LEDGER_DAMAGE,candidate),0,"damage second publication predecessor");
  auto rollback_token=invoke(RT_REF_PUBLISH,candidate);if(rollback_token<=0)return 14;
  auto reserved_generation=rt_reference_inventory(&data)->generation;
  expect(invoke(RT_REF_MIG_ABORT,candidate,cancelled_token),-116,"stale migration abort");
  expect(invoke(RT_REF_MIG_PUBLISH,candidate,cancelled_token),-116,"stale migration publication");stale_migrations+=2;
  expect(invoke(RT_REF_MIG_ABORT,current,rollback_token),-116,"wrong loaded reference cannot abort migration");
  expect(invoke(RT_REF_MIG_PUBLISH,current,rollback_token),-116,"wrong loaded reference cannot publish migration");stale_migrations+=2;
  failures+=rt_reference_inventory(&data)->generation!=reserved_generation || rt_reference_program(&data,candidate)->state!=EBPFOS_PROGRAM_MIGRATING || !alive(fds[candidate]);
  expect(invoke(RT_REF_MIG_COPY,candidate,rollback_token),0,"copy before partial publication");
  expect(invoke(RT_REF_MIG_PUBLISH,candidate,rollback_token),-116,"partial migration publication rollback");++rollbacks;
  failures+=storage(variants[current])!=completed || memcmp(&before_registry,rt_reference_registry(&data),sizeof(before_registry))!=0 ||
   rt_reference_program(&data,candidate)->state!=EBPFOS_PROGRAM_PREPARED || !alive(fds[candidate]);observe_migration(trial,"publication_rollback_preserved_old_state");observe_effects(trial,"rolled_back_with_loaded_candidate");
#ifdef RT_REGISTERED_ARRIVALS
  failures+=memcmp(&queued_initial_input,&data.arrivals[1],sizeof(queued_initial_input));observe_registered_input(trial,"input_survives_registration_rollback",0);
#endif
#ifdef RT_REFERENCE_ARRIVALS
  failures+=memcmp(&conserved_input,&data.arrivals[0],sizeof(conserved_input))!=0 || memcmp(&second_input,&data.arrivals[1],sizeof(second_input))!=0;
  observe_arrival(trial,"preserved_after_publication_rollback",0);observe_arrival(trial,"preserved_after_publication_rollback",1);
#endif
  expect(invoke(RT_REF_LEDGER_PREPARE,candidate),0,"prepare final migration");expect(invoke(RT_REF_SCAN,0,old_handle),0,"fresh scan after migration rollback");
#elif defined(RT_REFERENCE_EFFECTS)
#ifdef RT_REFERENCE_VM
  auto before_registry=(*rt_reference_registry(&data));auto completed=owned_snapshot(current);
#else
  auto before_registry=(*rt_reference_registry(&data));pcpu_block_md completed={};if(compiled)owned[current].read(&completed,sizeof(completed));else completed=native_reference_owned;
#endif
  expect(invoke(RT_REF_LEDGER_DAMAGE,candidate),0,"damage second inverse predecessor");
  expect(invoke(RT_REF_PUBLISH,candidate),-116,"partial effect publication rollback");++rollbacks;
  failures+=memcmp(&before_registry,&(*rt_reference_registry(&data)),sizeof(before_registry))!=0 ||
   data.registrations[candidate].ledger.state!=EBPFOS_EFFECT_ROLLED_BACK || data.registrations[candidate].ledger.applied ||
   data.registrations[candidate].reference.state!=EBPFOS_PROGRAM_PREPARED || !alive(fds[candidate]);
#ifdef RT_REFERENCE_VM
  failures+=owned_snapshot(current)!=completed;observe_owned(trial,"after_rollback",current,request);
#else
  pcpu_block_md after_rollback={};if(compiled)owned[current].read(&after_rollback,sizeof(after_rollback));else after_rollback=native_reference_owned;
  failures+=memcmp(&completed,&after_rollback,sizeof(completed))!=0;
#endif
  observe_effects(trial,"rolled_back_with_loaded_candidate");
#ifdef RT_REGISTERED_ARRIVALS
  failures+=memcmp(&queued_initial_input,&data.arrivals[1],sizeof(queued_initial_input));observe_registered_input(trial,"input_survives_registration_rollback",0);
#endif
  expect(invoke(RT_REF_LEDGER_PREPARE,candidate),0,"reprepare effects");expect(invoke(RT_REF_SCAN,0,old_handle),0,"fresh scan after rollback");
#endif
  auto started=std::chrono::steady_clock::now();
#ifdef RT_REFERENCE_LAYOUT
  auto published_token=invoke(RT_REF_PUBLISH,candidate);if(published_token<=0)return 14;
  expect(invoke(RT_REF_MIG_COPY,candidate,published_token),0,"generated migration of actual owned state");
#ifdef RT_PROGRAM_RETENTION
  retain_owned(trial,candidate,published_token,true);
#else
  expect(invoke(RT_REF_MIG_PUBLISH,candidate,published_token),0,"publish loaded code and layout");
#endif
#else
  expect(invoke(RT_REF_PUBLISH,candidate),0,"publish loaded reference");
#endif
  auto publication_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count();
  auto switch_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-switch_started).count();++publications;observe(trial,"published");
#ifdef RT_REFERENCE_EFFECTS
  observe_effects(trial,"published");
#endif
#ifdef RT_REFERENCE_LAYOUT
  observe_migration(trial,"published_loaded_layout");
#endif
#ifdef RT_REGISTERED_ENTRY
#ifdef RT_REGISTERED_ARRIVALS
  failures+=memcmp(&queued_initial_input,&data.arrivals[1],sizeof(queued_initial_input));observe_registered_input(trial,
#ifdef RT_REFERENCE_VM
   "input_survives_code_publication",
#else
   "input_survives_layout_publication",
#endif
   0);
#ifndef RT_UNSAFE_REGISTERED_ARRIVALS
  if(old_queued_acceptance){auto current_input=data.arrivals[1];auto current_slot=data.slots[1];expect(invoke(RT_REF_REGISTERED_BEGIN,1,old_queued_acceptance,trial%2,EBPFOS_TASK_SEGMENT),-116,"stale acceptance cannot claim current registered input");++registered_input_refusals;failures+=memcmp(&current_input,&data.arrivals[1],sizeof(current_input)) || memcmp(&current_slot,&data.slots[1],sizeof(current_slot));observe_registered_input(trial,"old_acceptance_refused",-116);}
#endif
#endif
  observe_registered(trial,"replacement_published_before_reservation",0);auto old_before=storage(variants[current]),new_before=storage(variants[candidate]);
#ifdef RT_REGISTERED_DIRECT
  registered_ticket=invoke(RT_REF_REGISTERED_BEGIN,1,queued_acceptance,trial%2,EBPFOS_TASK_SEGMENT,&queued_dispatch);if(registered_ticket<=0)std::exit(21);
#else
  release_registered();registered_worker.join();read();auto h=registered_hold_read();
  if(registered_ticket<=0 || h.timed_out || !h.entered || !h.stop)std::exit(21);
#endif
  observe_registered(trial,"registered_pending",registered_ticket);
#ifdef RT_REGISTERED_ARRIVALS
  observe_registered_input(trial,"registered_input_pending",registered_ticket);
#endif
  auto admitted_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-registered_start).count();
  registered_times<<trial<<','<<admitted_ns<<',';
  rt_reference_call queued={};
#ifdef RT_REGISTERED_ARRIVALS
#ifdef RT_REFERENCE_VM
  queued.flags=data.arrivals[1].arguments.first;queued.pages=data.arrivals[1].arguments.second;
#else
  queued.start=data.arrivals[1].arguments.first;queued.end=data.arrivals[1].arguments.second;
#endif
  failures+=data.arrivals[1].acceptance!=queued_acceptance || data.arrivals[1].operation!=9000+trial || data.arrivals[1].arguments.first!=queued_first || data.arrivals[1].arguments.second!=queued_second;
#else
  queued.start=32+trial;queued.end=96+trial;
#endif
#ifdef RT_UNSAFE_REGISTERED_ARRIVALS
  failures+=registered_selected().target!=rt_reference_program(&data,candidate)->handle || data.slots[1].record.code_version!=data.domain.binding.code_version || data.arrivals[1].claimant==static_cast<ebpfos_u64>(registered_ticket);
  expect(invoke(RT_REF_CHANGE,1,registered_ticket,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"execute accepted input with separately reserved target");expect(call(candidate,queued),0,"actual current source effects before failed pair completion");output("registered_input_separate",trial,candidate,queued);++registered_calls;
  auto input_before_finish=data.arrivals[1];auto slot_before_finish=data.slots[1];auto finish=invoke(RT_REF_REGISTERED_COMPLETE,1,registered_ticket);expect(finish,-116,"separate claim cannot complete the bound pair");
  failures+=memcmp(&input_before_finish,&data.arrivals[1],sizeof(input_before_finish)) || memcmp(&slot_before_finish,&data.slots[1],sizeof(slot_before_finish));observe_registered_input(trial,"actual_source_returned_pair_cannot_finish",finish);
  std::ofstream("/output/registered-input-verdict.csv")<<"acceptance,input_claimant,execution_ticket,finish,input_claimed,execution_retained,source_calls,failures\n"<<queued_acceptance<<','<<data.arrivals[1].claimant<<','<<registered_ticket<<','<<finish<<','<<(data.arrivals[1].state==EBPFOS_ARRIVAL_CLAIMED)<<','<<(data.slots[1].record.holders==EBPFOS_EXECUTING)<<','<<calls<<','<<failures<<'\n';registered_times<<"0\n";registered_times.flush();std::exit(failures?24:12);
#endif
#ifdef RT_UNSAFE_REGISTERED_ENTRY
  failures+=registered_selected().target!=old_handle || data.slots[1].record.code_version!=rt_reference_program(&data,candidate)->handle || registered_selected().registration==data.domain.binding.incarnation;
  expect(invoke(RT_REF_CHANGE,1,registered_ticket,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"execute mismatched old target while old descriptor retained");
  expect(call(current,queued),0,"actual retained old allocator call");output("registered_old_target",trial,current,queued);++registered_calls;
  observe_registered(trial,"old_target_changed_inactive_layout",0);
  failures+=storage(variants[current])==old_before || storage(variants[candidate])!=new_before || queued.before!=variants[current] || queued.after!=variants[current];
  std::ofstream("/output/registered-verdict.csv")<<"old_target,new_binding,selected_target,reserved_version,registration_matches,old_data_changed,current_data_unchanged,source_calls,failures\n"<<old_handle<<','<<data.domain.binding.code_version<<','<<registered_selected().target<<','<<data.slots[1].record.code_version<<','<<(registered_selected().registration==data.domain.binding.incarnation)<<','<<(storage(variants[current])!=old_before)<<','<<(storage(variants[candidate])==new_before)<<','<<calls<<','<<failures<<'\n';
  registered_times<<"0\n";registered_times.flush();
  std::exit(failures?22:12);
#else
  failures+=registered_selected().target!=rt_reference_program(&data,candidate)->handle || registered_selected().registration!=data.domain.binding.incarnation || data.slots[1].record.code_version!=data.domain.binding.code_version || data.slots[1].record.holders!=EBPFOS_PENDING_ENTRY;
  auto entry=registered_selected();auto execution=data.slots[1];
#ifdef RT_REGISTERED_ARRIVALS
  auto duplicate_input=data.arrivals[1];struct ebpfos_registered_arrival_entry refused_dispatch={{0x1111111111111111ULL,0x2222222222222222ULL,trial%2,EBPFOS_TASK_SEGMENT},queued_acceptance};auto expected_refusal=refused_dispatch;
#endif
  expect(invoke(RT_REF_REGISTERED_BEGIN,1,
#ifdef RT_REGISTERED_ARRIVALS
   queued_acceptance,
#else
   0,
#endif
   trial%2,EBPFOS_TASK_SEGMENT
#ifdef RT_REGISTERED_ARRIVALS
   ,&refused_dispatch
#endif
   ),-16,"occupied registered reservation refuses duplicate");++registered_busy;
  failures+=memcmp(&entry,&registered_selected(),sizeof(entry)) || memcmp(&execution,&data.slots[1],sizeof(execution));observe_registered(trial,"duplicate_refused",-16);
#ifdef RT_REGISTERED_ARRIVALS
  failures+=memcmp(&duplicate_input,&data.arrivals[1],sizeof(duplicate_input)) || memcmp(&refused_dispatch,&expected_refusal,sizeof(refused_dispatch));observe_registered_input(trial,"duplicate_dispatch_preserves_input_and_output",-16);
#endif
  if(previous_registered){expect(invoke(RT_REF_CHANGE,1,previous_registered,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),-116,"old queued owner cannot enter new reservation");++registered_stale;failures+=memcmp(&execution,&data.slots[1],sizeof(execution));observe_registered(trial,"old_ticket_refused",-116);}
  expect(invoke(RT_REF_CLOSE),0,"close admission with a registered entry still pending");observe_registered(trial,"pending_closes_current_admission",0);
  auto unused_slot=data.slots[0];expect(invoke(RT_REF_REGISTERED_BEGIN,0,
#ifdef RT_REGISTERED_ARRIVALS
   queued_acceptance,
#else
   0,
#endif
   trial%2,EBPFOS_TASK_SEGMENT),-11,"new registered arrival defers behind queued reservation");++registered_closed;
  failures+=memcmp(&unused_slot,&data.slots[0],sizeof(unused_slot));
  expect(invoke(RT_REF_SCAN,0,data.domain.binding.code_version),-16,"registered pending entry blocks current drain");++registered_blockers;observe_registered(trial,"pending_blocks_current_drain",-16);
  auto registered_reference=data.registrations[candidate];auto registered_registry=*rt_reference_registry(&data);
  expect(invoke(RT_REF_REMOVE,candidate,data.domain.binding.code_version),-16,"unexecuted registered entry prevents inverse and descriptor close");++registered_removals;
  failures+=memcmp(&registered_reference,&data.registrations[candidate],sizeof(registered_reference)) || memcmp(&registered_registry,rt_reference_registry(&data),sizeof(registered_registry)) || !alive(fds[candidate]);observe_registered(trial,"pending_refuses_current_removal",-16);
#ifdef RT_REGISTERED_ARRIVALS
  auto pending_input=data.arrivals[1];auto pending_execution=data.slots[1];auto inactive_before_defer=storage(variants[current]),current_before_defer=storage(variants[candidate]);auto relinquished=static_cast<ebpfos_u64>(registered_ticket);
  expect(invoke(RT_REF_REGISTERED_DEFER,1,relinquished),0,"return unexecuted registered input to waiting");++registered_deferred;
  auto waiting_input=pending_input;waiting_input.claimant=0;waiting_input.state=EBPFOS_ARRIVAL_WAITING;auto returned_execution=pending_execution;returned_execution.record.holders=0;returned_execution.record.code_version=0;
  failures+=memcmp(&waiting_input,&data.arrivals[1],sizeof(waiting_input)) || memcmp(&returned_execution,&data.slots[1],sizeof(returned_execution)) || storage(variants[current])!=inactive_before_defer || storage(variants[candidate])!=current_before_defer;
  queued_dispatch={};observe_registered_input(trial,"registered_input_returned_to_waiting",0);
  expect(invoke(RT_REF_CHANGE,1,relinquished,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),-16,"relinquished pending owner cannot start source code");++registered_input_refusals;
  expect(invoke(RT_REF_REGISTERED_BEGIN,1,queued_acceptance,trial%2,EBPFOS_TASK_SEGMENT),-11,"returned input waits behind closed registration");++registered_input_refusals;++registered_closed;
  failures+=memcmp(&waiting_input,&data.arrivals[1],sizeof(waiting_input)) || memcmp(&returned_execution,&data.slots[1],sizeof(returned_execution));observe_registered_input(trial,"deferred_input_still_waits",-11);
  expect(invoke(RT_REF_SCAN,0,data.domain.binding.code_version),0,"released execution drains while scalar input remains waiting");
  expect(invoke(RT_REF_REOPEN,0,data.domain.binding.code_version),0,"reopen the unchanged registered graph for fresh dispatch");
  registered_ticket=invoke(RT_REF_REGISTERED_BEGIN,1,queued_acceptance,trial%2,EBPFOS_TASK_SEGMENT,&queued_dispatch);if(registered_ticket<=0)std::exit(25);
  failures+=static_cast<ebpfos_u64>(registered_ticket)<=relinquished || data.arrivals[1].claimant!=static_cast<ebpfos_u64>(registered_ticket) || data.arrivals[1].acceptance!=queued_acceptance || registered_selected().target!=data.domain.binding.code_version || registered_selected().registration!=data.domain.binding.incarnation;
  observe_registered_input(trial,"same_input_reclaimed_with_fresh_selection",registered_ticket);
  auto fresh_input=data.arrivals[1];auto fresh_execution=data.slots[1];expect(invoke(RT_REF_REGISTERED_COMPLETE,1,relinquished),-116,"old owner cannot finish freshly selected input");++registered_input_refusals;
  failures+=memcmp(&fresh_input,&data.arrivals[1],sizeof(fresh_input)) || memcmp(&fresh_execution,&data.slots[1],sizeof(fresh_execution));observe_registered_input(trial,"relinquished_finish_refused",-116);
  expect(invoke(RT_REF_CLOSE),0,"keep new admission closed during the retained redispatch");
#endif
  expect(invoke(RT_REF_CHANGE,1,registered_ticket,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"registered entry executes its admitted version");
#ifdef RT_REGISTERED_ARRIVALS
  auto executing_input=data.arrivals[1];auto executing_slot=data.slots[1];expect(invoke(RT_REF_REGISTERED_DEFER,1,registered_ticket),-16,"executing registered input cannot return to waiting");++registered_input_refusals;failures+=memcmp(&executing_input,&data.arrivals[1],sizeof(executing_input)) || memcmp(&executing_slot,&data.slots[1],sizeof(executing_slot));observe_registered_input(trial,"executing_input_cannot_defer",-16);
#endif
  auto source_start=std::chrono::steady_clock::now();expect(call(candidate,queued),0,"actual current registered allocator target");auto source_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-source_start).count();
  output("registered_current_target",trial,candidate,queued);++registered_calls;failures+=storage(variants[current])!=old_before;
  observe_registered(trial,"current_target_returned",0);
#ifdef RT_REGISTERED_ARRIVALS
  failures+=data.arrivals[1].claimant!=static_cast<ebpfos_u64>(registered_ticket) || data.arrivals[1].state!=EBPFOS_ARRIVAL_CLAIMED;
  observe_registered_input(trial,"actual_source_returned_before_finish",0);
  expect(invoke(RT_REF_REGISTERED_COMPLETE,1,registered_ticket),0,"complete registered input and execution together after return");++registered_completed;observe_registered_input(trial,"registered_input_completed",0);
  auto completed_input=data.arrivals[1];auto completed_slot=data.slots[1];expect(invoke(RT_REF_REGISTERED_COMPLETE,1,registered_ticket),-114,"duplicate registered input finish cannot repeat source work");++registered_input_refusals;failures+=memcmp(&completed_input,&data.arrivals[1],sizeof(completed_input)) || memcmp(&completed_slot,&data.slots[1],sizeof(completed_slot));observe_registered_input(trial,"duplicate_input_finish_refused",-114);
#else
  expect(invoke(RT_REF_CHANGE,1,registered_ticket,EBPFOS_EXECUTING,0),0,"registered entry releases only after actual return");
#endif
  previous_registered=registered_ticket;
  observe_registered(trial,"registered_returned",0);expect(invoke(RT_REF_REOPEN,0,data.domain.binding.code_version),0,"reopen the same registration after actual queued return");observe_registered(trial,"same_registration_reopened",0);expect(invoke(RT_REF_SCAN,0,old_handle),0,"fresh old drain after registered entry returns");observe_registered(trial,"old_drains_before_regular_pending",0);registered_times<<source_ns<<'\n';registered_times.flush();
#endif
#endif
#if defined(RT_REFERENCE_ARRIVALS) && !defined(RT_REFERENCE_DATA_ARRIVALS)
  auto pending=begin_operation(trial,0);++parked;
#else
  auto pending=invoke(RT_REF_BEGIN,1);if(pending<=0)return 11;
#endif
  expect(invoke(RT_REF_RELEASE,current,old_handle),-116,"stale drain retirement");failures+=!alive(old_fd);observe(trial,"stale_drain_preserved_old");
  expect(invoke(RT_REF_SCAN,0,old_handle),0,"old drain with new pending entry");
  started=std::chrono::steady_clock::now();expect(invoke(RT_REF_RELEASE,current,old_handle),0,"retire detached reference");
  auto retirement_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count();
  errno=0;int checked=fcntl(old_fd,F_GETFD);failures+=checked>=0 || errno!=EBADF;++closed;observe(trial,"retired_while_new_entry_pending");
  previous_handles[current]=old_handle;previous_fds[current]=old_fd;
#ifdef RT_REFERENCE_EFFECTS
  ++removed_ledgers;observe_effects(trial,"old_exports_removed_new_exports_preserved");
  auto new_registry=(*rt_reference_registry(&data));expect(invoke(RT_REF_LEDGER_REMOVE,current),-114,"delayed duplicate ledger removal");
  failures+=memcmp(&new_registry,&(*rt_reference_registry(&data)),sizeof(new_registry))!=0;observe_effects(trial,"duplicate_removal_refused");
#endif
  bpf_object__close(objects[current]);objects[current]=nullptr;
#if defined(RT_REFERENCE_ARRIVALS) && !defined(RT_REFERENCE_DATA_ARRIVALS)
  failures+=memcmp(&second_input,&data.arrivals[1],sizeof(second_input))!=0;observe_arrival(trial,"new_pending_survives_old_descriptor_close",0);
  finish_operation(trial,0,candidate,pending,"parked0");auto second_pending=begin_operation(trial,1);finish_operation(trial,1,candidate,second_pending,"parked1");++parked;
#else
  expect(invoke(RT_REF_CHANGE,1,pending,EBPFOS_PENDING_ENTRY,0),0,"release pending");
#endif
  current=candidate;
  timings<<trial<<','<<loaded_ns<<','<<publication_ns<<','<<retirement_ns<<','<<switch_ns<<','<<release_to_join_ns<<'\n';
#ifdef RT_REFERENCE_STORAGE
  /* Finish real source work, then remove every component and bootstrap map
   * reference. Only the independently owned storage descriptor can keep the
   * object reachable for a later compatible compilation. */
  rt_reference_call retained_input={};retained_input.flags=2;retained_input.pages=trial+1;retained_input.retain=1;
  auto retained_entry=invoke(RT_REF_BEGIN,0);if(retained_entry<=0)return 16;
  expect(invoke(RT_REF_CHANGE,0,retained_entry,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"execute retained accounting");
  expect(call(current,retained_input),0,"commit original Linux accounting");expected_accounting.total+=trial+1;expected_accounting.data+=trial+1;
  output("retained",trial,current,retained_input);expect(invoke(RT_REF_CHANGE,0,retained_entry,EBPFOS_EXECUTING,0),0,"finish retained accounting");
  auto completed_storage=owned_snapshot(current);unsigned old_map_id=map_id(owned[current].fd);auto removed_handle=rt_reference_program(&data,current)->handle;int removed_fd=fds[current];
  observe_storage(trial,"completed_source_state");expect(invoke(RT_REF_CLOSE),0,"close for complete code removal");expect(invoke(RT_REF_SCAN,0,removed_handle),0,"drain for complete removal");
  auto removal_started=std::chrono::steady_clock::now();expect(invoke(RT_REF_REMOVE,current,removed_handle),0,"remove current code and registrations");
  auto remove_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-removal_started).count();++closed;++removed_ledgers;
  failures+=fcntl(removed_fd,F_GETFD)>=0;for(auto &cell:rt_reference_registry(&data)->cells)failures+=cell.owner || cell.target || cell.incarnation;
  observe(trial,"removed_with_completed_data");observe_effects(trial,"all_code_exports_removed");
  bpf_object__close(objects[current]);objects[current]=nullptr;
  observe_storage(trial,"all_component_and_bootstrap_descriptors_closed");
  expect(invoke(RT_REF_BEGIN,0),-11,"absent entry remains closed");
#ifdef RT_REGISTERED_STORAGE
  accept_without_code(trial);
#endif
#ifdef RT_REFERENCE_DATA_ARRIVALS
  failures+=memcmp(&conserved_input,&data.arrivals[0],sizeof(conserved_input))!=0;observe_arrival(trial,"waiting_with_no_component_code",0);
  expect(invoke(RT_REF_DATA_SCAN),-16,"waiting input blocks data scan despite zero frames");observe_data_scan(trial,"pending_input_without_frames");
  failures+=data.data_scan.executions.blockers || data.data_scan.pending!=1 || !data.data_scan.finished;
  auto retained_reference=data.storage;
#ifdef RT_REFERENCE_UNSAFE_DATA_END
  expect(invoke(RT_REF_STORAGE_RELEASE,0,data.storage.handle),0,"control ends data lifetime without inspecting pending input");++storage_releases;
  if(await_map_removal(old_map_id))++unowned_losses;else ++failures;
#else
  expect(invoke(RT_REF_DATA_REMOVE,0,data.storage.handle),-16,"conserved input retains owned object");++pending_data_refusals;
  failures+=memcmp(&retained_reference,&data.storage,sizeof(retained_reference))!=0 || fcntl(data.storage.fd,F_GETFD)<0;
#endif
  (void)retained_reference;observe_storage(trial,"data_removal_with_waiting_input");
#endif
#ifdef RT_REFERENCE_UNPINNED
  if(await_map_removal(old_map_id))++unowned_losses;else ++failures;
#elif !defined(RT_REFERENCE_UNSAFE_DATA_END)
  failures+=map_id(data.storage.fd)!=old_map_id;
#endif
  auto reloaded_ns=load(current,3-variants[current],9+trial);
#ifdef RT_REFERENCE_UNSAFE_DATA_END
  acquire_storage(map_id(owned[current].fd));
#endif
  failures+=owned_snapshot(current)!=completed_storage;
#if !defined(RT_REFERENCE_UNPINNED) && !defined(RT_REFERENCE_UNSAFE_DATA_END)
  failures+=map_id(owned[current].fd)!=old_map_id;
#endif
  observe_storage(trial,"fresh_code_loaded_over_owned_data");
#ifdef RT_REGISTERED_STORAGE
  preserve_absent_input(trial,"waiting_input_survives_fresh_code_loading");
#endif
#ifdef RT_REFERENCE_DATA_ARRIVALS
  accept_operation(trial,1,1001+trial*2,2,trial+2);auto second_input=data.arrivals[1];
#endif
  expect(invoke(RT_REF_RELEASE,current,removed_handle),-116,"removed code command cannot close fresh load");++stale;reused+=fds[current]==removed_fd;
  expect(invoke(RT_REF_LEDGER_PREPARE,current),0,"prepare absent exports");expect(invoke(RT_REF_SELECT,current),0,"select fresh compatible accounting");
  expect(invoke(RT_REF_SCAN_ABSENT),0,"scan absent domain");expect(invoke(RT_REF_LEDGER_DAMAGE,current),0,"damage absent predecessor");
  expect(invoke(RT_REF_ACTIVATE,current),-116,"rollback partial absent publication");++rollbacks;
  failures+=rt_reference_binding(&data)->code_version || !rt_reference_binding(&data)->closed;
  for(auto &cell:rt_reference_registry(&data)->cells)failures+=cell.owner || cell.target || cell.incarnation;
  observe_effects(trial,"absent_publication_rollback");observe_storage(trial,"absent_publication_rollback_preserves_data");
#ifdef RT_REGISTERED_STORAGE
  preserve_absent_input(trial,"waiting_input_survives_activation_rollback");
#endif
#ifdef RT_REFERENCE_DATA_ARRIVALS
  failures+=memcmp(&conserved_input,&data.arrivals[0],sizeof(conserved_input))!=0 || memcmp(&second_input,&data.arrivals[1],sizeof(second_input))!=0;
  observe_arrival(trial,"absent_rollback_retains_input",0);observe_arrival(trial,"absent_rollback_retains_input",1);
#endif
  expect(invoke(RT_REF_LEDGER_PREPARE,current),0,"prepare repaired absent exports");expect(invoke(RT_REF_SCAN_ABSENT),0,"fresh absent scan");
  auto activation_started=std::chrono::steady_clock::now();expect(invoke(RT_REF_ACTIVATE,current),0,"activate new code over retained storage");
  auto activation_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-activation_started).count();
  auto absent_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-removal_started).count();++publications;++reactivations;
  observe(trial,"fresh_code_reactivated");observe_effects(trial,"fresh_exports_reactivated");observe_storage(trial,"reactivated_without_state_restore");
#ifdef RT_REGISTERED_STORAGE
  preserve_absent_input(trial,"waiting_input_survives_compatible_activation");resume_absent_input(trial);
#endif
  rt_reference_call probe={};auto probe_entry=invoke(RT_REF_BEGIN,0);if(probe_entry<=0)return 16;
  expect(invoke(RT_REF_CHANGE,0,probe_entry,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"execute state probe");expect(call(current,probe),0,"original source observes retained counters");
  output("reloaded",trial,current,probe);expect(invoke(RT_REF_CHANGE,0,probe_entry,EBPFOS_EXECUTING,0),0,"finish state probe");
#ifdef RT_REFERENCE_DATA_ARRIVALS
  auto queued0=begin_operation(trial,0);finish_operation(trial,0,current,queued0,"queued0");
  auto queued1=begin_operation(trial,1);finish_operation(trial,1,current,queued1,"queued1");parked+=2;
#endif
  long long storage_reacquire_ns=0;
#ifndef RT_REFERENCE_UNPINNED
  auto storage_handle=data.storage.handle;int storage_fd=data.storage.fd;auto reacquire_started=std::chrono::steady_clock::now();
  expect(invoke(RT_REF_STORAGE_RELEASE,0,storage_handle),0,"release old storage ownership while new code holds data");++storage_releases;
  failures+=fcntl(storage_fd,F_GETFD)>=0;acquire_storage(map_id(owned[current].fd));storage_fd_reuse+=data.storage.fd==(unsigned)storage_fd;
  storage_reacquire_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-reacquire_started).count();
  auto conserved=data.storage;expect(invoke(RT_REF_STORAGE_RELEASE,0,storage_handle),-116,"stale storage release cannot close new owner");++stale_storage;
  failures+=memcmp(&conserved,&data.storage,sizeof(conserved))!=0 || fcntl(data.storage.fd,F_GETFD)<0;
  observe_storage(trial,"stale_storage_release_preserved_new_owner");
#endif
  storage_times<<trial<<','<<remove_ns<<','<<reloaded_ns<<','<<activation_ns<<','<<absent_ns<<','<<storage_reacquire_ns<<'\n';storage_times.flush();
#endif
  for(unsigned i=0;i<16;++i){unsigned iteration,seed;if(scanf("%u %u",&iteration,&seed)!=2 || iteration!=trial*16+i+1)return 12;
   started=std::chrono::steady_clock::now();
#if defined(RT_REGISTERED_DIRECT) && defined(RT_REFERENCE_VM)
   const auto flags=classes[iteration%4];auto accepted_ticket=invoke(RT_REF_ARRIVAL_ACCEPT,0,20000+iteration,flags,seed);if(accepted_ticket<=0)return 27;++registered_accepted;auto accepted_input=data.arrivals[0];
   struct ebpfos_registered_arrival_entry dispatch={};auto token=invoke(RT_REF_REGISTERED_BEGIN,0,accepted_ticket,iteration%2,EBPFOS_TASK_SEGMENT,&dispatch);if(token<=0)return 27;auto claimed_input=data.arrivals[0];auto claimed_execution=data.slots[0];
   failures+=claimed_input.claimant!=(ebpfos_u64)token || claimed_execution.incarnation!=(ebpfos_u64)token || dispatch.selection.target!=rt_reference_program(&data,current)->handle || dispatch.selection.registration!=data.domain.binding.incarnation;
   expect(invoke(RT_REF_CHANGE,0,token,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"execute accepted BusyBox accounting request");
   rt_reference_call input={};input.flags=data.arrivals[0].arguments.first;input.pages=data.arrivals[0].arguments.second;failures+=input.flags!=flags || input.pages!=seed;
   expect(call(current,input),0,"original accounting source for accepted BusyBox request");
   expect(invoke(RT_REF_REGISTERED_COMPLETE,0,token),0,"complete accounting input after actual source return");++registered_completed;++registered_workload_calls;
   ordinary_registered<<iteration<<','<<flags<<','<<seed<<','<<accepted_ticket<<','<<token<<','<<dispatch.selection.target<<','<<dispatch.selection.registration<<','<<input.before<<','<<input.after<<','<<calls+(input.before!=0)+(input.after!=0);
   auto workload_hex=[&](const void *pointer,unsigned count){ordinary_registered<<',';static const char digits[]="0123456789abcdef";auto *bytes=(const unsigned char *)pointer;for(unsigned j=0;j<count;++j)ordinary_registered<<digits[bytes[j]>>4]<<digits[bytes[j]&15];};
   workload_hex(&accepted_input,sizeof(accepted_input));workload_hex(&claimed_input,sizeof(claimed_input));workload_hex(&data.arrivals[0],sizeof(data.arrivals[0]));workload_hex(&claimed_execution,sizeof(claimed_execution));workload_hex(&data.slots[0],sizeof(data.slots[0]));workload_hex(&dispatch,sizeof(dispatch));auto mm=owned_snapshot(current);workload_hex(mm.data(),mm.size());ordinary_registered<<'\n';ordinary_registered.flush();
#elif defined(RT_REFERENCE_ARRIVALS)
#ifdef RT_REFERENCE_DATA_ARRIVALS
   accept_operation(trial,0,iteration,2,seed);auto token=begin_operation(trial,0);finish_operation(trial,0,current,token,std::to_string(iteration));
#else
   accept_operation(trial,0,iteration,(seed%8)*16,(seed%8)*16+8+seed%8);auto token=begin_operation(trial,0);finish_operation(trial,0,current,token,std::to_string(iteration));
#endif
#else
   auto token=invoke(RT_REF_BEGIN,0);if(token<=0)return 12;expect(invoke(RT_REF_CHANGE,0,token,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"ordinary begin");
   rt_reference_call input={};
#ifdef RT_REFERENCE_VM
   input.flags=classes[iteration%4];input.pages=seed;
#else
   input.start=(seed%8)*16;input.end=input.start+8+seed%8;
#endif
   expect(call(current,input),0,"ordinary source call");
   expect(invoke(RT_REF_CHANGE,0,token,EBPFOS_EXECUTING,0),0,"ordinary return");
#endif
   ordinary<<iteration<<','<<std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count()<<'\n';
#ifndef RT_REFERENCE_ARRIVALS
   output(std::to_string(iteration),trial,current,input);
#endif
   std::ofstream("/ack")<<iteration;
  }
 }
#ifdef RT_REGISTERED_HANDOFF
#include "registered_handoff.h"
#endif
#ifdef RT_REGISTERED_STORAGE
 hold_final_client();
#endif
#ifdef RT_REFERENCE_DATA_ARRIVALS
 /* Source has returned, but its client has not completed the claimed input.
  * The execution holder can end while the accepted-operation holder remains. */
 accept_operation(8,0,9000,2,1);auto final_entry=begin_operation(8,0);
 expect(invoke(RT_REF_CHANGE,0,final_entry,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"execute final accepted source call");
 rt_reference_call final_input={};final_input.flags=data.arrivals[0].arguments.first;final_input.pages=data.arrivals[0].arguments.second;final_input.retain=1;
 expect(call(current,final_input),0,"source returns before client completion");++expected_accounting.total;++expected_accounting.data;
 output("pending_completion",8,current,final_input);
 expect(invoke(RT_REF_CHANGE,0,final_entry,EBPFOS_EXECUTING,0),0,"source frame ends before acknowledgement");observe_arrival(8,"claimed_after_source_frame_ends",0);
#endif
 auto final_handle=(*rt_reference_program(&data,current)).handle;int final_fd=fds[current];
 expect(invoke(RT_REF_CLOSE),0,"close final");expect(invoke(RT_REF_SCAN,0,final_handle),0,"final drain");
#ifdef RT_REFERENCE_EFFECTS
 expect(invoke(RT_REF_REGISTRY_DAMAGE,current),0,"damage owned current export");
 auto damaged_registry=(*rt_reference_registry(&data));auto current_reference=*rt_reference_program(&data,current);auto current_binding=*rt_reference_binding(&data);
 expect(invoke(RT_REF_REMOVE,current,final_handle),-116,"refuse unrepresentable removal inverse");++inverse_refusals;
 failures+=memcmp(&damaged_registry,&(*rt_reference_registry(&data)),sizeof(damaged_registry))!=0 ||
  memcmp(&current_reference,rt_reference_program(&data,current),sizeof(current_reference))!=0 ||
  memcmp(&current_binding,rt_reference_binding(&data),sizeof(current_binding))!=0 || !alive(final_fd);
 observe_effects(8,"inverse_refused_reference_and_closed_binding_preserved");observe(8,"inverse_refused");
 expect(invoke(RT_REF_REGISTRY_DAMAGE,current),0,"repair owned current export");
 expect(invoke(RT_REF_SCAN,0,final_handle),0,"fresh scan after inverse refusal");
#endif
 expect(invoke(RT_REF_REMOVE,current,final_handle),0,"remove final entry/reference");errno=0;int checked=fcntl(final_fd,F_GETFD);failures+=checked>=0 || errno!=EBADF;++closed;observe(8,"removed_final");
#ifdef RT_REFERENCE_EFFECTS
 ++removed_ledgers;for(auto &cell:(*rt_reference_registry(&data)).cells)failures+=cell.owner || cell.target || cell.incarnation;
 observe_effects(8,"final_exports_and_reference_removed");
 std::ofstream("/output/effect-verdict.csv")<<"partial_rollbacks,removed_ledgers,inverse_refusals,failures\n"<<rollbacks<<','<<removed_ledgers<<','<<inverse_refusals<<','<<failures<<'\n';
#endif
#ifdef RT_REFERENCE_LAYOUT
 std::ofstream("/output/migration-verdict.csv")<<"cancelled_copies,reverse_refusals,stale_commands,publications,failures\n"<<cancelled_copies<<','<<reverse_refusals<<','<<stale_migrations<<','<<publications<<','<<failures<<'\n';
#endif
 bpf_object__close(objects[current]);objects[current]=nullptr;
#ifdef RT_REFERENCE_STORAGE
 observe_storage(8,"final_code_removed_data_retained");
#ifndef RT_REFERENCE_UNPINNED
 unsigned final_map_id=data.storage.map_id;auto last_storage_handle=data.storage.handle;int last_storage_fd=data.storage.fd;
#ifdef RT_REFERENCE_DATA_ARRIVALS
 expect(invoke(RT_REF_DATA_SCAN),-16,"claimed input blocks destruction with no source code or frames");observe_data_scan(8,"claimed_completion_without_frames");
 failures+=data.data_scan.executions.blockers || data.data_scan.pending!=1;
 expect(invoke(RT_REF_DATA_REMOVE,0,last_storage_handle),-16,"client completion retains object");++pending_data_refusals;
 expect(invoke(RT_REF_ARRIVAL_COMPLETE,0,claimant[0]),0,"complete final client operation");++completed_operations;observe_arrival(8,"completed_once",0);
 expect(invoke(RT_REF_DATA_SCAN),0,"complete final object scan");observe_data_scan(8,"complete_zero_scan");
 expect(invoke(RT_REF_DATA_REMOVE,0,last_storage_handle-1),-116,"obsolete storage owner cannot destroy current object");++stale_data_handles;
 expect(invoke(RT_REF_DATA_SCAN),0,"refresh after rejected ownership command");
 expect(invoke(RT_REF_ARRIVAL_COMPLETE,0,claimant[0]),-114,"duplicate completion changes inspection generation");
 expect(invoke(RT_REF_DATA_REMOVE,0,last_storage_handle),-116,"changed zero data scan refuses");++stale_data_scans;
 failures+=fcntl(last_storage_fd,F_GETFD)<0;observe_data_scan(8,"stale_zero_scan_preserves_storage");
 expect(invoke(RT_REF_DATA_SCAN),0,"fresh data scan after delayed completion");
 expect(invoke(RT_REF_DATA_REMOVE,0,last_storage_handle),0,"end fully drained object lifetime");++storage_releases;
#elif defined(RT_REGISTERED_STORAGE)
 complete_final_client();
#else
 expect(invoke(RT_REF_STORAGE_RELEASE,0,last_storage_handle),0,"end owned data lifetime");++storage_releases;
#endif
 failures+=fcntl(last_storage_fd,F_GETFD)>=0 || !await_map_removal(final_map_id);
 expect(invoke(RT_REF_STORAGE_RELEASE,0,last_storage_handle),-116,"duplicate data release refuses");++stale_storage;
#endif
 observe_storage(8,"data_lifetime_ended");
#ifdef RT_REGISTERED_STORAGE
 auto ended_input=data.arrivals[0];expect(invoke(RT_REF_ARRIVAL_ACCEPT,0,40001,2,1),-19,"ended object refuses future registered input");++registered_storage_ended;failures+=memcmp(&ended_input,&data.arrivals[0],sizeof(ended_input));registered_storage_record(8,"ended_object_refuses_future_input",-19);
 std::ofstream("/output/registered-storage-verdict.csv")<<"pending_destruction_refusals,stale_scan_refusals,absent_dispatch_refusals,resumed_inputs,ended_acceptance_refusals,source_calls,failures\n"<<registered_storage_pending<<','<<registered_storage_stale<<','<<registered_storage_absent<<','<<registered_storage_resumed<<','<<registered_storage_ended<<','<<calls<<','<<failures<<'\n';
#endif
#ifdef RT_REFERENCE_DATA_ARRIVALS
 auto ended_record=data.arrivals[0];auto ended_slot=data.slots[0];
 expect(invoke(RT_REF_ARRIVAL_ACCEPT,0,9001,2,1),-19,"destroyed object rejects future input");++ended_input_refusals;
 failures+=memcmp(&ended_record,&data.arrivals[0],sizeof(ended_record))!=0 || memcmp(&ended_slot,&data.slots[0],sizeof(ended_slot))!=0;
 observe_data_scan(8,"destroyed_object_refuses_input");
 std::ofstream("/output/data-verdict.csv")<<"pending_refusals,stale_scans,stale_handles,ended_input_refusals,failures\n"<<pending_data_refusals<<','<<stale_data_scans<<','<<stale_data_handles<<','<<ended_input_refusals<<','<<failures<<'\n';
#endif
#ifdef RT_STORAGE_ROTATION
 std::ofstream("/output/storage-rotation-verdict.csv")<<"absent_rotations,acquisition_refusals,close_failures,stale_refusals,source_calls,failures\n"<<absent_rotations<<','<<rotation_acquire_failures<<','<<rotation_close_failures<<','<<rotation_stale<<','<<calls<<','<<failures<<'\n';
#endif
 std::ofstream("/output/storage-verdict.csv")<<"reactivations,storage_acquisitions,storage_releases,stale_storage_refusals,storage_fd_reuse,unowned_map_losses,failures\n"<<reactivations<<','<<storage_acquisitions<<','<<storage_releases<<','<<stale_storage<<','<<storage_fd_reuse<<','<<unowned_losses<<','<<failures<<'\n';
#endif
#ifdef RT_REFERENCE_ARRIVALS
 std::ofstream("/output/arrival-verdict.csv")<<"accepted,completed,occupied_refusals,stale_entries,stale_completions,deferred,closed_entry_refusals,parked,failures\n"<<accepted<<','<<completed_operations<<','<<occupied_refusals<<','<<stale_entries<<','<<stale_completions<<','<<deferred<<','<<closed_entry_refusals<<','<<parked<<','<<failures<<'\n';
#endif
#ifdef RT_PROGRAM_RETENTION
 std::ofstream("/output/retention-verdict.csv")<<"retained_aborts,retained_publications,competing_refusals,source_calls,failures\n"<<retained_aborts<<','<<retained_publications<<','<<command_refusals<<','<<calls<<','<<failures<<'\n';
#endif
#ifdef RT_REGISTERED_ENTRY
 std::ofstream("/output/registered-verdict.csv")<<"registered_calls,closed_refusals,occupied_refusals,current_drain_refusals,stale_ticket_refusals,removal_refusals,source_calls,failures\n"<<registered_calls<<','<<registered_closed<<','<<registered_busy<<','<<registered_blockers<<','<<registered_stale<<','<<registered_removals<<','<<calls<<','<<failures<<'\n';
#endif
#ifdef RT_REGISTERED_ARRIVALS
#if defined(RT_REGISTERED_DIRECT) && defined(RT_REFERENCE_VM)
 std::ofstream("/output/ordinary-registered-verdict.csv")<<"accepted_busybox_requests,source_calls,failures\n"<<registered_workload_calls<<','<<calls<<','<<failures<<'\n';
#endif
 std::ofstream("/output/registered-input-verdict.csv")<<"accepted,completed,deferred,input_refusals,registered_calls,source_calls,failures\n"<<registered_accepted<<','<<registered_completed<<','<<registered_deferred<<','<<registered_input_refusals<<','<<registered_calls<<','<<calls<<','<<failures<<'\n';
#endif
#ifdef RT_VM_MANAGER_HANDOVER
 std::ofstream("/output/reference-handover-verdict.csv")<<"runtime_switches,source_calls,failures\n"<<reference_runtime_switches<<','<<calls<<','<<failures<<'\n';
#ifdef RT_RUNTIME_PARKING
 parking_finish();
#endif
 runtime.finish();
#else
 if(manager_object)bpf_object__close(manager_object);
#endif
 std::ofstream("/output/verdict.csv")<<"loads,publications,source_calls,closed_references,stale_release_refusals,numeric_fd_reuse,live_refusals,failed_loads,failures\n"<<loads<<','<<publications<<','<<calls<<','<<closed<<','<<stale<<','<<reused<<','<<blocked<<','<<failed_loads<<','<<failures<<'\n';
 return failures?13:0;
}
