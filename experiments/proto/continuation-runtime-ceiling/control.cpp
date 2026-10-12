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
 puts("variant,bound,id,input_bytes,accept_bytes,null_accept,result,oracle,input_base,result_pointer,reads,input_reads,accept_reads,calls,yields,inner_calls,handoffs,status,address_checks,selector_checks,inactive_checks,last_copy_checks,first_record_base,last_record_base,trace_errors,input_errors,result_errors,pointer_errors,read_errors,done_errors,invalid_errors,test_run_errors,relocation_errors,selector_errors,inactive_errors,copy_errors");
 std::ofstream admission("/output/admission.csv");admission<<"variant,bound,rc,errno,instructions,jit_bytes,map_bytes\n";
 std::ofstream allocations("/output/allocations.csv");allocations<<"variant,role,map_id,key_size,value_size,max_entries,map_type\n";
 std::ofstream guards("/output/guards.csv");guards<<"variant,raw_ceiling,phase,status,source_unchanged,record_a_unchanged,record_b_unchanged,test_run_errors,errors\n";
 std::ofstream actual("/output/events.bin",std::ios::binary);auto storage=std::make_unique<Store>(),snapshot=std::make_unique<Store>();Store &s=*storage;unsigned executed=0,rejected=0;
 for(unsigned variant:{928u,1001u,1008u,1032u,1127u,1128u}) {
  bool dynamic=variant>=1000;unsigned bound=dynamic?variant-1000:variant-800;std::vector<char> log(32<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;
  std::string path="/"+std::to_string(dynamic?1000:variant)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;
  std::ofstream("/output/"+std::to_string(variant)+"-verifier.log")<<log.data();
  if(rc){admission<<variant<<','<<bound<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();rejected++;if(!libbpf_get_error(o))bpf_object__close(o);continue;}
  auto *program=bpf_object__find_program_by_name(o,"repeat_entry");if(!program)return 4;int fd=bpf_program__fd(program),mapfd=-1,recordFd[2]={-1,-1};bpf_map *map;
  bpf_object__for_each_map(map,o){const char *name=bpf_map__name(map);if(strstr(name,".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);if(!strcmp(name,"record_a"))recordFd[0]=bpf_map__fd(map);if(!strcmp(name,"record_b"))recordFd[1]=bpf_map__fd(map);}
  bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || recordFd[0]<0 || recordFd[1]<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;
  admission<<variant<<','<<bound<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)+2*sizeof(Record)<<'\n';admission.flush();
  for(unsigned which=0;which<3;which++){bpf_map_info mi={};unsigned msize=sizeof(mi);if(bpf_map_get_info_by_fd(which==2?mapfd:recordFd[which],&mi,&msize))return 4;allocations<<variant<<','<<(which==0?"record_a":which==1?"record_b":"source")<<','<<mi.id<<','<<mi.key_size<<','<<mi.value_size<<','<<mi.max_entries<<','<<mi.type<<'\n';}allocations.flush();
  if(dynamic) {
   for(U64 ceiling:{0ull,129ull,1ull<<32,(1ull<<32)+8,1ull<<63,~0ull})for(U64 phase:{0ull,1ull,2ull,3ull,99ull}) {
   memset(&s,0x3c,sizeof(s));s.ceiling=ceiling;*snapshot=s;Record before[2],after[2];memset(&before[0],0xa5,sizeof(Record));memset(&before[1],0x5a,sizeof(Record));before[0].header[4]=before[1].header[4]=phase;unsigned key=0;
   if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY) || bpf_map_update_elem(recordFd[0],&key,&before[0],BPF_ANY) || bpf_map_update_elem(recordFd[1],&key,&before[1],BPF_ANY))return 4;
   unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;
   unsigned failed=bpf_prog_test_run_opts(fd,&test)!=0;
   if(bpf_map_lookup_elem(mapfd,&key,&s) || bpf_map_lookup_elem(recordFd[0],&key,&after[0]) || bpf_map_lookup_elem(recordFd[1],&key,&after[1]))return 4;
   bool sameSource=!memcmp(&s,snapshot.get(),sizeof(s)),sameA=!memcmp(&before[0],&after[0],sizeof(Record)),sameB=!memcmp(&before[1],&after[1],sizeof(Record));
   unsigned bad=failed || test.retval!=5 || !sameSource || !sameA || !sameB;errors+=bad;
   guards<<variant<<','<<ceiling<<','<<phase<<','<<test.retval<<','<<sameSource<<','<<sameA<<','<<sameB<<','<<failed<<','<<bad<<'\n';
   }
  }
  guards.flush();
  for(const auto &c:inputs) {
   s={};s.ceiling=bound;memcpy(s.input,c.input.c_str(),c.input.size()+1);memcpy(s.accept,c.accept.c_str(),c.accept.size()+1);*snapshot=s;const auto &n=expected[c.id];
   Record r={};memset((unsigned char *)&r+75,0x5a,5);r.header[3]=c.null_accept;r.header[5]=0xdeadbeef;Record inactive;memset(&inactive,0xcc,sizeof(inactive));inactive.header[4]=99;
   unsigned key=0,active=0,calls=0,yields=0,innerCalls=0,handoffs=0,status=0,runErrors=0,traceErrors=0,addressChecks=0,selectorChecks=0,inactiveChecks=0,copyChecks=0,relocationErrors=0,selectorErrors=0,inactiveErrors=0,copyErrors=0;
   U64 addresses[2]={},previousBase=0,firstBase=0;unsigned previousSelector=0;observed.clear();
   if(bpf_map_update_elem(recordFd[0],&key,&r,BPF_ANY) || bpf_map_update_elem(recordFd[1],&key,&inactive,BPF_ANY))return 4;
   auto enter=[&](){
    selectorErrors+=s.control[3]!=active;s.frame[3]=0;std::fill(std::begin(s.handoff_events),std::end(s.handoff_events),0);
    if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}
    unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;
    if(bpf_prog_test_run_opts(fd,&test) || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;
    U64 count=s.frame[3];if(!count || count>bound){selectorErrors++;return 4u;}
    for(unsigned i=0;i<count;i++) {
     U64 base=s.handoff_events[0+i*4],selected=s.handoff_events[1+i*4],returned=s.handoff_events[2+i*4],copies=s.handoff_events[3+i*4];innerCalls++;
     if(!base)relocationErrors++;if(!firstBase)firstBase=base;
     if(previousBase){addressChecks++;relocationErrors+=(base!=previousBase)!=(active!=previousSelector);}
     if(addresses[active] && addresses[active]!=base)relocationErrors++;addresses[active]=base;if(addresses[0] && addresses[1] && addresses[0]==addresses[1])relocationErrors++;previousBase=base;previousSelector=active;
     if(returned==0){handoffs++;active^=1;}
     selectorChecks++;selectorErrors+=selected!=active || copies!=handoffs || (i+1<count && returned!=0) || (i+1==count && returned!=test.retval);
    }
    selectorErrors+=s.control[3]!=active || s.control[7]!=handoffs || s.control[4]!=previousBase || (test.retval==0 && count!=bound);
    if(bpf_map_lookup_elem(recordFd[active],&key,&r) || bpf_map_lookup_elem(recordFd[active^1],&key,&inactive)){runErrors++;return 4u;}
    inactiveChecks++;inactiveErrors+=inactive.header[4]!=99;
    if(test.retval==0) {
     // Only the last copy remains directly observable after several handoffs.
     Record before;memcpy(&before,&inactive,sizeof(before));before.header[4]=s.frame[0];copyChecks++;
     copyErrors+=s.frame[0]<1 || s.frame[0]>2 || r.header[4]!=s.frame[0] || r.header[5]!=0xdeadbeef || memcmp(&before,&r,sizeof(r))!=0;
     relocationErrors+=s.control[5]!=previousBase || !s.control[6] || s.control[5]==s.control[6];
     if(addresses[active] && addresses[active]!=s.control[6])relocationErrors++;addresses[active]=s.control[6];
    }
    return test.retval;
   };
   while(!status && calls<1000000u) {
    s.control[1]=0;std::fill(std::begin(s.trace),std::end(s.trace),0);status=enter();
    if(s.control[1]>TRACE_EVENTS){traceErrors++;break;}for(U64 i=0;i<s.control[1];i++)observed.push_back(s.trace[i]);if(!status)yields++;
   }
   U64 pointer=r.header[5],result=pointer?pointer-r.header[1]:UINT64_MAX,faults=s.control[0];unsigned counts[2]={};for(auto e:observed){if((e>>32)>1){traceErrors++;continue;}counts[e>>32]++;}
   traceErrors+=observed!=n.events || s.control[2]!=observed.size();unsigned inputErrors=(s.ceiling!=bound) || memcmp(s.input,snapshot->input,sizeof(s.input))!=0 || memcmp(s.accept,snapshot->accept,sizeof(s.accept))!=0,resultErrors=status!=1 || result!=n.result,pointerErrors=pointer!=(n.result==UINT64_MAX?0:r.header[1]+n.result);writeEvents(actual,c.id,result,observed);
   auto stable=[&](){return s.ceiling==snapshot->ceiling && memcmp(s.input,snapshot->input,sizeof(s.input))==0 && memcmp(s.accept,snapshot->accept,sizeof(s.accept))==0 && memcmp(s.control,snapshot->control,sizeof(s.control))==0 && memcmp(s.frame,snapshot->frame,3*sizeof(U64))==0 && memcmp(s.trace,snapshot->trace,sizeof(s.trace))==0;};
   s.control[1]=0;std::fill(std::begin(s.trace),std::end(s.trace),0);*snapshot=s;Record before,oldInactive;memcpy(&before,&r,sizeof(before));memcpy(&oldInactive,&inactive,sizeof(inactive));unsigned done=enter()!=1 || !stable() || memcmp(&r,&before,sizeof(r)) || memcmp(&inactive,&oldInactive,sizeof(inactive));
   r.header[4]=99;if(bpf_map_update_elem(recordFd[active],&key,&r,BPF_ANY))return 4;*snapshot=s;memcpy(&before,&r,sizeof(before));unsigned invalid=enter()!=2 || !stable() || memcmp(&r,&before,sizeof(r)) || memcmp(&inactive,&oldInactive,sizeof(inactive));
   unsigned local=traceErrors+inputErrors+resultErrors+pointerErrors+faults+done+invalid+runErrors+relocationErrors+selectorErrors+inactiveErrors+copyErrors;errors+=local;executed++;
   printf("%u,%u,%u,%zu,%zu,%u,%llu,%llu,%llu,%llu,%zu,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%llu,%llu,%u,%u,%u,%u,%llu,%u,%u,%u,%u,%u,%u,%u\n",variant,bound,c.id,c.input.size(),c.accept.size(),c.null_accept,result,n.result,r.header[1],pointer,observed.size(),counts[0],counts[1],calls,yields,innerCalls,handoffs,status,addressChecks,selectorChecks,inactiveChecks,copyChecks,firstBase,previousBase,traceErrors,inputErrors,resultErrors,pointerErrors,faults,done,invalid,runErrors,relocationErrors,selectorErrors,inactiveErrors,copyErrors);
  }
  bpf_object__close(o);
 }
 std::ofstream("/output/verdict.csv")<<"cases,rejected_programs,errors\n"<<executed<<','<<rejected<<','<<errors<<'\n';return errors?6:0;
}
