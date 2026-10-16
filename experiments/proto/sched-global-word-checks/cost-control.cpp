// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <bpf/bpf.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <fstream>
#include <vector>
struct State{unsigned index,pad;unsigned long count,result,duration;};
static void need(bool ok,const char *s){if(!ok){perror(s);exit(2);}}
int main(){
 FILE *samples=fopen("/output/samples.csv","w"),*loads=fopen("/output/loads.csv","w");
 fputs("copy,trial,arm,count,total_ns,result\n",samples);fputs("copy,program,functions,verified,jit_bytes\n",loads);
 for(unsigned copy=0;copy<3;copy++){
  LIBBPF_OPTS(bpf_object_open_opts,opts,.kernel_log_level=1);auto *o=bpf_object__open_file("/cost.o",&opts);need(!libbpf_get_error(o),"open");
  bpf_program *p;bpf_object__for_each_program(p,o){bpf_program__set_type(p,BPF_PROG_TYPE_SYSCALL);bpf_program__set_flags(p,BPF_F_SLEEPABLE);if(!strcmp(bpf_program__name(p),"invalid_entry"))bpf_program__set_autoload(p,false);}
  need(!bpf_object__load(o),"normal verifier");int map=-1;bpf_map *m;bpf_object__for_each_map(m,o)if(strstr(bpf_map__name(m),".bss"))map=bpf_map__fd(m);need(map>=0,"state");
  bpf_object__for_each_program(p,o)if(bpf_program__autoload(p)){
   bpf_prog_info info={};unsigned size=sizeof(info);need(!bpf_obj_get_info_by_fd(bpf_program__fd(p),&info,&size),"info");need(info.nr_func_info==2,"BTF functions");fprintf(loads,"%u,%s,%u,%u,%u\n",copy,bpf_program__name(p),info.nr_func_info,info.verified_insns,info.jited_prog_len);
   if(!copy){std::vector<char> jit(info.jited_prog_len),bpf(info.xlated_prog_len);std::vector<bpf_func_info> functions(info.nr_func_info);std::vector<unsigned> lengths(info.nr_jited_func_lens);bpf_prog_info q={};q.jited_prog_len=jit.size();q.jited_prog_insns=(unsigned long long)jit.data();q.xlated_prog_len=bpf.size();q.xlated_prog_insns=(unsigned long long)bpf.data();q.nr_func_info=functions.size();q.func_info=(unsigned long long)functions.data();q.func_info_rec_size=sizeof(bpf_func_info);q.nr_jited_func_lens=lengths.size();q.jited_func_lens=(unsigned long long)lengths.data();size=sizeof(q);need(!bpf_obj_get_info_by_fd(bpf_program__fd(p),&q,&size),"code");std::string prefix="/output/"+std::string(bpf_program__name(p));std::ofstream(prefix+".jit",std::ios::binary).write(jit.data(),jit.size());std::ofstream(prefix+".bpf",std::ios::binary).write(bpf.data(),bpf.size());std::ofstream csv(prefix+".csv");csv<<"function,bpf_offset,jit_offset,jit_bytes\n";unsigned offset=0;for(unsigned i=0;i<functions.size();i++){auto *t=btf__type_by_id(bpf_object__btf(o),functions[i].type_id);csv<<btf__name_by_offset(bpf_object__btf(o),t->name_off)<<','<<functions[i].insn_off<<','<<offset<<','<<lengths[i]<<'\n';offset+=lengths[i];}}
  }
  auto run=[&](const char *name,unsigned index,unsigned count){unsigned key=0;State state={index,0,count,0,0};need(!bpf_map_update_elem(map,&key,&state,BPF_ANY),"input");LIBBPF_OPTS(bpf_test_run_opts,test);need(!bpf_prog_test_run_opts(bpf_program__fd(bpf_object__find_program_by_name(o,name)),&test),"execute");need(!test.retval,"entry result");need(!bpf_map_lookup_elem(map,&key,&state),"output");return state;};
  for(unsigned trial=0;trial<63;trial++)for(unsigned position=0;position<2;position++){
   unsigned arm=(copy+trial+position)%2;auto state=run(arm?"after_entry":"before_entry",0,128);need(state.result==15*128,"real four-CPU online mask");fprintf(samples,"%u,%u,%s,128,%lu,%lu\n",copy,trial,arm?"checked":"proof",state.duration,state.result);
  }
  for(unsigned index:{1U,0xffffffffU}){auto state=run("after_entry",index,1);need(state.result==-34UL,"added bounds failure");}
  bpf_object__close(o);
  auto *negative=bpf_object__open_file("/cost.o",&opts);need(!libbpf_get_error(negative),"negative open");bpf_object__for_each_program(p,negative){bpf_program__set_type(p,BPF_PROG_TYPE_SYSCALL);bpf_program__set_flags(p,BPF_F_SLEEPABLE);bpf_program__set_autoload(p,!strcmp(bpf_program__name(p),"invalid_entry"));}int rc=bpf_object__load(negative);need(rc<0,"max-zero caller refusal");std::ofstream("/output/negative"+std::to_string(copy))<<rc<<'\n';bpf_object__close(negative);
 }
 fclose(samples);fclose(loads);return 0;
}
