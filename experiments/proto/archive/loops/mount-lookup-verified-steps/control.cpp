// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <memory>
#include <cstdarg>
#include <algorithm>
#include "cases.h"
extern "C" {alignas(64) U64 mount_input[INPUT_WORDS];void *lookup_native(void *,void *);void *lookup_traced(void *,void *);}
static Store *observed;
extern "C" U64 native_read(U64 address,U64 width,U64 pointer,U64 is_volatile) {
 U64 base=(U64)mount_input,offset=address-base,value=0;
 if((width!=4 && width!=8) || offset>sizeof(mount_input)-width){observed->control[0]++;return 0;}
 memcpy(&value,(void *)address,width);U64 n=observed->control[1]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=offset;observed->trace[n][1]=width|(pointer?256:0)|(is_volatile?512:0);observed->trace[n][2]=pointer && value?value-base:value;}else observed->control[0]++;
 return value;
}
static U64 normalized(void *value,U64 base){return value?(U64)value-base:0;}
struct Oracle {U64 result,reads,bucket;std::vector<U64> trace;};
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
static unsigned compareTrace(const Store &s,const Oracle &o,unsigned bucket) {
 U64 n=s.control[1];if(n!=o.reads || n>TRACE_EVENTS)return 1;unsigned bad=0,heads=0;
 for(U64 i=0;i<n;i++) {
  U64 address=s.trace[i][0],reference=o.trace[i*4];
  if(bucketRead(address) || bucketRead(reference)) {heads++;bad+=address!=BUCKET_OFFSET+bucket*8 || reference!=BUCKET_OFFSET+o.bucket*8;}
  else bad+=address!=reference;
  for(unsigned j=1;j<4;j++)bad+=s.trace[i][j]!=o.trace[i*4+j];
 }return bad+(heads!=1);
}
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;auto cases=plans();unsigned errors=0;libbpf_set_print(diagnostic);
 auto storage=std::make_unique<Store>();auto snapshot=std::make_unique<Store>();Store &s=*storage;
 if(native) {
  std::ofstream oracle("/output/oracle.bin",std::ios::binary);puts("id,bits,nodes,mode,low,pattern,bucket,result,traced_result,expected,reads,point_reads,input_errors,errors");
  for(const auto &p:cases) {
   U64 base=(U64)mount_input,expected=initialize(s,p,base);memcpy(mount_input,s.input,sizeof(mount_input));
   U64 result=normalized(lookup_native((void *)s.frame[1],(void *)s.frame[2]),base);unsigned inputErrors=memcmp(s.input,mount_input,sizeof(mount_input))!=0;
   observed=&s;U64 traced=normalized(lookup_traced((void *)s.frame[1],(void *)s.frame[2]),base);inputErrors+=memcmp(s.input,mount_input,sizeof(mount_input))!=0;
   unsigned bucket=hashKey(s.frame[1],s.frame[2],p.bits),heads=0,points=0;for(U64 i=0;i<s.control[1] && i<TRACE_EVENTS;i++) {
    if(bucketRead(s.trace[i][0])){heads++;inputErrors+=s.trace[i][0]!=BUCKET_OFFSET+bucket*8;}
    points+=s.trace[i][0]>=NODE_OFFSET && (s.trace[i][0]-NODE_OFFSET)%NODE_BYTES==POINT_FIELD;
   }
   bool bad=result!=expected || traced!=result || inputErrors || s.control[0] || s.control[1]>TRACE_EVENTS || heads!=1;errors+=bad;
   U64 header[4]={p.id,result,s.control[1],bucket};oracle.write((char *)header,sizeof(header));oracle.write((char *)s.trace,s.control[1]*4*sizeof(U64));
   printf("%u,%u,%u,%u,%u,%u,%u,%llu,%llu,%llu,%llu,%u,%u,%u\n",p.id,p.bits,p.nodes,p.mode,p.low,p.pattern,bucket,result,traced,expected,s.control[1],points,inputErrors,bad);
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.bin",std::ios::binary);std::vector<Oracle> expected;
 for(const auto &p:cases){U64 h[4];if(!oracle.read((char *)h,sizeof(h)) || h[0]!=p.id || h[2]>TRACE_EVENTS)return 3;Oracle o={h[1],h[2],h[3],std::vector<U64>(h[2]*4)};if(!oracle.read((char *)o.trace.data(),o.trace.size()*sizeof(U64)))return 3;expected.push_back(std::move(o));}char extra;if(oracle.read(&extra,1))return 3;
 puts("quantum,id,bits,nodes,mode,low,pattern,bucket,native_bucket,result,oracle,reads,point_reads,calls,pending,pending_result_errors,trace_errors,input_errors,result_errors,read_errors,done_errors,invalid_errors,test_run_errors");
 std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";std::ofstream actual("/output/events.bin",std::ios::binary);
 for(unsigned q:{0u,1u,16u}) {
  std::vector<char> log(32<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;
  std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();
  if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();if(q)return 4;bpf_object__close(o);continue;}
  auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);
  bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();if(!q)return 5;
  auto run=[&](){unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;if(bpf_prog_test_run_opts(fd,&test))return 4u;return test.retval;};
  s={};s.frame[4]=88;unsigned key=0;if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY) || run()!=3 || bpf_map_lookup_elem(mapfd,&key,&s))return 7;U64 base=s.frame[0];if(!base)return 7;
  for(const auto &p:cases) {
   U64 ref=initialize(s,p,base);auto &n=expected[p.id];if(ref!=n.result)return 3;*snapshot=s;unsigned bucket=hashKey(s.frame[1],s.frame[2],p.bits),calls=0,pending=0,status=0,runErrors=0,pendingErrors=0;
   auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned value=run();if(value==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return value;};
   while(!status && calls<8192){status=enter();if(!status){pending++;pendingErrors+=s.frame[5]!=0xdeadbeef;}}
   U64 result=s.frame[5]?s.frame[5]-base:0,reads=s.control[1],readErrors=s.control[0];unsigned points=0;for(U64 i=0;i<reads && i<TRACE_EVENTS;i++)points+=s.trace[i][0]>=NODE_OFFSET && (s.trace[i][0]-NODE_OFFSET)%NODE_BYTES==POINT_FIELD;
   unsigned resultErrors=status!=1 || result!=n.result,traceErrors=compareTrace(s,n,bucket),inputErrors=memcmp(snapshot->input,s.input,sizeof(s.input))!=0;
   U64 h[4]={p.id,result,reads,bucket};actual.write((char *)h,sizeof(h));if(reads<=TRACE_EVENTS)actual.write((char *)s.trace,reads*4*sizeof(U64));
   *snapshot=s;unsigned doneErrors=enter()!=1 || memcmp(&s,snapshot.get(),sizeof(s));s.frame[4]=99;*snapshot=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,snapshot.get(),sizeof(s));errors+=pendingErrors+resultErrors+traceErrors+inputErrors+readErrors+doneErrors+invalidErrors+runErrors;
   printf("%u,%u,%u,%u,%u,%u,%u,%u,%llu,%llu,%llu,%llu,%u,%u,%u,%u,%u,%u,%u,%llu,%u,%u,%u\n",q,p.id,p.bits,p.nodes,p.mode,p.low,p.pattern,bucket,n.bucket,result,n.result,reads,points,calls,pending,pendingErrors,traceErrors,inputErrors,resultErrors,readErrors,doneErrors,invalidErrors,runErrors);
  }bpf_object__close(o);
 }std::ofstream("/output/verdict.csv")<<"cases,errors\n"<<cases.size()*2<<','<<errors<<'\n';return errors?6:0;
}
