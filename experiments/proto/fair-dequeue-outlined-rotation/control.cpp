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
extern "C" void fair_dequeue_native(void *,void *);
extern "C" void fair_dequeue_traced(void *,void *);
static Store *observed;
static U64 normalize(U64 value,unsigned kind,U64 base) {
 if(kind==1)return value?value-base+ADDRESS_BASE:0;
 if(kind==2){U64 address=value&~3ULL;return (address?address-base+ADDRESS_BASE:0)|(value&3);}
 return value;
}
static void observation(U64 address,U64 width,U64 value,U64 supplied,bool write) {
 U64 offset=address-(U64)observed->input;unsigned kind=fixture_kind(offset,supplied);U64 n=observed->control[1]++;
 if(n<TRACE_EVENTS){observed->trace[n][0]=offset;observed->trace[n][1]=(width<<1)|(write?256:0)|(U64(kind)<<9);observed->trace[n][2]=normalize(value,kind,(U64)observed->input);}else observed->control[0]++;
}
extern "C" U64 native_read(U64 address,U64 width,U64 pointer) {
 U64 off=address-(U64)observed->input,value=0;
 if(off>sizeof(observed->input)-8 || (off&3) || (width!=4 && width!=8)){observed->control[0]++;return 0;}
 memcpy(&value,(void *)address,width);observation(address,width,value,pointer,false);return value;
}
extern "C" void native_write(U64 address,U64 width,U64 value,U64 pointer) {
 U64 off=address-(U64)observed->input;
 if(off>sizeof(observed->input)-8 || (off&3) || (width!=4 && width!=8)){observed->control[0]++;return;}
 memcpy((void *)address,&value,width);observation(address,width,value,pointer,true);
}
static void put(Store &s,unsigned off,U64 value,unsigned width=8){memcpy((char *)s.input+off,&value,width);}
static U64 get(const Store &s,unsigned off,unsigned width=8){U64 value=0;memcpy(&value,(const char *)s.input+off,width);return value;}
struct Node {int parent=-1,left=-1,right=-1;bool black=true;};
struct Plan {unsigned id,shape,pattern,target;int root;std::vector<Node> nodes;};
static std::pair<std::vector<Node>,int> inserted(unsigned n,unsigned order) {
 std::vector<Node> nodes(n);int root=-1;std::vector<int> keys;
 std::function<void(int,int)> balanced=[&](int l,int h){if(l>h)return;int mid=(l+h)/2;keys.push_back(mid);balanced(l,mid-1);balanced(mid+1,h);};
 if(order==3)balanced(0,n-1);else for(unsigned i=0;i<n;i++)keys.push_back(order==0?int(i):order==1?int(n-i-1):i%2?int(n-1-i/2):int(i/2));
 auto rotate=[&](int x,bool left){int y=left?nodes[x].right:nodes[x].left;int child=left?nodes[y].left:nodes[y].right;int parent=nodes[x].parent;
  if(left)nodes[x].right=child;else nodes[x].left=child;if(child>=0)nodes[child].parent=x;nodes[y].parent=parent;
  if(parent<0)root=y;else if(nodes[parent].left==x)nodes[parent].left=y;else nodes[parent].right=y;
  if(left)nodes[y].left=x;else nodes[y].right=x;nodes[x].parent=y;
 };
 for(int key:keys){int parent=-1,current=root;while(current>=0){parent=current;current=key<current?nodes[current].left:nodes[current].right;}
  nodes[key].parent=parent;nodes[key].black=false;if(parent<0)root=key;else if(key<parent)nodes[parent].left=key;else nodes[parent].right=key;
  int z=key;while(nodes[z].parent>=0 && !nodes[nodes[z].parent].black){int p=nodes[z].parent,g=nodes[p].parent;bool side=nodes[g].left==p;int uncle=side?nodes[g].right:nodes[g].left;
   if(uncle>=0 && !nodes[uncle].black){nodes[p].black=nodes[uncle].black=true;nodes[g].black=false;z=g;continue;}
   if((side && nodes[p].right==z)||(!side && nodes[p].left==z)){rotate(p,side);z=p;p=nodes[z].parent;g=nodes[p].parent;}
   nodes[p].black=true;nodes[g].black=false;rotate(g,!side);
  }nodes[root].black=true;
 }
 return {nodes,root};
}
static std::vector<Plan> plans(){std::vector<Plan> out;
 auto add=[&](std::vector<Node> nodes,int root,unsigned shape){for(unsigned pattern=0;pattern<3;pattern++)for(unsigned target=0;target<nodes.size();target++)out.push_back({unsigned(out.size()),shape,pattern,target,root,nodes});};
 for(unsigned n:{1u,3u,7u,31u,63u}){std::vector<Node> nodes(n);std::function<int(int,int,int)> build=[&](int l,int h,int parent){if(l>h)return -1;int mid=(l+h)/2;nodes[mid].parent=parent;nodes[mid].left=build(l,mid-1,mid);nodes[mid].right=build(mid+1,h,mid);return mid;};int root=build(0,n-1,-1);add(nodes,root,0);}
 for(unsigned n:{5u,10u,31u})for(unsigned order=0;order<4;order++){auto tree=inserted(n,order);add(tree.first,tree.second,order+1);}return out;
}
static U64 epoch(const Plan &p){return p.pattern==0?1000ULL:p.pattern==1?0x8000000000000000ULL-32:~0ULL-32;}
static U64 vruntime(const Plan &p,unsigned i){return epoch(p)+ (p.pattern==0?i*3:p.pattern==1?(p.nodes.size()-1-i)*3:(i%2?63-i:i));}
static U64 slice(const Plan &p){return p.pattern==0?1:p.pattern==1?1000:0x8000000000000001ULL;}
static U64 weight(const Plan &p,unsigned i){U64 w=((i%5)+1)*1024;unsigned shift=p.pattern==0?0:p.pattern==1?10:63;return shift?std::max(2ULL,w>>shift):w;}
static U64 pointer(U64 base,int i){return i<0?0:base+ENTITY_OFFSET+ENTITY_BYTES*i+RB_OFFSET;}
static void initialize(Store &s,const Plan &p,U64 base){s={};memset(s.input,0xa5,sizeof(s.input));s.frame[0]=base;s.frame[1]=base+ENTITY_OFFSET+ENTITY_BYTES*p.target;s.frame[5]=RESULT_SENTINEL;
 U64 sum=0,weights=0,zero=epoch(p)-3;for(unsigned i=0;i<p.nodes.size();i++){unsigned off=ENTITY_OFFSET+ENTITY_BYTES*i;const auto &n=p.nodes[i];put(s,off,((i%5)+1)*1024);put(s,off+16,pointer(base,n.parent)|(n.black?1:0));put(s,off+24,pointer(base,n.right));put(s,off+32,pointer(base,n.left));put(s,off+40,100+i);put(s,off+120,vruntime(p,i));put(s,off+144,slice(p));sum+=weight(p,i)*(vruntime(p,i)-zero);weights+=weight(p,i);}
 std::function<U64(int)> aggregate=[&](int i){U64 best=vruntime(p,i);for(int child:{p.nodes[i].left,p.nodes[i].right})if(child>=0){U64 v=aggregate(child);if(int64_t(v-best)<0)best=v;}unsigned off=ENTITY_OFFSET+ENTITY_BYTES*i;put(s,off+48,best);put(s,off+56,slice(p));put(s,off+64,slice(p));return best;};aggregate(p.root);
 put(s,32,sum);put(s,40,weights);put(s,48,zero);put(s,56,p.pattern==0?0:p.pattern==1?10:63,4);put(s,64,pointer(base,p.root));int first=p.root;while(p.nodes[first].left>=0)first=p.nodes[first].left;put(s,72,pointer(base,first));
}
static std::vector<U32> normalized(const Store &s,const Plan &p,U64 base){Store copy=s;
 for(unsigned off:{64u,72u})put(copy,off,normalize(get(copy,off),1,base));
 for(unsigned i=0;i<p.nodes.size();i++){unsigned off=ENTITY_OFFSET+ENTITY_BYTES*i;put(copy,off+16,normalize(get(copy,off+16),2,base));for(unsigned field:{24u,32u})put(copy,off+field,normalize(get(copy,off+field),1,base));}
 return {copy.input,copy.input+INPUT_WORDS};
}
static unsigned audit(const Store &s,const Store &before,const Plan &p,U64 base,bool removed){unsigned errors=0;std::vector<bool> seen(p.nodes.size());std::vector<unsigned> order;
 auto index=[&](U64 address){if(!address)return -1;if(address<base+ENTITY_OFFSET+RB_OFFSET)return -2;U64 off=address-base-ENTITY_OFFSET-RB_OFFSET;if(off%ENTITY_BYTES || off/ENTITY_BYTES>=p.nodes.size())return -2;return int(off/ENTITY_BYTES);};
 std::function<std::pair<int,U64>(int,int)> walk=[&](int i,int parent)->std::pair<int,U64>{if(i==-1)return {1,0};if(i<0 || seen[i] || (removed && unsigned(i)==p.target)){errors++;return {-100,0};}seen[i]=true;unsigned off=ENTITY_OFFSET+ENTITY_BYTES*i;U64 packed=get(s,off+16);if(index(packed&~3ULL)!=parent)errors++;bool black=packed&1;int left=index(get(s,off+32)),right=index(get(s,off+24));if(!black){for(int child:{left,right})if(child>=0 && !(get(s,ENTITY_OFFSET+ENTITY_BYTES*child+16)&1))errors++;}
 auto l=walk(left,i);order.push_back(i);auto r=walk(right,i);if(l.first!=r.first)errors++;U64 best=vruntime(p,i);if(left>=0 && int64_t(l.second-best)<0)best=l.second;if(right>=0 && int64_t(r.second-best)<0)best=r.second;
 if(get(s,off+48)!=best || get(s,off+56)!=slice(p) || get(s,off+64)!=slice(p))errors++;return {l.first+black,best};};
 int root=index(get(s,64));if(root>=0 && !(get(s,ENTITY_OFFSET+ENTITY_BYTES*root+16)&1))errors++;walk(root,-1);
 std::vector<unsigned> wanted;U64 sum=0,weights=0,zero=epoch(p)-3;for(unsigned i=0;i<p.nodes.size();i++)if(!removed || i!=p.target){wanted.push_back(i);sum+=weight(p,i)*(vruntime(p,i)-zero);weights+=weight(p,i);}if(order!=wanted || get(s,72)!=pointer(base,wanted.empty()?-1:int(wanted.front())) || get(s,32)!=sum || get(s,40)!=weights)errors++;
 // Only fields actually assigned by the source may differ. Removed nodes keep
 // their original stale links; the whole-image oracle checks those too.
 std::vector<bool> writable(sizeof(s.input));for(unsigned off:{32u,40u,64u,72u})for(unsigned j=0;j<8;j++)writable[off+j]=true;for(unsigned i=0;i<p.nodes.size();i++)for(unsigned field:{16u,24u,32u,48u,56u,64u})for(unsigned j=0;j<8;j++)writable[ENTITY_OFFSET+ENTITY_BYTES*i+field+j]=true;
 const auto *a=(const unsigned char *)s.input,*b=(const unsigned char *)before.input;for(unsigned i=0;i<sizeof(s.input);i++)if(!writable[i] && a[i]!=b[i])errors++;return errors;
}
static int diagnostic(libbpf_print_level,const char *format,va_list args){return vfprintf(stderr,format,args);}
struct Oracle {U64 events;std::vector<U64> trace;std::vector<U32> final;};
int main(int argc,char **argv){if(argc!=2)return 2;bool native=!strcmp(argv[1],"native");if(!native && strcmp(argv[1],"compiled"))return 2;auto cases=plans();unsigned errors=0,executed=0,admitted=0;libbpf_set_print(diagnostic);static Store s;
 if(native){std::ofstream inputs("/output/inputs.bin",std::ios::binary);std::ofstream oracle("/output/oracle.txt");puts("id,shape,pattern,nodes,target,events,writes,model_errors,trace_errors,access_errors,errors");for(const auto &p:cases){initialize(s,p,(U64)s.input);Store initial=s;auto normalizedInitial=normalized(initial,p,(U64)s.input);U64 identity=p.id;inputs.write((char *)&identity,8);inputs.write((char *)normalizedInitial.data(),sizeof(s.input));unsigned model=audit(s,initial,p,(U64)s.input,false);fair_dequeue_native((void *)s.frame[0],(void *)s.frame[1]);model+=audit(s,initial,p,(U64)s.input,true);auto final=normalized(s,p,(U64)s.input);s=initial;observed=&s;fair_dequeue_traced((void *)s.frame[0],(void *)s.frame[1]);model+=audit(s,initial,p,(U64)s.input,true);unsigned mismatch=final!=normalized(s,p,(U64)s.input);bool bad=model || mismatch || s.control[0] || s.control[1]>TRACE_EVENTS;errors+=bad;unsigned writes=0;for(U64 i=0;i<s.control[1] && i<TRACE_EVENTS;i++)writes+=bool(s.trace[i][1]&256);
 oracle<<p.id<<' '<<s.control[1];for(U64 i=0;i<s.control[1]*3 && i<TRACE_EVENTS*3;i++)oracle<<' '<<((U64 *)s.trace)[i];for(U32 v:final)oracle<<' '<<v;oracle<<'\n';std::cout<<p.id<<','<<p.shape<<','<<p.pattern<<','<<p.nodes.size()<<','<<p.target<<','<<s.control[1]<<','<<writes<<','<<model<<','<<mismatch<<','<<s.control[0]<<','<<bad<<'\n';}return errors?3:0;}
 std::ifstream oracle("/oracle.txt");std::vector<Oracle> expected;for(const auto &p:cases){unsigned id;Oracle o={};if(!(oracle>>id>>o.events) || id!=p.id || o.events>TRACE_EVENTS)return 3;o.trace.resize(o.events*3);for(auto &v:o.trace)if(!(oracle>>v))return 3;o.final.resize(INPUT_WORDS);for(auto &v:o.final)if(!(oracle>>v))return 3;expected.push_back(std::move(o));}U64 extra;if(oracle>>extra)return 3;
 std::ofstream actual("/output/actual.bin",std::ios::binary),pendingFile("/output/pending.bin",std::ios::binary);
 puts("quantum,id,events,calls,pending,trace_errors,prefix_errors,final_errors,model_errors,result_errors,access_errors,done_errors,invalid_errors,test_run_errors,pending_result_errors,phase1,phase2,phase3,phase4,phase5,phase6,phase7,phase8");std::ofstream admission("/output/admission.csv");admission<<"quantum,rc,errno,instructions,jit_bytes,map_bytes\n";
 for(unsigned q:{0u,1u,2u}){std::vector<char> log(64<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=6;std::string path="/"+std::to_string(q)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);int rc=libbpf_get_error(o);if(!rc)rc=bpf_object__load(o);int saved=errno;std::ofstream("/output/"+std::to_string(q)+"-verifier.log")<<log.data();if(rc){admission<<q<<','<<rc<<','<<saved<<",0,0,0\n";admission.flush();bpf_object__close(o);if(q)return 4;continue;}
 admitted++;auto *prog=bpf_object__next_program(o,nullptr);int fd=bpf_program__fd(prog),mapfd=-1;bpf_map *map;bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss") && bpf_map__value_size(map)==sizeof(s))mapfd=bpf_map__fd(map);bpf_prog_info info={};unsigned size=sizeof(info);if(mapfd<0 || bpf_prog_get_info_by_fd(fd,&info,&size))return 4;admission<<q<<",0,0,"<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<sizeof(s)<<'\n';admission.flush();
 auto run=[&](){bpf_test_run_opts test={};test.sz=sizeof(test);if(bpf_prog_test_run_opts(fd,&test))return 4u;return test.retval;};unsigned key=0;
 for(const auto &p:cases){initialize(s,p,ADDRESS_BASE);const auto &n=expected[p.id];Store initial=s,modelImage=s;unsigned runErrors=0,calls=0,pending=0,traceErrors=0,prefixErrors=0,pendingResultErrors=0;U64 replayed=0;std::array<unsigned,8> phases={};auto enter=[&](){if(bpf_map_update_elem(mapfd,&key,&s,BPF_ANY)){runErrors++;return 4u;}unsigned status=run();if(status==4 || bpf_map_lookup_elem(mapfd,&key,&s)){runErrors++;return 4u;}calls++;return status;};unsigned status=0;
 while(!status && calls<65536){status=enter();U64 count=s.control[1];if(count>n.events || count>TRACE_EVENTS || count<replayed)traceErrors++;else{traceErrors+=!std::equal(n.trace.begin(),n.trace.begin()+count*3,(U64 *)s.trace);for(;replayed<count;replayed++){const U64 *e=&n.trace[replayed*3];if(e[1]&256)put(modelImage,e[0],e[2],(e[1]&255)>>1);}prefixErrors+=memcmp(modelImage.input,s.input,sizeof(s.input))!=0;}if(!status){pending++;pendingResultErrors+=s.frame[5]!=RESULT_SENTINEL;if(s.frame[4]<1 || s.frame[4]>6)traceErrors++;else phases[s.frame[4]-1]++;U64 header[5]={q,p.id,pending,s.frame[4],count};pendingFile.write((char *)header,sizeof(header));pendingFile.write((char *)s.frame,sizeof(s.frame));pendingFile.write((char *)s.input,sizeof(s.input));pendingFile.write((char *)s.control,sizeof(s.control));}}
 U64 events=s.control[1];U64 header[3]={q,p.id,events};actual.write((char *)header,sizeof(header));actual.write((char *)s.trace,std::min<U64>(events,TRACE_EVENTS)*24);actual.write((char *)s.input,sizeof(s.input));actual.write((char *)s.frame,sizeof(s.frame));unsigned resultErrors=status!=1 || s.frame[5]!=0;traceErrors+=events!=n.events;if(events<=TRACE_EVENTS && events==n.events)traceErrors+=!std::equal(n.trace.begin(),n.trace.end(),(U64 *)s.trace);else traceErrors++;unsigned finalErrors=!std::equal(n.final.begin(),n.final.end(),s.input),modelErrors=audit(s,initial,p,ADDRESS_BASE,true),accessErrors=s.control[0];Store complete=s;unsigned doneErrors=enter()!=1 || memcmp(&s,&complete,sizeof(s));s.frame[4]=99;Store invalid=s;unsigned invalidErrors=enter()!=2 || memcmp(&s,&invalid,sizeof(s));errors+=traceErrors+prefixErrors+finalErrors+modelErrors+resultErrors+accessErrors+doneErrors+invalidErrors+runErrors+pendingResultErrors;executed++;std::cout<<q<<','<<p.id<<','<<events<<','<<calls<<','<<pending<<','<<traceErrors<<','<<prefixErrors<<','<<finalErrors<<','<<modelErrors<<','<<resultErrors<<','<<accessErrors<<','<<doneErrors<<','<<invalidErrors<<','<<runErrors<<','<<pendingResultErrors;for(unsigned value:phases)std::cout<<','<<value;std::cout<<'\n';}bpf_object__close(o);}
 std::ofstream("/output/verdict.csv")<<"cases,admitted,errors\n"<<executed<<','<<admitted<<','<<errors<<'\n';return errors?6:admitted?0:5;
}
