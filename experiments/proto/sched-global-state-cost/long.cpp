// SPDX-License-Identifier: GPL-2.0-only
// Reuse the exact source contracts; alternate resident objects in one guest.
#define main earlier_cost_main
#include "control-long.cpp"
#undef main
#include <array>
struct Resident {bpf_object *object;binding bound;unsigned copy,form;};
int main(){
 std::ifstream online("/sys/devices/system/cpu/online");std::string online_set;online>>online_set;need(online_set=="0","only CPU0 online");cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(0,&cpus);need(!sched_setaffinity(0,sizeof(cpus),&cpus),"CPU0");need(clock_name()=="tsc","TSC before");int device=open("/dev/px2-global-long-cost",O_RDWR);need(device>=0,"carrier");need(!ebpfos_field_authority_open("/fields.tsv",&authority),"writer declarations");libbpf_prog_handler_opts handler={};handler.sz=sizeof(handler);handler.prog_prepare_load_fn=prepare;need(libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler)>=0,"loader");
 std::array<std::array<Resident,3>,5> resident{};std::ofstream admissions("/output/admissions.csv"),samples("/output/samples.csv");admissions<<"copy,form,result,writer_rows,functions,verified,jit_bytes\n";samples<<"copy,form,function,input,repetitions,trial,direct,ticks,result,byte_match,tsc_khz\n";
 for(unsigned copy=0;copy<5;copy++)for(unsigned form=0;form<3;form++){
  auto &r=resident[copy][form];r.copy=copy;r.form=form;r.bound.count=6;std::vector<char> log(16<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=4;r.object=bpf_object__open_file(form==0?"/component.o":form==1?"/checks.o":"/divide.o",&opts);need(!libbpf_get_error(r.object),"open full ELF");loading=r.object;int rc=bpf_object__load(r.object);std::ofstream("/output/"+std::to_string(copy)+"-"+std::to_string(form)+".verifier")<<log.data();need(!rc,"full-object admission");r.bound.fd=bpf_program__fd(bpf_object__next_program(r.object,nullptr));bpf_prog_info counts={};unsigned size=sizeof(counts);need(!bpf_obj_get_info_by_fd(r.bound.fd,&counts,&size),"counts");std::vector<bpf_func_info> funcs(counts.nr_func_info);bpf_prog_info info={};info.nr_func_info=funcs.size();info.func_info=(U64)funcs.data();info.func_info_rec_size=sizeof(bpf_func_info);size=sizeof(info);need(!bpf_obj_get_info_by_fd(r.bound.fd,&info,&size),"function records");
  for(unsigned i=0;i<funcs.size();i++){auto *t=btf__type_by_id(bpf_object__btf(r.object),funcs[i].type_id);need(t&&btf_is_func(t),"FUNC");auto name=source_name(btf__name_by_offset(bpf_object__btf(r.object),t->name_off));for(unsigned j=0;j<6;j++)if(name==names[j]){need(btf_vlen(t)==BTF_FUNC_GLOBAL,"independent GLOBAL");r.bound.indexes[j]=i;}}
  for(auto index:r.bound.indexes)need(index>0,"selected index");admissions<<copy<<','<<form<<",0,"<<rows<<','<<funcs.size()<<','<<counts.verified_insns<<','<<counts.jited_prog_len<<'\n';admissions.flush();
 }
 for(unsigned copy=0;copy<5;copy++)for(unsigned slot:{4U})for(unsigned input:{0U,1U,2U,3U,4U,5U,6U,7U,8U,9U,10U,11U,12U,13U,14U,15U})for(unsigned reps:{256U})for(unsigned round=0;round<63U;round++)for(unsigned position=0;position<3;position++){
  unsigned form=(copy+input+round+position)%3;auto &r=resident[copy][form];need(!ioctl(device,STATE_BIND,&r.bound),"cold bind");
  auto run=[&](unsigned n,unsigned direct){trial t={};t.slot=slot;t.input=input;t.repetitions=n;t.direct=direct;need(!ioctl(device,STATE_RUN,&t),"source call");need(t.byte_match==1,"complete state check");return t;};
  run(32,0);run(32,1);
  for(unsigned p=0;p<2;p++){unsigned direct=(round+p)%2;auto t=run(reps,direct);samples<<copy<<','<<form<<','<<names[slot]<<','<<input<<','<<reps<<','<<round<<','<<direct<<','<<t.ticks<<','<<t.result<<','<<t.byte_match<<','<<r.bound.tsc_khz<<'\n';}
  samples.flush();
 }
 auto restore=resident[0][0].bound;restore.fd=-1;need(!ioctl(device,STATE_BIND,&restore),"restore before close");for(auto &copy:resident)for(auto &r:copy)bpf_object__close(r.object);need(clock_name()=="tsc","TSC after");close(device);ebpfos_field_authority_close(authority);return 0;
}
