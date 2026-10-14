// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <zlib.h>
#include <algorithm>
#include <array>
#include <cstdarg>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>
#include "fixture.h"
extern "C" U32 constant_lookup_native(void *,const char *,int);
extern "C" U32 constant_lookup_traced(void *,const char *,int);
extern "C" void *native_table(unsigned);
extern "C" U64 native_offset(U64);
static LiteralData literals;
static Store *observed;
static U64 selectedName,selectedOffset;
static U64 offset(U64 address){U64 base=(U64)observed->input;if(address>=base && address-base<sizeof(observed->input))return address-base;return native_offset(address);}
extern "C" U64 native_read(U64 address,U64 width,U64 pointer){
 U64 base=(U64)observed->input;bool query=address>=base+QUERY_OFFSET && address<base+sizeof(observed->input);U64 off=width==1 && !query?selectedOffset+address-selectedName:offset(address),value=0;if(off>=sizeof(observed->input) || width>sizeof(observed->input)-off || (width!=1 && width!=4 && width!=8)){observed->control[0]++;return 0;}memcpy(&value,(void *)address,width);U64 normalized=value;
 if(pointer){selectedName=value;normalized=0;if(value){memcpy(&normalized,literals.image+off,8);selectedOffset=normalized-ADDRESS_BASE;if(selectedOffset>=QUERY_OFFSET)observed->control[0]++;}}
 U64 n=observed->control[1]++;if(n<TRACE_EVENTS){observed->trace[n][0]=off;observed->trace[n][1]=(width<<1)|(pointer?512:0);observed->trace[n][2]=normalized;}else observed->control[0]++;return value;
}
static U64 word(const void *p,unsigned size){U64 v=0;memcpy(&v,p,size);return v;}
static std::string key(unsigned table,unsigned row){U64 off=word(literals.image+literals.tables[table].offset+row*16,8)-ADDRESS_BASE;if(off>=QUERY_OFFSET)std::abort();return (char *)literals.image+off;}
struct Plan {unsigned id,table,kind;std::string query;int fallback;};
static std::vector<Plan> plans(){std::vector<Plan> out;auto add=[&](unsigned table,unsigned kind,const std::string &query){for(int fallback:{-1,0,2147483647,(-2147483647-1)})out.push_back({unsigned(out.size()),table,kind,query,fallback});};
 for(unsigned table=0;table<3;table++){
  for(unsigned row=0;row<literals.tables[table].rows;row++){
   std::string name=key(table,row);add(table,0,name);
   for(unsigned n=0;n<=name.size();n++)add(table,1,name.substr(0,n));
   for(unsigned n=0;n<=name.size();n++)for(unsigned byte:{0u,1u,127u,128u,255u}){std::string query=name;if(n==name.size())query+=char(byte);else query[n]=char(byte);add(table,2,query);}
   add(table,3,name+"x");add(table,4,name+std::string("\0tail",5));add(table,5,name+std::string(1023,'x'));
  }
  add(table,6,"");add(table,6,"absent");add(table,6,std::string(2047,'x'));add(table,6,std::string(255,char(255)));
 }return out;}
static U32 initialize(Store &s,const Plan &p,int &selected){s={};memcpy(s.input,literals.image,sizeof(s.input));memset((char *)s.input+QUERY_OFFSET,0xa5,sizeof(s.input)-QUERY_OFFSET);if(p.query.size()+QUERY_OFFSET+1>sizeof(s.input))std::abort();memcpy((char *)s.input+QUERY_OFFSET,p.query.c_str(),p.query.size()+1);s.frame[0]=ADDRESS_BASE+literals.tables[p.table].offset;s.frame[1]=ADDRESS_BASE+QUERY_OFFSET;s.frame[2]=(U32)p.fallback;s.frame[5]=RESULT_SENTINEL;std::string query=p.query.substr(0,p.query.find(char(0)));selected=-1;U32 result=p.fallback;for(unsigned row=0;row<literals.tables[p.table].rows;row++)if(query==key(p.table,row)){selected=row;result=word(literals.image+literals.tables[p.table].offset+row*16+8,4);break;}return result;}
static std::string hex(const std::string &s){static const char digits[]="0123456789abcdef";std::string out;for(unsigned char c:s){out+=digits[c>>4];out+=digits[c&15];}return out;}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
static void write(std::ofstream &out,const void *p,size_t size){out.write((const char *)p,size);if(!out)std::abort();}
struct Oracle {U64 result;std::vector<U64> all,query;};
int main(int argc,char **argv){if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;std::ifstream in("/literals.bin",std::ios::binary);if(!in.read((char *)&literals,sizeof(literals)) || literals.magic!=LITERAL_MAGIC || literals.count!=3)return 3;auto cases=plans();static Store s;unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);
 if(native){std::ofstream oracle("/output/oracle.bin",std::ios::binary);puts("id,table,kind,query_hex,fallback,selected,result,traced,expected,events,query_reads,input_errors,access_errors,errors");
  for(auto &p:cases){int selected;U32 expected=initialize(s,p,selected);Store before=s;U32 result=constant_lookup_native(native_table(p.table),(char *)s.input+QUERY_OFFSET,p.fallback);unsigned inputErrors=memcmp(before.input,s.input,sizeof(s.input))!=0;observed=&s;U32 traced=constant_lookup_traced(native_table(p.table),(char *)s.input+QUERY_OFFSET,p.fallback);inputErrors+=memcmp(before.input,s.input,sizeof(s.input))!=0;unsigned queryReads=0;for(U64 i=0;i<s.control[1] && i<TRACE_EVENTS;i++)queryReads+=s.trace[i][0]>=QUERY_OFFSET;unsigned bad=result!=expected || traced!=result || inputErrors || s.control[0] || s.control[1]>TRACE_EVENTS;errors+=bad;U64 header[3]={p.id,result,s.control[1]};write(oracle,header,sizeof(header));write(oracle,s.trace,std::min<U64>(s.control[1],TRACE_EVENTS)*24);std::cout<<p.id<<','<<p.table<<','<<p.kind<<','<<hex(p.query)<<','<<(U32)p.fallback<<','<<selected<<','<<result<<','<<traced<<','<<expected<<','<<s.control[1]<<','<<queryReads<<','<<inputErrors<<','<<s.control[0]<<','<<bad<<'\n';}
  return errors?4:0;
 }
 std::ifstream oracle("/oracle.bin",std::ios::binary);std::vector<Oracle> expected;
 for(auto &p:cases){U64 header[3];if(!oracle.read((char *)header,sizeof(header)) || header[0]!=p.id || header[2]>TRACE_EVENTS)return 5;Oracle n{header[1],{}, {}};n.all.resize(header[2]*3);if(!oracle.read((char *)n.all.data(),n.all.size()*8))return 5;for(U64 i=0;i<header[2];i++)if(n.all[i*3]>=QUERY_OFFSET)n.query.insert(n.query.end(),n.all.begin()+i*3,n.all.begin()+i*3+3);expected.push_back(std::move(n));}char surplus;if(oracle.get(surplus))return 5;
 std::ofstream admission("/output/admission.csv");admission<<"variant,table,rc,errno,instructions,jit_bytes,map_bytes\n";puts("variant,id,table,result,events,calls,pending,phase1,phase2,trace_errors,input_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors");gzFile snapshots=gzopen("/output/pending.bin.z","wb"),histories=gzopen("/output/histories.bin.z","wb");if(!snapshots || !histories)return 6;
 for(auto [variant,table]:{std::pair<unsigned,int>{0,-1},{1,-1},{2,0},{2,1},{2,2},{3,0},{3,1},{3,2},{4,0},{4,1},{4,2}}){std::vector<char> log(8<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=variant?6:4;std::string label=std::to_string(variant)+(table<0?"":"-"+std::to_string(table));auto *object=bpf_object__open_file(("/"+label+".o").c_str(),&opts);int rc=libbpf_get_error(object);if(!rc)rc=bpf_object__load(object);int saved=errno;std::ofstream("/output/"+label+"-verifier.log")<<log.data();if(rc){admission<<variant<<','<<table<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(object);if(variant)return 7;continue;}
  admitted++;auto *program=bpf_object__next_program(object,nullptr);int fd=bpf_program__fd(program),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,object)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 7;admission<<variant<<','<<table<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();unsigned mapkey=0;
  for(auto &p:cases){if(table>=0 && p.table!=(unsigned)table)continue;int selected;U32 result=initialize(s,p,selected);auto &n=expected[p.id];if(result!=n.result)return 8;auto &trace=variant>=2?n.query:n.all;Store initial=s;unsigned calls=0,pending=0,prefixErrors=0,inputErrors=0,runErrors=0,sentinelErrors=0;std::array<unsigned,2> phases={};auto enter=[&](){if(bpf_map_update_elem(mapfd,&mapkey,&s,BPF_ANY)){runErrors++;return 4u;}bpf_test_run_opts test={};test.sz=sizeof(test);if(bpf_prog_test_run_opts(fd,&test)){runErrors++;return 4u;}if(bpf_map_lookup_elem(mapfd,&mapkey,&s)){runErrors++;return 4u;}calls++;return test.retval;};unsigned status=0;
   while(!status && calls<65536){status=enter();U64 count=s.control[1];prefixErrors+=count*3>trace.size() || count>TRACE_EVENTS;if(count*3<=trace.size() && count<=TRACE_EVENTS)prefixErrors+=!std::equal(trace.begin(),trace.begin()+count*3,(U64 *)s.trace);inputErrors+=memcmp(initial.input,s.input,sizeof(s.input))!=0;if(!status){pending++;sentinelErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>2)prefixErrors++;else phases[s.frame[4]-1]++;U64 h[3]={variant,p.id,count};gzwrite(snapshots,h,sizeof(h));gzwrite(snapshots,s.frame,sizeof(s.frame));gzwrite(snapshots,s.input,sizeof(s.input));}}
   U64 events=s.control[1],answer=s.frame[5];unsigned traceErrors=prefixErrors+(events*3!=trace.size());if(events*3==trace.size())traceErrors+=!std::equal(trace.begin(),trace.end(),(U64 *)s.trace);unsigned resultErrors=status!=1 || answer!=n.result,accessErrors=s.control[0];U64 h[3]={variant,p.id,events};gzwrite(histories,h,sizeof(h));gzwrite(histories,s.trace,std::min<U64>(events,TRACE_EVENTS)*24);gzwrite(histories,s.input,sizeof(s.input));Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));errors+=traceErrors+inputErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+sentinelErrors;executed++;std::cout<<variant<<','<<p.id<<','<<p.table<<','<<answer<<','<<events<<','<<calls<<','<<pending<<','<<phases[0]<<','<<phases[1]<<','<<traceErrors<<','<<inputErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<sentinelErrors<<'\n';
  }bpf_object__close(object);
 }gzclose(snapshots);gzclose(histories);std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?9:0;
}
