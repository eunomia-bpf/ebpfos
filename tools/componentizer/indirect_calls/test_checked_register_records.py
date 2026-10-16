#!/usr/bin/env python3
"""Actual C aggregate ABI versus checked dispatch; host diagnostics, not KVM."""
import argparse,importlib.util,json,subprocess,time
from pathlib import Path

FIXTURES=r'''
#include <stdint.h>
struct record_s32 { int32_t value; };
struct record_u32 { uint32_t value; };
struct record_u64 { uint64_t value; };
struct record_s64 { int64_t value; };
struct record_nested { struct record_s32 value; };
struct record_object { uint64_t value; };
extern unsigned long effects;
uint64_t record_s32_case(struct record_s32 x) { ++effects;return (uint64_t)(int64_t)x.value ^ 0xa55a5aa55aa55aa5UL; }
uint64_t record_u32_case(struct record_u32 x) { ++effects;return (uint64_t)x.value + 0x8765432112345678UL; }
uint64_t record_u64_case(struct record_u64 x) { ++effects;return x.value ^ 0x0123456789abcdefUL; }
struct record_s64 record_return_case(struct record_s64 x) { ++effects;x.value=(int64_t)((uint64_t)x.value ^ 0x8877665544332211UL);return x; }
uint64_t record_nested_case(struct record_nested x) { ++effects;return (uint64_t)(int64_t)x.value.value + 0x97531abcdeUL; }
int32_t record_device_case(struct record_object *p, struct record_s32 x) { ++effects;uint64_t old=p->value;p->value += (uint64_t)(int64_t)x.value;return (int32_t)(old ^ (uint64_t)(int64_t)x.value); }
struct record_span { struct record_object *pointer; uint64_t size; };
struct record_pair { struct record_object *first, *second; };
uint64_t record_span_case(struct record_span x) { ++effects;uint64_t old=x.pointer->value;x.pointer->value^=x.size;return old+x.size; }
uint64_t record_pair_case(struct record_pair x) { ++effects;x.first->value+=x.second->value;return x.first->value^0x123456UL; }
'''
DRIVER=r'''
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <dlfcn.h>
#include <cassert>
#include <cstdio>
#include <fstream>
#include <string>
#include <vector>
#include "kernel/kernel/ebpfos/checked_dispatch_types.h"
struct record_s32 { int value; };struct record_u32 { unsigned value; };
struct record_u64 { unsigned long value; };struct record_s64 { long value; };
struct record_nested { record_s32 value; };struct record_object {unsigned long value;};
struct record_span { record_object *pointer; unsigned long size; };
struct record_pair { record_object *first,*second; };
extern "C" {
 unsigned long effects;
 unsigned long record_s32_case(record_s32);unsigned long record_u32_case(record_u32);
 unsigned long record_u64_case(record_u64);record_s64 record_return_case(record_s64);
 unsigned long record_nested_case(record_nested);int record_device_case(record_object *,record_s32);
 unsigned long record_span_case(record_span);unsigned long record_pair_case(record_pair);
 extern const unsigned long *const ebpfos_checked_native_functions;
 extern const unsigned ebpfos_checked_native_function_count;
}
static btf *image;
static const btf_type *type(const void *b,unsigned id){return btf__type_by_id((const btf *)b,id);}
static const char *name(const void *b,unsigned id){return btf__name_by_offset((const btf *)b,id);}
static unsigned prototype(unsigned long address){
 Dl_info info;if(!address || !dladdr((void *)address,&info)||info.dli_saddr!=(void *)address||!info.dli_sname)return 0;
 unsigned found=0;ebpfos_checked_types checks{image,type,name};
 for(unsigned id=1;id<btf__type_cnt(image);++id){auto*t=btf__type_by_id(image,id);
  if(BTF_INFO_KIND(t->info)!=BTF_KIND_FUNC || std::string(info.dli_sname)!=btf__name_by_offset(image,t->name_off))continue;
  if(found && !ebpfos_checked_type_equal(&checks,found,t->type,0))return 0;found=t->type;}
 return found;
}
extern "C" bool ebpfos_checked_function(unsigned long target,unsigned long witness){
 bool allowed=false;for(unsigned i=0;i<ebpfos_checked_native_function_count;++i)allowed|=target==ebpfos_checked_native_functions[i];
 if(!allowed)return false;auto a=prototype(target),b=prototype(witness);ebpfos_checked_types checks{image,type,name};
 return a && b && ebpfos_checked_type_equal(&checks,a,b,0);
}
int main(int argc,char**argv){
 assert(argc==2);image=btf__parse(argv[0],nullptr);assert(image&&!libbpf_get_error(image));
 std::ifstream file(argv[1]);std::string line;std::getline(file,line);std::vector<void*> entries;std::vector<unsigned long> targets;
 while(std::getline(file,line)){auto split=line.find(',');targets.push_back((unsigned long)dlsym(RTLD_DEFAULT,line.substr(0,split).c_str()));entries.push_back(dlsym(RTLD_DEFAULT,line.substr(line.rfind(',')+1).c_str()));}
 assert(entries.size()==8 && ebpfos_checked_native_function_count==8);unsigned pairs=0,refusals=0;
 for(unsigned i=0;i<257;++i){unsigned long raw=(unsigned long)i*0x9e3779b97f4a7c15UL;
  record_object direct{raw^0xabcdef123456UL},checked=direct,other{~raw},checkedOther=other;
  for(unsigned j=0;j<8;++j){unsigned long expected=0;unsigned long before=effects;
   switch(j){case 0:expected=record_s32_case({(int)raw});break;case 1:expected=record_u32_case({(unsigned)raw});break;
   case 2:expected=record_u64_case({raw});break;case 3:expected=(unsigned long)record_return_case({(long)raw}).value;break;
   case 4:expected=record_nested_case({{(int)raw}});break;case 5:expected=record_device_case(&direct,{(int)raw});break;
   case 6:expected=record_span_case({&direct,raw});break;
   case 7:expected=record_pair_case({&direct,i%3?&other:&direct});break;}
   assert(effects==before+1);before=effects;
   unsigned long words[]={j==2||j==3?raw:(unsigned)(int)raw,targets[j],1};unsigned long result;
   if(j==5)result=((int(*)(record_object*,unsigned long*,unsigned))entries[j])(&checked,words,sizeof(words));
   else if(j==6){words[0]=raw;result=((unsigned long(*)(record_object*,unsigned long*,unsigned))entries[j])(&checked,words,sizeof(words));}
   else if(j==7){unsigned long pairWords[]={targets[j],1};result=((unsigned long(*)(record_object*,record_object*,unsigned long*,unsigned))entries[j])(&checked,i%3?&checkedOther:&checked,pairWords,sizeof(pairWords));words[2]=pairWords[1];}
   else result=((unsigned long(*)(unsigned long*,unsigned))entries[j])(words,sizeof(words));
   assert(!words[2] && result==expected && effects==before+1 && direct.value==checked.value && other.value==checkedOther.value);++pairs;
  }
 }
 auto before=effects;unsigned long words[]={7,targets[1],1};
 auto invoke=(unsigned long(*)(unsigned long*,unsigned))entries[0];
 assert(!invoke(words,sizeof(words)) && words[2]==1 && effects==before);++refusals;
 for(auto target:{0UL,targets[0]+1}){words[1]=target;words[2]=1;assert(!invoke(words,sizeof(words))&&words[2]==1&&effects==before);++refusals;}
 words[1]=targets[0];words[2]=1;assert(!invoke(words,0)&&words[2]==1&&effects==before);++refusals;
 printf("{\"host_pairs\":%u,\"invalid_targets_or_spans_refused\":%u,\"differences\":0,\"KVM\":false}\n",pairs,refusals);
}
'''

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.out.resolve();w.mkdir(exist_ok=True,parents=True);here=Path(__file__).resolve().parent;root=here.parents[2];commands=[]
 def run(label,args):
  start=time.time();q=subprocess.run(list(map(str,args)),capture_output=True,text=True);commands.append(dict(label=label,argv=list(map(str,args)),rc=q.returncode,seconds=time.time()-start,stdout=q.stdout,stderr=q.stderr));(w/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');assert not q.returncode,(label,q.stderr[-2400:]);return q.stdout
 (w/'fixtures.c').write_text(FIXTURES);(w/'driver.cpp').write_text(DRIVER)
 run('fixture-IR',['clang-18','-g','-O1','-fno-inline','-emit-llvm','-c',w/'fixtures.c','-o',w/'fixtures.bc'])
 run('fixture-object',['clang-18','-g','-O1','-fno-inline','-c',w/'fixtures.c','-o',w/'fixtures.o'])
 run('fixture-BTF',['pahole','-J',w/'fixtures.o']);run('extract-source-BTF',['objcopy','--dump-section','.BTF='+str(w/'source.btf'),w/'fixtures.o'])
 flags=subprocess.check_output(['llvm-config','--cxxflags','--ldflags','--libs','all'],text=True).split()
 run('build-controls',['clang++','-O0',here/'test_checked_register_records.cpp','-o',w/'controls','-I'+str(root/'kernel/tools/lib'),*flags,'-l:libbpf.so.1','-lelf','-lz'])
 controls=json.loads(run('record-controls',[w/'controls',w/'fixtures.bc',w/'source.btf',w/'checked.bc',w/'entries.csv']))
 run('BPF-codegen',['llc-18','-march=bpf','-mcpu=v3','-filetype=obj',w/'checked.bc.callers.bc','-o',w/'callers.o'])
 spec=importlib.util.spec_from_file_location('dispatch_controls',here/'test_checked_dispatch.py');metrics=importlib.util.module_from_spec(spec);spec.loader.exec_module(metrics);bpf=metrics.bpf_metrics(w/'callers.o',expected_calls=16)
 for n in ['record_s32_case','record_u32_case','record_u64_case','record_return_case','record_nested_case','record_device_case','record_span_case','record_pair_case']:run('body-'+n,['llvm-diff-18',w/'fixtures.bc',w/'checked.bc',n])
 run('native-IR-object',['clang-18','-g','-O1','-c',w/'checked.bc','-o',w/'checked.o'])
 run('host-link',['clang++-18','-g0','-O1','-rdynamic','-I'+str(root),'-I'+str(root/'kernel/tools/lib'),w/'driver.cpp',w/'checked.o','-o',w/'host','-l:libbpf.so.1','-lelf','-lz','-ldl'])
 run('host-BTF',['pahole','-J',w/'host']);host=json.loads(run('host-differential',[w/'host',w/'entries.csv']))
 result=dict(controls=controls,host=host,BPF_codegen=bpf,original_body_diffs=0,KVM=False);(w/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':main()
