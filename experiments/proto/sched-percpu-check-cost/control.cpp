// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <bpf/bpf.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
#include "tools/componentizer/idioms/field_authority.h"
struct Fields {const btf *types=nullptr;ebpfos_field_authority *authority=nullptr;};
static int prepare(bpf_program *,bpf_prog_load_opts *options,long cookie) {
 auto *fields=reinterpret_cast<Fields *>(cookie);options->prog_flags|=BPF_F_SLEEPABLE;
 return ebpfos_field_authority_prepare(fields->types,options,fields->authority);
}
static void need(bool okay,const char *what){if(!okay){perror(what);exit(2);}}
static void code(bpf_program *program,bpf_object *object,bpf_prog_info info) {
 std::vector<char> jit(info.jited_prog_len),bpf(info.xlated_prog_len);
 std::vector<bpf_func_info> functions(info.nr_func_info);std::vector<unsigned> lengths(info.nr_jited_func_lens);
 bpf_prog_info query={};query.jited_prog_len=jit.size();query.jited_prog_insns=(unsigned long long)jit.data();
 query.xlated_prog_len=bpf.size();query.xlated_prog_insns=(unsigned long long)bpf.data();
 query.nr_func_info=functions.size();query.func_info=(unsigned long long)functions.data();query.func_info_rec_size=sizeof(bpf_func_info);
 query.nr_jited_func_lens=lengths.size();query.jited_func_lens=(unsigned long long)lengths.data();unsigned size=sizeof(query);
 need(!bpf_obj_get_info_by_fd(bpf_program__fd(program),&query,&size),"loaded code");
 std::string prefix="/output/"+std::string(bpf_program__name(program));
 std::ofstream(prefix+".jit",std::ios::binary).write(jit.data(),jit.size());
 std::ofstream(prefix+".bpf",std::ios::binary).write(bpf.data(),bpf.size());
 std::ofstream table(prefix+".csv");table<<"function,bpf_offset,jit_offset,jit_bytes\n";unsigned offset=0;
 for(unsigned n=0;n<functions.size();++n) {
  auto *type=btf__type_by_id(bpf_object__btf(object),functions[n].type_id);
  table<<btf__name_by_offset(bpf_object__btf(object),type->name_off)<<','<<functions[n].insn_off<<','<<offset<<','<<lengths[n]<<'\n';offset+=lengths[n];
 }
}
int main() {
 FILE *samples=fopen("/output/samples.csv","w"),*loads=fopen("/output/loads.csv","w"),*checks=fopen("/output/checks.csv","w");
 need(samples&&loads&&checks,"tables");
 fputs("copy,index,trial,arm,count,total_ns\n",samples);fputs("copy,program,functions,verified,jit_bytes\n",loads);
 fputs("copy,control,result\n",checks);Fields fields;
 need(!ebpfos_field_authority_open("/fields.tsv",&fields.authority),"compiler source writes");
 LIBBPF_OPTS(libbpf_prog_handler_opts,handler_options,.cookie=reinterpret_cast<long>(&fields),.prog_prepare_load_fn=prepare);
 int handler=libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler_options);need(handler>=0,"handler");
 std::vector<char> log(8*1024*1024);
 for(unsigned copy=0;copy<3;++copy) {
  LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log.data(),.kernel_log_size=log.size(),.kernel_log_level=2);
  auto *object=bpf_object__open_file("/cost.o",&options);need(!libbpf_get_error(object),"open");bpf_program *program;
  bpf_object__for_each_program(program,object) {
   bpf_program__set_type(program,BPF_PROG_TYPE_SYSCALL);bpf_program__set_flags(program,BPF_F_SLEEPABLE);
   if(!strcmp(bpf_program__name(program),"invalid_entry"))bpf_program__set_autoload(program,false);
  }
  fields.types=bpf_object__btf(object);int rc=bpf_object__load(object);
  std::ofstream("/output/copy"+std::to_string(copy)+".verifier")<<log.data();need(!rc,"ordinary verifier");
  bpf_object__for_each_program(program,object)if(bpf_program__autoload(program)) {
   bpf_prog_info info={};unsigned size=sizeof(info);need(!bpf_obj_get_info_by_fd(bpf_program__fd(program),&info,&size),"info");
   need(info.nr_func_info==2,"two checked functions");
   fprintf(loads,"%u,%s,%u,%u,%u\n",copy,bpf_program__name(program),info.nr_func_info,info.verified_insns,info.jited_prog_len);
   if(!copy)code(program,object,info);
  }
  auto run=[&](const std::string &name) {
   LIBBPF_OPTS(bpf_test_run_opts,test);auto *entry=bpf_object__find_program_by_name(object,name.c_str());need(entry,"entry");
   need(!bpf_prog_test_run_opts(bpf_program__fd(entry),&test),"execute");need(test.retval<0x80000000U,"returned sum");return test.retval;
  };
  const char *suffixes[]={"zero","one","middle","high"};unsigned indices[]={0,1,4,9};
  for(unsigned n=0;n<4;++n) {
   for(unsigned warm=0;warm<7;++warm)for(const char *arm:{"before_","after_","guard_"})run(std::string(arm)+suffixes[n]);
   for(unsigned trial=0;trial<63;++trial)for(unsigned position=0;position<3;++position) {
    unsigned arm=(copy+trial+position)%3;const char *prefixes[]={"before_","after_","guard_"};const char *labels[]={"proof","checked","guard"};
    unsigned duration=run(std::string(prefixes[arm])+suffixes[n]);
    fprintf(samples,"%u,%u,%u,%s,128,%u\n",copy,indices[n],trial,labels[arm],duration);
   }
  }
  for(const char *name:{"error_low","error_high","guard_error_low","guard_error_high"}) {
   LIBBPF_OPTS(bpf_test_run_opts,test);auto *entry=bpf_object__find_program_by_name(object,name);
   need(!bpf_prog_test_run_opts(bpf_program__fd(entry),&test),"error execution");need(test.retval==static_cast<unsigned>(-34),"-ERANGE result");
   fprintf(checks,"%u,%s,-34\n",copy,name);
  }
  bpf_object__close(object);std::fill(log.begin(),log.end(),0);
  auto *negative=bpf_object__open_file("/cost.o",&options);need(!libbpf_get_error(negative),"negative open");
  bpf_object__for_each_program(program,negative) {
   bpf_program__set_type(program,BPF_PROG_TYPE_SYSCALL);bpf_program__set_flags(program,BPF_F_SLEEPABLE);
   bpf_program__set_autoload(program,!strcmp(bpf_program__name(program),"invalid_entry"));
  }
  fields.types=bpf_object__btf(negative);rc=bpf_object__load(negative);
  std::ofstream("/output/negative"+std::to_string(copy)+".verifier")<<log.data();need(rc<0,"index maximum refusal");
  fprintf(checks,"%u,invalid_entry,%d\n",copy,rc);bpf_object__close(negative);
 }
 ebpfos_field_authority_close(fields.authority);libbpf_unregister_prog_handler(handler);
 fclose(samples);fclose(loads);fclose(checks);return 0;
}
