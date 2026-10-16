// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <fstream>
#include <vector>
#include <string>
#include <cstdio>
#include <cstdlib>
#include <cstring>
struct Trial{unsigned index,kind;unsigned long count,result,duration;};
static void need(bool ok,const char *what){if(!ok){perror(what);exit(2);}}
int main(){
 FILE *samples=fopen("/output/samples.csv","w"),*counts=fopen("/output/admission.csv","w"),*controls=fopen("/output/errors.csv","w");
 fputs("copy,elements,index,trial,arm,invocations,total_ns,result\n",samples);
 fputs("copy,program,functions,verified,jit_bytes\n",counts);
 fputs("copy,index,invocations,result,expected\n",controls);
 for(unsigned copy=0;copy<3;copy++){
  std::vector<char> log(16<<20);LIBBPF_OPTS(bpf_object_open_opts,opts,.kernel_log_level=1);
  auto *o=bpf_object__open_file("/cost.o",&opts);need(!libbpf_get_error(o),"open");
  bpf_program *p;bpf_object__for_each_program(p,o){bpf_program__set_type(p,BPF_PROG_TYPE_SYSCALL);bpf_program__set_flags(p,BPF_F_SLEEPABLE);if(!strcmp(bpf_program__name(p),"pointer_invalid"))bpf_program__set_autoload(p,false);}
  int rc=bpf_object__load(o);std::ofstream("/output/copy"+std::to_string(copy)+".verifier")<<log.data();need(!rc,"ordinary verifier");
  bpf_object__for_each_program(p,o){if(!bpf_program__autoload(p))continue;bpf_prog_info info={};unsigned size=sizeof(info);need(!bpf_obj_get_info_by_fd(bpf_program__fd(p),&info,&size),"info");fprintf(counts,"%u,%s,%u,%u,%u\n",copy,bpf_program__name(p),info.nr_func_info,info.verified_insns,info.jited_prog_len);need(info.nr_func_info>=2,"retained BTF function records");
   if(copy==0){std::vector<char> jit(info.jited_prog_len),bpf(info.xlated_prog_len);std::vector<bpf_func_info> funcs(info.nr_func_info);std::vector<unsigned> lengths(info.nr_jited_func_lens);bpf_prog_info q={};q.jited_prog_len=jit.size();q.jited_prog_insns=(unsigned long long)jit.data();q.xlated_prog_len=bpf.size();q.xlated_prog_insns=(unsigned long long)bpf.data();q.nr_func_info=funcs.size();q.func_info=(unsigned long long)funcs.data();q.func_info_rec_size=sizeof(bpf_func_info);q.nr_jited_func_lens=lengths.size();q.jited_func_lens=(unsigned long long)lengths.data();size=sizeof(q);need(!bpf_obj_get_info_by_fd(bpf_program__fd(p),&q,&size),"code");std::string prefix="/output/"+std::string(bpf_program__name(p));std::ofstream(prefix+".jit",std::ios::binary).write(jit.data(),jit.size());std::ofstream(prefix+".bpf",std::ios::binary).write(bpf.data(),bpf.size());std::ofstream f(prefix+".functions.csv");f<<"function,bpf_offset,jit_offset,jit_bytes\n";unsigned offset=0;for(unsigned i=0;i<funcs.size();i++){auto *t=btf__type_by_id(bpf_object__btf(o),funcs[i].type_id);f<<btf__name_by_offset(bpf_object__btf(o),t->name_off)<<','<<funcs[i].insn_off<<','<<offset<<','<<lengths[i]<<'\n';offset+=lengths[i];}}
  }
  int bss=-1;bpf_map *map;bpf_object__for_each_map(map,o)if(strstr(bpf_map__name(map),".bss"))bss=bpf_map__fd(map);need(bss>=0,"state");
  for(unsigned index:{0U,31U,32U,0xffffffffU}){
   auto *entry=bpf_object__find_program_by_name(o,"error_checked");unsigned key=0;Trial state={index,0,1,0,0};need(!bpf_map_update_elem(bss,&key,&state,BPF_ANY),"error input");LIBBPF_OPTS(bpf_test_run_opts,run);need(!bpf_prog_test_run_opts(bpf_program__fd(entry),&run),"error execution");need(!bpf_map_lookup_elem(bss,&key,&state),"error output");unsigned long expected=index==0?11UL:index==31?367UL:-34UL;need(state.result==expected&&!run.retval,"injected error path");fprintf(controls,"%u,%u,1,%lu,%lu\n",copy,index,state.result,expected);
  }
  {
   auto *entry=bpf_object__find_program_by_name(o,"pointer_after");unsigned key=0;Trial state={0xffffffffU,0,1,0,0};need(!bpf_map_update_elem(bss,&key,&state,BPF_ANY),"NULL input");LIBBPF_OPTS(bpf_test_run_opts,run);need(!bpf_prog_test_run_opts(bpf_program__fd(entry),&run),"NULL execution");need(!bpf_map_lookup_elem(bss,&key,&state),"NULL output");need(state.result==-14UL&&!run.retval,"NULL failure path");fprintf(controls,"%u,%u,1,%lu,%lu\n",copy,state.index,state.result,-14UL);
  }
  for(unsigned elements:{0U,4U,32U})for(unsigned index:{0U,1U,3U,31U,32U})for(unsigned trial=0;trial<35;trial++){
   unsigned long reference=0;
   for(unsigned position=0;position<2;position++){
    unsigned arm=(position+trial+copy)%2;std::string name=(elements==0?"pointer_":elements==4?"four_":"thirtytwo_")+std::string(arm?"after":"before");auto *p=bpf_object__find_program_by_name(o,name.c_str());need(p,"entry");
    unsigned key=0;Trial state={index,0,128,0,0};need(!bpf_map_update_elem(bss,&key,&state,BPF_ANY),"input");LIBBPF_OPTS(bpf_test_run_opts,run);need(!bpf_prog_test_run_opts(bpf_program__fd(p),&run),"execute");need(!bpf_map_lookup_elem(bss,&key,&state),"output");need(!run.retval,"entry result");
    static const unsigned long values[]={11,23,37,41,53,67,73,89,97,107,127,131,139,151,163,173,181,197,211,223,233,241,251,263,277,283,307,311,331,347,353,367};
    unsigned long expected=(elements==0?337UL:index>=elements?-34UL:values[index])*128;need(state.result==expected,"arithmetic/error oracle");if(position)need(reference==state.result,"paired result");reference=state.result;
    fprintf(samples,"%u,%u,%u,%u,%s,128,%lu,%lu\n",copy,elements,index,trial,arm?"checked":"proof",state.duration,state.result);
   }
  }
  bpf_object__close(o);
  auto *bad=bpf_object__open_file("/cost.o",&opts);need(!libbpf_get_error(bad),"negative open");bpf_object__for_each_program(p,bad){bpf_program__set_type(p,BPF_PROG_TYPE_SYSCALL);bpf_program__set_flags(p,BPF_F_SLEEPABLE);bpf_program__set_autoload(p,!strcmp(bpf_program__name(p),"pointer_invalid"));}int refused=bpf_object__load(bad);need(refused<0,"NULL cannot satisfy nonnull contract");std::ofstream("/output/negative"+std::to_string(copy)+".txt")<<refused<<'\n';bpf_object__close(bad);
 }
 fclose(samples);fclose(counts);fclose(controls);return 0;
}
