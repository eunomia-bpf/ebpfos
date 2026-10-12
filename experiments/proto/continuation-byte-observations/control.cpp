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
 puts("variant,quantum,high_bits,high_entries,injected_cells,retained_cells,id,input_bytes,accept_bytes,null_accept,result,oracle,input_base,result_pointer,reads,input_reads,accept_reads,calls,pending,status,pending_result_errors,trace_errors,input_errors,result_errors,pointer_errors,read_errors,done_errors,invalid_errors,test_run_errors");std::ofstream admission("/output/admission.csv");admission<<"variant,quantum,rc,errno,instructions,jit_bytes,map_bytes\n";std::ofstream actual("/output/events.bin",std::ios::binary);auto storage=std::make_unique<Store>();auto snapshot=std::make_unique<Store>();Store &s=*storage;
 for(unsigned variant:{401u,416u,501u,516u}) {
  unsigned q=variant%100;
  std::vector<char> log(32<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;std::string path="/"+std::to_string(variant)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(variant)+"-verifier.log")<<log.data();
  if(rc){admission<<variant<<','<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();if(q)return 4;bpf_object__close(o);continue;}
  auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;admission<<variant<<','<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();if(!q)return 5;
  std::ifstream masks("/byte-masks.txt");U64 byteMask=0;unsigned maskVariant;U64 maskValue;while(masks>>maskVariant>>maskValue)if(maskVariant==variant)byteMask=maskValue;if(!byteMask)return 7;
  for(unsigned high:{0u,1u}) {
   for(const auto &c:inputs) {
   s={};s.frame[3]=c.null_accept;s.frame[5]=0xdeadbeef;memcpy(s.input,c.input.c_str(),c.input.size()+1);memcpy(s.accept,c.accept.c_str(),c.accept.size()+1);*snapshot=s;const auto &n=expected[c.id];unsigned key=0,calls=0,pending=0,status=0,runErrors=0,pendingErrors=0,traceErrors=0,highEntries=0,injectedCells=0,retainedCells=0;observed.clear();
   auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;if(bpf_prog_test_run_opts(fd,&test) || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return test.retval;};
   while(!status && calls<1000000u) {
    bool inject=high && (s.frame[4]==1 || s.frame[4]==2);
    if(inject) {
     highEntries++;
     for(unsigned cell=0;cell<64;cell++)if(byteMask & (U64(1)<<cell)) {
      U64 upper=(0xa5b6c7d8e9f00100ULL ^ (U64(c.id+1)<<32) ^ (U64(calls+1)<<8) ^ (U64(cell)<<48)) & ~U64(255);
      s.frame[cell]=(s.frame[cell]&255)|upper;injectedCells++;
     }
    }
    s.control[1]=0;std::fill(std::begin(s.trace),std::end(s.trace),0);status=enter();if(inject)for(unsigned cell=0;cell<64;cell++)if((byteMask & (U64(1)<<cell)) && (s.frame[cell]&~U64(255)))retainedCells++;if(s.control[1]>TRACE_EVENTS){traceErrors++;break;}for(U64 i=0;i<s.control[1];i++)observed.push_back(s.trace[i]);if(!status){pending++;pendingErrors+=s.frame[5]!=0xdeadbeef;}
   }
   U64 pointer=s.frame[5],result=pointer?pointer-s.frame[1]:UINT64_MAX,faults=s.control[0];unsigned counts[2]={};for(auto e:observed){if((e>>32)>1){traceErrors++;continue;}counts[e>>32]++;}traceErrors+=observed!=n.events || s.control[2]!=observed.size();unsigned inputErrors=memcmp(s.input,snapshot->input,sizeof(s.input))!=0 || memcmp(s.accept,snapshot->accept,sizeof(s.accept))!=0,resultErrors=status!=1 || result!=n.result,pointerErrors=pointer!=(n.result==UINT64_MAX?0:s.frame[1]+n.result);writeEvents(actual,c.id,result,observed);
   s.control[1]=0;std::fill(std::begin(s.trace),std::end(s.trace),0);*snapshot=s;unsigned done=enter()!=1 || memcmp(&s,snapshot.get(),sizeof(s));s.frame[4]=99;*snapshot=s;unsigned invalid=enter()!=2 || memcmp(&s,snapshot.get(),sizeof(s));unsigned localErrors=pendingErrors+traceErrors+inputErrors+resultErrors+pointerErrors+faults+done+invalid+runErrors;
   errors+=localErrors;
   printf("%u,%u,%u,%u,%u,%u,%u,%zu,%zu,%u,%llu,%llu,%llu,%llu,%zu,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%llu,%u,%u,%u\n",variant,q,high,highEntries,injectedCells,retainedCells,c.id,c.input.size(),c.accept.size(),c.null_accept,result,n.result,s.frame[1],pointer,observed.size(),counts[0],counts[1],calls,pending,status,pendingErrors,traceErrors,inputErrors,resultErrors,pointerErrors,faults,done,invalid,runErrors);
   }
  }
  bpf_object__close(o);
 }std::ofstream("/output/verdict.csv")<<"cases,errors\n"<<inputs.size()*8<<','<<errors<<'\n';return errors?6:0;
}
