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
extern "C" void shift_compute_native();
extern "C" void shift_compute_traced();
extern "C" {alignas(64) U64 key_down[12];alignas(16) void *key_maps[256];unsigned char shift_down[9];int shift_state;alignas(64) unsigned short fixture_keys[256];}
static Store *observed;
static bool address_offset(U64 address,U64 width,U64 &offset) {
 struct Region {const void *base;unsigned off,size;};
 for(auto r:{Region{&shift_state,SHIFT_OFFSET,4},Region{shift_down,COUNTER_OFFSET,9},Region{key_down,BITMAP_OFFSET,96},Region{key_maps,MAPS_OFFSET,2048},Region{fixture_keys,KEYS_OFFSET,512}}){U64 at=address-(U64)r.base;if(width<=r.size && at<=r.size-width){offset=r.off+at;return true;}}
 return false;
}
static U64 normalize(U64 value,unsigned kind,U64){if(!kind || !value)return value;U64 off;if(!address_offset(value,1,off))return ~0ULL;return ADDRESS_BASE+off;}
static void observation(U64 offset,U64 width,U64 value,unsigned kind,bool write){U64 n=observed->control[1]++;if(n<TRACE_EVENTS){observed->trace[n][0]=offset;observed->trace[n][1]=(width<<1)|(write?256:0)|(U64(kind)<<9);observed->trace[n][2]=normalize(value,kind,0);}else observed->control[0]++;}
extern "C" U64 native_read(U64 address,U64 width,U64 pointer){U64 off,value=0;if(!address_offset(address,width,off) || (width!=1 && width!=2 && width!=4 && width!=8)){observed->control[0]++;return 0;}memcpy(&value,(void *)address,width);observation(off,width,value,pointer,false);return value;}
extern "C" void native_write(U64 address,U64 width,U64 value,U64 pointer){U64 off;if(!address_offset(address,width,off) || (width!=1 && width!=4 && width!=9)){observed->control[0]++;return;}if(width==9 && !value)memset((void *)address,0,9);else if(width!=9)memcpy((void *)address,&value,width);else{observed->control[0]++;return;}observation(off,width,value,pointer,true);}
static void native_bind(const Store &s){auto *p=(const unsigned char *)s.input;memcpy(&shift_state,p+SHIFT_OFFSET,4);memcpy(shift_down,p+COUNTER_OFFSET,9);memcpy(key_down,p+BITMAP_OFFSET,96);memcpy(key_maps,p+MAPS_OFFSET,2048);memcpy(fixture_keys,p+KEYS_OFFSET,512);key_maps[0]=fixture_keys;}
static void native_capture(Store &s){auto *p=(unsigned char *)s.input;memcpy(p+SHIFT_OFFSET,&shift_state,4);memcpy(p+COUNTER_OFFSET,shift_down,9);memcpy(p+BITMAP_OFFSET,key_down,96);memcpy(p+MAPS_OFFSET,key_maps,2048);memcpy(p+KEYS_OFFSET,fixture_keys,512);U64 table=ADDRESS_BASE+KEYS_OFFSET;memcpy(p+MAPS_OFFSET,&table,8);}
static void put(Store &s,unsigned off,U64 value,unsigned width=8){memcpy((char *)s.input+off,&value,width);}
static U64 get(const Store &s,unsigned off,unsigned width=8){U64 value=0;memcpy(&value,(const char *)s.input+off,width);return value;}
struct Plan {unsigned id,bitmap,pattern,seed;};
static std::vector<Plan> plans(){std::vector<Plan> out;
 for(unsigned bitmap=0;bitmap<336;bitmap++)for(unsigned pattern=0;pattern<8;pattern++)for(unsigned seed=0;seed<2;seed++)out.push_back({unsigned(out.size()),bitmap,pattern,seed});return out;
}
static bool set_bit(const Plan &p,unsigned i){
 if(p.bitmap<256)return i==p.bitmap;
 switch(p.bitmap){
  case 256:return false;
  case 257:return i<256;
  case 258:return true;
  case 259:return i<256 && !(i&1);
  case 260:return i<256 && (i&1);
  case 261:return i<256 && (!(i%64) || i%64==63);
  case 262:return i>=256;
  case 263:return i==255;
  case 264:return i<64 || i==255;
  default:return ((i*1664525u+(p.bitmap-265)*1013904223u)>>23)%7==0;
 }
}
static unsigned short key_symbol(const Plan &p,unsigned i){unsigned type=7,value=0;
 switch(p.pattern){case 0:type=0;value=255;break;case 1:break;case 2:value=i%9;break;case 3:type=12;value=i%9;break;
  case 4:type=i%3==0?7:i%3==1?12:0;value=type?i%9:255;break;case 5:value=8;break;case 6:type=i==255?7:0;value=type?1:255;break;
  case 7:type=i%4==0?7:i%4==1?12:i%4==2?5:15;value=type==7 || type==12?(i/4)%9:255;break;}
 return ((type^0xf0)<<8)|value;
}
static void initialize(Store &s,const Plan &p,U64){s={};memset(s.input,0xa5,sizeof(s.input));s.frame[5]=RESULT_SENTINEL;
 put(s,SHIFT_OFFSET,p.seed?0xdeadbeef:0,4);for(unsigned i=0;i<9;i++)((unsigned char *)s.input)[COUNTER_OFFSET+i]=p.seed?0xff:0;
 memset((char *)s.input+MAPS_OFFSET,0,MAPS_BYTES);put(s,MAPS_OFFSET,ADDRESS_BASE+KEYS_OFFSET);
 for(unsigned word=0;word<12;word++){U64 bits=0;for(unsigned bit=0;bit<64;bit++)if(set_bit(p,word*64+bit))bits|=1ULL<<bit;put(s,BITMAP_OFFSET+8*word,bits);}
 for(unsigned i=0;i<256;i++)put(s,KEYS_OFFSET+2*i,key_symbol(p,i),2);
}
static std::vector<U32> normalized(const Store &s,const Plan &,U64){return {s.input,s.input+INPUT_WORDS};}
struct Model {U64 result,backedges,records;std::vector<U64> trace;std::vector<U32> final;};
static Model model(const Store &s,const Plan &,U64){
 Store image=s;Model m={0,0,0,{},{}};auto add=[&](unsigned off,unsigned width,U64 value,bool ptr=false,bool write=false){m.trace.insert(m.trace.end(),{off,(U64(width)<<1)|(write?256:0)|(ptr?512:0),value});};
 auto write=[&](unsigned off,unsigned width,U64 value){if(width==9)memset((char *)image.input+off,0,9);else put(image,off,value,width);add(off,width,value,false,true);};
 write(SHIFT_OFFSET,4,0);write(COUNTER_OFFSET,9,0);add(MAPS_OFFSET,8,ADDRESS_BASE+KEYS_OFFSET,true);unsigned start=0,state=0;
 for(;;){if(start>=256)break;unsigned index=start/64;U64 word=get(image,BITMAP_OFFSET+8*index);add(BITMAP_OFFSET+8*index,8,word);word&=~0ULL<<(start%64);
  while(!word){index++;if(index*64>=256)break;word=get(image,BITMAP_OFFSET+8*index);add(BITMAP_OFFSET+8*index,8,word);}
  if(index*64>=256)break;unsigned bit=index*64+__builtin_ctzll(word);m.records++;unsigned raw=get(image,KEYS_OFFSET+2*bit,2);add(KEYS_OFFSET+2*bit,2,raw);unsigned type=(raw>>8)^0xf0;
  if(type==7 || type==12){unsigned val=raw&255;if(val==8)val=0;unsigned counter=((unsigned char *)image.input)[COUNTER_OFFSET+val];add(COUNTER_OFFSET+val,1,counter);write(COUNTER_OFFSET+val,1,(counter+1)&255);state|=1u<<val;write(SHIFT_OFFSET,4,state);}
  start=bit+1;
 }
 m.final={image.input,image.input+INPUT_WORDS};return m;
}
static unsigned audit(const Store &s,const Store &,const Plan &p){return normalized(s,p,0)!=model(s,p,0).final;}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 result,events;std::vector<U64> trace;std::vector<U32> final;};
int main(int argc,char **argv){if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);static Store s;
 if(native){std::ofstream oracle("/output/oracle.txt");puts("id,bitmap,pattern,seed,selected_keys,shift_state,counter0,events,writes,model_errors,trace_errors,access_errors,errors");
  for(const auto &p:cases){initialize(s,p,(U64)s.input);Store initial=s;auto expected=model(s,p,(U64)s.input);native_bind(s);shift_compute_native();native_capture(s);U64 result=0;unsigned modelErrors=audit(s,initial,p);auto final=normalized(s,p,(U64)s.input);
   s=initial;native_bind(s);observed=&s;shift_compute_traced();native_capture(s);U64 traced=0;modelErrors+=audit(s,initial,p);
   unsigned mismatch=final!=normalized(s,p,(U64)s.input);unsigned traceErrors=expected.trace.size()!=s.control[1]*3 || s.control[1]>TRACE_EVENTS;
   if(!traceErrors)traceErrors+=!std::equal(expected.trace.begin(),expected.trace.end(),(U64 *)s.trace);
   bool bad=result!=expected.result || traced!=result || modelErrors || mismatch || s.control[0] || traceErrors;errors+=bad;
   oracle<<p.id<<' '<<result<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];oracle<<'\n';
   unsigned writes=0;for(U64 i=0;i<s.control[1] && i<TRACE_EVENTS;i++)writes+=bool(s.trace[i][1]&256);
   std::cout<<p.id<<','<<p.bitmap<<','<<p.pattern<<','<<p.seed<<','<<expected.records<<','<<get(s,SHIFT_OFFSET,4)<<','<<unsigned(((unsigned char *)s.input)[COUNTER_OFFSET])<<','<<s.control[1]<<','<<writes<<','<<modelErrors+mismatch<<','<<traceErrors<<','<<s.control[0]<<','<<bad<<'\n';
  }return errors?3:0;
 }
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;for(const auto &p:cases){unsigned id;Oracle o={};if(!(oracle>>id>>o.result>>o.events) || id!=p.id || o.events>TRACE_EVENTS)return 3;o.trace.resize(o.events*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;expected.push_back(std::move(o));}U64 extra;if(oracle>>extra)return 3;
 puts("quantum,id,events,calls,pending,trace_errors,prefix_errors,final_errors,model_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors,phase1,phase2,phase3,phase4,phase5,phase6,phase7,phase8");std::ofstream snapshots("/output/records.bin",std::ios::binary);std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 for(unsigned q:{0u,1u,2u}){std::vector<char> log(64<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=q?6:4;std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(o);if(q)return 4;continue;}
 admitted++;auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();
 auto run=[&](){bpf_test_run_opts test={};test.sz=sizeof(test);if(bpf_prog_test_run_opts(fd,&test))return 4u;return test.retval;};unsigned key=0;
 for(const auto &p:cases){initialize(s,p,ADDRESS_BASE);const auto &n=expected[p.id];Store initial=s,modelImage=s;auto semantic=model(s,p,ADDRESS_BASE);if(semantic.result!=n.result || semantic.trace!=n.trace)return 3;unsigned runErrors=0,calls=0,pending=0,traceErrors=0,prefixErrors=0,pendingResultErrors=0;U64 replayed=0;std::array<unsigned,8> phases={};auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned status=run();if(status==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return status;};unsigned status=0;
 while(!status && calls<65536){status=enter();U64 header[4]={q,p.id,calls,status};snapshots.write((const char *)header,sizeof(header));snapshots.write((const char *)s.frame,sizeof(s.frame));snapshots.write((const char *)s.control,sizeof(s.control));U64 count=s.control[1];if(count>n.events || count>TRACE_EVENTS || count<replayed)traceErrors++;else{traceErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);for(;replayed<count;replayed++){const U64 *e=&n.trace[replayed*3];if(e[1]&256){unsigned width=(e[1]&255)>>1;if(width==9)memset((char *)modelImage.input+e[0],0,9);else put(modelImage,e[0],e[2],width);}}prefixErrors+=memcmp(modelImage.input,s.input,sizeof(s.input))!=0;}if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>8)traceErrors++;else phases[s.frame[4]-1]++;}}
 U64 events=s.control[1];unsigned resultErrors=status!=1 || s.frame[5]!=n.result;traceErrors+=events!=n.events;if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;unsigned finalErrors=memcmp(modelImage.input,s.input,sizeof(s.input))!=0,modelErrors=audit(s,initial,p),accessErrors=s.control[0];Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));errors+=traceErrors+prefixErrors+finalErrors+modelErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors;executed++;std::cout<<q<<','<<p.id<<','<<events<<','<<calls<<','<<pending<<','<<traceErrors<<','<<prefixErrors<<','<<finalErrors<<','<<modelErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors;for(unsigned value:phases)std::cout<<','<<value;std::cout<<'\n';}bpf_object__close(o);}
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted?0:5;
}
