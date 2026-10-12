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
static constexpr U64 SENTINEL=0x2468ace013579bdfULL,BEFORE=0x1122334455667788ULL,AFTER=0x8877665544332211ULL;
struct Buffer {unsigned char input[INPUT_BYTES];U64 before;Output output;U64 after;};
static void setup(Buffer &b,const Case &c){memset(b.input,0xa5,sizeof(b.input));memcpy(b.input,c.input.c_str(),c.input.size()+1);b.before=BEFORE;b.output.value=SENTINEL;b.after=AFTER;}
static const char *input_base;static U64 *output_base,*local_base;static std::vector<U64> reads,stores,calls,loads;
extern "C" U64 native_read(U64 address){U64 index=address-(U64)input_base;if(index>=INPUT_BYTES)__builtin_trap();unsigned byte=*(const unsigned char *)address;reads.push_back((index<<8)|byte);return byte;}
extern "C" U64 native_store(U64 *out,U64 value,U64 kind){if(kind>1 || (kind==1 && out!=output_base) || *out!=value)__builtin_trap();if(kind==0 && stores.empty())local_base=out;stores.insert(stores.end(),{kind,value,*out,reads.size(),out==(kind?output_base:local_base),0});return 1;}
extern "C" U64 native_call(U64 input,U64 base,U64 limit){calls.insert(calls.end(),{input-(U64)input_base,base,limit});return 1;}
extern "C" U64 native_local_load(U64 value){loads.insert(loads.end(),{value,reads.size()});return value;}
struct Oracle {U64 result,value,local;std::vector<U64> reads,stores,calls,loads;};
static void write(std::ofstream &f,U64 id,U64 result,U64 value,U64 local,const std::vector<U64> &r,const std::vector<U64> &s,const std::vector<U64> &c,const std::vector<U64> &l){U64 h[8]={id,result,value,local,r.size(),s.size()/6,c.size()/3,l.size()/2};f.write((char *)h,sizeof(h));for(auto *v:{&r,&s,&c,&l})f.write((char *)v->data(),v->size()*8);}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
int main(int argc,char **argv){
 if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;auto inputs=cases();unsigned errors=0;libbpf_set_print(diagnostic);
 if(native){puts("id,base,input_bytes,result,value,local_value,reads,stores,calls,local_loads,success,errors");std::ofstream out("/output/oracle.bin",std::ios::binary);
  for(const auto &c:inputs){Buffer original,observed,before;setup(original,c);setup(observed,c);setup(before,c);auto ref=reference(c);int result=parser_native((char *)original.input,c.base,&original.output.value);input_base=(char *)observed.input;output_base=&observed.output.value;reads.clear();stores.clear();calls.clear();loads.clear();int traced=parser_observed(input_base,c.base,output_base);Buffer expected=before;expected.output.value=ref.value;unsigned bad=result!=traced || result!=ref.result || memcmp(&original,&observed,sizeof(original)) || memcmp(&original,&expected,sizeof(original)) || stores.size()!=(result?12:18) || stores[0]!=0 || stores[1]!=0 || stores[2]!=0 || stores[6]!=0 || stores[7]!=ref.local || stores[8]!=ref.local || calls!=std::vector<U64>({ref.offset,ref.radix,2147483647}) || loads.size()!=(result?0:2) || (!result && loads[0]!=ref.value);errors+=bad;write(out,c.id,uint32_t(result),original.output.value,ref.local,reads,stores,calls,loads);
   printf("%u,%u,%zu,%d,%llu,%llu,%zu,%zu,%zu,%zu,%u,%u\n",c.id,c.base,c.input.size(),result,original.output.value,ref.local,reads.size(),stores.size()/6,calls.size()/3,loads.size()/2,result==0,bad);
  }return errors?3:0;
 }
 std::ifstream in("/oracle.bin",std::ios::binary);std::vector<Oracle> expected;for(const auto &c:inputs){U64 h[8];if(!in.read((char *)h,sizeof(h)) || h[0]!=c.id || h[4]>10000 || h[5]<2 || h[5]>3 || h[6]!=1 || h[7]>1)return 3;Oracle n={h[1],h[2],h[3],std::vector<U64>(h[4]),std::vector<U64>(h[5]*6),std::vector<U64>(h[6]*3),std::vector<U64>(h[7]*2)};for(auto *v:{&n.reads,&n.stores,&n.calls,&n.loads})if(!in.read((char *)v->data(),v->size()*8))return 3;auto ref=reference(c);if(n.result!=uint32_t(ref.result) || n.value!=ref.value || n.local!=ref.local)return 3;expected.push_back(std::move(n));}char extra;if(in.read(&extra,1))return 3;
 struct Layout {U64 variant,own,total,done,returned,offset,bytes,phase,local;};std::ifstream layoutFile("/layouts.txt");std::vector<Layout> layouts;for(unsigned q:{101u,116u,201u,216u}){Layout l={};if(!(layoutFile>>l.variant>>l.own>>l.total>>l.done>>l.returned>>l.offset>>l.bytes>>l.phase>>l.local) || l.variant!=q || l.total>sizeof(CallData::frame) || l.local!=56 || l.offset!=l.own || l.offset+l.bytes!=l.total || l.returned==l.phase)return 3;layouts.push_back(l);}
 puts("variant,schedule,pair,call,id,result,oracle_result,value,oracle_value,local_after,reads,stores,calls,local_loads,entries,pending,returned_handoffs,output_match,load_match,store_values_match,destination_mismatches,cross_writes,other_mutations,inactive_checks,address_checks,trace_errors,guard_errors,run_errors,errors");
 std::ofstream admission("/output/admission.csv");admission<<"variant,rc,errno,instructions,jit_bytes,map_bytes\n";
 std::ofstream events("/output/events.bin",std::ios::binary),entriesLog("/output/entries.csv");
 entriesLog<<"variant,schedule,pair,entry,call,phase_before,phase_after,status,other_phase,other_local_before,other_local_after,local_after,output,stores_added,loads_added,destination_mismatches,other_changed,expected_other_changed,original_value,errors\n";
 auto data=std::make_unique<Store>();auto saved=std::make_unique<CallData>();Store &s=*data;
 unsigned comparisons=0,wrongOutputs=0,wrongDestinations=0,crossWrites=0,otherMutations=0;
 struct Stream {std::vector<U64> reads,stores,calls,loads;unsigned entries=0,pending=0,returned=0,inactiveChecks=0,addressChecks=0,traceErrors=0,guardErrors=0,runErrors=0,destinationMismatches=0,crossWrites=0,otherMutations=0;};
 for(const auto &l:layouts){
  unsigned q=l.variant;bool correct=q<200;std::vector<char> log(32<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;
  std::string path="/"+std::to_string(q)+".o";auto *object=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(object);if(!rc)rc=bpf_object__load(object);int savedErrno=errno;
  std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();if(rc){admission<<q<<','<<rc<<','<<savedErrno<<",0,0,0\n";admission.flush();return 4;}
  auto *program=bpf_object__next_program(object,nullptr);int fd=bpf_program__fd(program),mapfd=-1;bpf_map *map;
  bpf_object__for_each_map(map,object)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);
  bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();
  for(unsigned schedule=0;schedule<4;schedule++){
   for(unsigned pair=0;pair<inputs.size()/2;pair++){
    s={};Stream stream[2];U64 modelLocal[2]={SENTINEL,SENTINEL},modelOutput[2]={SENTINEL,SENTINEL},address[2]={0,0};unsigned status[2]={0,0},globalEntry=0,turn=0;
    for(unsigned call=0;call<2;call++){const auto &c=inputs[pair*2+call];Buffer before;setup(before,c);auto &d=s.call[call];memcpy(d.input,before.input,sizeof(d.input));d.output=before.output;d.out_before=BEFORE;d.out_after=AFTER;for(unsigned i=0;i<64;i++)d.frame[i]=0xcdcdcdcdcdcdcdcdULL;for(unsigned i=0;i<l.total/8;i++)d.frame[i]=0;d.frame[2]=c.base;d.frame[5]=SENTINEL;d.frame[l.local/8]=SENTINEL;}
    auto enter=[&](unsigned call,bool completed){
     auto &d=s.call[call];auto &other=s.call[1-call];auto &st=stream[call];const auto &n=expected[pair*2+call];U64 phaseBefore=d.frame[4],otherPhase=other.frame[4],otherBefore=other.frame[l.local/8],oldStores=d.store_count,oldLoads=d.local_load_count,oldCalls=d.call_count;
     *saved=other;s.selected=call;d.controls[1]=0;unsigned key=0,entryErrors=0;
     if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){st.runErrors++;return 4u;}
     unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;
     if(bpf_prog_test_run_opts(fd,&test) || bpf_map_lookup_elem(mapfd,&key,&s)){st.runErrors++;return 4u;}
     globalEntry++;st.entries++;st.addressChecks++;if(!address[call])address[call]=s.entry_address;
     entryErrors+=s.selected!=call || !s.entry_address || s.entry_address!=address[call] || (address[0] && address[1] && address[1]-address[0]!=sizeof(CallData));
     if(d.controls[1]>TRACE_EVENTS || d.store_count>STORE_EVENTS || d.local_load_count>8 || d.call_count>8 || oldStores>d.store_count || oldLoads>d.local_load_count || oldCalls>d.call_count){st.runErrors++;return 4u;}
     for(U64 i=0;i<d.controls[1];i++)st.reads.push_back(d.trace[i]);
     for(U64 i=oldCalls;i<d.call_count;i++)st.calls.insert(st.calls.end(),d.call_events[i],d.call_events[i]+3);
     unsigned newMismatches=0;
     for(U64 i=oldStores;i<d.store_count;i++){
      auto *event=d.store_events[i];unsigned kind=event[0],destination=call;U64 wanted;
      if(i==0){wanted=0;modelLocal[call]=0;}else if(i==1){wanted=n.local;destination=correct?call:0;modelLocal[destination]=wanted;if(destination!=call){st.crossWrites++;saved->frame[l.local/8]=wanted;}}
      else if(i==2){wanted=modelLocal[call];modelOutput[call]=wanted;}else{wanted=0;entryErrors++;}
      entryErrors+=kind!=(i==2) || event[1]!=wanted || event[2]!=wanted || event[4]!=(destination==call) || event[5]!=modelLocal[1-call];
      if(!event[4]){st.destinationMismatches++;newMismatches++;}
      st.stores.insert(st.stores.end(),event,event+6);
     }
     for(U64 i=oldLoads;i<d.local_load_count;i++){auto *event=d.local_loads[i];entryErrors+=event[0]!=modelLocal[call] || event[1]!=st.reads.size();st.loads.insert(st.loads.end(),event,event+2);}
     st.inactiveChecks++;unsigned otherChanged=memcmp(&other,saved.get(),sizeof(other))!=0;entryErrors+=otherChanged;
     unsigned visibleOtherChange=otherBefore!=other.frame[l.local/8];st.otherMutations+=visibleOtherChange;
     entryErrors+=d.frame[l.local/8]!=modelLocal[call] || d.output.value!=modelOutput[call];
     Buffer original;setup(original,inputs[pair*2+call]);entryErrors+=memcmp(d.input,original.input,sizeof(d.input)) || d.out_before!=BEFORE || d.out_after!=AFTER;
     for(unsigned i=l.total/8;i<64;i++)entryErrors+=d.frame[i]!=0xcdcdcdcdcdcdcdcdULL;
     if(!test.retval){st.pending++;entryErrors+=d.frame[5]!=SENTINEL || d.output.value!=SENTINEL || d.local_load_count!=0 || (d.frame[4]!=l.phase && d.frame[4]!=l.returned);if(d.frame[4]==l.returned){st.returned++;entryErrors+=d.store_count!=2;}}
     else entryErrors+=test.retval!=1 || d.frame[4]!=l.done || d.frame[5]!=n.result;
     if(completed)entryErrors+=d.store_count!=oldStores || d.local_load_count!=oldLoads || d.call_count!=oldCalls || d.controls[1]!=0;
     st.runErrors+=entryErrors;
     entriesLog<<q<<','<<schedule<<','<<pair<<','<<globalEntry<<','<<call<<','<<phaseBefore<<','<<d.frame[4]<<','<<test.retval<<','<<otherPhase<<','<<otherBefore<<','<<other.frame[l.local/8]<<','<<d.frame[l.local/8]<<','<<d.output.value<<','<<d.store_count-oldStores<<','<<d.local_load_count-oldLoads<<','<<newMismatches<<','<<visibleOtherChange<<','<<(newMismatches && otherBefore!=n.local)<<','<<n.local<<','<<entryErrors<<'\n';
     return test.retval;
    };
    while((!status[0] || !status[1]) && globalEntry<10000){
     unsigned call;if(schedule==0)call=status[0]?1:0;else if(schedule==1)call=turn%2;else if(schedule==2)call=1-turn%2;else call=(turn/2)%2;turn++;if(status[call])call=1-call;status[call]=enter(call,false);if(status[call]>1)return 6;
    }
    for(unsigned call=0;call<2;call++){
     auto &d=s.call[call];auto &st=stream[call];const auto &n=expected[pair*2+call];unsigned sourceEntries=st.entries;bool outputMatch=d.output.value==n.value,loadMatch=st.loads==n.loads,storeMatch=true;
     st.traceErrors+=st.reads!=n.reads || st.calls!=n.calls || st.loads.size()!=n.loads.size() || st.stores.size()!=n.stores.size() || d.controls[2]!=st.reads.size() || d.controls[0]!=0;
     for(unsigned i=0;i<st.stores.size()/6;i++)for(unsigned j=0;j<4;j++)storeMatch&=st.stores[i*6+j]==n.stores[i*6+j];
     if(correct)st.traceErrors+=!outputMatch || !loadMatch || !storeMatch || st.destinationMismatches;
     unsigned wrong=!outputMatch;wrongOutputs+=wrong;wrongDestinations+=st.destinationMismatches;crossWrites+=st.crossWrites;otherMutations+=st.otherMutations;
     write(events,pair*2+call,d.frame[5],d.output.value,d.frame[l.local/8],st.reads,st.stores,st.calls,st.loads);
     for(unsigned repeat=0;repeat<3;repeat++){auto before=d;before.controls[1]=0;enter(call,true);st.guardErrors+=memcmp(&d,&before,sizeof(d))!=0;}
     unsigned bad=st.traceErrors+st.guardErrors+st.runErrors;errors+=bad;comparisons++;
     printf("%u,%u,%u,%u,%u,%d,%d,%llu,%llu,%llu,%zu,%zu,%zu,%zu,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u\n",q,schedule,pair,call,pair*2+call,int32_t(d.frame[5]),int32_t(n.result),d.output.value,n.value,d.frame[l.local/8],st.reads.size(),st.stores.size()/6,st.calls.size()/3,st.loads.size()/2,sourceEntries,st.pending,st.returned,outputMatch,loadMatch,storeMatch,st.destinationMismatches,st.crossWrites,st.otherMutations,st.inactiveChecks,st.addressChecks,st.traceErrors,st.guardErrors,st.runErrors,bad);
    }
   }
  }
  bpf_object__close(object);
 }
 std::ofstream("/output/verdict.csv")<<"cases,correct_comparisons,wrong_outputs,destination_mismatches,cross_writes,other_mutations,errors\n"<<comparisons<<','<<inputs.size()*8<<','<<wrongOutputs<<','<<wrongDestinations<<','<<crossWrites<<','<<otherMutations<<','<<errors<<'\n';return errors?6:0;
}
