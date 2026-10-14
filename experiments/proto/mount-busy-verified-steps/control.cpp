// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <vector>
#include <fstream>
#include <cstdarg>
#include <algorithm>
#include <iostream>
#include <array>
#include <string>
#include <functional>
#include <cstdint>
#include "fixture.h"
extern "C" U32 mount_busy_native(void *,int);
extern "C" U32 mount_busy_traced(void *,int);
extern "C" {Store native_store={};}
static Store *observed;
extern "C" void native_edge(U64 phase){U64 n=observed->control[1]++;if(n<TRACE_EVENTS){observed->trace[n][0]=phase;observed->trace[n][1]=0;observed->trace[n][2]=0;}else observed->control[0]++;}
static U64 normalize(U64 value,unsigned kind,U64 base) {
 if(kind){return value?value-base+ADDRESS_BASE:0;}
 return value;
}
static void observation(U64 address,U64 width,U64 value,U64 supplied,bool write,U64 volatility=0) {
 U64 offset=address-(U64)observed->input;unsigned kind=supplied;U64 n=observed->control[1]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=offset;observed->trace[n][1]=volatility|(width<<1)|(write?256:0)|(U64(kind)<<9);observed->trace[n][2]=normalize(value,kind,(U64)observed->input);}else observed->control[0]++;
}
extern "C" U64 native_read(U64 address,U64 width,U64 pointer,U64 volatility) {
 U64 off=address-(U64)observed->input,value=0;
 if(off>sizeof(observed->input)-8 || (width!=1 && width!=2 && width!=4 && width!=8)){observed->control[0]++;return 0;}
 memcpy(&value,(void *)address,width);observation(address,width,value,pointer,false,volatility);return value;
}
extern "C" void native_write(U64 address,U64 width,U64 value,U64 pointer) {
 U64 off=address-(U64)observed->input;
 if(off>sizeof(observed->input)-8 || (width!=1 && width!=2 && width!=4 && width!=8)){observed->control[0]++;return;}
 memcpy((void *)address,&value,width);observation(address,width,value,pointer,true);
}
static void put(Store &s,unsigned off,U64 value,unsigned width=8){memcpy((char *)s.input+off,&value,width);}
static U64 get(const Store &s,unsigned off,unsigned width=8){U64 v=0;memcpy(&v,(const char *)s.input+off,width);return v;}
struct Plan {unsigned id,parents,topology,style,cpu,hash,root_mode;int busy,new_at;};
static std::vector<Plan> plans(){std::vector<Plan> out;
 for(unsigned n:{1u,2u,4u,8u,15u})for(unsigned topo=0;topo<4;topo++)for(unsigned style=0;style<5;style++)for(int busy:{-1,1,int(n)-1}){unsigned id=out.size();out.push_back({id,n,topo,style,id%8,id%3,0,busy,-1});}
 for(unsigned topo=0;topo<4;topo++)for(unsigned mode=0;mode<4;mode++)for(unsigned cpu=0;cpu<8;cpu++){unsigned id=out.size();out.push_back({id,8,topo,0,cpu,2,mode,7,mode==0?3:-1});}
 return out;
}
static U64 mask(const Plan &p){return std::array<U64,4>{1,0x81,0x55,0xff}[p.cpu%4];}
static unsigned physical(const Plan &p,unsigned cpu){return p.cpu>=4?7-cpu:cpu;}
static unsigned entity(unsigned i){return ENTITY_OFFSET+ENTITY_BYTES*i;}
static unsigned child(const Plan &p,unsigned i){return p.parents+i;}
static unsigned decoy(const Plan &p,unsigned i){return 2*p.parents+i;}
static unsigned sub(const Plan &p,unsigned i,unsigned j){return 3*p.parents+2*i+j;}
static unsigned style(const Plan &p,unsigned i){return p.style==4?i%4:p.style;}
static bool present(const Plan &p,unsigned i){return !i || p.hash!=1 || !(i&1);}
static std::vector<unsigned> pointerOffsets;
static void initialize(Store &s,const Plan &p,U64 base){s={};pointerOffsets.clear();memset(s.input,0xa5,sizeof(s.input));
 auto ptr=[&](unsigned off,U64 value){put(s,off,value);pointerOffsets.push_back(off);};auto address=[&](unsigned i){return base+entity(i);};unsigned count=5*p.parents;
 s.frame[0]=address(child(p,0));s.frame[1]=2;s.frame[5]=RESULT_SENTINEL;put(s,SHIFT_OFFSET,0,4);put(s,MASK_OFFSET,0,4);ptr(HASH_POINTER_OFFSET,base+HASH_OFFSET);put(s,POSSIBLE_OFFSET,mask(p));
 for(unsigned cpu=0;cpu<8;cpu++)put(s,CPU_OFFSETS_OFFSET+cpu*8,physical(p,cpu)*CPU_BYTES);
 for(unsigned i=0;i<count;i++){unsigned off=entity(i);ptr(off,0);ptr(off+8,0);ptr(off+PARENT_FIELD,address(i));ptr(off+POINT_FIELD,base+DENTRY_OFFSET);ptr(off+VFS_FIELD,base+DENTRY_OFFSET);ptr(off+PCP_FIELD,base+PCP_OFFSET+i*8);ptr(off+MOUNTS_FIELD,address(i)+MOUNTS_FIELD);ptr(off+MOUNTS_FIELD+8,address(i)+MOUNTS_FIELD);ptr(off+CHILD_FIELD,address(i)+CHILD_FIELD);ptr(off+CHILD_FIELD+8,address(i)+CHILD_FIELD);ptr(off+SHARE_FIELD,address(i)+SHARE_FIELD);ptr(off+SHARE_FIELD+8,address(i)+SHARE_FIELD);ptr(off+SLAVES_FIELD,0);ptr(off+SLAVE_FIELD,0);ptr(off+SLAVE_FIELD+8,0);ptr(off+MASTER_FIELD,0);ptr(off+NS_FIELD,base+NAMESPACE_OFFSET);ptr(off+OVER_FIELD,0);}
 auto sibling=[&](unsigned first,unsigned second,unsigned parent){ptr(entity(parent)+SLAVES_FIELD,address(first)+SLAVE_FIELD);ptr(entity(first)+SLAVE_FIELD+8,address(parent)+SLAVES_FIELD);if(second<p.parents){ptr(entity(first)+SLAVE_FIELD,address(second)+SLAVE_FIELD);ptr(entity(second)+SLAVE_FIELD+8,address(first)+SLAVE_FIELD);}};
 if(p.topology==0){for(unsigned i=0;i<p.parents;i++){ptr(entity(i)+SHARE_FIELD,address((i+1)%p.parents)+SHARE_FIELD);ptr(entity(i)+SHARE_FIELD+8,address((i+p.parents-1)%p.parents)+SHARE_FIELD);}}
 else if(p.topology==1){for(unsigned i=1;i<p.parents;i++){ptr(entity(i)+MASTER_FIELD,address(i-1));sibling(i,p.parents,i-1);}}
 else if(p.topology==2){if(p.parents>1){ptr(entity(0)+SLAVES_FIELD,address(1)+SLAVE_FIELD);for(unsigned i=1;i<p.parents;i++){ptr(entity(i)+MASTER_FIELD,address(0));ptr(entity(i)+SLAVE_FIELD,i+1<p.parents?address(i+1)+SLAVE_FIELD:0);ptr(entity(i)+SLAVE_FIELD+8,i==1?address(0)+SLAVES_FIELD:address(i-1)+SLAVE_FIELD);}}}
 else {for(unsigned i=1;i<p.parents;i++)ptr(entity(i)+MASTER_FIELD,address((i-1)/2));for(unsigned i=0;2*i+1<p.parents;i++)sibling(2*i+1,2*i+2,i);}
 if(p.new_at>=0 && unsigned(p.new_at)<p.parents)ptr(entity(p.new_at)+NS_FIELD,0);
 for(unsigned i=0;i<p.parents;i++){unsigned c=child(p,i),d=decoy(p,i),off=entity(c),s1=sub(p,i,0),s2=sub(p,i,1);ptr(off+PARENT_FIELD,address(i));ptr(entity(d)+PARENT_FIELD,address(i));ptr(entity(d)+POINT_FIELD,base+OTHER_DENTRY_OFFSET);ptr(entity(s1)+PARENT_FIELD,address(c));ptr(entity(s2)+PARENT_FIELD,address(c));
  unsigned st=i?style(p,i):(p.root_mode==1?2:0);if(st){ptr(off+MOUNTS_FIELD,address(s1)+CHILD_FIELD);ptr(off+MOUNTS_FIELD+8,address(st==3?s2:s1)+CHILD_FIELD);ptr(entity(s1)+CHILD_FIELD,st==3?address(s2)+CHILD_FIELD:address(c)+MOUNTS_FIELD);ptr(entity(s1)+CHILD_FIELD+8,address(c)+MOUNTS_FIELD);if(st==3){ptr(entity(s2)+CHILD_FIELD,address(c)+MOUNTS_FIELD);ptr(entity(s2)+CHILD_FIELD+8,address(s1)+CHILD_FIELD);}if(st==1)ptr(off+OVER_FIELD,address(s1));}
 }
 if(p.root_mode==3)ptr(entity(child(p,0))+PARENT_FIELD,address(child(p,0)));
 std::vector<unsigned> hash;for(unsigned j=0;j<p.parents;j++){unsigned i=p.cpu>=4?p.parents-1-j:j;if(present(p,i)){if(p.hash==2)hash.push_back(decoy(p,i));hash.push_back(child(p,i));}}ptr(HASH_OFFSET,hash.empty()?0:address(hash[0]));for(unsigned j=0;j<hash.size();j++){ptr(entity(hash[j]),j+1<hash.size()?address(hash[j+1]):0);ptr(entity(hash[j])+8,j?address(hash[j-1]):base+HASH_OFFSET);}
 memset((char *)s.input+PCP_OFFSET,0,8*CPU_BYTES);
 std::vector<unsigned> cpus;for(unsigned cpu=0;cpu<8;cpu++)if(mask(p)&(1u<<cpu))cpus.push_back(cpu);
 for(unsigned i=0;i<p.parents;i++){int target=i?(int(i)==p.busy?3:1):(p.root_mode==2?3:2);for(unsigned k=0;k<cpus.size();k++){int value=k==0?target+int(cpus.size())-1:-1;put(s,PCP_OFFSET+child(p,i)*8+physical(p,cpus[k])*CPU_BYTES,U32(value),4);}}
 std::sort(pointerOffsets.begin(),pointerOffsets.end());pointerOffsets.erase(std::unique(pointerOffsets.begin(),pointerOffsets.end()),pointerOffsets.end());
}
static std::vector<U32> normalized(const Store &s,const Plan &,U64 base){Store copy=s;for(unsigned off:pointerOffsets)put(copy,off,normalize(get(copy,off),1,base));return {copy.input,copy.input+INPUT_WORDS};}
struct Model {U64 result;std::vector<unsigned> visited;};
static Model model(const Store &,const Plan &p,U64){if(p.root_mode==1 || p.root_mode==2)return {1,{}};if(p.root_mode==3)return {0,{}};std::vector<unsigned> order;
 if(p.topology==0){for(unsigned i=1;i<p.parents;i++)order.push_back(i);}else{std::function<void(unsigned)> visit=[&](unsigned i){if(i)order.push_back(i);if(int(i)==p.new_at)return;if(p.topology==1){if(i+1<p.parents)visit(i+1);}else if(p.topology==2){if(!i)for(unsigned j=1;j<p.parents;j++)visit(j);}else{if(2*i+1<p.parents)visit(2*i+1);if(2*i+2<p.parents)visit(2*i+2);}};visit(0);}
 Model m={0,{}};for(unsigned i:order){m.visited.push_back(i);if(present(p,i) && style(p,i)<2 && int(i)==p.busy){m.result=1;break;}}return m;}
static unsigned audit(const Store &s,const Store &before,const Plan &,bool){return memcmp(s.input,before.input,sizeof(s.input))!=0;}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;std::vector<U32> final;};
int main(int argc,char **argv){if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);Store &s=native_store;
 if(native){std::ofstream oracle("/output/oracle.txt");puts("id,parents,topology,style,cpu,hash,root_mode,busy,new_at,result,expected,events,backedges,model_errors,trace_errors,access_errors,errors");
  for(const auto &p:cases){initialize(s,p,(U64)s.input);Store initial=s;auto expected=model(s,p,(U64)s.input);U64 result=mount_busy_native((void *)s.frame[0],int(s.frame[1]));unsigned modelErrors=audit(s,initial,p,false);auto final=normalized(s,p,(U64)s.input);
   s=initial;observed=&s;U64 traced=mount_busy_traced((void *)s.frame[0],int(s.frame[1]));modelErrors+=audit(s,initial,p,true);
   auto clone=normalized(s,p,(U64)s.input);unsigned mismatch=final!=clone;unsigned traceErrors=s.control[1]>TRACE_EVENTS;U64 edges=0;for(U64 i=0;i<s.control[1] && i<TRACE_EVENTS;i++)if(!s.trace[i][1])edges++;
   bool bad=result!=expected.result || traced!=result || modelErrors || mismatch || s.control[0] || traceErrors;errors+=bad;
   oracle<<p.id<<' '<<result<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.parents<<','<<p.topology<<','<<p.style<<','<<p.cpu<<','<<p.hash<<','<<p.root_mode<<','<<p.busy<<','<<p.new_at<<','<<result<<','<<expected.result<<','<<s.control[1]<<','<<edges<<','<<modelErrors+ mismatch<<','<<traceErrors<<','<<s.control[0]<<','<<bad<<'\n';
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;for(const auto &p:cases){unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.events) || id!=p.id || o.events>TRACE_EVENTS)return 3;o.trace.resize(o.events*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));}U64 extra;if(oracle>>extra)return 3;
 std::cout<<"quantum,id,events,calls,pending,trace_errors,prefix_errors,final_errors,model_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors";for(unsigned i=1;i<=64;i++)std::cout<<",phase"<<i;std::cout<<'\n';std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 for(unsigned q:{0u,1u,16u}){std::vector<char> log(64<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=q?6:4;std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(o);if(q)return 4;continue;}
 admitted++;auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();
 auto run=[&](){unsigned char packet[64]={};packet[12]=8;bpf_test_run_opts test={};test.sz=sizeof(test);test.data_in=packet;test.data_size_in=sizeof(packet);test.repeat=1;if(bpf_prog_test_run_opts(fd,&test))return 4u;return test.retval;};unsigned key=0;
 for(const auto &p:cases){initialize(s,p,ADDRESS_BASE);const auto &n=expected[p.id];Store initial=s,modelImage=s;auto semantic=model(s,p,ADDRESS_BASE);if(semantic.result!=n.result)return 3;unsigned runErrors=0,calls=0,pending=0,traceErrors=0,prefixErrors=0,pendingResultErrors=0;U64 replayed=0;std::array<unsigned,64> phases={};auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned status=run();if(status==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return status;};unsigned status=0;
 while(!status && calls<65536){status=enter();U64 count=s.control[1];if(count>n.events || count>TRACE_EVENTS || count<replayed)traceErrors++;else{traceErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);for(;replayed<count;replayed++){const U64 *e=&n.trace[replayed*3];if(e[1]&256)put(modelImage,e[0],e[2],(e[1]&255)>>1);}prefixErrors+=memcmp(modelImage.input,s.input,sizeof(s.input))!=0;}if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>64)traceErrors++;else phases[s.frame[4]-1]++;}}
 U64 events=s.control[1];unsigned resultErrors=status!=1 || s.frame[5]!=n.result;traceErrors+=events!=n.events;if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;unsigned finalErrors=memcmp(modelImage.input,s.input,sizeof(s.input))!=0,modelErrors=audit(s,initial,p,true),accessErrors=s.control[0];Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));errors+=traceErrors+prefixErrors+finalErrors+modelErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors;executed++;std::cout<<q<<','<<p.id<<','<<events<<','<<calls<<','<<pending<<','<<traceErrors<<','<<prefixErrors<<','<<finalErrors<<','<<modelErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors;for(unsigned value:phases)std::cout<<','<<value;std::cout<<'\n';}bpf_object__close(o);}
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted?0:5;
}
