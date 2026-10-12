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
extern "C" {int parser_native(const char *,unsigned,U64 *);int parser_observed(const char *,unsigned,U64 *);}
static constexpr U64 SENTINEL=0x2468ace013579bdfULL,BEFORE=0x1122334455667788ULL,AFTER=0x8877665544332211ULL;static constexpr U64 NEIGHBOR=0xdadababeabbaf00dULL;
struct Buffer {unsigned char input[INPUT_BYTES];U64 before;Output output;U64 after;};
static void setup(Buffer &b,const Case &c){memset(&b,0,sizeof(b));memset(b.input,0xa5,sizeof(b.input));memcpy(b.input,c.input.c_str(),c.input.size()+1);b.before=BEFORE;b.output={SENTINEL,NEIGHBOR};b.after=AFTER;}
static const char *input_base;static U64 *output_base;static std::vector<U64> reads,stores,calls,loads;
extern "C" U64 native_read(U64 address){U64 index=address-(U64)input_base;if(index>=INPUT_BYTES)__builtin_trap();unsigned byte=*(const unsigned char *)address;reads.push_back((index<<8)|byte);return byte;}
extern "C" U64 native_store64(U64 *out,U64 value,U64 kind){if(kind>2 || (kind==2 && out!=output_base) || *out!=value)__builtin_trap();stores.insert(stores.end(),{kind,64,value,*out,reads.size()});return 1;}
extern "C" U64 native_call(U64 level,U64 input,U64 base,U64 limit){calls.insert(calls.end(),{level,input-(U64)input_base,base,limit});return 1;}
extern "C" U64 native_local_load(U64 value,U64 level){loads.insert(loads.end(),{level,value,reads.size()});return value;}
struct Oracle {U64 result,value;std::vector<U64> reads,stores,calls,loads;};
static void write(std::ofstream &f,U64 id,U64 result,U64 value,const std::vector<U64> &r,const std::vector<U64> &s,const std::vector<U64> &c,const std::vector<U64> &l){U64 h[7]={id,result,value,r.size(),s.size()/5,c.size()/4,l.size()/3};f.write((char *)h,sizeof(h));for(auto *v:{&r,&s,&c,&l})f.write((char *)v->data(),v->size()*8);}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
int main(int argc,char **argv){
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;auto inputs=cases();unsigned errors=0;libbpf_set_print(diagnostic);
 if(native){puts("id,base,input_bytes,result,value,reads,stores,calls,loads,errors");std::ofstream out("/output/oracle.bin",std::ios::binary);
  for(const auto &c:inputs){Buffer original,observed,expected;setup(original,c);setup(observed,c);setup(expected,c);int result=parser_native((char *)original.input,c.base,&original.output.value);input_base=(char *)observed.input;output_base=&observed.output.value;reads.clear();stores.clear();calls.clear();loads.clear();int traced=parser_observed(input_base,c.base,output_base);expected.output.value=c.value;unsigned bad=result!=traced || result!=c.result || memcmp(&original,&observed,sizeof(original)) || memcmp(&original,&expected,sizeof(original));errors+=bad;write(out,c.id,uint32_t(result),original.output.value,reads,stores,calls,loads);
   printf("%u,%u,%zu,%d,%llu,%zu,%zu,%zu,%zu,%u\n",c.id,c.base,c.input.size(),result,original.output.value,reads.size(),stores.size()/5,calls.size()/4,loads.size()/3,bad);
  }return errors?3:0;
 }
 std::ifstream in("/oracle.bin",std::ios::binary);std::vector<Oracle> expected;for(const auto &c:inputs){U64 h[7];if(!in.read((char *)h,sizeof(h)) || h[0]!=c.id || h[3]>10000 || h[4]>STORE_EVENTS || h[5]>8 || h[6]>8)return 3;Oracle n={h[1],h[2],std::vector<U64>(h[3]),std::vector<U64>(h[4]*5),std::vector<U64>(h[5]*4),std::vector<U64>(h[6]*3)};for(auto *v:{&n.reads,&n.stores,&n.calls,&n.loads})if(!in.read((char *)v->data(),v->size()*8))return 3;if(n.result!=uint32_t(c.result) || n.value!=c.value)return 3;expected.push_back(std::move(n));}char extra;if(in.read(&extra,1))return 3;
 struct Layout {U64 variant,own,total,first,second,innerBytes,innerOwn,outerLocal,innerLocal;};std::ifstream layoutFile("/layouts.txt");std::vector<Layout> layouts;for(unsigned q:{101u,116u,201u,216u}){Layout l={};if(!(layoutFile>>l.variant>>l.own>>l.total>>l.first>>l.second>>l.innerBytes>>l.innerOwn>>l.outerLocal>>l.innerLocal) || l.variant!=q || l.total>sizeof(Store::frame) || l.first!=l.own || l.second+l.innerBytes!=l.total || l.innerBytes<=l.innerOwn)return 3;layouts.push_back(l);}
 puts("variant,sequence,id,base,input_bytes,result,oracle_result,value,oracle_value,outer_local,inner_local,reads,stores,calls,loads,entries,pending,inner_returns,outer_returns,return_match,output_match,store_match,load_match,guard_errors,errors");
 std::ofstream admission("/output/admission.csv");admission<<"variant,rc,errno,instructions,jit_bytes,map_bytes\n";std::ofstream events("/output/events.bin",std::ios::binary),entryLog("/output/entries.csv");entryLog<<"variant,sequence,id,entry,outer_phase,inner_phase,leaf_phase,status,outer_local,inner_local,output,reads_added,stores_added,loads_added,errors\n";
 auto data=std::make_unique<Store>();Store &s=*data;unsigned comparisons=0,wrongReturns=0,wrongOutputs=0;
 for(const auto &l:layouts){unsigned q=l.variant;bool shared=true;std::vector<char> log(32<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;std::string path="/"+std::to_string(q)+".o";auto *object=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(object);if(!rc)rc=bpf_object__load(object);int savedErrno=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();if(rc){admission<<q<<','<<rc<<','<<savedErrno<<",0,0,0\n";admission.flush();return 4;}
  auto *program=bpf_object__next_program(object,nullptr);int fd=bpf_program__fd(program),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,object)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();
  s={};for(auto &word:s.frame)word=0xcdcdcdcdcdcdcdcdULL;
  for(unsigned sequence=0;sequence<2;sequence++){
   for(unsigned ordinal=0;ordinal<inputs.size();ordinal++){
   const auto &c=inputs[sequence?inputs.size()-1-ordinal:ordinal];const auto &n=expected[c.id];Buffer initial;setup(initial,c);U64 retained[128];memcpy(retained,s.frame,sizeof(retained));s={};memcpy(s.frame,retained,sizeof(retained));memcpy(s.input,initial.input,sizeof(s.input));s.output=initial.output;s.out_before=BEFORE;s.out_after=AFTER;for(unsigned i=0;i<l.own/8;i++)s.frame[i]=0;s.frame[2]=c.base;s.frame[5]=SENTINEL;unsigned site=n.calls.at(0);if(site>1)return 3;U64 inner=site?l.second:l.first,leaf=inner+l.innerOwn,innerLocal=inner+l.innerLocal,inactive=site?l.first:l.second;
   std::vector<U64> r,st,ca,lo;unsigned entries=0,pending=0,innerReturns=0,outerReturns=0,bad=0,guardErrors=0;
   auto enter=[&](bool completed){U64 oldStores=s.store_count,oldLoads=s.load_count,oldCalls=s.call_count;s.controls[1]=0;unsigned key=0,entryErrors=0;if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY))return 4u;unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;if(bpf_prog_test_run_opts(fd,&test) || bpf_map_lookup_elem(mapfd,&key,&s))return 4u;entries++;
    if(s.controls[1]>TRACE_EVENTS || s.store_count>STORE_EVENTS || s.call_count>8 || s.load_count>8 || oldStores>s.store_count || oldLoads>s.load_count || oldCalls>s.call_count)return 4u;
    for(U64 i=0;i<s.controls[1];i++)r.push_back(s.trace[i]);for(U64 i=oldStores;i<s.store_count;i++)st.insert(st.end(),s.store_events[i],s.store_events[i]+5);for(U64 i=oldCalls;i<s.call_count;i++)ca.insert(ca.end(),s.call_events[i],s.call_events[i]+4);for(U64 i=oldLoads;i<s.load_count;i++)lo.insert(lo.end(),s.load_events[i],s.load_events[i]+3);
    entryErrors+=s.controls[0]!=0 || s.out_before!=BEFORE || s.out_after!=AFTER || s.output.neighbor!=NEIGHBOR || memcmp(s.input,initial.input,sizeof(s.input));for(unsigned i=l.total/8;i<128;i++)entryErrors+=s.frame[i]!=0xcdcdcdcdcdcdcdcdULL;if(!shared)for(unsigned i=inactive/8;i<(inactive+l.innerBytes)/8;i++)entryErrors+=s.frame[i]!=0xcdcdcdcdcdcdcdcdULL;
    if(completed)entryErrors+=s.controls[1]!=0 || s.store_count!=oldStores || s.call_count!=oldCalls || s.load_count!=oldLoads;else{pending+=test.retval==0;innerReturns+=s.frame[inner/8+4]==2;outerReturns+=s.frame[4]==3 || s.frame[4]==4;}
    entryLog<<q<<','<<sequence<<','<<c.id<<','<<entries<<','<<s.frame[4]<<','<<s.frame[inner/8+4]<<','<<s.frame[leaf/8+4]<<','<<test.retval<<','<<s.frame[l.outerLocal/8]<<','<<s.frame[innerLocal/8]<<','<<s.output.value<<','<<s.controls[1]<<','<<s.store_count-oldStores<<','<<s.load_count-oldLoads<<','<<entryErrors<<'\n';bad+=entryErrors;return test.retval;
   };
   unsigned status=0;while(!status && entries<10000)status=enter(false);if(status!=1)return 5;unsigned sourceEntries=entries;bool retMatch=uint32_t(s.frame[5])==uint32_t(n.result),outMatch=s.output.value==n.value,storeMatch=st==n.stores,loadMatch=lo==n.loads;bad+=r!=n.reads || ca!=n.calls || s.controls[2]!=r.size();bad+=!retMatch || !outMatch || !storeMatch || !loadMatch;wrongReturns+=!retMatch;wrongOutputs+=!outMatch;
   write(events,c.id,s.frame[5],s.output.value,r,st,ca,lo);for(unsigned repeat=0;repeat<3;repeat++){auto before=s;before.controls[1]=0;if(enter(true)!=1)guardErrors++;guardErrors+=memcmp(&s,&before,sizeof(s))!=0;}errors+=bad+guardErrors;comparisons++;
   printf("%u,%u,%u,%u,%zu,%d,%d,%llu,%llu,%llu,%llu,%zu,%zu,%zu,%zu,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u\n",q,sequence,c.id,c.base,c.input.size(),int32_t(s.frame[5]),int32_t(n.result),s.output.value,n.value,s.frame[l.outerLocal/8],s.frame[innerLocal/8],r.size(),st.size()/5,ca.size()/4,lo.size()/3,sourceEntries,pending,innerReturns,outerReturns,retMatch,outMatch,storeMatch,loadMatch,guardErrors,bad+guardErrors);
   }
  }
  bpf_object__close(object);
 }
 std::ofstream("/output/verdict.csv")<<"comparisons,correct_comparisons,wrong_returns,wrong_outputs,errors\n"<<comparisons<<','<<inputs.size()*8<<','<<wrongReturns<<','<<wrongOutputs<<','<<errors<<'\n';return errors?6:0;
}
