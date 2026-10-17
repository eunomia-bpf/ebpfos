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
extern "C" void *xattr_resolve_native(void *,const char **);
extern "C" void *xattr_resolve_traced(void *,const char **);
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
static U64 get(const Store &s,unsigned off){U64 v;memcpy(&v,(const char *)s.input+off,8);return v;}
static U64 resultBits(U64 value,U64 base){return value>=U64(-4095)?value:normalize(value,1,base);}
struct Plan {unsigned id,count,mode,padding,state,reversed,align;std::string text;};
static std::vector<Plan> plans(){std::vector<Plan> out;auto add=[&](unsigned count,unsigned mode,unsigned padding,unsigned state,std::string text){unsigned id=out.size();out.push_back({id,count,mode,padding,state,id%2,id%8,text});};
 for(unsigned count:{0u,1u,2u,4u,8u,16u,31u})for(unsigned mode=0;mode<7;mode++)for(std::string text:{"user.alpha","user.","","other.name","system.acl"})add(count,mode,0,0,text);
 for(unsigned count:{1u,8u,31u})for(unsigned padding:{7u,31u,63u})for(unsigned mode:{0u,2u,3u,4u,5u})add(count,mode,padding,0,std::string(padding,'q')+"target.x");
 for(unsigned state:{1u,2u,3u})for(unsigned count:{0u,4u})for(unsigned mode:{0u,3u})add(count,mode,0,state,"user.alpha");return out;
}
static unsigned physical(const Plan &p,unsigned i){return p.reversed?p.count-1-i:i;}
struct Key {bool prefix;std::string bytes;};
static Key key(const Plan &p,unsigned i){std::string wanted=p.padding?p.text.substr(0,p.text.size()-1):p.text.substr(0,p.text.size()>2?2:p.text.size());Key k={bool(i&1),p.padding?std::string(p.padding,'q')+"target.Y":"miss."+std::to_string(i)};
 if((p.mode==1 && !i) || (p.mode==2 && i+1==p.count) || p.mode==6)k={true,wanted};
 if(p.mode==3 && i+1==p.count)k={false,p.text};
 if(p.mode==4){if(!i)k={false,wanted};else if(i+1==p.count)k={true,wanted};}
 if(p.mode==5){if(!i)k={true,p.text};else if(i+1==p.count)k={false,p.text};}return k;}
static std::vector<unsigned> pointerOffsets;
static void initialize(Store &s,const Plan &p,U64 base){s={};pointerOffsets.clear();memset(s.input,0xa5,sizeof(s.input));auto ptr=[&](unsigned off,U64 value){put(s,off,value);pointerOffsets.push_back(off);};
 s.frame[0]=base;s.frame[1]=base+NAME_CELL;s.frame[5]=RESULT_SENTINEL;put(s,INODE_FLAGS_FIELD,p.state==1 || p.state==2?0:8,2);ptr(INODE_OP_FIELD,base+(p.state==2?BAD_OPS_OFFSET:OTHER_OPS_OFFSET));ptr(INODE_SB_FIELD,base+SB_OFFSET);ptr(SB_OFFSET+SB_XATTR_FIELD,p.state==3?0:base+TABLE_OFFSET);ptr(NAME_CELL,base+TEXT_OFFSET+p.align);memcpy((char *)s.input+TEXT_OFFSET+p.align,p.text.c_str(),p.text.size()+1);
 for(unsigned i=0;i<p.count;i++){unsigned physicalIndex=physical(p,i),off=HANDLER_OFFSET+physicalIndex*HANDLER_BYTES,keyOff=KEY_OFFSET+physicalIndex*KEY_BYTES;auto k=key(p,i);if(k.bytes.size()+1>KEY_BYTES)std::exit(2);ptr(TABLE_OFFSET+i*8,base+off);ptr(off,k.prefix?0:base+keyOff);ptr(off+8,k.prefix?base+keyOff:0);memcpy((char *)s.input+keyOff,k.bytes.c_str(),k.bytes.size()+1);}ptr(TABLE_OFFSET+p.count*8,0);
}
static std::vector<U32> normalized(const Store &s,U64 base){Store copy=s;for(unsigned off:pointerOffsets)put(copy,off,normalize(get(copy,off),1,base));return {copy.input,copy.input+INPUT_WORDS};}
struct Model {U64 result,name;unsigned visited,stage;};
static Model model(const Store &,const Plan &p){U64 name=ADDRESS_BASE+TEXT_OFFSET+p.align;if(p.state==1 || p.state==2)return {U64(p.state==2?-5:-95),name,0,1};if(p.state==3)return {U64(-95),name,0,2};
 for(unsigned i=0;i<p.count;i++){auto k=key(p,i);if(p.text.size()<k.bytes.size() || p.text.compare(0,k.bytes.size(),k.bytes))continue;bool suffix=p.text.size()>k.bytes.size();if(k.prefix && !suffix)return {U64(-22),name,i+1,3};if(!k.prefix && suffix)continue;return {ADDRESS_BASE+HANDLER_OFFSET+physical(p,i)*HANDLER_BYTES,name+k.bytes.size(),i+1,4};}return {U64(-95),name,p.count,5};}
static unsigned audit(const Store &s,const Store &before,const Plan &p){Store wanted=before;auto m=model(before,p);U64 base=s.frame[0];put(wanted,NAME_CELL,m.name-ADDRESS_BASE+base);return memcmp(s.input,wanted.input,sizeof(s.input))!=0;}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;std::vector<U32> final;};
int main(int argc,char **argv){if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);Store &s=native_store;
 if(native){std::ofstream oracle("/output/oracle.txt"),inputs("/output/inputs.csv"),handlers("/output/handlers.csv");inputs<<"id,count,mode,padding,state,reversed,query_offset,text_hex\n";handlers<<"id,order,physical,prefix,key_offset,key_hex\n";puts("id,count,mode,padding,state,reversed,query_bytes,result,expected,final_name,visited,stage,events,backedges,model_errors,trace_errors,access_errors,errors");
  for(const auto &p:cases){auto hex=[](const std::string &v){std::string x;for(unsigned char c:v){x.push_back("0123456789abcdef"[c>>4]);x.push_back("0123456789abcdef"[c&15]);}return x;};inputs<<p.id<<','<<p.count<<','<<p.mode<<','<<p.padding<<','<<p.state<<','<<p.reversed<<','<<TEXT_OFFSET+p.align<<','<<hex(p.text)<<'\n';for(unsigned i=0;i<p.count;i++){auto k=key(p,i);unsigned phys=physical(p,i);handlers<<p.id<<','<<i<<','<<phys<<','<<k.prefix<<','<<KEY_OFFSET+phys*KEY_BYTES<<','<<hex(k.bytes)<<'\n';}initialize(s,p,(U64)s.input);Store initial=s;auto expected=model(s,p);U64 result=resultBits((U64)xattr_resolve_native((void *)s.frame[0],(const char **)s.frame[1]),(U64)s.input);unsigned modelErrors=audit(s,initial,p);auto final=normalized(s,(U64)s.input);
   s=initial;observed=&s;U64 traced=resultBits((U64)xattr_resolve_traced((void *)s.frame[0],(const char **)s.frame[1]),(U64)s.input);modelErrors+=audit(s,initial,p);
   auto clone=normalized(s,(U64)s.input);unsigned mismatch=final!=clone;unsigned traceErrors=s.control[1]>TRACE_EVENTS;U64 edges=0;for(U64 i=0;i<s.control[1] && i<TRACE_EVENTS;i++)if(!s.trace[i][1])edges++;
   bool bad=result!=expected.result || traced!=result || modelErrors || mismatch || s.control[0] || traceErrors;errors+=bad;
   oracle<<p.id<<' '<<result<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   std::cout<<p.id<<','<<p.count<<','<<p.mode<<','<<p.padding<<','<<p.state<<','<<p.reversed<<','<<p.text.size()<<','<<result<<','<<expected.result<<','<<normalize(get(s,NAME_CELL),1,(U64)s.input)<<','<<expected.visited<<','<<expected.stage<<','<<s.control[1]<<','<<edges<<','<<modelErrors+mismatch<<','<<traceErrors<<','<<s.control[0]<<','<<bad<<'\n';
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;for(const auto &p:cases){unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.events) || id!=p.id || o.events>TRACE_EVENTS)return 3;o.trace.resize(o.events*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));}U64 extra;if(oracle>>extra)return 3;
 std::cout<<"quantum,id,events,calls,pending,trace_errors,prefix_errors,final_errors,model_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors";for(unsigned i=1;i<=64;i++)std::cout<<",phase"<<i;std::cout<<'\n';std::ofstream snapshots("/output/records.bin",std::ios::binary);std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 for(unsigned q:{0u,1u,2u}){std::vector<char> log(64<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=q?6:4;std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(o);if(q)return 4;continue;}
 admitted++;auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();
 auto run=[&](){bpf_test_run_opts test={};test.sz=sizeof(test);if(bpf_prog_test_run_opts(fd,&test))return 4u;return test.retval;};unsigned key=0;
 for(const auto &p:cases){initialize(s,p,ADDRESS_BASE);const auto &n=expected[p.id];Store initial=s,modelImage=s;auto semantic=model(s,p);if(semantic.result!=n.result)return 3;unsigned runErrors=0,calls=0,pending=0,traceErrors=0,prefixErrors=0,pendingResultErrors=0;U64 replayed=0;std::array<unsigned,64> phases={};auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned status=run();if(status==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return status;};unsigned status=0;
 while(!status && calls<65536){status=enter();U64 header[4]={q,p.id,calls,status};snapshots.write((const char *)header,sizeof(header));snapshots.write((const char *)s.frame,sizeof(s.frame));snapshots.write((const char *)s.control,sizeof(s.control));U64 count=s.control[1];if(count>n.events || count>TRACE_EVENTS || count<replayed)traceErrors++;else{traceErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);for(;replayed<count;replayed++){const U64 *e=&n.trace[replayed*3];if(e[1]&256)put(modelImage,e[0],e[2],(e[1]&255)>>1);}prefixErrors+=memcmp(modelImage.input,s.input,sizeof(s.input))!=0;}if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>64)traceErrors++;else phases[s.frame[4]-1]++;}}
 U64 events=s.control[1];unsigned resultErrors=status!=1 || s.frame[5]!=n.result;traceErrors+=events!=n.events;if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;unsigned finalErrors=memcmp(modelImage.input,s.input,sizeof(s.input))!=0,modelErrors=audit(s,initial,p),accessErrors=s.control[0];Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));errors+=traceErrors+prefixErrors+finalErrors+modelErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors;executed++;std::cout<<q<<','<<p.id<<','<<events<<','<<calls<<','<<pending<<','<<traceErrors<<','<<prefixErrors<<','<<finalErrors<<','<<modelErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors;for(unsigned value:phases)std::cout<<','<<value;std::cout<<'\n';}bpf_object__close(o);}
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted?0:5;
}
