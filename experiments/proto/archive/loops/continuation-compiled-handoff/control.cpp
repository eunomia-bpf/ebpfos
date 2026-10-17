// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <memory>
#include <cstdarg>
#include "fixture.h"
#include "cases.h"
extern "C" {char *strpbrk_native(const char *,const char *);char *strpbrk_observed(const char *,const char *);}
static const char *input_base,*accept_base;static std::vector<U64> observed;
extern "C" U64 native_read(U64 address,U64 role) {
 const char *base=role?accept_base:input_base;U64 index=address-(U64)base;if(role>1 || index>=INPUT_BYTES)__builtin_trap();unsigned value=*(const unsigned char *)address;observed.push_back((role<<32)|(index<<8)|value);return value;
}
struct Oracle {U64 result;std::vector<U64> events;};
static void writeEvents(std::ofstream &f,U64 id,U64 result,const std::vector<U64> &events){U64 h[3]={id,result,events.size()};f.write((char *)h,sizeof(h));f.write((char *)events.data(),events.size()*8);}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;auto inputs=cases();unsigned errors=0;libbpf_set_print(diagnostic);
 if(native) {
  puts("id,input_bytes,accept_bytes,null_accept,result,observed_result,reference,input_base,result_pointer,observed_pointer,reads,input_reads,accept_reads,input_errors,pointer_errors,errors");std::ofstream oracle("/output/oracle.bin",std::ios::binary);
  for(const auto &c:inputs) {
   auto beforeInput=c.input,beforeAccept=c.accept;input_base=c.input.c_str();accept_base=c.null_accept?nullptr:c.accept.c_str();observed.clear();char *pointer=strpbrk_native(input_base,accept_base),*traced=strpbrk_observed(input_base,accept_base);U64 ref=reference(c),result=pointer?(U64)pointer-(U64)input_base:UINT64_MAX,traceResult=traced?(U64)traced-(U64)input_base:UINT64_MAX;unsigned inputErrors=beforeInput!=c.input || beforeAccept!=c.accept;unsigned counts[2]={};for(auto e:observed)counts[e>>32]++;
   char *expected=ref==UINT64_MAX?nullptr:const_cast<char*>(input_base)+ref;unsigned pointerErrors=pointer!=expected || traced!=expected;bool bad=result!=traceResult || result!=ref || inputErrors || pointerErrors;errors+=bad;writeEvents(oracle,c.id,result,observed);
   printf("%u,%zu,%zu,%u,%llu,%llu,%llu,%llu,%llu,%llu,%zu,%u,%u,%u,%u,%u\n",c.id,c.input.size(),c.accept.size(),c.null_accept,result,traceResult,ref,(U64)input_base,(U64)pointer,(U64)traced,observed.size(),counts[0],counts[1],inputErrors,pointerErrors,bad);
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.bin",std::ios::binary);std::vector<Oracle> expected;for(const auto &c:inputs){U64 h[3];if(!oracle.read((char *)h,sizeof(h)) || h[0]!=c.id || h[2]>1000000)return 3;Oracle n={h[1],std::vector<U64>(h[2])};if(!oracle.read((char *)n.events.data(),h[2]*8) || n.result!=reference(c))return 3;expected.push_back(std::move(n));}char extra;if(oracle.read(&extra,1))return 3;
 static_assert(sizeof(Record)==80,"Packed record size");
 puts("variant,quantum,joined,id,input_bytes,accept_bytes,null_accept,result,oracle,input_base,result_pointer,reads,input_reads,accept_reads,calls,pending,status,relocations,address_checks,inactive_checks,first_record_base,last_record_base,pending_result_errors,trace_errors,input_errors,result_errors,pointer_errors,read_errors,done_errors,invalid_errors,test_run_errors,relocation_errors,inactive_errors,copy_calls,copy_checks,copy_errors,extra_copy_entries,host_invalidations");
 std::ofstream admission("/output/admission.csv");admission<<"variant,quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 std::ofstream copyAdmission("/output/copy-admission.csv");copyAdmission<<"variant,rc,instructions,jit_bytes\n";
 std::ofstream joinedAdmission("/output/joined-admission.csv");joinedAdmission<<"variant,rc,instructions,jit_bytes\n";
 std::ofstream allocations("/output/allocations.csv");allocations<<"variant,role,map_id,key_size,value_size,max_entries,map_type\n";
 std::ofstream actual("/output/events.bin",std::ios::binary);auto storage=std::make_unique<Store>();auto snapshot=std::make_unique<Store>();Store &s=*storage;
 for(unsigned variant:{601u,616u}) {
  unsigned q=variant%100;
  std::vector<char> log(32<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;
  std::string path="/"+std::to_string(variant)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);std::vector<char> copyLog(32<<20),joinedLog(32<<20);bpf_program *stepProgram=nullptr,*copyProgram=nullptr,*joinedProgram=nullptr;
  if(!rc){stepProgram=bpf_object__find_program_by_name(o,"strpbrk_entry");copyProgram=bpf_object__find_program_by_name(o,"copy_entry");joinedProgram=bpf_object__find_program_by_name(o,"handoff_entry");if(!stepProgram || !copyProgram || !joinedProgram)return 4;bpf_program__set_log_buf(joinedProgram,joinedLog.data(),joinedLog.size());bpf_program__set_log_buf(stepProgram,log.data(),log.size());bpf_program__set_log_buf(copyProgram,copyLog.data(),copyLog.size());rc=bpf_object__load(o);}int saved=errno;
  std::ofstream("/output/"+std::to_string(variant)+"-joined-verifier.log")<<joinedLog.data();
  std::ofstream("/output/"+std::to_string(variant)+"-copy-verifier.log")<<copyLog.data();std::ofstream("/output/"+std::to_string(variant)+"-verifier.log")<<log.data();
  if(rc){admission<<variant<<','<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();return 4;}
  int fd=bpf_program__fd(stepProgram),copyFd=bpf_program__fd(copyProgram),joinedFd=bpf_program__fd(joinedProgram),mapfd=-1,recordFd[2]={-1,-1};bpf_map *map;
  bpf_object__for_each_map(map,o) {
   const char *name=bpf_map__name(map);
   if(strstr(name,".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);
   if(!strcmp(name,"record_a"))recordFd[0]=bpf_map__fd(map);
   if(!strcmp(name,"record_b"))recordFd[1]=bpf_map__fd(map);
  }
  bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || recordFd[0]<0 || recordFd[1]<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;
  bpf_prog_info copyInfo={};unsigned copySize=sizeof(copyInfo);if(bpf_prog_get_info_by_fd(copyFd,&copyInfo,&copySize))return 4;
  copyAdmission<<variant<<",0,"<<copyInfo.xlated_prog_len/8<<','<<copyInfo.jited_prog_len<<'\n';copyAdmission.flush();
  bpf_prog_info joinedInfo={};unsigned joinedSize=sizeof(joinedInfo);if(bpf_prog_get_info_by_fd(joinedFd,&joinedInfo,&joinedSize))return 4;joinedAdmission<<variant<<",0,"<<joinedInfo.xlated_prog_len/8<<','<<joinedInfo.jited_prog_len<<'\n';joinedAdmission.flush();
  admission<<variant<<','<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)+2*sizeof(Record)<<'\n';admission.flush();
  for(unsigned which=0;which<3;which++) {
   bpf_map_info mapInfo={};unsigned mapSize=sizeof(mapInfo);int selected=which==2?mapfd:recordFd[which];if(bpf_map_get_info_by_fd(selected,&mapInfo,&mapSize))return 4;
   allocations<<variant<<','<<(which==0?"record_a":which==1?"record_b":"source")<<','<<mapInfo.id<<','<<mapInfo.key_size<<','<<mapInfo.value_size<<','<<mapInfo.max_entries<<','<<mapInfo.type<<'\n';
  }
  allocations.flush();
  for(unsigned joined:{0u,1u}) {
   for(const auto &c:inputs) {
   s={};memcpy(s.input,c.input.c_str(),c.input.size()+1);memcpy(s.accept,c.accept.c_str(),c.accept.size()+1);*snapshot=s;const auto &n=expected[c.id];
   Record r={};memset((unsigned char *)&r+75,0x5a,5);r.header[3]=c.null_accept;r.header[5]=0xdeadbeef;Record poison;memset(&poison,0xcc,sizeof(poison));poison.header[4]=99;
   unsigned key=0,active=0,calls=0,pending=0,status=0,runErrors=0,pendingErrors=0,traceErrors=0,relocations=0,addressChecks=0,inactiveChecks=0,relocationErrors=0,inactiveErrors=0,copyCalls=0,copyChecks=0,copyErrors=0,extraCopyEntries=0,hostInvalidations=0;
   U64 addresses[2]={},previousBase=0,firstBase=0;observed.clear();
   if(bpf_map_update_elem(recordFd[1],&key,&poison,BPF_ANY) || bpf_map_update_elem(recordFd[0],&key,&r,BPF_ANY))return 4;
   auto enter=[&](bool changed=false){
    if(joined){copyErrors+=s.control[3]!=active;}else s.control[3]=active;
    if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}
    unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;
    if(bpf_prog_test_run_opts(joined?joinedFd:fd,&test) || bpf_map_lookup_elem(mapfd,&key,&s) || bpf_map_lookup_elem(recordFd[active],&key,&r)){runErrors++;return 4u;}
    calls++;U64 base=s.control[4];if(!base)relocationErrors++;if(!firstBase)firstBase=base;
    if(previousBase){addressChecks++;relocationErrors+=(base!=previousBase)!=changed;}
    if(addresses[active] && addresses[active]!=base)relocationErrors++;
    addresses[active]=base;if(addresses[0] && addresses[1] && addresses[0]==addresses[1])relocationErrors++;previousBase=base;
    if(joined && test.retval==0) {
     Record sourceRecord;memcpy(&sourceRecord,&r,sizeof(r));
     if(bpf_map_lookup_elem(recordFd[active^1],&key,&r)){runErrors++;return 4u;}
     copyErrors+=sourceRecord.header[4]!=99 || s.frame[0]<1 || s.frame[0]>2 || r.header[4]!=s.frame[0] || s.control[3]!=(active^1) || s.control[5]!=base || !s.control[6] || s.control[6]==base || s.control[7]!=pending+1;
     memcpy(&poison,&sourceRecord,sizeof(poison));sourceRecord.header[4]=s.frame[0];copyChecks++;copyErrors+=memcmp(&sourceRecord,&r,sizeof(r))!=0;
     if(addresses[active^1] && addresses[active^1]!=s.control[6])copyErrors++;addresses[active^1]=s.control[6];active^=1;
    }
    Record inactive;if(bpf_map_lookup_elem(recordFd[active^1],&key,&inactive)){runErrors++;return 4u;}
    inactiveChecks++;inactiveErrors+=memcmp(&inactive,&poison,sizeof(poison))!=0;return test.retval;
   };
   while(!status && calls<1000000u) {
    s.control[1]=0;std::fill(std::begin(s.trace),std::end(s.trace),0);status=enter(calls!=0);
    if(s.control[1]>TRACE_EVENTS){traceErrors++;break;}
    for(U64 i=0;i<s.control[1];i++)observed.push_back(s.trace[i]);
    if(!status) {
     pending++;pendingErrors+=r.header[5]!=0xdeadbeef;
     copyCalls++;
     if(!joined) {
      unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;
      if(bpf_prog_test_run_opts(copyFd,&test) || test.retval!=1 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;break;}extraCopyEntries++;
      copyErrors+=s.control[5]!=previousBase || !s.control[6] || s.control[5]==s.control[6] || s.control[7]!=copyCalls || s.frame[0]!=r.header[4];
      if(addresses[active^1] && addresses[active^1]!=s.control[6])copyErrors++;addresses[active^1]=s.control[6];
      Record destination,sourceRecord;
      if(bpf_map_lookup_elem(recordFd[active^1],&key,&destination) || bpf_map_lookup_elem(recordFd[active],&key,&sourceRecord)){runErrors++;break;}
      copyChecks++;copyErrors+=memcmp(&destination,&r,sizeof(r))!=0 || memcmp(&sourceRecord,&r,sizeof(r))!=0;
      memcpy(&poison,&r,sizeof(poison));poison.header[4]=99;
      if(bpf_map_update_elem(recordFd[active],&key,&poison,BPF_ANY)){runErrors++;break;}hostInvalidations++;active^=1;
     }
     relocations++;
    }
   }
   U64 pointer=r.header[5],result=pointer?pointer-r.header[1]:UINT64_MAX,faults=s.control[0];unsigned counts[2]={};
   for(auto e:observed){if((e>>32)>1){traceErrors++;continue;}counts[e>>32]++;}
   traceErrors+=observed!=n.events || s.control[2]!=observed.size();unsigned inputErrors=memcmp(s.input,snapshot->input,sizeof(s.input))!=0 || memcmp(s.accept,snapshot->accept,sizeof(s.accept))!=0,resultErrors=status!=1 || result!=n.result,pointerErrors=pointer!=(n.result==UINT64_MAX?0:r.header[1]+n.result);
   writeEvents(actual,c.id,result,observed);
   s.control[1]=0;std::fill(std::begin(s.trace),std::end(s.trace),0);*snapshot=s;Record before=r;unsigned done=enter()!=1 || memcmp(&s,snapshot.get(),sizeof(s)) || memcmp(&r,&before,sizeof(r));
   r.header[4]=99;if(bpf_map_update_elem(recordFd[active],&key,&r,BPF_ANY))return 4;*snapshot=s;before=r;unsigned invalid=enter()!=2 || memcmp(&s,snapshot.get(),sizeof(s)) || memcmp(&r,&before,sizeof(r));
   unsigned localErrors=pendingErrors+traceErrors+inputErrors+resultErrors+pointerErrors+faults+done+invalid+runErrors+relocationErrors+inactiveErrors+copyErrors;errors+=localErrors;
   printf("%u,%u,%u,%u,%zu,%zu,%u,%llu,%llu,%llu,%llu,%zu,%u,%u,%u,%u,%u,%u,%u,%u,%llu,%llu,%u,%u,%u,%u,%u,%llu,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u\n",variant,q,joined,c.id,c.input.size(),c.accept.size(),c.null_accept,result,n.result,r.header[1],pointer,observed.size(),counts[0],counts[1],calls,pending,status,relocations,addressChecks,inactiveChecks,firstBase,previousBase,pendingErrors,traceErrors,inputErrors,resultErrors,pointerErrors,faults,done,invalid,runErrors,relocationErrors,inactiveErrors,copyCalls,copyChecks,copyErrors,extraCopyEntries,hostInvalidations);
   }
  }
  bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,errors\n"<<inputs.size()*4<<','<<errors<<'\n';return errors?6:0;
}
