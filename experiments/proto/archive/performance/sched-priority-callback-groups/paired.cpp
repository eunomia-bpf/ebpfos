// SPDX-License-Identifier: GPL-2.0-only
// Same immutable fixture and native source bodies as the preceding experiment.
#define main earlier_cost_main
#include "../sched-priority-loop-cost/control.cpp"
#undef main
#include <array>
static const char *forms[]={"step","clean","pair","quad","oct"};
struct Resident {bpf_object *object;binding bound;};
int main(){
 cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(0,&cpus);need(!sched_setaffinity(0,sizeof(cpus),&cpus),"CPU0");need(clock_name()=="tsc","TSC before");int device=open("/dev/px2-state-cost",O_RDWR);need(device>=0,"carrier");need(!ebpfos_field_authority_open("/fields.tsv",&authority),"writer declarations");libbpf_prog_handler_opts handler={};handler.sz=sizeof(handler);handler.prog_prepare_load_fn=prepare;need(libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler)>=0,"loader");
 std::array<std::array<Resident,5>,3> resident{};std::ofstream admissions("/output/admissions.csv"),samples("/output/samples.csv"),exports("/output/exports.csv");admissions<<"copy,form,result,writer_rows,functions,verified,jit_bytes\n";samples<<"copy,form,function,input,repetitions,trial,direct,ticks,result,byte_match,tsc_khz\n";exports<<"copy,form,function,jit_bytes\n";
 for(unsigned copy=0;copy<3;copy++)for(unsigned form=0;form<5;form++){
  auto &r=resident[copy][form];r.bound.count=3;std::vector<char> log(16<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;std::string path="/"+std::string(forms[form])+".o";r.object=bpf_object__open_file(path.c_str(),&opts);need(!libbpf_get_error(r.object),"open full ELF");loading=r.object;int rc=bpf_object__load(r.object);std::ofstream("/output/"+std::to_string(copy)+"-"+forms[form]+".verifier")<<log.data();if(rc){admissions<<copy<<','<<forms[form]<<','<<rc<<','<<rows<<",0,0,0\n";admissions.flush();}need(!rc,"full-object admission");r.bound.fd=bpf_program__fd(bpf_object__next_program(r.object,nullptr));bpf_prog_info counts={};unsigned size=sizeof(counts);need(!bpf_obj_get_info_by_fd(r.bound.fd,&counts,&size),"counts");std::vector<bpf_func_info> funcs(counts.nr_func_info);std::vector<unsigned> lengths(counts.nr_jited_func_lens);std::vector<char> bytes(counts.jited_prog_len);bpf_prog_info info={};info.nr_func_info=funcs.size();info.func_info=(U64)funcs.data();info.func_info_rec_size=sizeof(bpf_func_info);info.nr_jited_func_lens=lengths.size();info.jited_func_lens=(U64)lengths.data();info.jited_prog_len=bytes.size();info.jited_prog_insns=(U64)bytes.data();size=sizeof(info);need(!bpf_obj_get_info_by_fd(r.bound.fd,&info,&size)&&funcs.size()==lengths.size(),"function records");
  unsigned offset=0;for(unsigned i=0;i<funcs.size();i++){auto *t=btf__type_by_id(bpf_object__btf(r.object),funcs[i].type_id);need(t&&btf_is_func(t),"FUNC");auto name=source_name(btf__name_by_offset(bpf_object__btf(r.object),t->name_off));for(unsigned j=0;j<3;j++)if(name==names[j]){need(btf_vlen(t)==BTF_FUNC_GLOBAL,"independent GLOBAL");r.bound.indexes[j]=i;}exports<<copy<<','<<forms[form]<<','<<name<<','<<lengths[i]<<'\n';if(copy==0)std::ofstream("/output/"+std::string(forms[form])+"-"+name+".body",std::ios::binary).write(bytes.data()+offset,lengths[i]);offset+=lengths[i];}
  for(auto index:r.bound.indexes)need(index>0,"selected index");admissions<<copy<<','<<forms[form]<<",0,"<<rows<<','<<funcs.size()<<','<<counts.verified_insns<<','<<counts.jited_prog_len<<'\n';admissions.flush();exports.flush();
 }
 for(unsigned copy=0;copy<3;copy++)for(unsigned input=0;input<16;input++)for(unsigned reps:{1U,32U})for(unsigned round=0;round<(reps==1?63U:31U);round++)for(unsigned position=0;position<5;position++){
  unsigned form=(copy+input+round+position)%5;auto &r=resident[copy][form];need(!ioctl(device,STATE_BIND,&r.bound),"cold bind");
  auto run=[&](unsigned n,unsigned direct){trial t={};t.slot=2;t.input=input;t.repetitions=n;t.direct=direct;need(!ioctl(device,STATE_RUN,&t),"source call");need(t.byte_match==1,"complete state check");return t;};
  run(32,0);run(32,1);
  for(unsigned p=0;p<2;p++){unsigned direct=(round+p)%2;auto t=run(reps,direct);samples<<copy<<','<<forms[form]<<",cpupri_find,"<<input<<','<<reps<<','<<round<<','<<direct<<','<<t.ticks<<','<<t.result<<','<<t.byte_match<<','<<r.bound.tsc_khz<<'\n';}samples.flush();
 }
 auto restore=resident[0][0].bound;restore.fd=-1;need(!ioctl(device,STATE_BIND,&restore),"restore before close");for(auto &copy:resident)for(auto &r:copy)bpf_object__close(r.object);need(clock_name()=="tsc","TSC after");close(device);ebpfos_field_authority_close(authority);return 0;
}
