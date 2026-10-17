// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstdarg>
#include <fstream>
#include <memory>
#include "cases.h"
extern "C" {void hint_native(void *,bool);void hint_traced(void *,bool);}
static Store *observed;
static U64 nativeBase;
static void event(U64 offset,U64 flags,U64 value) {
 U64 n=observed->control[0]++;if(n<TRACE_EVENTS){observed->trace[n][0]=offset;observed->trace[n][1]=flags;observed->trace[n][2]=value;}else observed->control[1]++;
}
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 offset=address-nativeBase,value=0;
 if(offset>sizeof(observed->input)-8 || (offset&3) || (width!=4 && width!=8)){observed->control[1]++;return 0;}
 memcpy(&value,(char *)observed->input+offset,width);event(offset,(width<<1)|(pointer?512:0),pointer?value-nativeBase+ADDRESS_BASE:value);return value;
}
extern "C" void native_write(U64 address,U64 width,U64 value) {
 U64 offset=address-nativeBase;
 if(width==4 && offset>=MD_OFFSET && offset<MD_OFFSET+32 && !(offset&3))memcpy((char *)observed->input+offset,&value,4);else observed->control[1]++;
 event(offset,(width<<1)|256,value);
}
static void rebase(Store &s,bool native){U64 pointer=(native?(U64)s.input:ADDRESS_BASE)+BLOCKS_OFFSET;memcpy((char *)s.input+PTR_OFFSET,&pointer,8);}
static unsigned modelErrors(const Store &s,const std::vector<unsigned char> &free) {
 auto best=largest(free);U32 fields[8];memcpy(fields,(char *)s.input+MD_OFFSET,32);
 return fields[2]!=best.size || (best.size && fields[3]!=best.start);
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;libbpf_set_print(diagnostic);auto cases=plans();unsigned errors=0;
 auto store=std::make_unique<Store>();auto original=std::make_unique<Store>();auto prefix=std::make_unique<Store>();Store &s=*store;
 if(native) {
  puts("id,blocks,pattern,mode,events,reads,writes,contig_start,contig_size,original_errors,model_errors,faults");std::ofstream oracle("/output/oracle.bin",std::ios::binary);
  for(const auto &p:cases) {
   auto free=initialize(s,p);*original=s;rebase(*original,true);hint_native(original->input,p.mode==1);rebase(*original,false);
   observed=&s;nativeBase=(U64)s.input;rebase(s,true);hint_traced(s.input,p.mode==1);rebase(s,false);
   unsigned mismatch=memcmp(s.input,original->input,sizeof(s.input))!=0,model=modelErrors(s,free);U64 reads=0,writes=0;
   for(U64 i=0;i<s.control[0] && i<TRACE_EVENTS;i++)(s.trace[i][1]&256?writes:reads)++;
   errors+=mismatch+model+s.control[1];U32 fields[8];memcpy(fields,(char *)s.input+MD_OFFSET,32);
   printf("%u,%u,%u,%u,%llu,%llu,%llu,%u,%u,%u,%u,%llu\n",p.id,p.blocks,p.pattern,p.mode,s.control[0],reads,writes,fields[3],fields[2],mismatch,model,s.control[1]);
   oracle.write((char *)&s.control[0],sizeof(U64));oracle.write((char *)s.input,sizeof(s.input));oracle.write((char *)s.trace,s.control[0]*3*sizeof(U64));
  }return errors?3:0;
 }
 auto expected=std::make_unique<Store>();
 std::ifstream records("/slots.txt");unsigned slotsByQuantum[17]={},quantum,slots;while(records>>quantum>>slots){if(quantum>16 || slots>FRAME_WORDS)return 3;slotsByQuantum[quantum]=slots;}
 puts("quantum,id,blocks,pattern,mode,events,reads,writes,contig_start,contig_size,calls,pending,pending_with_writes,trace_errors,input_errors,prefix_errors,faults,done_errors,invalid_errors,test_run_errors");std::ofstream admissions("/output/admission.csv");admissions<<"quantum,rc,errno,instructions,jit_bytes,map_bytes,record_slots\n";
 for(unsigned q:{0u,1u,16u}) {
  if(slotsByQuantum[q]<6)return 3;std::vector<char> log(32<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;
  std::string name="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(name.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admissions<<q<<','<<rc<<','<<saved<<",0,0,0,"<<slotsByQuantum[q]<<'\n';admissions.flush();if(q)return 4;bpf_object__close(o);continue;}
  auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);
  bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;admissions<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<','<<slotsByQuantum[q]<<'\n';admissions.flush();if(!q)return 5;
  std::ifstream oracle("/oracle.bin",std::ios::binary);
  for(const auto &p:cases) {
   auto &n=*expected;n={};if(!oracle.read((char *)&n.control[0],sizeof(U64)) || n.control[0]>TRACE_EVENTS || !oracle.read((char *)n.input,sizeof(n.input)) || !oracle.read((char *)n.trace,n.control[0]*3*sizeof(U64)))return 3;
   initialize(s,p);*prefix=s;unsigned key=0,calls=0,pending=0,dirty=0,status=0,runErrors=0,traceErrors=0,prefixErrors=0;U64 checked=0,writeCount=0,reads=0;
   auto run=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;if(bpf_prog_test_run_opts(fd,&test) || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return test.retval;};
   while(!status && calls<20000) {
    status=run();U64 end=s.control[0];if(end>n.control[0] || end>TRACE_EVENTS){traceErrors++;break;}
    traceErrors+=memcmp(s.trace,n.trace,end*3*sizeof(U64))!=0;
    for(;checked<end;checked++){U64 offset=n.trace[checked][0],flags=n.trace[checked][1],v=n.trace[checked][2];if(flags&256){if(offset+4<=sizeof(prefix->input))memcpy((char *)prefix->input+offset,&v,4);else prefixErrors++;writeCount++;}else reads++;}
    prefixErrors+=memcmp(prefix->input,s.input,sizeof(s.input))!=0;if(!status){pending++;dirty+=writeCount!=0;}
   }
   unsigned inputErrors=memcmp(n.input,s.input,sizeof(s.input))!=0;traceErrors+=status!=1 || checked!=n.control[0];U64 faults=s.control[1],events=s.control[0];U32 fields[8];memcpy(fields,(char *)s.input+MD_OFFSET,32);
   *original=s;unsigned doneErrors=run()!=1 || memcmp(&s,original.get(),sizeof(s));s.frame[4]=999;*original=s;unsigned invalidErrors=run()!=2 || memcmp(&s,original.get(),sizeof(s));errors+=traceErrors+inputErrors+prefixErrors+faults+doneErrors+invalidErrors+runErrors;
   printf("%u,%u,%u,%u,%u,%llu,%llu,%llu,%u,%u,%u,%u,%u,%u,%u,%u,%llu,%u,%u,%u\n",q,p.id,p.blocks,p.pattern,p.mode,events,reads,writeCount,fields[3],fields[2],calls,pending,dirty,traceErrors,inputErrors,prefixErrors,faults,doneErrors,invalidErrors,runErrors);
  }char extra;if(oracle.read(&extra,1))return 3;bpf_object__close(o);
 }std::ofstream("/output/verdict.csv")<<"cases,errors\n"<<cases.size()*2<<','<<errors<<'\n';return errors?6:0;
}
