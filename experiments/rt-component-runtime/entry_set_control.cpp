// SPDX-License-Identifier: GPL-2.0-only
// Bootstrap relocation and observations; compiled C owns complete entry sets.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <atomic>
#include <cerrno>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <thread>
#include <vector>
#ifdef RT_REFERENCE_CONCURRENT
#include <mutex>
#endif
#include <fcntl.h>
#include <unistd.h>
#include <sys/syscall.h>
#include "entry_set_fixture.h"
#include "reference_call.h"
#ifdef RT_REFERENCE_PERCPU
#include "pcpu_percpu_storage.h"
#include <sched.h>
#endif
extern "C" {
int native_set_manager(RT_SET_REQUEST_QUALIFIER rt_entry_set_request *);
extern struct rt_entry_set_data native_set_data;
#ifdef RT_REFERENCE_ABORT_COMMAND
extern volatile struct rt_abort_hold native_abort_hold;
#ifdef RT_REFERENCE_RETENTION
extern volatile struct rt_abort_hold native_retention_hold;
#endif
#endif
volatile struct rt_reference_hold native_reference_hold;
int native_entry_a_1(rt_reference_call *);int native_entry_b_1(rt_reference_call *);
int native_entry_a_2(rt_reference_call *);int native_entry_b_2(rt_reference_call *);
#ifdef RT_REFERENCE_LAYOUT
extern struct pcpu_block_md native_reference_owned;
extern struct pcpu_block_md_v2 native_reference_owned_v2;
#else
unsigned rt_vm_reference_extent(void);void rt_vm_reference_snapshot(void *);
#endif
#ifdef RT_REFERENCE_PERCPU
unsigned rt_native_cpu(void){return sched_getcpu();}
#endif
long ebpfos_test_sys_bpf(unsigned cmd,void *attr,unsigned size)
{int result=syscall(__NR_bpf,cmd,attr,size);return result<0?-errno:result;}
long ebpfos_test_sys_close(unsigned fd){return close(fd)?-errno:0;}
long rt_reference_native_loop(unsigned count,long (*callback)(unsigned,void *),void *context,unsigned long long)
{for(unsigned i=0;i<count;++i){if(callback(i,context))return i+1;if(!(i%4096))std::this_thread::yield();}return count;}
}
struct Blob {
 int fd=-1;unsigned size=0,offset=0;std::vector<unsigned char> bytes;
 void locate(bpf_object *object,bpf_map *map,const char *section,const char *variable,unsigned extent){
  if(!map)std::exit(3);fd=bpf_map__fd(map);size=bpf_map__value_size(map);bool found=false;
  auto *btf=bpf_object__btf(object);int id=btf__find_by_name_kind(btf,section,BTF_KIND_DATASEC);if(id<0)std::exit(3);
  auto *type=btf__type_by_id(btf,id);for(unsigned i=0;i<btf_vlen(type);++i){auto &info=btf_var_secinfos(type)[i];auto *var=btf__type_by_id(btf,info.type);
   if(!strcmp(btf__name_by_offset(btf,var->name_off),variable)){if(info.size!=extent)std::exit(3);offset=info.offset;found=true;}}
  if(fd<0 || !found || offset+extent>size)std::exit(3);bytes.resize(size);
 }
 void read(void *target,unsigned extent){unsigned key=0;if(bpf_map_lookup_elem(fd,&key,bytes.data()))std::exit(3);memcpy(target,bytes.data()+offset,extent);}
 void write(const void *source,unsigned extent){unsigned key=0;if(bpf_map_lookup_elem(fd,&key,bytes.data()))std::exit(3);memcpy(bytes.data()+offset,source,extent);if(bpf_map_update_elem(fd,&key,bytes.data(),BPF_ANY))std::exit(3);}
};
#ifdef RT_REFERENCE_HANDOVER
#include "entry_set_runtime_control.h"
#endif
int main(int argc,char **argv)
{
 if(argc!=2)return 2;bool compiled=!strcmp(argv[1],"compiled");if(!compiled && strcmp(argv[1],"native"))return 2;
 std::atomic<unsigned> failures{0};
#ifdef RT_REFERENCE_HANDOVER
 RuntimeOwner runtime(compiled,&failures);runtime.bootstrap();
#endif
 struct rt_entry_set_data data={};bpf_object *manager=nullptr;int manager_fd=-1;Blob manager_memory;
#ifdef RT_REFERENCE_LAYOUT
#ifdef RT_REFERENCE_PERCPU
 int percpu_fds[2]={-1,-1};
#else
 Blob layout_memory[2];
#endif
#endif
 if(compiled){
#ifdef RT_REFERENCE_HANDOVER
  manager=runtime.object();manager_fd=runtime.fd();
#else
  manager=bpf_object__open_file("/manager.o",nullptr);if(libbpf_get_error(manager))return 3;
  auto *program=bpf_object__find_program_by_name(manager,"rt_entry_set_manager");if(!program)return 3;
  std::vector<char> log(32<<20);bpf_program__set_log_level(program,2);bpf_program__set_log_buf(program,log.data(),log.size());
  int error=bpf_object__load(manager);std::ofstream("/output/manager-admission.csv")<<"error\n"<<error<<'\n';std::ofstream("/output/manager-verifier.log")<<log.data();bpf_program__set_log_buf(program,nullptr,0);if(error)return 4;
  manager_fd=bpf_program__fd(program);
#endif
#ifdef RT_REFERENCE_HANDOVER
  bpf_map *map=runtime.map(0);
#else
  bpf_map *map=bpf_object__find_map_by_name(manager,".bss");
#endif
  manager_memory.locate(manager,map,".bss","rt_entry_set_data",sizeof(data));
#ifdef RT_REFERENCE_LAYOUT
#ifdef RT_REFERENCE_PERCPU
  if(libbpf_num_possible_cpus()!=RT_PCPU_CPUS)return 3;
#ifdef RT_REFERENCE_HANDOVER
  auto *old=runtime.map(1),*next=runtime.map(2);
#else
  auto *old=bpf_object__find_map_by_name(manager,"rt_pcpu_old"),*next=bpf_object__find_map_by_name(manager,"rt_pcpu_new");
#endif
  if(!old||!next)return 3;percpu_fds[0]=bpf_map__fd(old);percpu_fds[1]=bpf_map__fd(next);
#else
  layout_memory[0].locate(manager,bpf_object__find_map_by_name(manager,".data.layout.old"),".data.layout.old","rt_reference_owned",sizeof(pcpu_block_md));
  layout_memory[1].locate(manager,bpf_object__find_map_by_name(manager,".data.layout.new"),".data.layout.new","rt_reference_owned_v2",sizeof(pcpu_block_md_v2));
#endif
#endif
 }
 auto read=[&](){if(compiled)manager_memory.read(&data,sizeof(data));else data=native_set_data;};
 auto write=[&](){if(compiled)manager_memory.write(&data,sizeof(data));else native_set_data=data;};
#ifdef RT_REFERENCE_HANDOVER
 auto rebind_manager=[&](){
  if(compiled){manager=runtime.object();manager_fd=runtime.fd();manager_memory.locate(manager,runtime.map(0),".bss","rt_entry_set_data",sizeof(data));
#ifdef RT_REFERENCE_PERCPU
   auto *old=runtime.map(1),*next=runtime.map(2);
   if(!old||!next)std::exit(3);percpu_fds[0]=bpf_map__fd(old);percpu_fds[1]=bpf_map__fd(next);
#else
   layout_memory[0].locate(manager,runtime.map(1),".data.layout.old","rt_reference_owned",sizeof(pcpu_block_md));
   layout_memory[1].locate(manager,runtime.map(2),".data.layout.new","rt_reference_owned_v2",sizeof(pcpu_block_md_v2));
#endif
  }
  read();
 };
#endif
 auto private_command=[&](unsigned operation,unsigned index=0,unsigned active=0,ebpfos_u64 expected=0,unsigned from=0,unsigned to=0){
  rt_entry_set_request request={};request.operation=operation;request.index=index;request.active=active;request.from=from;request.to=to;request.expected=expected;
#ifdef RT_REFERENCE_HANDOVER
  runtime.enter();manager_fd=runtime.fd();
#endif
  if(compiled){bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&request;run.ctx_size_in=sizeof(request);if(bpf_prog_test_run_opts(manager_fd,&run) || run.retval)std::exit(5);}
  else {
#ifdef RT_REFERENCE_HANDOVER
   if(runtime.current?native_set_manager_2(&request):native_set_manager(&request))std::exit(5);
#else
   if(native_set_manager(&request))std::exit(5);
#endif
  }
#ifdef RT_REFERENCE_RACING
  return request.response;
#else
  read();
#ifdef RT_REFERENCE_HANDOVER
  failures+=data.runtime_before!=runtime.current+1 || data.runtime_after!=runtime.current+1;
  runtime.leave(data.runtime_continuation);
#endif
  return data.result;
#endif
 };
 auto invoke=[&](unsigned operation,unsigned index=0,unsigned active=0,ebpfos_u64 expected=0,unsigned from=0,unsigned to=0){auto result=private_command(operation,index,active,expected,from,to);read();return result;};
 unsigned loads=0,closes=0,rejections=0,publications=0,outer_calls=0,refusals=0,reused=0;
 auto expect=[&](long long actual,long long required,const char *label){if(actual!=required){fprintf(stderr,"%s: %lld expected %lld\n",label,actual,required);++failures;}};
#ifdef RT_REFERENCE_LAYOUT
 ebpfos_link_contract contracts[2];for(unsigned v=1;v<=2;++v){std::ifstream contract("/contract"+std::to_string(v)+".bin",std::ios::binary);contract.read((char *)&contracts[v-1],sizeof(data.contract));if(!contract)return 6;}data.contract=contracts[0];
#else
 std::ifstream contract("/contract.bin",std::ios::binary);contract.read((char *)&data.contract,sizeof(data.contract));if(!contract)return 6;
#endif
 rt_set_binding(&data)->closed=1;write();
 std::ofstream sets("/output/sets.csv"),states("/output/state.csv"),programs("/output/programs.csv"),times("/output/timings.csv");
 sets<<"trial,event,generation,binding,closed,incarnation,owner,candidate,expected,loaded,state,error,active,active_expected,active_loaded,active_state,member0,ordinal0,member1,ordinal1,active0,active1,slot0,holder0,slot1,holder1"
#ifdef RT_REFERENCE_CONCURRENT
  ",slot2,holder2"
#endif
  "\n";
#ifdef RT_REFERENCE_LAYOUT
 states<<"trial,event,complete_owned_storage\n";
#else
 states<<"trial,event,complete_mm_storage\n";
#endif
 programs<<"trial,event,entry,variant,fd,program_id,btf_id,instructions,jit_bytes,functions,submitted_instructions,submitted_functions\n";
 times<<"trial,failed_preparation_ns,complete_preparation_ns,publication_ns,closed_to_publication_ns,retirement_ns,ordinary_entry_ns\n";
 auto observe=[&](unsigned trial,const char *event){read();auto &s=(*rt_set_candidate(&data));sets<<trial<<','<<event<<','<<rt_set_inventory(&data)->generation<<','<<rt_set_binding(&data)->code_version<<','<<rt_set_binding(&data)->closed<<','<<rt_set_binding(&data)->incarnation<<','<<data.loader.owner.next_handle<<','<<s.handle<<','<<s.expected<<','<<s.loaded<<','<<s.state<<','<<s.error<<','<<rt_set_active(&data)->handle<<','<<rt_set_active(&data)->expected<<','<<rt_set_active(&data)->loaded<<','<<rt_set_active(&data)->state;
  for(auto &m:data.members)sets<<','<<m.program.handle<<','<<m.ordinal;for(auto &m:data.active_members)sets<<','<<m.program.handle;
  for(auto &slot:data.slots)sets<<','<<slot.record.code_version<<','<<slot.record.holders;sets<<'\n';sets.flush();};
 bpf_object *active_object=nullptr,*candidate=nullptr;Blob active_owned,active_hold,candidate_owned,candidate_hold;
 unsigned active_variant=0;int active_fds[2]={-1,-1};ebpfos_u64 discarded_handle=0;int discarded_fd=-1;
#ifdef RT_REFERENCE_LAYOUT
 auto extent=[](unsigned v){return (unsigned)(v==1?sizeof(pcpu_block_md):sizeof(pcpu_block_md_v2));};
#ifdef RT_REFERENCE_PERCPU
 auto storage=[&](unsigned v){std::vector<unsigned char> bytes(RT_PCPU_CPUS*extent(v));unsigned key=0;if(compiled){if(bpf_map_lookup_elem(percpu_fds[v-1],&key,bytes.data()))std::exit(3);}else memcpy(bytes.data(),v==1?(const void *)rt_pcpu_old:(const void *)rt_pcpu_new,bytes.size());return bytes;};
 expect(invoke(RT_SET_PCPU_INITIALIZE),0,"initialize all actual CPU records");
 unsigned partial_copy_refusals=0,copy_order_refusals=0,source_cpu_checks=0;
 std::ofstream cpu_calls("/output/cpu-calls.csv");cpu_calls<<"ordinal,variant,entry,expected_cpu,actual_cpu,complete_before,complete_after,other_cpus_unchanged\n";
#else
 auto storage=[&](unsigned v){std::vector<unsigned char> bytes(extent(v));if(compiled)layout_memory[v-1].read(bytes.data(),bytes.size());else memcpy(bytes.data(),v==1?(const void *)&native_reference_owned:(const void *)&native_reference_owned_v2,bytes.size());return bytes;};
#endif
 unsigned cancelled=0,reverse_refusals=0,stale_migrations=0;
 std::ofstream copy_times("/output/copy-timings.csv");copy_times<<"trial,begin_ns,copy_ns,publish_ns\n";
 std::ofstream migrations("/output/migrations.csv");migrations<<"trial,event,generation,binding,closed,token,retiring,selected,expected,completed,phase,error,candidate,state,loaded,old_storage,new_storage,transaction_storage\n";
 auto observe_migration=[&](unsigned trial,const char *event){read();auto &c=data.migration.transaction.cursor;auto &s=data.candidate_registration.set;
  migrations<<trial<<','<<event<<','<<data.domain.inventory.generation<<','<<data.domain.binding.code_version<<','<<data.domain.binding.closed<<','<<c.token<<','<<c.retiring_version<<','<<c.selected_version<<','<<c.expected<<','<<c.completed<<','<<c.phase<<','<<c.error<<','<<s.handle<<','<<s.state<<','<<s.loaded;
  auto hex=[&](const void *pointer,unsigned count){auto *bytes=(const unsigned char *)pointer;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<count;++i)migrations<<digits[bytes[i]>>4]<<digits[bytes[i]&15];};
  for(unsigned v=1;v<=2;++v){auto bytes=storage(v);migrations<<',';hex(bytes.data(),bytes.size());}migrations<<',';hex(&data.migration,sizeof(data.migration));migrations<<'\n';migrations.flush();};
#ifdef RT_REFERENCE_PERCPU
 auto copy_all=[&](ebpfos_u64 token,unsigned variant,unsigned first_cpu=0){
  for(unsigned cpu=first_cpu;cpu<RT_PCPU_CPUS;++cpu){
   expect(invoke(RT_SET_MIG_COPY,0,0,token,variant,cpu),0,"copy actual CPU record");
   if(cpu+1<RT_PCPU_CPUS){expect(invoke(RT_SET_MIG_PUBLISH,0,0,token),-EAGAIN,"CPU prefix cannot publish any entry");++partial_copy_refusals;}
  }
 };
#endif
 auto snapshot=[&](unsigned trial,const char *event,Blob &){auto bytes=storage(active_variant?active_variant:1);states<<trial<<','<<event<<',';static const char digits[]="0123456789abcdef";for(auto byte:bytes)states<<digits[byte>>4]<<digits[byte&15];states<<'\n';states.flush();return bytes;};
#else
 unsigned extent=rt_vm_reference_extent();
 auto snapshot=[&](unsigned trial,const char *event,Blob &owned){std::vector<unsigned char> bytes(extent);if(compiled)owned.read(bytes.data(),extent);else rt_vm_reference_snapshot(bytes.data());states<<trial<<','<<event<<',';static const char digits[]="0123456789abcdef";for(auto byte:bytes)states<<digits[byte>>4]<<digits[byte&15];states<<'\n';states.flush();return bytes;};
#endif
 auto prepare=[&](unsigned variant){candidate=bpf_object__open_file(variant==1?"/component1.o":"/component2.o",nullptr);if(libbpf_get_error(candidate))std::exit(7);
#ifdef RT_REFERENCE_LAYOUT
#ifdef RT_REFERENCE_PERCPU
  const char *section=variant==1?"rt_pcpu_old":"rt_pcpu_new";
#else
  const char *section=variant==1?".data.layout.old":".data.layout.new";
#endif
auto *map=bpf_object__find_map_by_name(candidate,section);
#else
  auto *map=bpf_object__find_map_by_name(candidate,".data.vmowned");
#endif
  auto *hold=bpf_object__find_map_by_name(candidate,".data.reference");if(!map || !hold)std::exit(7);
#ifdef RT_REFERENCE_LAYOUT
  if(compiled && bpf_map__reuse_fd(map,
#ifdef RT_REFERENCE_PERCPU
   percpu_fds[variant-1]
#else
   layout_memory[variant-1].fd
#endif
   ))std::exit(7);
  if(active_object && bpf_map__reuse_fd(hold,active_hold.fd))std::exit(7);
#else
  if(active_object && (bpf_map__reuse_fd(map,active_owned.fd) || bpf_map__reuse_fd(hold,active_hold.fd)))std::exit(7);
#endif
  if(bpf_object__prepare(candidate))std::exit(7);
#ifdef RT_REFERENCE_LAYOUT
#ifndef RT_REFERENCE_PERCPU
  candidate_owned.locate(candidate,map,section,variant==1?"rt_reference_owned":"rt_reference_owned_v2",extent(variant));
#endif
  read();data.contract=contracts[variant-1];write();
#else
  candidate_owned.locate(candidate,map,".data.vmowned","rt_vm_reference_owned",extent);
#endif
  candidate_hold.locate(candidate,hold,".data.reference","rt_reference_hold",sizeof(rt_reference_hold));
  unsigned entries=0;bpf_program *program;bpf_object__for_each_program(program,candidate)++entries;if(entries!=2){fprintf(stderr,"entries %u\n",entries);std::exit(7);}
  expect(invoke(RT_SET_BEGIN),0,"begin complete entry list");
 };
 std::vector<char> child_log(4<<20);
 auto load=[&](unsigned trial,unsigned entry,unsigned variant,bool corrupt){
  auto *program=bpf_object__find_program_by_name(candidate,entry?"rt_entry_b":"rt_entry_a");if(!program)std::exit(7);read();
  data.description={(unsigned)bpf_program__type(program),bpf_program__flags(program)|BPF_F_SLEEPABLE,(unsigned)bpf_program__insn_cnt(program),(unsigned)btf__fd(bpf_object__btf(candidate)),bpf_program__func_info_cnt(program),(unsigned)child_log.size(),2,(unsigned long long)child_log.data()};
  if(data.description.instructions>RT_SET_INSTRUCTIONS || data.description.functions>32)std::exit(7);
  memcpy(data.instructions,bpf_program__insns(program),data.description.instructions*sizeof(bpf_insn));memcpy(data.functions,bpf_program__func_info(program),data.description.functions*sizeof(bpf_func_info));
  if(corrupt)data.instructions[0].code=0xff;memset(child_log.data(),0,child_log.size());write();
  auto result=invoke(RT_SET_LOAD,entry);std::ofstream("/output/entry-"+std::to_string(trial)+"-"+std::to_string(entry)+(corrupt?"-rejected":"-loaded-"+std::to_string(loads))+".log")<<child_log.data();
  if(corrupt){expect(result,-EINVAL,"second entry verifier rejection");++rejections;return;}
  expect(result,0,"entry stock load");if(result)std::exit(8);++loads;auto &m=data.members[entry];bpf_prog_info info={};unsigned size=sizeof(info);if(bpf_prog_get_info_by_fd(m.program.fd,&info,&size))std::exit(8);
  programs<<trial<<",loaded,"<<entry<<','<<variant<<','<<m.program.fd<<','<<info.id<<','<<info.btf_id<<','<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<info.nr_func_info<<','<<data.description.instructions<<','<<data.description.functions<<'\n';
 };
#ifdef RT_SET_EFFECTS
 unsigned partial_rollbacks=0,inverse_refusals=0,removed_journals=0,repeated_removals=0,target_checks=0,residual_targets=0;
 std::ofstream effects("/output/effects.csv");effects<<"trial,event,binding,closed,candidate,state0,applied0,active,state1,applied1,owner0,target0,inc0,owner1,target1,inc1,member0,member1,complete_registration_storage\n";
 auto observe_effects=[&](unsigned trial,const char *event){read();auto &a=data.candidate_registration;auto &b=data.active_registration;
  effects<<trial<<','<<event<<','<<data.domain.binding.code_version<<','<<data.domain.binding.closed<<','<<a.set.handle<<','<<a.ledger.state<<','<<a.ledger.applied<<','<<b.set.handle<<','<<b.ledger.state<<','<<b.ledger.applied;
  for(unsigned i=0;i<2;++i){auto &cell=(*rt_set_registry(&data)).cells[i];effects<<','<<cell.owner<<','<<cell.target<<','<<cell.incarnation;}
  effects<<','<<data.active_members[0].program.handle<<','<<data.active_members[1].program.handle<<',';
  auto hex=[&](const void *pointer,unsigned count){auto *bytes=(const unsigned char *)pointer;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<count;++i)effects<<digits[bytes[i]>>4]<<digits[bytes[i]&15];};
  hex(&(*rt_set_registry(&data)),sizeof((*rt_set_registry(&data))));hex(&a,sizeof(a));hex(&b,sizeof(b));effects<<'\n';effects.flush();};
 auto prepare_ledger=[&](){expect(invoke(RT_SET_LEDGER_PREPARE),0,"record both admitted entry targets");};
 auto check_targets=[&](){read();for(unsigned i=0;i<2;++i){auto &cell=(*rt_set_registry(&data)).cells[i];failures+=cell.owner!=data.domain.binding.code_version || cell.target!=data.active_members[i].program.handle || cell.incarnation!=data.domain.binding.incarnation;}++target_checks;};
#endif
 auto close_member=[&](unsigned entry,unsigned active,ebpfos_u64 handle,bool raw=false){int fd=active?data.active_members[entry].program.fd:data.members[entry].program.fd;expect(invoke(RT_SET_CLOSE,entry,active,handle,raw),0,"close owned entry");++closes;errno=0;failures+=fcntl(fd,F_GETFD)>=0 || errno!=EBADF;};
#ifdef RT_REFERENCE_CONCURRENT
 std::mutex source_observations;
#endif
 auto source=[&](unsigned variant,unsigned entry,int fd,rt_reference_call &request,unsigned cpu=0){int error;
#ifdef RT_REFERENCE_PERCPU
  cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET(cpu,&affinity);if(pthread_setaffinity_np(pthread_self(),sizeof(affinity),&affinity))std::exit(18);
  auto before=storage(variant);
#else
  (void)cpu;
#endif
  if(compiled){bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&request;run.ctx_size_in=sizeof(request);error=bpf_prog_test_run_opts(fd,&run);if(!error)error=(int)run.retval;}
  else error=variant==1?(entry?native_entry_b_1(&request):native_entry_a_1(&request)):(entry?native_entry_b_2(&request):native_entry_a_2(&request));
#ifdef RT_REFERENCE_CONCURRENT
  std::lock_guard<std::mutex> lock(source_observations);
#endif
  if(error){fprintf(stderr,"source error %d\n",error);++failures;}failures+=request.before!=variant || request.after!=variant;++outer_calls;
#ifdef RT_REFERENCE_PERCPU
  auto after=storage(variant);bool preserved=true;unsigned width=extent(variant);
  for(unsigned i=0;i<RT_PCPU_CPUS;++i)if(i!=cpu)preserved&=!memcmp(before.data()+i*width,after.data()+i*width,width);
#ifdef RT_REFERENCE_CONCURRENT
  // Another retained source pointer may legitimately change its own cell.
  failures+=request.cpu!=cpu || (!request.hold && !preserved);
  failures+=memcmp(&request.block,after.data()+cpu*width+(variant==2?8:0),sizeof(request.block))!=0;
#else
  failures+=request.cpu!=cpu || !preserved;
#endif
  ++source_cpu_checks;
  cpu_calls<<outer_calls<<','<<variant<<','<<entry<<','<<cpu<<','<<request.cpu<<',';
  auto hex=[&](const std::vector<unsigned char> &b){static const char digits[]="0123456789abcdef";for(auto x:b)cpu_calls<<digits[x>>4]<<digits[x&15];};
  hex(before);cpu_calls<<',';hex(after);cpu_calls<<','<<preserved<<'\n';cpu_calls.flush();
#endif
 };
#ifdef RT_REFERENCE_ARRIVALS
 unsigned accepted=0,completed_operations=0,occupied_refusals=0,stale_entries=0,stale_completions=0,deferred=0,parked=0;
 ebpfos_u64 acceptance[RT_SET_ACTORS]={},claimant[RT_SET_ACTORS]={},previous_acceptance[RT_SET_ACTORS]={},previous_claimant[RT_SET_ACTORS]={},operation[RT_SET_ACTORS]={};
 unsigned first[RT_SET_ACTORS]={},second[RT_SET_ACTORS]={};
 std::ofstream arrivals("/output/arrivals.csv"),operations("/output/operations.csv");
 arrivals<<"trial,event,index,expected_operation,expected_first,expected_second,operation,first,second,acceptance,claimant,state,binding,closed,slot_version,holders,slot_incarnation,source_calls,complete_record\n";
 operations<<"trial,operation,index,entry,variant,first,second,acceptance,claimant,source_calls,complete_returned_value\n";
 auto observe_arrival=[&](unsigned trial,const char *event,unsigned index){read();auto &record=data.arrivals[index];auto &slot=data.slots[index];
  arrivals<<trial<<','<<event<<','<<index<<','<<operation[index]<<','<<first[index]<<','<<second[index]<<','<<record.operation<<','<<record.arguments.first<<','<<record.arguments.second<<','<<record.acceptance<<','<<record.claimant<<','<<record.state<<','<<rt_set_binding(&data)->code_version<<','<<rt_set_binding(&data)->closed<<','<<slot.record.code_version<<','<<slot.record.holders<<','<<slot.incarnation<<','<<outer_calls*2<<',';
  auto *bytes=(const unsigned char *)&record;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<sizeof(record);++i)arrivals<<digits[bytes[i]>>4]<<digits[bytes[i]&15];arrivals<<'\n';arrivals.flush();
  failures+=record.operation!=operation[index] || record.arguments.first!=first[index] || record.arguments.second!=second[index];};
 auto accept_operation=[&](unsigned trial,unsigned index,ebpfos_u64 number,unsigned begin,unsigned end){
#ifdef RT_REFERENCE_PERCPU
  unsigned cpu=
#ifdef RT_REFERENCE_CONCURRENT
   number>=3000?(number-3000+1)%RT_PCPU_CPUS:
#endif
   number>=2000?(number-2001)%RT_PCPU_CPUS:((number-1000)/3+(number-1000)%3)%RT_PCPU_CPUS;
  number|=(ebpfos_u64)cpu<<32; // Stable operation context, never an encoded pointer.
#endif
  previous_acceptance[index]=acceptance[index];previous_claimant[index]=claimant[index];operation[index]=number;first[index]=begin;second[index]=end;
  auto result=invoke(RT_SET_ARRIVAL_ACCEPT,index,0,number,begin,end);if(result<=0)std::exit(15);acceptance[index]=result;++accepted;
  failures+=data.arrivals[index].acceptance!=acceptance[index] || data.arrivals[index].state!=EBPFOS_ARRIVAL_WAITING;
  auto conserved=data.arrivals[index];expect(invoke(RT_SET_ARRIVAL_ACCEPT,index,0,number+10000,begin+1,end+1),-EBUSY,"occupied input refuses");++occupied_refusals;
  failures+=memcmp(&conserved,&data.arrivals[index],sizeof(conserved))!=0;observe_arrival(trial,"accepted",index);};
 auto stale_operation=[&](unsigned trial,unsigned index){auto conserved=data.arrivals[index];auto slot=data.slots[index];unsigned source_count=outer_calls;
  if(previous_acceptance[index]){expect(invoke(RT_SET_ARRIVAL_BEGIN,index,0,previous_acceptance[index]),-ESTALE,"delayed old acceptance refuses");++stale_entries;}
  if(previous_claimant[index]){expect(invoke(RT_SET_ARRIVAL_COMPLETE,index,0,previous_claimant[index]),-ESTALE,"delayed old completion refuses");++stale_completions;}
  failures+=memcmp(&conserved,&data.arrivals[index],sizeof(conserved))!=0 || memcmp(&slot,&data.slots[index],sizeof(slot))!=0 || source_count!=outer_calls;
  observe_arrival(trial,"stale_commands_preserved_input",index);};
#ifdef RT_REFERENCE_CLAIMS
 unsigned claim_pairs=0,claim_winners=0,claim_busy=0;
 std::ofstream claim_attempts("/output/claim-attempts.csv"),claim_states("/output/claim-states.csv");
 claim_attempts<<"trial,actor,operation,acceptance,result,attempts\n";
 claim_states<<"trial,operation,acceptance,binding,generation_before,generation_after,incarnation_before,incarnation_after,holders,source_calls_before,source_calls_after,record_before,record_after,slot_before,slot_after\n";
 auto race_claim=[&](unsigned trial,unsigned index){
  auto before=data.arrivals[index];auto slot=data.slots[index];auto generation=rt_set_inventory(&data)->generation;unsigned source_before=outer_calls;
  std::atomic<unsigned> ready{0};std::atomic<bool> go{false};long long answers[2]={};unsigned attempts[2]={};
  auto contender=[&](unsigned actor){
   cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET((trial+actor)%RT_PCPU_CPUS,&affinity);
   if(pthread_setaffinity_np(pthread_self(),sizeof(affinity),&affinity))std::exit(18);
   ready.fetch_add(1);while(!go.load())std::this_thread::yield();
   auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(3);
   do{answers[actor]=private_command(RT_SET_ARRIVAL_BEGIN,index,0,acceptance[index]);++attempts[actor];
    if(answers[actor]!=-EAGAIN)break;std::this_thread::yield();
   }while(std::chrono::steady_clock::now()<deadline);
  };
  std::thread threads[2]={std::thread(contender,0),std::thread(contender,1)};
  auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(3);
  while(ready.load()!=2 && std::chrono::steady_clock::now()<deadline)std::this_thread::yield();
  if(ready.load()!=2)std::exit(19);go=true;threads[0].join();threads[1].join();read();
  unsigned winners=(answers[0]>0)+(answers[1]>0),busy=(answers[0]==-EBUSY)+(answers[1]==-EBUSY);
  if(winners!=1 || busy!=1)std::exit(19);++claim_pairs;claim_winners+=winners;claim_busy+=busy;
  long long result=answers[0]>0?answers[0]:answers[1];
  auto expected=before;expected.claimant=result;expected.state=EBPFOS_ARRIVAL_CLAIMED;
  failures+=memcmp(&expected,&data.arrivals[index],sizeof(expected))!=0 || rt_set_inventory(&data)->generation!=generation+4 ||
   (ebpfos_u64)result!=generation+1 ||
   data.slots[index].incarnation!=(ebpfos_u64)result || data.slots[index].incarnation<=slot.incarnation ||
   data.slots[index].record.holders!=EBPFOS_PENDING_ENTRY || data.slots[index].record.kind!=EBPFOS_TASK_SEGMENT ||
   data.slots[index].record.code_version!=rt_set_binding(&data)->code_version || source_before!=outer_calls;
  for(unsigned actor=0;actor<2;++actor)claim_attempts<<trial<<','<<actor<<','<<operation[index]<<','<<acceptance[index]<<','<<answers[actor]<<','<<attempts[actor]<<'\n';
  claim_attempts.flush();
  claim_states<<trial<<','<<operation[index]<<','<<acceptance[index]<<','<<rt_set_binding(&data)->code_version<<','<<generation<<','<<rt_set_inventory(&data)->generation<<','<<slot.incarnation<<','<<data.slots[index].incarnation<<','<<data.slots[index].record.holders<<','<<source_before*2<<','<<outer_calls*2;
  auto hex=[&](const void *pointer,unsigned size){claim_states<<',';auto *bytes=(const unsigned char *)pointer;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<size;++i)claim_states<<digits[bytes[i]>>4]<<digits[bytes[i]&15];};
  hex(&before,sizeof(before));hex(&data.arrivals[index],sizeof(before));hex(&slot,sizeof(slot));hex(&data.slots[index],sizeof(slot));claim_states<<'\n';claim_states.flush();
  return result;
 };
#endif
#ifdef RT_REFERENCE_ABORT_COMMAND
 unsigned abort_trials=0,abort_refusals=0,abort_publish_refusals=0,abort_restart_refusals=0;
 std::ofstream abort_commands("/output/abort-commands.csv");
 abort_commands<<"trial,event,old_token,new_token,result,generation,binding,closed,phase,error,completed,journal_state,journal_applied,candidate_state,complete_transaction,complete_arrivals,old_storage,new_storage\n";
 auto observe_abort=[&](unsigned trial,const char *event,ebpfos_u64 old_token,ebpfos_u64 new_token,long long result){read();
  auto &transaction=data.migration.transaction;
  abort_commands<<trial<<','<<event<<','<<old_token<<','<<new_token<<','<<result<<','<<rt_set_inventory(&data)->generation<<','<<rt_set_binding(&data)->code_version<<','<<rt_set_binding(&data)->closed<<','<<transaction.cursor.phase<<','<<transaction.cursor.error<<','<<transaction.cursor.completed<<','<<transaction.journal.state<<','<<transaction.journal.applied<<','<<rt_set_candidate(&data)->state;
  auto hex=[&](const void *pointer,unsigned size){abort_commands<<',';auto *bytes=(const unsigned char *)pointer;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<size;++i)abort_commands<<digits[bytes[i]>>4]<<digits[bytes[i]&15];};
  hex(&transaction,sizeof(transaction));hex(data.arrivals,sizeof(data.arrivals));
  for(unsigned v=1;v<=2;++v){auto bytes=storage(v);hex(bytes.data(),bytes.size());}
  abort_commands<<'\n';abort_commands.flush();
 };
 auto abort_owned=[&](unsigned trial,ebpfos_u64 token)->long long{
  Blob memory;struct rt_abort_hold control={};control.armed=token;
  if(compiled){
   bpf_map *map=
#ifdef RT_REFERENCE_HANDOVER
    runtime.map(4);
#else
    bpf_object__find_map_by_name(manager,".data.mig.hold");
#endif
   memory.locate(manager,map,".data.mig.hold","rt_abort_hold",sizeof(control));memory.write(&control,sizeof(control));
  }else{native_abort_hold.armed=token;native_abort_hold.entered=0;native_abort_hold.stop=0;native_abort_hold.timed_out=0;}
#ifdef RT_REFERENCE_HANDOVER
  auto runtime_segment=runtime.invoke(RT_RUNTIME_ENTER,1);if(runtime_segment<=0)std::exit(21);
  runtime.expect(runtime.invoke(RT_RUNTIME_CHANGE,1,runtime_segment,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"abort call retains actual runtime");
#endif
  int held_fd=manager_fd;std::atomic<bool> returned{false};std::atomic<long long> held_result{0};
  rt_entry_set_request request={};request.operation=RT_SET_MIG_ABORT;request.expected=token;
#ifdef RT_REFERENCE_HANDOVER
  unsigned held_variant=runtime.current;
#endif
  std::thread worker([&](){
   cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET((trial+3)%RT_PCPU_CPUS,&affinity);if(pthread_setaffinity_np(pthread_self(),sizeof(affinity),&affinity))std::exit(18);
   int error=0;
   if(compiled){bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&request;run.ctx_size_in=sizeof(request);
    error=bpf_prog_test_run_opts(held_fd,&run);if(!error)error=run.retval;
   }else{
#ifdef RT_REFERENCE_HANDOVER
    error=held_variant?native_set_manager_2(&request):native_set_manager(&request);
#else
    error=native_set_manager(&request);
#endif
   }
   if(error){fprintf(stderr,"held abort entry error %d\n",error);++failures;}
#ifdef RT_REFERENCE_RACING
   held_result=request.response;
#else
   // The contender has returned before this held call is released.
   if(compiled){struct rt_entry_set_data final={};manager_memory.read(&final,sizeof(final));held_result=final.result;}
   else held_result=native_set_data.result;
#endif
   returned=true;
  });
  auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(3);
  do{if(compiled)memory.read(&control,sizeof(control));else control.entered=__sync_val_compare_and_swap(&native_abort_hold.entered,0,0);
   if(control.entered)break;std::this_thread::yield();}while(std::chrono::steady_clock::now()<deadline && !returned);
  if(!control.entered || returned)std::exit(21);
  observe_abort(trial,"first_held",token,0,0);auto before=data.migration.transaction;
  auto second=invoke(RT_SET_MIG_ABORT,0,0,token);
#ifdef RT_UNSAFE_ABORT_COMMAND
  expect(second,-EIO,"old second abort releases the transaction");failures+=data.migration.transaction.cursor.token!=before.cursor.token;observe_abort(trial,"second_completed",token,0,second);
  prepare_ledger();expect(invoke(RT_SET_SCAN,0,0,rt_set_binding(&data)->code_version),0,"new zero after second abort");
  auto successor=invoke(RT_SET_MIG_BEGIN);if(successor<=0)std::exit(21);observe_abort(trial,"new_transaction_started",token,successor,successor);
#else
  expect(second,-EBUSY,"another abort cannot steal command ownership");++abort_refusals;
  failures+=memcmp(&before,&data.migration.transaction,sizeof(before));observe_abort(trial,"second_refused",token,0,second);
  auto publishing=invoke(RT_SET_MIG_PUBLISH,0,0,token);expect(publishing,-EBUSY,"publish refuses an owned abort command");++abort_publish_refusals;
  failures+=memcmp(&before,&data.migration.transaction,sizeof(before));observe_abort(trial,"publish_refused",token,0,publishing);
  auto restart=invoke(RT_SET_MIG_BEGIN);expect(restart,-EAGAIN,"an in-flight abort cannot reuse the candidate");++abort_restart_refusals;
  failures+=memcmp(&before,&data.migration.transaction,sizeof(before));observe_abort(trial,"restart_refused",token,0,restart);
#endif
  if(compiled){memory.read(&control,sizeof(control));control.stop=1;memory.write(&control,sizeof(control));}
  else __sync_lock_test_and_set(&native_abort_hold.stop,1);
  worker.join();read();if(compiled)memory.read(&control,sizeof(control));else control.timed_out=__sync_val_compare_and_swap(&native_abort_hold.timed_out,0,0);
  expect(held_result,-EIO,"held abort completes its own request");failures+=control.timed_out;
#ifdef RT_REFERENCE_HANDOVER
  runtime.expect(runtime.invoke(RT_RUNTIME_CHANGE,1,runtime_segment,EBPFOS_EXECUTING,0),0,"completed abort releases actual runtime call");
#endif
#ifdef RT_UNSAFE_ABORT_COMMAND
  observe_abort(trial,"old_call_aborted_successor",token,successor,held_result);
  failures+=data.migration.transaction.cursor.token!=(ebpfos_u64)successor || successor<=(long long)token || data.migration.transaction.cursor.phase!=EBPFOS_MIGRATION_ABORTED || (rt_set_inventory(&data)->generation&1);
  std::ofstream("/output/abort-counterexample.csv")<<"old_token,new_token,second_abort,old_return,new_phase,new_generation_odd,failures\n"<<token<<','<<successor<<','<<second<<','<<held_result<<','<<data.migration.transaction.cursor.phase<<','<<(rt_set_inventory(&data)->generation&1)<<','<<failures<<'\n';
  std::exit(failures?22:12);
#else
  failures+=data.migration.transaction.cursor.token!=token || data.migration.transaction.cursor.phase!=EBPFOS_MIGRATION_ABORTED || rt_set_inventory(&data)->generation!=token+1;
  observe_abort(trial,"first_finished",token,0,held_result);++abort_trials;return held_result.load();
#endif
 };
#endif
#ifdef RT_REFERENCE_COPY_COMMAND
 unsigned copy_trials=0,copy_abort_refusals=0,copy_publish_refusals=0,copy_copy_refusals=0,copy_restart_refusals=0,copy_replay_refusals=0;
 std::ofstream copy_commands("/output/copy-commands.csv");
 copy_commands<<"trial,event,old_token,new_token,result,generation,binding,closed,phase,error,completed,journal_state,journal_applied,candidate_state,complete_transaction,complete_arrivals,old_storage,new_storage\n";
 auto observe_copy=[&](unsigned trial,const char *event,ebpfos_u64 old_token,ebpfos_u64 new_token,long long result){read();
  auto &transaction=data.migration.transaction;
  copy_commands<<trial<<','<<event<<','<<old_token<<','<<new_token<<','<<result<<','<<rt_set_inventory(&data)->generation<<','<<rt_set_binding(&data)->code_version<<','<<rt_set_binding(&data)->closed<<','<<transaction.cursor.phase<<','<<transaction.cursor.error<<','<<transaction.cursor.completed<<','<<transaction.journal.state<<','<<transaction.journal.applied<<','<<rt_set_candidate(&data)->state;
  auto hex=[&](const void *pointer,unsigned size){copy_commands<<',';auto *bytes=(const unsigned char *)pointer;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<size;++i)copy_commands<<digits[bytes[i]>>4]<<digits[bytes[i]&15];};
  hex(&transaction,sizeof(transaction));hex(data.arrivals,sizeof(data.arrivals));
  for(unsigned v=1;v<=2;++v){auto bytes=storage(v);hex(bytes.data(),bytes.size());}
  copy_commands<<'\n';copy_commands.flush();
 };
 auto copy_owned=[&](unsigned trial,ebpfos_u64 token,unsigned next){
  Blob memory;struct rt_abort_hold control={};control.armed=token;
  if(compiled){
   bpf_map *map=
#ifdef RT_REFERENCE_HANDOVER
    runtime.map(4);
#else
    bpf_object__find_map_by_name(manager,".data.mig.hold");
#endif
   memory.locate(manager,map,".data.mig.hold","rt_abort_hold",sizeof(control));memory.write(&control,sizeof(control));
  }else{native_abort_hold.armed=token;native_abort_hold.entered=0;native_abort_hold.stop=0;native_abort_hold.timed_out=0;}
#ifdef RT_REFERENCE_HANDOVER
  auto runtime_segment=runtime.invoke(RT_RUNTIME_ENTER,1);if(runtime_segment<=0)std::exit(21);
  runtime.expect(runtime.invoke(RT_RUNTIME_CHANGE,1,runtime_segment,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"copy call retains actual runtime");
  unsigned held_variant=runtime.current;
#endif
  int held_fd=manager_fd;std::atomic<bool> returned{false};std::atomic<long long> held_result{0};
  rt_entry_set_request request={};request.operation=RT_SET_MIG_COPY;request.expected=token;request.to=1;request.from=next;
  std::thread worker([&](){
   cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET((trial+3)%RT_PCPU_CPUS,&affinity);if(pthread_setaffinity_np(pthread_self(),sizeof(affinity),&affinity))std::exit(18);
   int error=0;
   if(compiled){bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&request;run.ctx_size_in=sizeof(request);
    error=bpf_prog_test_run_opts(held_fd,&run);if(!error)error=run.retval;
   }else{
#ifdef RT_REFERENCE_HANDOVER
    error=held_variant?native_set_manager_2(&request):native_set_manager(&request);
#else
    error=native_set_manager(&request);
#endif
   }
   if(error){fprintf(stderr,"held copy entry error %d\n",error);++failures;}
#ifdef RT_REFERENCE_RACING
   held_result=request.response;
#else
   if(compiled){struct rt_entry_set_data final={};manager_memory.read(&final,sizeof(final));held_result=final.result;}
   else held_result=native_set_data.result;
#endif
   returned=true;
  });
  auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(3);
  do{if(compiled)memory.read(&control,sizeof(control));else control.entered=__sync_val_compare_and_swap(&native_abort_hold.entered,0,0);
   if(control.entered)break;std::this_thread::yield();}while(std::chrono::steady_clock::now()<deadline && !returned);
  if(!control.entered || returned)std::exit(21);
  observe_copy(trial,"copy_held",token,0,0);auto before=data.migration.transaction;auto target_before=storage(next);
  failures+=before.cursor.completed!=1;
#ifdef RT_UNSAFE_COPY
  auto abort_result=invoke(RT_SET_MIG_ABORT,0,0,token);expect(abort_result,-EIO,"legacy copy lets abort finish before stores");
  observe_copy(trial,"abort_completed",token,0,abort_result);auto after_abort=data.migration.transaction;
#else
  auto abort_result=invoke(RT_SET_MIG_ABORT,0,0,token);expect(abort_result,-EBUSY,"abort cannot terminate in-flight stores");++copy_abort_refusals;
  failures+=memcmp(&before,&data.migration.transaction,sizeof(before));observe_copy(trial,"abort_refused",token,0,abort_result);
  auto publish_result=invoke(RT_SET_MIG_PUBLISH,0,0,token);expect(publish_result,-EBUSY,"publish cannot pass in-flight stores");++copy_publish_refusals;
  failures+=memcmp(&before,&data.migration.transaction,sizeof(before));observe_copy(trial,"publish_refused",token,0,publish_result);
  auto contender=invoke(RT_SET_MIG_COPY,0,0,token,next,1);expect(contender,-EBUSY,"another copy cannot share stores");++copy_copy_refusals;
  failures+=memcmp(&before,&data.migration.transaction,sizeof(before));observe_copy(trial,"copy_refused",token,0,contender);
  auto restart=invoke(RT_SET_MIG_BEGIN);expect(restart,-EAGAIN,"begin cannot reuse in-flight copy");++copy_restart_refusals;
  failures+=memcmp(&before,&data.migration.transaction,sizeof(before));observe_copy(trial,"restart_refused",token,0,restart);
#endif
  if(compiled){memory.read(&control,sizeof(control));control.stop=1;memory.write(&control,sizeof(control));}
  else __sync_lock_test_and_set(&native_abort_hold.stop,1);
  worker.join();read();if(compiled)memory.read(&control,sizeof(control));else control.timed_out=__sync_val_compare_and_swap(&native_abort_hold.timed_out,0,0);
  failures+=control.timed_out;
#ifdef RT_REFERENCE_HANDOVER
  runtime.expect(runtime.invoke(RT_RUNTIME_CHANGE,1,runtime_segment,EBPFOS_EXECUTING,0),0,"returned copy releases actual runtime");
#endif
#ifdef RT_UNSAFE_COPY
  expect(held_result,-ESTALE,"legacy advance refuses after stores already ran");
  bool late_store=storage(next)!=target_before;failures+=!late_store || memcmp(&after_abort,&data.migration.transaction,sizeof(after_abort));
  observe_copy(trial,"store_after_abort",token,0,held_result);
  std::ofstream("/output/copy-counterexample.csv")<<"token,abort_result,copy_result,post_abort_store,phase,completed,failures\n"<<token<<','<<abort_result<<','<<held_result<<','<<late_store<<','<<data.migration.transaction.cursor.phase<<','<<data.migration.transaction.cursor.completed<<','<<failures<<'\n';
  std::exit(failures?22:12);
#else
  expect(held_result,0,"held generated copy finishes once");failures+=data.migration.transaction.cursor.completed!=2 || data.migration.transaction.cursor.phase!=EBPFOS_MIGRATION_COPYING;
  observe_copy(trial,"copy_finished",token,0,held_result);
  auto done=data.migration.transaction;auto finished_storage=storage(next);
  auto replay=invoke(RT_SET_MIG_COPY,0,0,token,next,1);expect(replay,-EINVAL,"completed copy cannot replay stores");++copy_replay_refusals;
  failures+=memcmp(&done,&data.migration.transaction,sizeof(done)) || storage(next)!=finished_storage;
  observe_copy(trial,"replay_refused",token,0,replay);++copy_trials;
#endif
 };
#endif
#ifdef RT_REFERENCE_RETENTION
#ifdef RT_REFERENCE_HANDOVER
 ebpfos_u64 retention_pending=0;
#endif
 unsigned retention_aborts=0,retention_publications=0,retention_abort_refusals=0,retention_publish_refusals=0,retention_copy_refusals=0,retention_restart_refusals=0;
 std::ofstream retention_commands("/output/retention-commands.csv");
 retention_commands<<"trial,event,old_token,publishing,result,generation,binding,closed,phase,error,completed,journal_state,journal_applied,candidate_state,complete_transaction,complete_registration,complete_arrivals,old_storage,new_storage\n";
 auto observe_retention=[&](unsigned trial,const char *event,ebpfos_u64 old_token,bool publishing,long long result){read();
  auto &transaction=data.migration.transaction;
  retention_commands<<trial<<','<<event<<','<<old_token<<','<<publishing<<','<<result<<','<<rt_set_inventory(&data)->generation<<','<<rt_set_binding(&data)->code_version<<','<<rt_set_binding(&data)->closed<<','<<transaction.cursor.phase<<','<<transaction.cursor.error<<','<<transaction.cursor.completed<<','<<transaction.journal.state<<','<<transaction.journal.applied<<','<<rt_set_candidate(&data)->state;
  auto hex=[&](const void *pointer,unsigned size){retention_commands<<',';auto *bytes=(const unsigned char *)pointer;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<size;++i)retention_commands<<digits[bytes[i]>>4]<<digits[bytes[i]&15];};
  hex(&transaction,sizeof(transaction));hex(&data.candidate_registration,sizeof(data.candidate_registration));hex(data.arrivals,sizeof(data.arrivals));
  for(unsigned v=1;v<=2;++v){auto bytes=storage(v);hex(bytes.data(),bytes.size());}
  retention_commands<<'\n';retention_commands.flush();
 };
 auto retain_owned=[&](unsigned trial,ebpfos_u64 token,bool publishing)->long long{
  Blob memory;struct rt_abort_hold control={};control.armed=token;
  if(compiled){
   bpf_map *map=
#ifdef RT_REFERENCE_HANDOVER
    runtime.map(5);
#else
    bpf_object__find_map_by_name(manager,".data.mig.result");
#endif
   memory.locate(manager,map,".data.mig.result","rt_retention_hold",sizeof(control));memory.write(&control,sizeof(control));
  }else{native_retention_hold.armed=token;native_retention_hold.entered=0;native_retention_hold.stop=0;native_retention_hold.timed_out=0;}
#ifdef RT_REFERENCE_HANDOVER
  auto runtime_segment=retention_pending?static_cast<long long>(retention_pending):runtime.invoke(RT_RUNTIME_ENTER,1);retention_pending=0;if(runtime_segment<=0)std::exit(21);
  runtime.expect(runtime.invoke(RT_RUNTIME_CHANGE,1,runtime_segment,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"retention call retains actual runtime");
#endif
#ifdef RT_REFERENCE_HANDOVER
  runtime.observe(trial,publishing?"publication_retention_entry":"abort_retention_entry");
#endif
  int held_fd=manager_fd;std::atomic<bool> returned{false};std::atomic<long long> held_result{0};
  rt_entry_set_request request={};request.operation=publishing?RT_SET_MIG_PUBLISH:RT_SET_MIG_ABORT;request.expected=token;
#ifdef RT_REFERENCE_HANDOVER
  unsigned held_variant=runtime.current;
#endif
  std::thread worker([&](){
   cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET((trial+3)%RT_PCPU_CPUS,&affinity);if(pthread_setaffinity_np(pthread_self(),sizeof(affinity),&affinity))std::exit(18);
   int error=0;
   if(compiled){bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&request;run.ctx_size_in=sizeof(request);
    error=bpf_prog_test_run_opts(held_fd,&run);if(!error)error=run.retval;
   }else{
#ifdef RT_REFERENCE_HANDOVER
    error=held_variant?native_set_manager_2(&request):native_set_manager(&request);
#else
    error=native_set_manager(&request);
#endif
   }
   if(error){fprintf(stderr,"held retention entry error %d\n",error);++failures;}
#ifdef RT_REFERENCE_RACING
   held_result=request.response;
#else
   // The contender has returned before this held call is released.
   if(compiled){struct rt_entry_set_data final={};manager_memory.read(&final,sizeof(final));held_result=final.result;}
   else held_result=native_set_data.result;
#endif
   returned=true;
  });
  auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(3);
  do{if(compiled)memory.read(&control,sizeof(control));else control.entered=__sync_val_compare_and_swap(&native_retention_hold.entered,0,0);
   if(control.entered)break;std::this_thread::yield();}while(std::chrono::steady_clock::now()<deadline && !returned);
  if(!control.entered || returned)std::exit(21);
  observe_retention(trial,"retention_held",token,publishing,0);auto before=data.migration.transaction;
  auto before_registration=data.candidate_registration;
  auto second=invoke(RT_SET_MIG_ABORT,0,0,token);
#ifdef RT_UNSAFE_RETENTION
  expect(second,-ESTALE,"refused old abort still retains the terminal journal");observe_retention(trial,"peer_retained",token,false,second);
  prepare_ledger();expect(invoke(RT_SET_SCAN,0,0,rt_set_binding(&data)->code_version),0,"new scan after peer retention");
  auto successor=invoke(RT_SET_MIG_BEGIN);if(successor<=0)std::exit(21);observe_retention(trial,"new_transaction",successor,false,successor);
#else
  expect(second,-EBUSY,"peer abort cannot retain another command journal");++retention_abort_refusals;
  failures+=memcmp(&before,&data.migration.transaction,sizeof(before)) || memcmp(&before_registration,&data.candidate_registration,sizeof(before_registration));
  observe_retention(trial,"abort_refused",token,publishing,second);
  auto publish=invoke(RT_SET_MIG_PUBLISH,0,0,token);expect(publish,-EBUSY,"publication waits for retained journal");++retention_publish_refusals;
  observe_retention(trial,"publish_refused",token,publishing,publish);
  auto copy=invoke(RT_SET_MIG_COPY,0,0,token,2,2);expect(copy,-EBUSY,"copy waits for retained journal");++retention_copy_refusals;
  observe_retention(trial,"copy_refused",token,publishing,copy);
  auto restart=invoke(RT_SET_MIG_BEGIN);expect(restart,-EAGAIN,"begin waits for retained journal");++retention_restart_refusals;
  failures+=memcmp(&before,&data.migration.transaction,sizeof(before)) || memcmp(&before_registration,&data.candidate_registration,sizeof(before_registration));
  observe_retention(trial,"restart_refused",token,publishing,restart);
#endif
  if(compiled){memory.read(&control,sizeof(control));control.stop=1;memory.write(&control,sizeof(control));}
  else __sync_lock_test_and_set(&native_retention_hold.stop,1);
  worker.join();read();if(compiled)memory.read(&control,sizeof(control));else control.timed_out=__sync_val_compare_and_swap(&native_retention_hold.timed_out,0,0);
  failures+=control.timed_out;expect(held_result,publishing?0:-EIO,"original retention call returns its own result");
#ifdef RT_REFERENCE_HANDOVER
  runtime.expect(runtime.invoke(RT_RUNTIME_CHANGE,1,runtime_segment,EBPFOS_EXECUTING,0),0,"returned retention releases actual runtime");
  if(runtime.segment)expect(invoke(RT_SET_MIG_PUBLISH,0,0,token),-ESTALE,"waiting parent observes completed command and returns");
  runtime.observe(trial,publishing?"publication_retention_returned":"abort_retention_returned");
#endif
#ifdef RT_UNSAFE_RETENTION
  failures+=before.cursor.token!=token || before_registration.set.state!=EBPFOS_SET_MIGRATING;
  observe_retention(trial,"old_retention_overwrites_new",successor,false,held_result);
  auto new_copy=invoke(RT_SET_MIG_COPY,0,0,successor,2,0);expect(new_copy,-ESTALE,"new copy stranded by old registration write");
  std::ofstream("/output/retention-counterexample.csv")<<"old_token,new_token,old_result,phase,candidate_state,new_copy,writer_odd,failures\n"<<token<<','<<successor<<','<<held_result<<','<<data.migration.transaction.cursor.phase<<','<<data.candidate_registration.set.state<<','<<new_copy<<','<<(rt_set_inventory(&data)->generation&1)<<','<<failures<<'\n';
  std::exit(failures?22:12);
#else
  failures+=data.migration.transaction.cursor.token!=token || rt_set_inventory(&data)->generation!=token+1 ||
   memcmp(&data.candidate_registration.ledger,&data.migration.transaction.journal,sizeof(data.candidate_registration.ledger));
  observe_retention(trial,"retention_finished",token,publishing,held_result);
  if(publishing)++retention_publications;else ++retention_aborts;return held_result.load();
#endif
 };
#endif
 unsigned pending_completion_refusals=0,completion_pair_checks=0;
#ifdef RT_REFERENCE_PENDING_HANDOFF
#ifdef RT_REFERENCE_CLAIMS
 bool handoff_claim=false;
#endif
 unsigned pending_handoffs=0,pending_only_refusals=0,handoff_stale_refusals=0;
 ebpfos_u64 handoff_old_token=0,handoff_old_version=0;
 std::ofstream pending_handoff("/output/pending-handoff.csv");
 pending_handoff<<"trial,event,old_version,binding,closed,old_claimant,source_calls,scan_blockers,phase,record,slot,all_slots,old_storage,new_storage\n";
 auto observe_handoff=[&](unsigned trial,const char *event){read();
  pending_handoff<<trial<<','<<event<<','<<handoff_old_version<<','<<rt_set_binding(&data)->code_version<<','<<rt_set_binding(&data)->closed<<','<<handoff_old_token<<','<<outer_calls*2<<','<<data.scan.blockers<<','<<data.migration.transaction.cursor.phase;
  auto hex=[&](const void *pointer,unsigned size){pending_handoff<<',';auto *bytes=(const unsigned char *)pointer;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<size;++i)pending_handoff<<digits[bytes[i]>>4]<<digits[bytes[i]&15];};
  hex(&data.arrivals[0],sizeof(data.arrivals[0]));hex(&data.slots[0],sizeof(data.slots[0]));hex(data.slots,sizeof(data.slots));
  for(unsigned v=1;v<=2;++v){auto bytes=storage(v);hex(bytes.data(),bytes.size());}
  pending_handoff<<'\n';pending_handoff.flush();
 };
#endif
 auto begin_operation=[&](unsigned trial,unsigned index){stale_operation(trial,index);long long result=0;bool contended=false;
#ifdef RT_REFERENCE_CLAIMS
  unsigned sequence=operation[index]&0xffffffff;
  contended=index==0 && sequence==1001+trial*3;
#ifdef RT_REFERENCE_PENDING_HANDOFF
  contended=contended && handoff_claim;
#endif
  if(contended)result=race_claim(trial,index);
#endif
  if(!contended)result=invoke(RT_SET_ARRIVAL_BEGIN,index,0,acceptance[index]);
  if(result<=0)std::exit(15);claimant[index]=result;
  failures+=data.arrivals[index].state!=EBPFOS_ARRIVAL_CLAIMED || data.arrivals[index].claimant!=claimant[index] || data.slots[index].record.code_version!=rt_set_binding(&data)->code_version;
  auto conserved=data.arrivals[index];auto slot=data.slots[index];if(!contended)expect(invoke(RT_SET_ARRIVAL_BEGIN,index,0,acceptance[index]),-EBUSY,"claimed operation refuses duplicate entry");++occupied_refusals;
  failures+=memcmp(&conserved,&data.arrivals[index],sizeof(conserved))!=0 || memcmp(&slot,&data.slots[index],sizeof(slot))!=0;
#ifdef RT_BOUND_COMPLETION
  expect(invoke(RT_SET_ARRIVAL_COMPLETE,index,0,claimant[index]),-EBUSY,"pending source entry cannot complete input");++pending_completion_refusals;
  failures+=memcmp(&conserved,&data.arrivals[index],sizeof(conserved))!=0 || memcmp(&slot,&data.slots[index],sizeof(slot))!=0;
#endif
  observe_arrival(trial,"claimed_in_published_set",index);return data.slots[index].incarnation;};
#ifdef RT_REFERENCE_DEFER
 unsigned pending_deferrals=0,defer_races=0,executing_defer_refusals=0,completed_defer_refusals=0,stale_deferred_entries=0;
 std::ofstream defer_states("/output/defer-states.csv"),defer_attempts("/output/defer-attempts.csv");
 defer_states<<"trial,event,claimant,result,source_calls_before,source_calls_after,record_before,record_after,slot_before,slot_after\n";
 defer_attempts<<"trial,actor,claimant,result,attempts\n";
 auto record_defer=[&](unsigned trial,const char *event,ebpfos_u64 token,long long result,unsigned source_before,
  const ebpfos_arrival_record &before,const ebpfos_execution_slot &slot,unsigned index){
  defer_states<<trial<<','<<event<<','<<token<<','<<result<<','<<source_before*2<<','<<outer_calls*2;
  auto hex=[&](const void *pointer,unsigned size){defer_states<<',';auto *bytes=(const unsigned char *)pointer;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<size;++i)defer_states<<digits[bytes[i]>>4]<<digits[bytes[i]&15];};
  hex(&before,sizeof(before));hex(&data.arrivals[index],sizeof(before));hex(&slot,sizeof(slot));hex(&data.slots[index],sizeof(slot));defer_states<<'\n';defer_states.flush();
 };
 auto refuse_defer=[&](unsigned trial,unsigned index,ebpfos_u64 token,int expected,const char *event){
  auto before=data.arrivals[index];auto slot=data.slots[index];unsigned source_before=outer_calls;
  auto result=invoke(RT_SET_ARRIVAL_DEFER,index,0,token);expect(result,expected,event);
  failures+=memcmp(&before,&data.arrivals[index],sizeof(before)) || memcmp(&slot,&data.slots[index],sizeof(slot)) || source_before!=outer_calls;
  record_defer(trial,event,token,result,source_before,before,slot,index);
 };
#ifdef RT_DEFER_CLOSED
 std::ofstream defer_closed("/output/defer-closed.csv");defer_closed<<"trial,version,closed_before,closed_after,scan_before,scan_after,begin_closed,record_after,record_reopened\n";
#endif
 auto defer_pending=[&](unsigned trial,unsigned index,ebpfos_u64 token){
#ifdef RT_DEFER_CLOSED
  auto deferred_version=rt_set_binding(&data)->code_version;
  expect(invoke(RT_SET_GATE),0,"close entries with a pending bound input");
  auto scan_before=invoke(RT_SET_SCAN,0,0,deferred_version);expect(scan_before,-EBUSY,"pending reservation blocks closed drain");
#endif
#ifndef RT_UNSAFE_DEFER
  refuse_defer(trial,index,token+2,-ESTALE,"wrong_claimant");
#endif
  auto before=data.arrivals[index];auto slot=data.slots[index];unsigned source_before=outer_calls;long long result=0;
#ifdef RT_RACING_DEFER
  std::atomic<unsigned> ready{0};std::atomic<bool> go{false};long long answers[2]={};unsigned attempts[2]={};
  auto cancel=[&](unsigned actor){cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET((trial+actor)%RT_PCPU_CPUS,&affinity);if(pthread_setaffinity_np(pthread_self(),sizeof(affinity),&affinity))std::exit(18);
   ready.fetch_add(1);while(!go.load())std::this_thread::yield();auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(3);
   do{answers[actor]=private_command(RT_SET_ARRIVAL_DEFER,index,0,token);++attempts[actor];if(answers[actor]!=-EAGAIN)break;std::this_thread::yield();}while(std::chrono::steady_clock::now()<deadline);
  };
  std::thread threads[2]={std::thread(cancel,0),std::thread(cancel,1)};auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(3);
  while(ready.load()!=2 && std::chrono::steady_clock::now()<deadline)std::this_thread::yield();if(ready.load()!=2)std::exit(19);go=true;threads[0].join();threads[1].join();read();
  if((answers[0]==0)+(answers[1]==0)!=1 || (answers[0]==-ESTALE)+(answers[1]==-ESTALE)!=1)std::exit(19);
  for(unsigned actor=0;actor<2;++actor)defer_attempts<<trial<<','<<actor<<','<<token<<','<<answers[actor]<<','<<attempts[actor]<<'\n';defer_attempts.flush();++defer_races;
#else
  result=invoke(RT_SET_ARRIVAL_DEFER,index,0,token);expect(result,0,"defer pending entry");
#endif
  record_defer(trial,"pending",token,result,source_before,before,slot,index);
#ifdef RT_UNSAFE_DEFER
  auto stranded=data.arrivals[index];auto empty=data.slots[index];auto retry=invoke(RT_SET_ARRIVAL_BEGIN,index,0,acceptance[index]);
  failures+=retry!=-EBUSY || stranded.state!=EBPFOS_ARRIVAL_CLAIMED || empty.record.holders || empty.record.code_version ||
   memcmp(&before,&stranded,sizeof(before)) || memcmp(&stranded,&data.arrivals[index],sizeof(stranded)) || source_before!=outer_calls;
  std::ofstream("/output/defer-counterexample.csv")<<"release,retry,claimed,holders,source_calls_before,source_calls_after,failures\n"<<result<<','<<retry<<','<<(stranded.state==EBPFOS_ARRIVAL_CLAIMED)<<','<<empty.record.holders<<','<<source_before*2<<','<<outer_calls*2<<','<<failures<<'\n';
  std::exit(failures?11:12);
#else
  auto expected=before;expected.state=EBPFOS_ARRIVAL_WAITING;expected.claimant=0;
  auto released=slot;released.record.holders=0;released.record.code_version=0;
  failures+=memcmp(&expected,&data.arrivals[index],sizeof(expected)) || memcmp(&released,&data.slots[index],sizeof(released)) || source_before!=outer_calls;
  ++pending_deferrals;refuse_defer(trial,index,token,-ESTALE,"duplicate_defer");
  expect(invoke(RT_SET_CHANGE,index,0,token,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),-EBUSY,"deferred reservation is no longer pending");
  observe_arrival(trial,"deferred_input_waiting",index);
#ifdef RT_DEFER_CLOSED
  auto waiting=data.arrivals[index];auto freed=data.slots[index];
  auto scan_after=invoke(RT_SET_SCAN,0,0,deferred_version);expect(scan_after,0,"deferred input retains no execution holder");
  auto begin_closed=invoke(RT_SET_ARRIVAL_BEGIN,index,0,acceptance[index]);expect(begin_closed,-EAGAIN,"waiting input cannot enter closed graph");
  failures+=memcmp(&waiting,&data.arrivals[index],sizeof(waiting)) || memcmp(&freed,&data.slots[index],sizeof(freed)) || !rt_set_binding(&data)->closed;
  defer_closed<<trial<<','<<deferred_version<<",1,"<<rt_set_binding(&data)->closed<<','<<scan_before<<','<<scan_after<<','<<begin_closed;
  auto hex_closed=[&](const void *pointer,unsigned size){defer_closed<<',';auto *bytes=(const unsigned char *)pointer;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<size;++i)defer_closed<<digits[bytes[i]>>4]<<digits[bytes[i]&15];};
  hex_closed(&waiting,sizeof(waiting));expect(invoke(RT_SET_REOPEN,0,0,deferred_version),0,"reopen unchanged graph for waiting input");
  hex_closed(&data.arrivals[index],sizeof(waiting));defer_closed<<'\n';defer_closed.flush();
  failures+=memcmp(&waiting,&data.arrivals[index],sizeof(waiting)) || rt_set_binding(&data)->closed || rt_set_binding(&data)->code_version!=deferred_version;
#endif
#endif
 };
#endif
 unsigned raced_completions=0;
#ifdef RT_RACING_COMPLETION
 std::ofstream completion_attempts("/output/completion-attempts.csv");completion_attempts<<"trial,actor,claimant,result,attempts\n";
 auto race_completion=[&](unsigned trial,unsigned index){
  std::atomic<unsigned> ready{0};std::atomic<bool> go{false};long long answers[2]={};unsigned attempts[2]={};
  auto finish=[&](unsigned actor){cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET((trial+actor)%RT_PCPU_CPUS,&affinity);if(pthread_setaffinity_np(pthread_self(),sizeof(affinity),&affinity))std::exit(18);
   ready.fetch_add(1);while(!go.load())std::this_thread::yield();auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(3);
   do{answers[actor]=private_command(RT_SET_ARRIVAL_COMPLETE,index,0,claimant[index]);++attempts[actor];if(answers[actor]!=-EAGAIN)break;std::this_thread::yield();}while(std::chrono::steady_clock::now()<deadline);
  };
  std::thread threads[2]={std::thread(finish,0),std::thread(finish,1)};auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(3);
  while(ready.load()!=2 && std::chrono::steady_clock::now()<deadline)std::this_thread::yield();if(ready.load()!=2)std::exit(19);go=true;threads[0].join();threads[1].join();read();
  if((answers[0]==0)+(answers[1]==0)!=1 || (answers[0]==-EALREADY)+(answers[1]==-EALREADY)!=1)std::exit(19);
  for(unsigned actor=0;actor<2;++actor)completion_attempts<<trial<<','<<actor<<','<<claimant[index]<<','<<answers[actor]<<','<<attempts[actor]<<'\n';completion_attempts.flush();++raced_completions;
 };
#endif
 std::ofstream completion_states("/output/completion-states.csv");completion_states<<"trial,operation,claimant,raced,record_before,record_after,slot_before,slot_after\n";
 auto complete_operation=[&](unsigned trial,unsigned index,unsigned entry,unsigned variant,const rt_reference_call &call){
  auto conserved=data.arrivals[index];auto slot=data.slots[index];
#ifdef RT_REFERENCE_DEFER
  refuse_defer(trial,index,claimant[index],-EBUSY,"executing");++executing_defer_refusals;
#endif
  if(previous_claimant[index]){expect(invoke(RT_SET_ARRIVAL_COMPLETE,index,0,previous_claimant[index]),-ESTALE,"old completion cannot finish successor");++stale_completions;}
  failures+=memcmp(&conserved,&data.arrivals[index],sizeof(conserved))!=0 || memcmp(&slot,&data.slots[index],sizeof(slot))!=0;
  bool raced=false;
#ifdef RT_RACING_COMPLETION
  raced=index==0 && (operation[index]&0xffffffff)==1001+trial*3;
  if(raced)race_completion(trial,index);else
#endif
  {expect(invoke(RT_SET_ARRIVAL_COMPLETE,index,0,claimant[index]),0,"complete accepted operation");}
  ++completed_operations;
  completion_states<<trial<<','<<operation[index]<<','<<claimant[index]<<','<<raced;
  auto hex_complete=[&](const void *pointer,unsigned size){completion_states<<',';auto *bytes=(const unsigned char *)pointer;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<size;++i)completion_states<<digits[bytes[i]>>4]<<digits[bytes[i]&15];};
  hex_complete(&conserved,sizeof(conserved));hex_complete(&data.arrivals[index],sizeof(conserved));hex_complete(&slot,sizeof(slot));hex_complete(&data.slots[index],sizeof(slot));completion_states<<'\n';completion_states.flush();
  auto completed_record=data.arrivals[index];auto completed_slot=data.slots[index];
#ifdef RT_REFERENCE_DEFER
  refuse_defer(trial,index,claimant[index],-ESTALE,"completed");++completed_defer_refusals;
#endif
  long long replay_error=rt_set_binding(&data)->closed?-EAGAIN:-EALREADY;
  if(!raced)expect(invoke(RT_SET_ARRIVAL_COMPLETE,index,0,claimant[index]),-EALREADY,"duplicate completion refuses");++occupied_refusals;
  expect(invoke(RT_SET_ARRIVAL_BEGIN,index,0,acceptance[index]),replay_error,"completed operation refuses duplicate execution");++occupied_refusals;
  failures+=memcmp(&completed_record,&data.arrivals[index],sizeof(completed_record))!=0 || memcmp(&completed_slot,&data.slots[index],sizeof(completed_slot))!=0;
  operations<<trial<<','<<operation[index]<<','<<index<<','<<entry<<','<<variant<<','<<first[index]<<','<<second[index]<<','<<acceptance[index]<<','<<claimant[index]<<','<<outer_calls*2<<',';
  auto *bytes=(const unsigned char *)&call.block;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<sizeof(call.block);++i)operations<<digits[bytes[i]>>4]<<digits[bytes[i]&15];operations<<'\n';operations.flush();observe_arrival(trial,"completed_once",index);};
#endif
#ifndef RT_REFERENCE_ARRIVALS
 auto activate_slot=[&](unsigned index){auto token=invoke(RT_SET_ENTER,index);if(token<=0)std::exit(9);expect(invoke(RT_SET_CHANGE,index,0,token,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"enter executable segment");return token;};
#endif
 auto leave_slot=[&](unsigned index,ebpfos_u64 token){
#ifdef RT_BOUND_COMPLETION
  failures+=data.arrivals[index].state!=EBPFOS_ARRIVAL_DONE || data.arrivals[index].claimant!=token || data.slots[index].incarnation!=token || data.slots[index].record.holders || data.slots[index].record.code_version;
#else
  expect(invoke(RT_SET_CHANGE,index,0,token,EBPFOS_EXECUTING,0),0,"complete executable segment");
#endif
 };
 auto saved=[&](unsigned variant){expect(invoke(RT_SET_SAVE),0,"retain complete published set");active_object=candidate;candidate=nullptr;active_owned=candidate_owned;active_hold=candidate_hold;active_variant=variant;for(unsigned i=0;i<2;++i)active_fds[i]=data.active_members[i].program.fd;};
 prepare(1);load(99,0,1,false);load(99,1,1,false);auto initial=(*rt_set_candidate(&data)).handle;
 expect(invoke(RT_SET_FINISH,0,0,initial),0,"seal initial entries");expect(invoke(RT_SET_SELECT),0,"typed original export");
#ifdef RT_SET_EFFECTS
 prepare_ledger();
#endif
 expect(invoke(RT_SET_SCAN),0,"absent zero scan");expect(invoke(RT_SET_PUBLISH),0,"initial set publication");++publications;saved(1);observe(99,"initial_published");snapshot(99,"initial",active_owned);
#ifdef RT_SET_EFFECTS
 observe_effects(99,"initial_published");check_targets();
#endif
#ifdef RT_REFERENCE_LAYOUT
 printf("iteration,trial,entry,variant,scan,scan_start,contig,contig_start,left,right,first,bits\n");
#else
 printf("iteration,trial,entry,variant,total,exec,stack,data\n");
#endif
#ifdef RT_REFERENCE_CONCURRENT
 unsigned joint_drains=0,remaining_refusals=0;
 std::ofstream concurrent("/output/concurrent.csv");concurrent<<"trial,event,binding,closed,generation,slot0,holder0,slot1,holder1,slot2,holder2,arrival0,arrival1,arrival2,first_returned,second_returned,scan_finished,scan_error,source_calls,complete_slots,complete_arrivals\n";
 auto concurrent_state=[&](unsigned trial,const char *event,bool first_returned,bool second_returned){read();concurrent<<trial<<','<<event<<','<<data.domain.binding.code_version<<','<<data.domain.binding.closed<<','<<data.domain.inventory.generation;
  for(auto &slot:data.slots)concurrent<<','<<slot.record.code_version<<','<<slot.record.holders;
  for(auto &arrival:data.arrivals)concurrent<<','<<arrival.state;
  concurrent<<','<<first_returned<<','<<second_returned<<','<<data.scan.finished<<','<<data.scan.error<<','<<outer_calls*2;
  auto hex=[&](const void *pointer,unsigned size){static const char digits[]="0123456789abcdef";auto *b=(const unsigned char *)pointer;for(unsigned i=0;i<size;++i)concurrent<<digits[b[i]>>4]<<digits[b[i]&15];};
  concurrent<<',';hex(data.slots,sizeof(data.slots));concurrent<<',';hex(data.arrivals,sizeof(data.arrivals));concurrent<<'\n';concurrent.flush();};
#endif
#if defined(RT_REFERENCE_HANDOVER) && defined(RT_REFERENCE_PERCPU)
 std::ofstream handover_states("/output/handover.csv"),handover_maps("/output/handover-maps.csv");
 handover_states<<"trial,event,runtime_variant,runtime_binding,runtime_closed,runtime_holder,source_binding,source_closed,holder1,holder2,phase,completed,expected,old_storage,new_storage,transaction_storage,complete_arrivals\n";
 handover_maps<<"trial,event,runtime_variant,old_map_id,new_map_id\n";
 auto handover_state=[&](unsigned trial,const char *event){read();runtime.read();auto &c=data.migration.transaction.cursor;
  handover_states<<trial<<','<<event<<','<<runtime.current+1<<','<<runtime.data.binding.code_version<<','<<runtime.data.binding.closed<<','<<runtime.data.slots[0].record.holders<<','<<data.domain.binding.code_version<<','<<data.domain.binding.closed<<','<<data.slots[1].record.holders<<',';
#ifdef RT_REFERENCE_CONCURRENT
  handover_states<<data.slots[2].record.holders;
#else
  handover_states<<0;
#endif
  handover_states<<','<<c.phase<<','<<c.completed<<','<<c.expected;
  auto hex=[&](const void *pointer,unsigned size){static const char digits[]="0123456789abcdef";auto *b=(const unsigned char *)pointer;for(unsigned i=0;i<size;++i)handover_states<<digits[b[i]>>4]<<digits[b[i]&15];};
  for(unsigned v=1;v<=2;++v){auto bytes=storage(v);handover_states<<',';hex(bytes.data(),bytes.size());}
  handover_states<<',';hex(&data.migration,sizeof(data.migration));handover_states<<',';hex(data.arrivals,sizeof(data.arrivals));handover_states<<'\n';handover_states.flush();
  if(compiled){handover_maps<<trial<<','<<event<<','<<runtime.current+1;for(int fd:percpu_fds){bpf_map_info info={};unsigned size=sizeof(info);if(bpf_map_get_info_by_fd(fd,&info,&size))std::exit(3);handover_maps<<','<<info.id;}handover_maps<<'\n';handover_maps.flush();}
 };
#endif
#ifdef RT_REFERENCE_RACING
 unsigned raced_pairs=0,blocked_offers=0;
 std::ofstream offers("/output/offers.csv");offers<<"trial,index,operation,first,second,first_result,acceptance,stored_acceptance,state,attempts,legacy_response,complete_record\n";
 auto race_offers=[&](unsigned trial,ebpfos_u64 migration_token){
  ebpfos_u64 ids[2]={1002+trial*3,4002+trial};unsigned starts[2]={64+trial*4,(trial%8)*16},ends[2]={72+trial*4,(trial%8)*16+10};
  for(unsigned actor=0;actor<2;++actor){unsigned index=actor+1;previous_acceptance[index]=acceptance[index];previous_claimant[index]=claimant[index];
   unsigned cpu=actor?(trial+3)%RT_PCPU_CPUS:(trial+2)%RT_PCPU_CPUS;
   operation[index]=ids[actor]|((ebpfos_u64)cpu<<32);first[index]=starts[actor];second[index]=ends[actor];}
  std::atomic<unsigned> ready{0};std::atomic<bool> go{false};long long initial[2]={},answer[2]={};unsigned attempts[2]={};
  auto producer=[&](unsigned actor){unsigned index=actor+1;cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET((trial+actor+1)%RT_PCPU_CPUS,&affinity);if(pthread_setaffinity_np(pthread_self(),sizeof(affinity),&affinity))std::exit(18);
   initial[actor]=private_command(RT_SET_ARRIVAL_ACCEPT,index,0,operation[index],first[index],second[index]);++attempts[actor];ready.fetch_add(1);
   while(!go.load())std::this_thread::yield();auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(3);
   do{answer[actor]=private_command(RT_SET_ARRIVAL_ACCEPT,index,0,operation[index],first[index],second[index]);++attempts[actor];if(answer[actor]!=-EAGAIN)break;std::this_thread::yield();}while(std::chrono::steady_clock::now()<deadline);
  };
  std::thread producers[2]={std::thread(producer,0),std::thread(producer,1)};
  auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(3);while(ready.load()!=2 && std::chrono::steady_clock::now()<deadline)std::this_thread::yield();if(ready.load()!=2)std::exit(16);
  expect(initial[0],-EAGAIN,"first offer defers behind migration writer");expect(initial[1],-EAGAIN,"second offer defers behind migration writer");blocked_offers+=2;
  go=true;expect(private_command(RT_SET_MIG_ABORT,0,0,migration_token),-EIO,"abort releases writer for both retained offers");
  producers[0].join();producers[1].join();read();++raced_pairs;
  long long legacy=0;
#ifdef RT_UNSAFE_SHARED_RESPONSE
  legacy=__sync_val_compare_and_swap(&data.result,0,0);
#endif
  for(unsigned actor=0;actor<2;++actor){unsigned index=actor+1;auto &record=data.arrivals[index];
   failures+=answer[actor]<=0 || record.acceptance!=(ebpfos_u64)answer[actor] || record.state!=EBPFOS_ARRIVAL_WAITING || record.operation!=operation[index] || record.arguments.first!=first[index] || record.arguments.second!=second[index];
   acceptance[index]=answer[actor];++accepted;
   offers<<trial<<','<<index<<','<<operation[index]<<','<<first[index]<<','<<second[index]<<','<<initial[actor]<<','<<answer[actor]<<','<<record.acceptance<<','<<record.state<<','<<attempts[actor]<<','<<legacy<<',';
   auto *bytes=(const unsigned char *)&record;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<sizeof(record);++i)offers<<digits[bytes[i]>>4]<<digits[bytes[i]&15];offers<<'\n';offers.flush();
  }
#ifdef RT_UNSAFE_SHARED_RESPONSE
  unsigned lost=(legacy!=answer[0])+(legacy!=answer[1]),stale_dispatches=0;
  expect(invoke(RT_SET_REOPEN,0,0,data.domain.binding.code_version),0,"diagnostic reopens unchanged old graph after abort");
  std::ofstream dispatches("/output/response-dispatch.csv");dispatches<<"index,actual_acceptance,shared_reply,result,state,holders\n";
  for(unsigned actor=0;actor<2;++actor){unsigned index=actor+1;auto result=invoke(RT_SET_ARRIVAL_BEGIN,index,0,(ebpfos_u64)legacy);
   if(legacy==answer[actor]){failures+=result<=0 || data.arrivals[index].state!=EBPFOS_ARRIVAL_CLAIMED;}
   else{expect(result,-ESTALE,"shared reply cannot claim another producer's input");++stale_dispatches;failures+=data.arrivals[index].state!=EBPFOS_ARRIVAL_WAITING;}
   dispatches<<index<<','<<answer[actor]<<','<<legacy<<','<<result<<','<<data.arrivals[index].state<<','<<data.slots[index].record.holders<<'\n';}
  dispatches.flush();
  std::ofstream("/output/response-verdict.csv")<<"accepted,distinct_acceptances,lost_shared_replies,stale_dispatches,failures\n"<<2<<','<<(answer[0]!=answer[1]?2:1)<<','<<lost<<','<<stale_dispatches<<','<<failures<<'\n';
  if(!lost || !stale_dispatches || failures)std::exit(17);std::exit(12);
#endif
  for(unsigned index=1;index<=2;++index){auto conserved=data.arrivals[index];expect(invoke(RT_SET_ARRIVAL_ACCEPT,index,0,operation[index]+10000,first[index]+1,second[index]+1),-EBUSY,"raced accepted input refuses overwrite");++occupied_refusals;
   failures+=memcmp(&conserved,&data.arrivals[index],sizeof(conserved))!=0;observe_arrival(trial,"accepted",index);}
 };
#endif
#ifdef RT_REFERENCE_TICKETS
 unsigned ticket_pairs=0,ticket_refusals=0;
 std::ofstream tickets("/output/slot-tokens.csv");
 tickets<<"trial,token1,token2,result1,result2,first_returned,second_returned,before,after\n";
#endif
 for(unsigned trial=0;trial<8;++trial){
#ifdef RT_REFERENCE_CONCURRENT
  cpu_set_t manager_affinity;CPU_ZERO(&manager_affinity);CPU_SET((trial+2)%RT_PCPU_CPUS,&manager_affinity);if(pthread_setaffinity_np(pthread_self(),sizeof(manager_affinity),&manager_affinity))return 18;
#endif
  unsigned next=active_variant^3,held_entry=trial%2;ebpfos_u64 old=rt_set_active(&data)->handle;
  struct rt_reference_hold hold={};if(compiled)active_hold.write(&hold,sizeof(hold));else memset((void *)&native_reference_hold,0,sizeof(native_reference_hold));
#ifdef RT_REFERENCE_ARRIVALS
  accept_operation(trial,1,1000+trial*3,(trial%8)*16,(trial%8)*16+8+trial%8);
  auto segment=begin_operation(trial,1);
#ifdef RT_REFERENCE_DEFER
  auto deferred_token=segment;defer_pending(trial,1,segment);segment=begin_operation(trial,1);
  auto reclaimed=data.arrivals[1];auto fresh_slot=data.slots[1];
  expect(invoke(RT_SET_CHANGE,1,0,deferred_token,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),-ESTALE,"deferred owner cannot enter the new reservation");++stale_deferred_entries;
  failures+=segment==deferred_token || memcmp(&reclaimed,&data.arrivals[1],sizeof(reclaimed)) || memcmp(&fresh_slot,&data.slots[1],sizeof(fresh_slot));
  refuse_defer(trial,1,deferred_token,-ESTALE,"reclaimed_old_owner");
#endif
  expect(invoke(RT_SET_CHANGE,1,0,segment,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"execute held accepted operation");
#else
  auto segment=activate_slot(0);
#endif
  rt_reference_call held={};held.hold=1;
#ifdef RT_REFERENCE_LAYOUT
#ifdef RT_REFERENCE_ARRIVALS
  held.start=data.arrivals[1].arguments.first;held.end=data.arrivals[1].arguments.second;observe_arrival(trial,"held_source_executing",1);
#else
  held.start=(trial%8)*16;held.end=held.start+8+trial%8;
#endif
#else
  held.flags=2;held.pages=trial+1;held.retain=1;
#endif
  std::atomic<bool> returned{false};std::thread worker([&](){source(active_variant,held_entry,active_fds[held_entry],held
#ifdef RT_REFERENCE_PERCPU
   ,operation[1]>>32
#endif
   );returned=true;});
  auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(3);
  do{if(compiled)active_hold.read(&hold,sizeof(hold));else memcpy(&hold,(const void *)&native_reference_hold,sizeof(hold));if(
#ifdef RT_REFERENCE_CONCURRENT
   hold.cpu_entered[operation[1]>>32]
#else
   hold.entered
#endif
   ){break;}
   std::this_thread::yield();}while(std::chrono::steady_clock::now()<deadline && !returned);
#ifdef RT_REFERENCE_CONCURRENT
  if(!hold.cpu_entered[operation[1]>>32] || returned)std::exit(10);
  accept_operation(trial,2,3000+trial,(trial%8)*16,(trial%8)*16+9);
  auto other_segment=begin_operation(trial,2);expect(invoke(RT_SET_CHANGE,2,0,other_segment,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"second CPU executes accepted operation");
  rt_reference_call other={};other.hold=1;other.start=first[2];other.end=second[2];
  std::atomic<bool> other_returned{false};unsigned other_entry=held_entry^1;
  std::thread other_worker([&](){source(active_variant,other_entry,active_fds[other_entry],other,operation[2]>>32);other_returned=true;});
  deadline=std::chrono::steady_clock::now()+std::chrono::seconds(3);
  do{if(compiled)active_hold.read(&hold,sizeof(hold));else memcpy(&hold,(const void *)&native_reference_hold,sizeof(hold));if(hold.cpu_entered[operation[2]>>32])break;std::this_thread::yield();}while(std::chrono::steady_clock::now()<deadline && !other_returned);
  if(!hold.cpu_entered[operation[2]>>32] || other_returned || returned)std::exit(10);
  concurrent_state(trial,"both_source_pointers_retained",returned,other_returned);
#ifdef RT_REFERENCE_TICKETS
  auto before1=data.slots[1],before2=data.slots[2];
  auto result1=invoke(RT_SET_CHANGE,1,0,other_segment,EBPFOS_EXECUTING,0);
  auto result2=invoke(RT_SET_CHANGE,2,0,segment,EBPFOS_EXECUTING,0);
  tickets<<trial<<','<<segment<<','<<other_segment<<','<<result1<<','<<result2<<','<<returned.load()<<','<<other_returned.load();
  auto hex=[&](const void *pointer,unsigned size){auto *bytes=(const unsigned char *)pointer;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<size;++i)tickets<<digits[bytes[i]>>4]<<digits[bytes[i]&15];};
  tickets<<',';hex(&before1,sizeof(before1));hex(&before2,sizeof(before2));tickets<<',';hex(&data.slots[1],sizeof(before1));hex(&data.slots[2],sizeof(before2));tickets<<'\n';tickets.flush();++ticket_pairs;
#ifdef RT_UNSAFE_SLOT_TICKETS
  expect(result1,0,"old ticket from second slot incorrectly finishes first");
  expect(result2,0,"old ticket from first slot incorrectly finishes second");
  expect(invoke(RT_SET_GATE),0,"close diagnostic admission");
  auto zero=invoke(RT_SET_SCAN,0,0,old);unsigned live=(!returned.load())+(!other_returned.load());
  failures+=segment!=other_segment || zero!=0 || live!=2 || data.scan.blockers!=0 || !data.scan.finished;
  std::ofstream("/output/slot-counterexample.csv")<<"token1,token2,accepted_cross_completions,scan_result,blockers,live_source_calls,failures\n"<<segment<<','<<other_segment<<','<<(result1==0)+(result2==0)<<','<<zero<<','<<data.scan.blockers<<','<<live<<','<<failures<<'\n';
  hold.cpu_stop[operation[1]>>32]=1;hold.cpu_stop[operation[2]>>32]=1;
  if(compiled)active_hold.write(&hold,sizeof(hold));
  else{__sync_lock_test_and_set(&native_reference_hold.cpu_stop[operation[1]>>32],1);__sync_lock_test_and_set(&native_reference_hold.cpu_stop[operation[2]>>32],1);}
  worker.join();other_worker.join();if(failures)std::exit(19);std::exit(12);
#else
  expect(result1,-ESTALE,"second slot ticket cannot finish first source call");
  expect(result2,-ESTALE,"first slot ticket cannot finish second source call");ticket_refusals+=2;
  failures+=segment==other_segment || returned.load() || other_returned.load() ||
   memcmp(&before1,&data.slots[1],sizeof(before1)) || memcmp(&before2,&data.slots[2],sizeof(before2));
#endif
#endif
#else
  if(!hold.entered || returned)std::exit(10);
#endif
  auto held_bytes=snapshot(trial,"held_before_preparation",active_owned);
#ifdef RT_REFERENCE_ARRIVALS
  accept_operation(trial,0,1001+trial*3,(trial%8)*16,(trial%8)*16+8);auto conserved_input=data.arrivals[0];
#ifdef RT_REFERENCE_PENDING_HANDOFF
  auto waiting_handoff=conserved_input;handoff_old_version=old;
#ifdef RT_REFERENCE_CLAIMS
  handoff_claim=true;
#endif
  handoff_old_token=begin_operation(trial,0);
#ifdef RT_REFERENCE_CLAIMS
  handoff_claim=false;
#endif
  conserved_input=data.arrivals[0];
  failures+=data.slots[0].record.code_version!=old || data.slots[0].record.holders!=EBPFOS_PENDING_ENTRY;
  observe_handoff(trial,"reserved_old_entry");
#endif
#endif
#ifdef RT_REFERENCE_HANDOVER
  unsigned next_runtime=runtime.current^1;auto runtime_start=std::chrono::steady_clock::now();runtime.prepare(trial,next_runtime);
  auto runtime_prepare_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-runtime_start).count();
  if(!(trial%2)){
#ifdef RT_REFERENCE_PERCPU
   handover_state(trial,"prepared_runtime_with_retained_source_pointers");
#endif
   runtime.held(trial,next_runtime);read();failures+=data.runtime_before!=runtime.current+1||data.runtime_after!=runtime.current+1||data.result!=0;
   runtime.publish(trial,next_runtime,runtime_prepare_ns);rebind_manager();
#ifdef RT_REFERENCE_PERCPU
   handover_state(trial,"new_runtime_with_retained_source_pointers");
#endif
  }
#endif
  auto bad_start=std::chrono::steady_clock::now();prepare(next);load(trial,0,next,false);discarded_handle=(*rt_set_candidate(&data)).handle;discarded_fd=data.members[0].program.fd;
  expect(invoke(RT_SET_FINISH,0,0,discarded_handle),-EAGAIN,"missing entry refuses readiness");++refusals;
  expect(invoke(RT_SET_SELECT),0,"selected incomplete candidate");expect(invoke(RT_SET_PUBLISH),-EAGAIN,"missing entry refuses publication");++refusals;
  load(trial,1,next,true);expect(invoke(RT_SET_FINISH,0,0,discarded_handle),-EINVAL,"failed entry refuses readiness");++refusals;
  expect(invoke(RT_SET_PUBLISH),-EINVAL,"failed candidate refuses publication");++refusals;
  observe(trial,"second_entry_rejected");failures+=rt_set_binding(&data)->code_version!=old || (*rt_set_candidate(&data)).loaded!=1;
  failures+=snapshot(trial,"failed_candidate_preserves_state",active_owned)!=held_bytes;
  close_member(0,0,discarded_handle);expect(invoke(RT_SET_CLEAR,0,0,discarded_handle),0,"discard partial preparation");bpf_object__close(candidate);candidate=nullptr;
  auto bad_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-bad_start).count();
  auto prep_start=std::chrono::steady_clock::now();prepare(next);load(trial,0,next,false);if((int)data.members[0].program.fd==discarded_fd)++reused;
  expect(invoke(RT_SET_CLOSE,0,0,discarded_handle),-ESTALE,"delayed failed-set close refuses reused fd");++refusals;
  load(trial,1,next,false);auto selected=(*rt_set_candidate(&data)).handle;
  expect(invoke(RT_SET_CLOSE,0,0,selected),-EBUSY,"reverse close order");++refusals;
  expect(invoke(RT_SET_FINISH,0,0,selected),0,"seal all admitted entries");expect(invoke(RT_SET_SELECT),0,"typed original export selected");
#ifdef RT_SET_EFFECTS
  prepare_ledger();observe_effects(trial,"prepared_targets");
#endif
#ifdef RT_REFERENCE_ARRIVALS
  failures+=memcmp(&conserved_input,&data.arrivals[0],sizeof(conserved_input))!=0;observe_arrival(trial,"preserved_across_complete_loading",0);
#endif
  auto prep_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-prep_start).count();
  auto closed_start=std::chrono::steady_clock::now();expect(invoke(RT_SET_GATE),0,"close complete old set");expect(invoke(RT_SET_SCAN,0,0,old),-EBUSY,"actual held old entry");
#ifdef RT_REFERENCE_PENDING_HANDOFF
  failures+=data.scan.blockers!=3;observe_handoff(trial,"closed_old_entry");
#endif
  expect(invoke(RT_SET_PUBLISH),-EBUSY,"held entry refuses all-entry publication");++refusals;
  expect(invoke(RT_SET_CLOSE,1,1,old),-EBUSY,"published entry refuses raw close");++refusals;
  expect(invoke(RT_SET_RETIRE,0,1,old),-EBUSY,"held set refuses retirement");++refusals;observe(trial,"held_refusals");failures+=returned.load();
#ifdef RT_REFERENCE_ARRIVALS
  expect(invoke(RT_SET_ARRIVAL_BEGIN,0,0,acceptance[0]),-EAGAIN,"accepted input parks behind held old entry");++parked;
  failures+=memcmp(&conserved_input,&data.arrivals[0],sizeof(conserved_input))!=0;observe_arrival(trial,"parked_with_old_call",0);
#endif
#ifdef RT_REFERENCE_CONCURRENT
  concurrent_state(trial,"closed_with_two_calls_and_waiting_input",returned,other_returned);
  hold.cpu_stop[operation[1]>>32]=1;if(compiled)active_hold.write(&hold,sizeof(hold));else __sync_lock_test_and_set(&native_reference_hold.cpu_stop[operation[1]>>32],1);
#else
  hold.stop=1;if(compiled)active_hold.write(&hold,sizeof(hold));else __sync_lock_test_and_set(&native_reference_hold.stop,1);
#endif
  worker.join();failures+=held.after!=active_variant;
#ifdef RT_REFERENCE_COMPLETION
  auto input_before=data.arrivals[1];auto slot_before=data.slots[1];auto peer_before=data.slots[2];
  auto wrong_pair=invoke(RT_SET_COMPLETION_PAIR,1,0,claimant[1],2);
  std::ofstream pair_log("/output/completion-pairs.csv",trial?std::ios::app:std::ios::out);
  if(!trial)pair_log<<"trial,result,first_returned,second_returned,input_before,input_after,slot_before,slot_after,peer_before,peer_after\n";
  pair_log<<trial<<','<<wrong_pair<<','<<returned.load()<<','<<other_returned.load();
  auto hex_pair=[&](const void *pointer,unsigned size){pair_log<<',';auto *bytes=(const unsigned char *)pointer;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<size;++i)pair_log<<digits[bytes[i]>>4]<<digits[bytes[i]&15];};
  hex_pair(&input_before,sizeof(input_before));hex_pair(&data.arrivals[1],sizeof(input_before));hex_pair(&slot_before,sizeof(slot_before));hex_pair(&data.slots[1],sizeof(slot_before));hex_pair(&peer_before,sizeof(peer_before));hex_pair(&data.slots[2],sizeof(peer_before));pair_log<<'\n';pair_log.flush();
  expect(wrong_pair,-ESTALE,"completion pair refuses another execution record");
  ++completion_pair_checks;
#ifdef RT_UNSAFE_COMPLETION
  failures+=data.arrivals[1].state!=EBPFOS_ARRIVAL_DONE || memcmp(&slot_before,&data.slots[1],sizeof(slot_before)) || memcmp(&peer_before,&data.slots[2],sizeof(peer_before)) || !returned.load() || other_returned.load();
  std::ofstream("/output/completion-counterexample.csv")<<"result,input_done,source_returned,peer_running,source_holder,peer_holder,failures\n"<<wrong_pair<<','<<(data.arrivals[1].state==EBPFOS_ARRIVAL_DONE)<<','<<returned.load()<<','<<!other_returned.load()<<','<<data.slots[1].record.holders<<','<<data.slots[2].record.holders<<','<<failures<<'\n';
  if(compiled)active_hold.read(&hold,sizeof(hold));else memcpy(&hold,(const void *)&native_reference_hold,sizeof(hold));hold.cpu_stop[operation[2]>>32]=1;
  if(compiled)active_hold.write(&hold,sizeof(hold));else __sync_lock_test_and_set(&native_reference_hold.cpu_stop[operation[2]>>32],1);
  other_worker.join();if(failures)std::exit(19);std::exit(12);
#else
  failures+=memcmp(&input_before,&data.arrivals[1],sizeof(input_before)) || memcmp(&slot_before,&data.slots[1],sizeof(slot_before)) || memcmp(&peer_before,&data.slots[2],sizeof(peer_before));
#endif
#endif
#ifdef RT_REFERENCE_ARRIVALS
  complete_operation(trial,1,held_entry,active_variant,held);leave_slot(1,segment);
#else
  leave_slot(0,segment);
#endif
#ifdef RT_REFERENCE_CONCURRENT
  expect(invoke(RT_SET_SCAN,0,0,old),-EBUSY,"remaining CPU retains old source pointer");
  expect(invoke(RT_SET_MIG_BEGIN),-EBUSY,"one completed CPU cannot start layout copy");++remaining_refusals;
  expect(invoke(RT_SET_PUBLISH),-EBUSY,"one completed CPU cannot publish new entries");++remaining_refusals;
  expect(invoke(RT_SET_RETIRE,0,1,old),-EBUSY,"remaining CPU cannot lose old descriptors");++remaining_refusals;
  failures+=other_returned.load() || rt_set_binding(&data)->code_version!=old || !rt_set_binding(&data)->closed;
  failures+=memcmp(&conserved_input,&data.arrivals[0],sizeof(conserved_input))!=0;
  concurrent_state(trial,"first_finished_second_still_retained",returned,other_returned);
  if(compiled)active_hold.read(&hold,sizeof(hold));else memcpy(&hold,(const void *)&native_reference_hold,sizeof(hold));
  hold.cpu_stop[operation[2]>>32]=1;if(compiled)active_hold.write(&hold,sizeof(hold));else __sync_lock_test_and_set(&native_reference_hold.cpu_stop[operation[2]>>32],1);
  other_worker.join();failures+=other.after!=active_variant;
  complete_operation(trial,2,other_entry,active_variant,other);leave_slot(2,other_segment);++joint_drains;
#endif
#ifdef RT_REFERENCE_PENDING_HANDOFF
  expect(invoke(RT_SET_SCAN,0,0,old),-EBUSY,"only pending input still blocks old version");
  failures+=data.scan.blockers!=1 || data.slots[1].record.holders || data.slots[2].record.holders;
  observe_handoff(trial,"only_pending_blocks");
  expect(invoke(RT_SET_MIG_BEGIN),-EBUSY,"pending input alone refuses layout migration");++pending_only_refusals;
  expect(invoke(RT_SET_PUBLISH),-EBUSY,"pending input alone refuses publication");++pending_only_refusals;
  expect(invoke(RT_SET_RETIRE,0,1,old),-EBUSY,"pending input alone refuses retirement");++pending_only_refusals;
  auto pending_before=data.arrivals[0];auto pending_slot=data.slots[0];auto old_bytes=storage(1),new_bytes=storage(2);
  expect(invoke(RT_SET_ARRIVAL_DEFER,0,0,handoff_old_token),0,"return pending input before layout migration");
  conserved_input=data.arrivals[0];
  auto freed=pending_slot;freed.record.holders=0;freed.record.code_version=0;
  failures+=memcmp(&waiting_handoff,&conserved_input,sizeof(conserved_input)) || memcmp(&freed,&data.slots[0],sizeof(freed)) ||
   pending_before.claimant!=handoff_old_token || storage(1)!=old_bytes || storage(2)!=new_bytes;
  expect(invoke(RT_SET_CHANGE,0,0,handoff_old_token,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),-EBUSY,"returned old reservation cannot enter");++handoff_stale_refusals;
  expect(invoke(RT_SET_ARRIVAL_BEGIN,0,0,acceptance[0]),-EAGAIN,"returned input remains waiting behind closed graph");
  expect(invoke(RT_SET_SCAN,0,0,old),0,"old version drains after pending handback");
  failures+=data.scan.blockers || memcmp(&conserved_input,&data.arrivals[0],sizeof(conserved_input));
  ++pending_handoffs;observe_handoff(trial,"returned_to_waiting");
#endif
  auto drained_bytes=snapshot(trial,"drained_state",active_owned);
#ifndef RT_REFERENCE_LAYOUT
  failures+=drained_bytes!=held_bytes;
#endif
  expect(invoke(RT_SET_SCAN,0,0,old),0,"complete old drain");
#ifdef RT_REFERENCE_CONCURRENT
  concurrent_state(trial,"both_finished_complete_drain",returned,other_returned);
#endif
#ifdef RT_SET_EFFECTS
  auto conserved_registry=(*rt_set_registry(&data));
#ifdef RT_REFERENCE_LAYOUT
  auto cancelled_token=invoke(RT_SET_MIG_BEGIN);if(cancelled_token<=0)return 14;
#ifdef RT_REFERENCE_HANDOVER
#ifndef RT_REFERENCE_PERCPU
  if(trial%2){runtime.close_and_refuse(trial,next_runtime,"saved_runtime_refuses");++runtime.saved_calls;}
#endif
#endif
  for(unsigned i=0;i<2;++i)expect(invoke(RT_SET_CLOSE,i,0,selected),-EBUSY,"migration retains every candidate entry");
  expect(invoke(RT_SET_ENTER,1),-EAGAIN,"migration retains admission writer");
  expect(invoke(RT_SET_MIG_PUBLISH,0,0,cancelled_token),-EAGAIN,"incomplete copying cannot publish any entry");
#ifdef RT_REFERENCE_ARRIVALS
  auto unaccepted=data.arrivals[1];expect(invoke(RT_SET_ARRIVAL_ACCEPT,1,0,1002+trial*3,64+trial*4,72+trial*4),-EAGAIN,"acceptance defers while copier owns writer");++deferred;
  failures+=memcmp(&unaccepted,&data.arrivals[1],sizeof(unaccepted))!=0;observe_arrival(trial,"preserved_during_reserved_copy",0);
#endif
  expect(invoke(RT_SET_MIG_COPY,0,0,cancelled_token,next),0,"copy actual object before cancellation");
#ifdef RT_REFERENCE_PERCPU
  auto once_old=storage(1),once_new=storage(2);
  expect(invoke(RT_SET_MIG_COPY,0,0,cancelled_token,next),-EINVAL,"completed CPU cannot copy twice");++copy_order_refusals;
  failures+=storage(1)!=once_old||storage(2)!=once_new;
  expect(invoke(RT_SET_MIG_PUBLISH,0,0,cancelled_token),-EAGAIN,"one of four CPUs cannot publish layout");++partial_copy_refusals;
#endif
  observe_migration(trial,"copied_before_cancel");
#ifdef RT_REFERENCE_COPY_COMMAND
  copy_owned(trial,cancelled_token,next);
#endif
#ifdef RT_REFERENCE_RETENTION
  expect(retain_owned(trial,cancelled_token,false),-EIO,"retain abort journal before releasing its command");
  prepare_ledger();expect(invoke(RT_SET_SCAN,0,0,old),0,"fresh zero after complete retention");
  cancelled_token=invoke(RT_SET_MIG_BEGIN);if(cancelled_token<=0)std::exit(21);
  for(unsigned cpu=0;cpu<2;++cpu)expect(invoke(RT_SET_MIG_COPY,0,0,cancelled_token,next,cpu),0,"copy fresh prefix after journal retention");
#endif
#ifdef RT_REFERENCE_RACING
#ifdef RT_REFERENCE_ABORT_COMMAND
  expect(abort_owned(trial,cancelled_token),-EIO,"exclusive abort before racing producers");
  prepare_ledger();expect(invoke(RT_SET_SCAN,0,0,old),0,"fresh zero after owned abort");
  cancelled_token=invoke(RT_SET_MIG_BEGIN);if(cancelled_token<=0)std::exit(21);
  expect(invoke(RT_SET_MIG_COPY,0,0,cancelled_token,next),0,"new partial copy before producer race");
#endif
  race_offers(trial,cancelled_token);
#else
#ifdef RT_REFERENCE_ABORT_COMMAND
  expect(abort_owned(trial,cancelled_token),-EIO,"cancel copied candidate with command ownership");
#else
  expect(invoke(RT_SET_MIG_ABORT,0,0,cancelled_token),-EIO,"cancel complete copied candidate");
#endif
#endif
  ++cancelled;
#ifdef RT_REFERENCE_HANDOVER
#ifndef RT_REFERENCE_PERCPU
  if(trial%2){runtime.observe(trial,"saved_runtime_finished");runtime.publish(trial,next_runtime,runtime_prepare_ns);rebind_manager();}
#endif
#endif
  failures+=snapshot(trial,"cancel_preserves_post_drain_state",active_owned)!=drained_bytes || data.candidate_registration.set.state!=EBPFOS_SET_READY || data.migration.transaction.cursor.error!=-EIO;
  observe_migration(trial,"cancelled_complete_set");
#ifdef RT_REFERENCE_PENDING_HANDOFF
  observe_handoff(trial,"copy_cancelled");
#endif
#ifdef RT_REFERENCE_ARRIVALS
  failures+=memcmp(&conserved_input,&data.arrivals[0],sizeof(conserved_input))!=0;observe_arrival(trial,"preserved_after_copy_cancel",0);
#ifndef RT_REFERENCE_RACING
  accept_operation(trial,1,1002+trial*3,64+trial*4,72+trial*4);
#endif
  auto second_input=data.arrivals[1];
#ifdef RT_REFERENCE_RACING
  auto third_input=data.arrivals[2];
#endif
#endif
  prepare_ledger();expect(invoke(RT_SET_SCAN,0,0,old),0,"fresh scan after cancellation");
  if(next==1){
#ifdef RT_REFERENCE_PERCPU
   expect(invoke(RT_SET_MIG_PREFIX,0,0,0,0,RT_PCPU_CPUS-1),0,"set unsupported final CPU prefix");
#else
   expect(invoke(RT_SET_MIG_PREFIX),0,"set unsupported prefix value");
#endif
   auto unsupported=storage(2),unchanged_target=storage(1);
   auto inverse_token=invoke(RT_SET_MIG_BEGIN);if(inverse_token<=0)return 14;
#ifdef RT_REFERENCE_PERCPU
   for(unsigned cpu=0;cpu+1<RT_PCPU_CPUS;++cpu)expect(invoke(RT_SET_MIG_COPY,0,0,inverse_token,next,cpu),0,"copy supported inverse CPU prefix");
   expect(invoke(RT_SET_MIG_COPY,0,0,inverse_token,next,RT_PCPU_CPUS-1),-ERANGE,"generated inverse refuses final CPU information loss");
#else
   expect(invoke(RT_SET_MIG_COPY,0,0,inverse_token,next),-ERANGE,"generated inverse refuses information loss");
#endif
++reverse_refusals;
   expect(invoke(RT_SET_MIG_ABORT,0,0,inverse_token,ERANGE),-ERANGE,"abort with actual inverse error");
   failures+=storage(2)!=unsupported ||
#ifdef RT_REFERENCE_PERCPU
    memcmp(storage(1).data()+(RT_PCPU_CPUS-1)*extent(1),unchanged_target.data()+(RT_PCPU_CPUS-1)*extent(1),extent(1))!=0 ||
#else
    storage(1)!=unchanged_target ||
#endif
 data.candidate_registration.set.state!=EBPFOS_SET_READY || data.migration.transaction.cursor.error!=-ERANGE;
   observe_migration(trial,"inverse_refused_complete_set");
#ifdef RT_REFERENCE_PERCPU
   expect(invoke(RT_SET_MIG_PREFIX,0,0,0,0,RT_PCPU_CPUS-1),0,"restore supported final CPU prefix");
#else
   expect(invoke(RT_SET_MIG_PREFIX),0,"restore supported current prefix");
#endif
   prepare_ledger();expect(invoke(RT_SET_SCAN,0,0,old),0,"fresh scan after inverse refusal");
  }
#endif
  expect(invoke(RT_SET_LEDGER_DAMAGE),0,"damage second predecessor");
#ifdef RT_REFERENCE_LAYOUT
  auto rollback_token=invoke(RT_SET_MIG_BEGIN);if(rollback_token<=0)return 14;
  expect(invoke(RT_SET_MIG_ABORT,0,0,cancelled_token),-ESTALE,"stale transaction cannot cancel ready entry set");
  expect(invoke(RT_SET_MIG_PUBLISH,0,0,cancelled_token),-ESTALE,"stale transaction cannot publish entry set");
  expect(invoke(RT_SET_MIG_ABORT,0,1,rollback_token),-ESTALE,"wrong set cannot cancel migration");
  expect(invoke(RT_SET_MIG_PUBLISH,0,1,rollback_token),-ESTALE,"wrong set cannot publish migration");stale_migrations+=4;
#ifdef RT_REFERENCE_PERCPU
  copy_all(rollback_token,next);
#else
  expect(invoke(RT_SET_MIG_COPY,0,0,rollback_token,next),0,"copy before partial registration publication");
#endif
  expect(invoke(RT_SET_MIG_PUBLISH,0,0,rollback_token),-ESTALE,"partial layout publication reverses actual journal");++partial_rollbacks;
  observe_migration(trial,"partial_layout_publication_reversed");
#else
  expect(invoke(RT_SET_PUBLISH),-ESTALE,"partial two-entry publication rolls back");++partial_rollbacks;
#endif
  failures+=memcmp(&conserved_registry,&(*rt_set_registry(&data)),sizeof(conserved_registry))!=0 || data.domain.binding.code_version!=old || !data.domain.binding.closed || data.candidate_registration.ledger.applied!=0;
#ifdef RT_REFERENCE_ARRIVALS
  failures+=memcmp(&conserved_input,&data.arrivals[0],sizeof(conserved_input))!=0 || memcmp(&second_input,&data.arrivals[1],sizeof(second_input))!=0;
  observe_arrival(trial,"preserved_after_publication_rollback",0);observe_arrival(trial,"preserved_after_publication_rollback",1);
#ifdef RT_REFERENCE_RACING
  failures+=memcmp(&third_input,&data.arrivals[2],sizeof(third_input))!=0;observe_arrival(trial,"preserved_after_publication_rollback",2);
#endif
#endif
  observe_effects(trial,"partial_publication_reversed");
#ifdef RT_REFERENCE_PENDING_HANDOFF
  observe_handoff(trial,"publication_rolled_back");
#endif
  failures+=snapshot(trial,"partial_publication_preserves_state",active_owned)!=drained_bytes;
  prepare_ledger();expect(invoke(RT_SET_SCAN,0,0,old),0,"fresh scan after rollback");
#endif
#ifdef RT_REFERENCE_LAYOUT
  auto begin_start=std::chrono::steady_clock::now();auto final_token=invoke(RT_SET_MIG_BEGIN);if(final_token<=0)return 14;
  auto begin_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-begin_start).count();
  auto copy_start=std::chrono::steady_clock::now();
#ifdef RT_REFERENCE_PERCPU
#ifdef RT_REFERENCE_HANDOVER
  if(trial%2){
   expect(invoke(RT_SET_MIG_COPY,0,0,final_token,next,0),0,"first CPU copy before saved-runtime closure");
   expect(invoke(RT_SET_MIG_PUBLISH,0,0,final_token),-EAGAIN,"one copied CPU cannot publish");++partial_copy_refusals;
#ifdef RT_REFERENCE_RETENTION
   auto pending_retention=runtime.invoke(RT_RUNTIME_ENTER,1);if(pending_retention<=0)std::exit(21);retention_pending=pending_retention;
   runtime.observe(trial,"retention_reserved_before_runtime_close");
#endif
   runtime.close_and_refuse(trial,next_runtime,"saved_runtime_refuses");++runtime.saved_calls;
   handover_state(trial,"saved_runtime_after_one_cpu_copy");
   copy_all(final_token,next,1);
   runtime.expect(runtime.invoke(RT_RUNTIME_PUBLISH,next_runtime),-EBUSY,"completed copying still retains runtime continuation");++runtime.refusals;
   handover_state(trial,"saved_runtime_after_four_cpu_copies");
  }else copy_all(final_token,next);
#else
  copy_all(final_token,next);
#endif
#else
  expect(invoke(RT_SET_MIG_COPY,0,0,final_token,next),0,"generated migration before whole-set publication");
#endif
  auto copy_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-copy_start).count();observe_migration(trial,"copied_for_publication");
#endif
  auto pub_start=std::chrono::steady_clock::now();
#ifdef RT_REFERENCE_LAYOUT
#ifdef RT_REFERENCE_RETENTION
  expect(retain_owned(trial,final_token,true),0,"retain published journal before opening every entry");
#else
  expect(invoke(RT_SET_MIG_PUBLISH,0,0,final_token),0,"publish every entry and its layout");
#endif
#else
  expect(invoke(RT_SET_PUBLISH),0,"all-entry publication");
#endif
  ++publications;
  auto pub_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-pub_start).count();
#ifdef RT_REFERENCE_LAYOUT
  copy_times<<trial<<','<<begin_ns<<','<<copy_ns<<','<<pub_ns<<'\n';
  observe_migration(trial,"published_complete_layout_set");
#ifdef RT_REFERENCE_PENDING_HANDOFF
  observe_handoff(trial,"new_layout_published");
#endif
#endif
  auto closed_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-closed_start).count();
#if defined(RT_REFERENCE_HANDOVER) && defined(RT_REFERENCE_PERCPU)
  if(trial%2){
   runtime.observe(trial,"saved_runtime_finished");handover_state(trial,"source_layout_published_old_runtime_quiescent");
   auto old_bytes=storage(1),new_bytes=storage(2);auto migration=data.migration;auto waiting0=data.arrivals[0],waiting1=data.arrivals[1];
   runtime.publish(trial,next_runtime,runtime_prepare_ns);rebind_manager();
   failures+=storage(1)!=old_bytes || storage(2)!=new_bytes || memcmp(&migration,&data.migration,sizeof(migration)) || memcmp(&waiting0,&data.arrivals[0],sizeof(waiting0)) || memcmp(&waiting1,&data.arrivals[1],sizeof(waiting1));
   handover_state(trial,"new_runtime_after_successful_layout_publication");
  }
#endif
#ifdef RT_REFERENCE_ARRIVALS
  failures+=memcmp(&conserved_input,&data.arrivals[0],sizeof(conserved_input))!=0 || memcmp(&second_input,&data.arrivals[1],sizeof(second_input))!=0;
  observe_arrival(trial,"waiting_in_published_layout",0);observe_arrival(trial,"waiting_in_published_layout",1);
#ifdef RT_REFERENCE_RACING
  failures+=memcmp(&third_input,&data.arrivals[2],sizeof(third_input))!=0;observe_arrival(trial,"waiting_in_published_layout",2);
#endif
  auto pending=begin_operation(trial,0);unsigned pending_index=0;unsigned warm_entry=0;++parked;
#ifdef RT_REFERENCE_PENDING_HANDOFF
  auto handoff_fresh_input=data.arrivals[0];auto handoff_fresh_slot=data.slots[0];
  expect(invoke(RT_SET_CHANGE,0,0,handoff_old_token,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),-ESTALE,"old owner cannot enter replacement reservation");++handoff_stale_refusals;
  expect(invoke(RT_SET_ARRIVAL_DEFER,0,0,handoff_old_token),-ESTALE,"old owner cannot return replacement input");++handoff_stale_refusals;
  expect(invoke(RT_SET_ARRIVAL_COMPLETE,0,0,handoff_old_token),-ESTALE,"old owner cannot complete replacement input");++handoff_stale_refusals;
  failures+=pending<=handoff_old_token || handoff_fresh_slot.record.code_version==old || memcmp(&handoff_fresh_input,&data.arrivals[0],sizeof(handoff_fresh_input)) || memcmp(&handoff_fresh_slot,&data.slots[0],sizeof(handoff_fresh_slot));
  observe_handoff(trial,"reclaimed_new_entry");
#endif
#else
  auto pending=invoke(RT_SET_ENTER,1);if(pending<=0)std::exit(9);unsigned pending_index=1;unsigned warm_entry=1;
#endif
  observe(trial,"new_entry_pending");
  expect(invoke(RT_SET_RETIRE,0,1,old),-ESTALE,"stale old zero after new entry");++refusals;
  expect(invoke(RT_SET_SCAN,0,0,old),0,"new pending entry does not pin old set");auto retire_start=std::chrono::steady_clock::now();
#ifdef RT_SET_EFFECTS
  auto superseding_registry=(*rt_set_registry(&data));
#endif
  expect(invoke(RT_SET_RETIRE,0,1,old),0,"detach drained old set");
#ifdef RT_SET_EFFECTS
  ++removed_journals;failures+=memcmp(&superseding_registry,&(*rt_set_registry(&data)),sizeof(superseding_registry))!=0;
  expect(invoke(RT_SET_LEDGER_REPEAT,0,1),-EALREADY,"superseded inverse is once only");++repeated_removals;
  failures+=memcmp(&superseding_registry,&(*rt_set_registry(&data)),sizeof(superseding_registry))!=0;observe_effects(trial,"superseded_removed_new_targets_live");
#endif
  close_member(1,1,old);close_member(0,1,old);expect(invoke(RT_SET_CLEAR,0,1,old),0,"clear completely retired set");bpf_object__close(active_object);active_object=nullptr;
  auto retire_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-retire_start).count();saved(next);
  expect(invoke(RT_SET_CLOSE,1,1,old),-ESTALE,"delayed retired-set close refuses replacement");++refusals;
#ifdef RT_REFERENCE_ARRIVALS
  failures+=memcmp(&second_input,&data.arrivals[1],sizeof(second_input))!=0;observe_arrival(trial,"new_pending_survives_all_old_closes",0);observe_arrival(trial,"waiting_survives_all_old_closes",1);
#endif
#ifdef RT_REFERENCE_PENDING_HANDOFF
  observe_handoff(trial,"old_set_closed");
#endif
  expect(invoke(RT_SET_CHANGE,pending_index,0,pending,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"new entry executes after old retirement");
  rt_reference_call warm={};
#ifdef RT_REFERENCE_LAYOUT
#ifdef RT_REFERENCE_ARRIVALS
  warm.start=data.arrivals[0].arguments.first;warm.end=data.arrivals[0].arguments.second;
#else
  warm.start=(trial%8)*16;warm.end=warm.start+8;
#endif
#else
  warm.flags=2;warm.pages=1;warm.retain=1;
#endif
#ifdef RT_SET_EFFECTS
  check_targets();observe_effects(trial,"replacement_retained");
#endif
  source(next,warm_entry,active_fds[warm_entry],warm
#ifdef RT_REFERENCE_PERCPU
   ,operation[0]>>32
#endif
   );
#ifdef RT_REFERENCE_ARRIVALS
  complete_operation(trial,0,warm_entry,next,warm);
#endif
  leave_slot(pending_index,pending);
#ifdef RT_REFERENCE_PENDING_HANDOFF
  observe_handoff(trial,"completed_new_entry");
#endif
#ifdef RT_REFERENCE_ARRIVALS
  auto second_segment=begin_operation(trial,1);expect(invoke(RT_SET_CHANGE,1,0,second_segment,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"execute second parked input");
  rt_reference_call second_call={};second_call.start=data.arrivals[1].arguments.first;second_call.end=data.arrivals[1].arguments.second;
  source(next,1,active_fds[1],second_call
#ifdef RT_REFERENCE_PERCPU
   ,operation[1]>>32
#endif
   );complete_operation(trial,1,1,next,second_call);leave_slot(1,second_segment);
#endif
#ifdef RT_REFERENCE_RACING
  failures+=memcmp(&third_input,&data.arrivals[2],sizeof(third_input))!=0;observe_arrival(trial,"waiting_survives_all_old_closes",2);
  auto third_segment=begin_operation(trial,2);expect(invoke(RT_SET_CHANGE,2,0,third_segment,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"execute third parked input");
  rt_reference_call third_call={};third_call.start=first[2];third_call.end=second[2];
  source(next,0,active_fds[0],third_call,operation[2]>>32);complete_operation(trial,2,0,next,third_call);leave_slot(2,third_segment);
#endif
  observe(trial,"retired_and_reentered");snapshot(trial,"new_set_state",active_owned);
  for(unsigned request=0;request<16;++request){unsigned iteration,seed;if(scanf("%u %u",&iteration,&seed)!=2 || iteration!=trial*16+request+1)return 11;
   auto start=std::chrono::steady_clock::now();rt_reference_call call={};unsigned entry=request%2;
#ifdef RT_REFERENCE_ARRIVALS
   accept_operation(trial,0,2000+iteration,(seed%8)*16,(seed%8)*16+8+seed%8);auto token=begin_operation(trial,0);
   expect(invoke(RT_SET_CHANGE,0,0,token,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"execute BusyBox scalar input");
#else
   auto token=activate_slot(0);
#endif
#ifdef RT_REFERENCE_LAYOUT
#ifdef RT_REFERENCE_ARRIVALS
   call.start=data.arrivals[0].arguments.first;call.end=data.arrivals[0].arguments.second;
#else
   call.start=(seed%8)*16;call.end=call.start+8+seed%8;
#endif
#else
   call.flags=request%2?4:2;call.pages=seed;call.retain=1;
#endif
#ifdef RT_SET_EFFECTS
   check_targets();
#endif
   source(next,entry,active_fds[entry],call
#ifdef RT_REFERENCE_PERCPU
   ,operation[0]>>32
#endif
   );
#ifdef RT_REFERENCE_ARRIVALS
   complete_operation(trial,0,entry,next,call);
#endif
   leave_slot(0,token);auto ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();
#ifdef RT_REFERENCE_LAYOUT
   printf("%u,%u,%u,%u,%d,%d,%d,%d,%d,%d,%d,%d\n",iteration,trial,entry,next,call.block.scan_hint,call.block.scan_hint_start,call.block.contig_hint,call.block.contig_hint_start,call.block.left_free,call.block.right_free,call.block.first_free,call.block.nr_bits);
#else
   printf("%u,%u,%u,%u,%llu,%llu,%llu,%llu\n",iteration,trial,entry,next,call.block.total,call.block.exec,call.block.stack,call.block.data);
#endif
   std::ofstream("/ack")<<iteration;
   times<<trial<<",0,0,0,0,0,"<<ns<<'\n';
  }
  snapshot(trial,"ordinary_complete_state",active_owned);times<<trial<<','<<bad_ns<<','<<prep_ns<<','<<pub_ns<<','<<closed_ns<<','<<retire_ns<<",0\n";
 }
 auto last=rt_set_active(&data)->handle;expect(invoke(RT_SET_GATE),0,"close final set");expect(invoke(RT_SET_SCAN,0,0,last),0,"final complete drain");
#ifdef RT_SET_EFFECTS
 expect(invoke(RT_SET_REGISTRY_DAMAGE),0,"damage current entry target");auto refused_registry=(*rt_set_registry(&data));
 expect(invoke(RT_SET_RETIRE,0,1,last),-ESTALE,"unavailable inverse retains complete set");++inverse_refusals;
 failures+=memcmp(&refused_registry,&(*rt_set_registry(&data)),sizeof(refused_registry))!=0 || data.domain.binding.code_version!=last || !data.domain.binding.closed || rt_set_active(&data)->state!=EBPFOS_SET_PUBLISHED;
 for(auto fd:active_fds){bpf_prog_info info={};unsigned size=sizeof(info);failures+=bpf_prog_get_info_by_fd(fd,&info,&size)!=0;}
 expect(invoke(RT_SET_CLOSE,1,1,last),-EBUSY,"inverse refusal cannot discard an entry");observe_effects(8,"inverse_refused_all_descriptors_live");
 expect(invoke(RT_SET_REGISTRY_DAMAGE),0,"repair exact current target");expect(invoke(RT_SET_SCAN,0,0,last),0,"fresh scan after inverse refusal");
#endif
#ifdef RT_SET_UNSAFE_REMOVE
 expect(invoke(RT_SET_RETIRE_RAW,0,1,last),0,"diagnostic retirement omits registrations");
 close_member(1,1,last,true);close_member(0,1,last,true);
 expect(invoke(RT_SET_CLEAR,0,1,last,1),0,"diagnostic clear omits registrations");
#else
 expect(invoke(RT_SET_RETIRE,0,1,last),0,"unbind final set");
#ifdef RT_SET_EFFECTS
 ++removed_journals;expect(invoke(RT_SET_LEDGER_REPEAT,0,1),-EALREADY,"current inverse is once only");++repeated_removals;observe_effects(8,"current_unregistered_before_close");
#endif
 close_member(1,1,last);close_member(0,1,last);expect(invoke(RT_SET_CLEAR,0,1,last),0,"clear final set");
#endif
 observe(8,"all_entries_removed");snapshot(8,"final_source_state",active_owned);
#ifdef RT_SET_EFFECTS
 for(unsigned i=0;i<2;++i)if((*rt_set_registry(&data)).cells[i].target){++residual_targets;++failures;}
 observe_effects(8,"all_descriptors_closed");
 std::ofstream("/output/effect-verdict.csv")<<"partial_rollbacks,inverse_refusals,removed_journals,repeated_removals,target_checks,residual_targets\n"<<partial_rollbacks<<','<<inverse_refusals<<','<<removed_journals<<','<<repeated_removals<<','<<target_checks<<','<<residual_targets<<'\n';
#endif
#ifdef RT_REFERENCE_CONCURRENT
 std::ofstream("/output/concurrent-verdict.csv")<<"joint_drains,remaining_call_refusals,accepted,completed,source_calls,failures\n"<<joint_drains<<','<<remaining_refusals<<','<<accepted<<','<<completed_operations<<','<<outer_calls*2<<','<<failures<<'\n';
#endif
#ifdef RT_REFERENCE_RACING
 std::ofstream("/output/offer-verdict.csv")<<"pairs,blocked_offers,accepted,completed,source_calls,failures\n"<<raced_pairs<<','<<blocked_offers<<','<<accepted<<','<<completed_operations<<','<<outer_calls*2<<','<<failures<<'\n';
#endif
#ifdef RT_REFERENCE_CLAIMS
 std::ofstream("/output/claim-verdict.csv")<<"pairs,winners,busy,accepted,completed,source_calls,failures\n"<<claim_pairs<<','<<claim_winners<<','<<claim_busy<<','<<accepted<<','<<completed_operations<<','<<outer_calls*2<<','<<failures<<'\n';
#endif
#ifdef RT_REFERENCE_TICKETS
 std::ofstream("/output/slot-verdict.csv")<<"pairs,refusals,accepted,completed,source_calls,failures\n"<<ticket_pairs<<','<<ticket_refusals<<','<<accepted<<','<<completed_operations<<','<<outer_calls*2<<','<<failures<<'\n';
#endif
#ifdef RT_REFERENCE_ARRIVALS
#ifdef RT_REFERENCE_DEFER
 std::ofstream("/output/defer-verdict.csv")<<"deferred,raced_pairs,executing_refusals,completed_refusals,stale_entries,source_calls,failures\n"<<pending_deferrals<<','<<defer_races<<','<<executing_defer_refusals<<','<<completed_defer_refusals<<','<<stale_deferred_entries<<','<<outer_calls*2<<','<<failures<<'\n';
#endif
#ifdef RT_REFERENCE_PENDING_HANDOFF
 std::ofstream("/output/pending-handoff-verdict.csv")<<"handoffs,pending_only_refusals,stale_refusals,accepted,completed,source_calls,failures\n"<<pending_handoffs<<','<<pending_only_refusals<<','<<handoff_stale_refusals<<','<<accepted<<','<<completed_operations<<','<<outer_calls*2<<','<<failures<<'\n';
#endif
#ifdef RT_REFERENCE_ABORT_COMMAND
 std::ofstream("/output/abort-verdict.csv")<<"trials,abort_refusals,publish_refusals,restart_refusals,source_calls,failures\n"<<abort_trials<<','<<abort_refusals<<','<<abort_publish_refusals<<','<<abort_restart_refusals<<','<<outer_calls*2<<','<<failures<<'\n';
#endif
#ifdef RT_REFERENCE_COPY_COMMAND
 std::ofstream("/output/copy-verdict.csv")<<"trials,abort_refusals,publish_refusals,copy_refusals,restart_refusals,replay_refusals,source_calls,failures\n"<<copy_trials<<','<<copy_abort_refusals<<','<<copy_publish_refusals<<','<<copy_copy_refusals<<','<<copy_restart_refusals<<','<<copy_replay_refusals<<','<<outer_calls*2<<','<<failures<<'\n';
#endif
#ifdef RT_REFERENCE_RETENTION
 std::ofstream("/output/retention-verdict.csv")<<"aborts,publications,abort_refusals,publish_refusals,copy_refusals,restart_refusals,source_calls,failures\n"<<retention_aborts<<','<<retention_publications<<','<<retention_abort_refusals<<','<<retention_publish_refusals<<','<<retention_copy_refusals<<','<<retention_restart_refusals<<','<<outer_calls*2<<','<<failures<<'\n';
#endif
 std::ofstream("/output/completion-verdict.csv")<<"completed,wrong_pair_refusals,pending_refusals,raced_pairs,source_calls,failures\n"<<completed_operations<<','<<completion_pair_checks<<','<<pending_completion_refusals<<','<<raced_completions<<','<<outer_calls*2<<','<<failures<<'\n';
#endif
 bpf_object__close(active_object);
#ifdef RT_REFERENCE_HANDOVER
 runtime.finish();
#else
 if(manager)bpf_object__close(manager);
#endif
 std::ofstream("/output/verdict.csv")<<"loaded_entries,closed_entries,rejected_second_entries,publications,source_calls,outer_calls,refusals,reused_failed_entry_fds,failures\n"<<loads<<','<<closes<<','<<rejections<<','<<publications<<','<<outer_calls*2<<','<<outer_calls<<','<<refusals<<','<<reused<<','<<failures<<'\n';
#ifdef RT_REFERENCE_LAYOUT
 std::ofstream("/output/migration-verdict.csv")<<"cancelled_copies,reverse_refusals,stale_commands,publications,failures\n"<<cancelled<<','<<reverse_refusals<<','<<stale_migrations<<','<<publications<<','<<failures<<'\n';
#endif
#ifdef RT_REFERENCE_ARRIVALS
 std::ofstream("/output/arrival-verdict.csv")<<"accepted,completed,occupied_refusals,stale_entries,stale_completions,deferred,parked,failures\n"<<accepted<<','<<completed_operations<<','<<occupied_refusals<<','<<stale_entries<<','<<stale_completions<<','<<deferred<<','<<parked<<','<<failures<<'\n';
#endif
#ifdef RT_REFERENCE_PERCPU
 std::ofstream("/output/percpu-verdict.csv")<<"cpus,source_cpu_checks,partial_copy_refusals,copy_order_refusals,failures\n"<<RT_PCPU_CPUS<<','<<source_cpu_checks<<','<<partial_copy_refusals<<','<<copy_order_refusals<<','<<failures<<'\n';
#endif
 return failures?12:0;
}
