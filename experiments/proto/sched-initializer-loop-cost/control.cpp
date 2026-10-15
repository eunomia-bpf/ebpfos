// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <sys/ioctl.h>
#include <sched.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
#include "abi.h"
#include "tools/componentizer/idioms/field_authority.h"
static bpf_object *loading;static ebpfos_field_authority *authority;static unsigned rows;
static int prepare(bpf_program *,bpf_prog_load_opts *opts,long){opts->prog_flags|=BPF_F_EBPFOS_COMPONENT|BPF_F_SLEEPABLE;int rc=ebpfos_field_authority_prepare(bpf_object__btf(loading),opts,authority);rows=opts->ebpfos_field_access_cnt;fprintf(stderr,"writer rows=%u flags=%u rc=%d\n",rows,opts->prog_flags,rc);return rc;}
static void need(bool v,const char *message){if(!v){perror(message);exit(2);}}
static std::string clock_name(){std::ifstream f("/sys/devices/system/clocksource/clocksource0/current_clocksource");std::string s;f>>s;return s;}
static std::string source_name(const char *name){std::string v=name,prefix="__wk_btf_";if(v.rfind(prefix,0))return v;v.erase(0,prefix.size());need(v.size()%2==0,"encoded name");std::string result;for(unsigned i=0;i<v.size();i+=2)result+=char(std::stoul(v.substr(i,2),nullptr,16));return result;}
static const char *names[]={
#define MEMBER(slot,id,name,ret,nargs,nvalues,bargs,bvalues,bits,pointer,has_result) name,
#include "members.h"
#undef MEMBER
};
int main(int argc,char **argv){
 std::ifstream online("/sys/devices/system/cpu/online");std::string online_set;online>>online_set;need(online_set=="0","only CPU0 online while initializing real counters");need(argc==2||argc==3,"arm");bool native=!strcmp(argv[1],"native");unsigned count=sizeof(names)/sizeof(names[0]);cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(0,&cpus);need(!sched_setaffinity(0,sizeof(cpus),&cpus),"CPU0");need(clock_name()=="tsc","TSC before");int device=open("/dev/px2-initializer-cost",O_RDWR);need(device>=0,"carrier");need(!ebpfos_field_authority_open("/fields.tsv",&authority),"writer declarations");
 libbpf_prog_handler_opts handler={};handler.sz=sizeof(handler);handler.prog_prepare_load_fn=prepare;need(libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler)>=0,"loader");
 FILE *samples=fopen("/output/samples.csv","w"),*bindings=fopen("/output/bindings.csv","w"),*exports=fopen("/output/exports.csv","w"),*admissions=fopen("/output/admissions.csv","w");
 fputs("form,copy,function,input,direct,repetitions,trial,ticks,result,byte_match,s0,s1,s2,s3,s4,s5,s6,s7\n",samples);fputs("form,copy,epoch,functions,patch_ticks,tsc_khz,bad_last_refused\n",bindings);fputs("form,copy,function,index,btf_type,jit_bytes\n",exports);fputs("form,copy,result,writer_rows,functions,slots,verified,jit_bytes\n",admissions);std::vector<bpf_object*> retained;
 for(auto form:argc==3?std::vector<std::string>{argv[2]}:native?std::vector<std::string>{"native"}:std::vector<std::string>{"base","unroll4","full","combined"})for(unsigned copy=0;copy<5;copy++){
  binding binding={};binding.fd=-1;binding.count=count;bpf_object *object=nullptr;
  if(!native){std::vector<char> log(16<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=4;object=bpf_object__open_file(("/"+form+".o").c_str(),&opts);need(!libbpf_get_error(object),"open complete ELF");loading=object;int rc=bpf_object__load(object);std::ofstream("/output/"+form+"-copy"+std::to_string(copy)+".verifier")<<log.data();if(rc){fprintf(admissions,"%s,%u,%d,%u,0,0,0,0\n",form.c_str(),copy,rc,rows);fflush(admissions);}need(!rc,"complete object admission");binding.fd=bpf_program__fd(bpf_object__next_program(object,nullptr));bpf_prog_info counts={};unsigned size=sizeof(counts);need(!bpf_obj_get_info_by_fd(binding.fd,&counts,&size),"counts");std::vector<bpf_func_info> funcs(counts.nr_func_info);std::vector<unsigned> lengths(counts.nr_jited_func_lens);std::vector<char> bytes(counts.jited_prog_len);bpf_prog_info info={};info.nr_func_info=funcs.size();info.func_info=(U64)funcs.data();info.func_info_rec_size=sizeof(bpf_func_info);info.nr_jited_func_lens=lengths.size();info.jited_func_lens=(U64)lengths.data();info.jited_prog_len=bytes.size();info.jited_prog_insns=(U64)bytes.data();size=sizeof(info);need(!bpf_obj_get_info_by_fd(binding.fd,&info,&size),"exports");need(funcs.size()==lengths.size(),"extents");std::ofstream("/output/"+form+"-copy"+std::to_string(copy)+".jit",std::ios::binary).write(bytes.data(),bytes.size());unsigned offset=0;
   for(unsigned i=0;i<funcs.size();i++){auto *t=btf__type_by_id(bpf_object__btf(object),funcs[i].type_id);need(t&&btf_is_func(t),"FUNC");auto name=source_name(btf__name_by_offset(bpf_object__btf(object),t->name_off));fprintf(exports,"%s,%u,%s,%u,%u,%u\n",form.c_str(),copy,name.c_str(),i,funcs[i].type_id,lengths[i]);for(unsigned slot=0;slot<count;slot++)if(name==names[slot]){need(!binding.indexes[slot]&&btf_vlen(t)==BTF_FUNC_GLOBAL,"independent global");binding.indexes[slot]=i;std::ofstream("/output/"+form+"-copy"+std::to_string(copy)+"-"+name+".body",std::ios::binary).write(bytes.data()+offset,lengths[i]);}offset+=lengths[i];}
   for(unsigned slot=0;slot<count;slot++)need(binding.indexes[slot]>0,"selected export");fprintf(admissions,"%s,%u,0,%u,%u,%u,%u,%u\n",form.c_str(),copy,rows,counts.nr_func_info,counts.xlated_prog_len/8,counts.verified_insns,counts.jited_prog_len);fflush(admissions);auto bad=binding;bad.indexes[count-1]=0;need(ioctl(device,STATE_BIND,&bad)==-1&&errno==EINVAL,"invalid export refusal");
  }
  need(!ioctl(device,STATE_BIND,&binding),"bind array");fprintf(bindings,"%s,%u,%llu,%u,%llu,%llu,%u\n",form.c_str(),copy,binding.epoch,count,binding.patch_ticks,binding.tsc_khz,!native);fflush(bindings);
  for(unsigned slot=0;slot<count;slot++)for(unsigned input=0;input<16;input++){
   auto run=[&](unsigned reps,unsigned direct){trial r={};r.slot=slot;r.input=input;r.direct=direct;r.repetitions=reps;need(!ioctl(device,STATE_RUN,&r),"source call");return r;};
   trial oracle[2]={run(1,1),run(32,1)};auto preflight=run(1,0);if(!preflight.byte_match){FILE *bad=fopen("/output/mismatches.csv","a");fprintf(bad,"%s,%u,%s,%u,%llu,%llu,%llu\n",form.c_str(),copy,names[slot],input,preflight.result,preflight.state[0],preflight.state[1]);fclose(bad);continue;}for(unsigned warm=0;warm<4;warm++)for(unsigned direct:{0U,1U})run(32,direct);
   for(unsigned reps:{1U,32U})for(unsigned t=0;t<(reps==1?63U:31U);t++)for(unsigned position=0;position<2;position++){unsigned direct=(t+position)%2;auto r=run(reps,direct);need(r.byte_match==1&&r.result==oracle[reps==32].result&&!memcmp(r.state,oracle[reps==32].state,sizeof(r.state)),"same-input native result and state");fprintf(samples,"%s,%u,%s,%u,%u,%u,%u,%llu,%llu,%u",form.c_str(),copy,names[slot],input,direct,reps,t,r.ticks,r.result,r.byte_match);for(auto x:r.state)fprintf(samples,",%llu",x);fputc('\n',samples);}fflush(samples);
  }
  auto restore=binding;restore.fd=-1;need(!ioctl(device,STATE_BIND,&restore),"restore before close");if(object)retained.push_back(object);
 }
 for(auto *object:retained)bpf_object__close(object);need(clock_name()=="tsc","TSC after");fclose(samples);fclose(bindings);fclose(exports);fclose(admissions);ebpfos_field_authority_close(authority);close(device);return 0;
}
