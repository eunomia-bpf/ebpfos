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
static bpf_object *loading;static ebpfos_field_authority *authority;
static int prepare(bpf_program *,bpf_prog_load_opts *opts,long){opts->prog_flags|=BPF_F_EBPFOS_COMPONENT|BPF_F_SLEEPABLE;int rc=ebpfos_field_authority_prepare(bpf_object__btf(loading),opts,authority);fprintf(stderr,"source writer rows=%u flags=%u rc=%d\n",opts->ebpfos_field_access_cnt,opts->prog_flags,rc);return rc;}
static void need(bool b,const char *s){if(!b){perror(s);exit(2);}}
static std::string clock_name(){std::ifstream f("/sys/devices/system/clocksource/clocksource0/current_clocksource");std::string s;f>>s;return s;}
struct input {const char *name;U64 u,s,rtime,pu,ps;};
int main(int argc,char **argv){need(argc==2,"arm");bool native=!strcmp(argv[1],"native");cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(0,&cpus);need(!sched_setaffinity(0,sizeof(cpus),&cpus),"pin CPU0");need(clock_name()=="tsc","TSC before");int fd=open("/dev/px2-cputime-cost",O_RDWR);need(fd>=0,"carrier");std::vector<bpf_object *> retained;unsigned admitted=0,refused=0;
 need(!ebpfos_field_authority_open("/fields.tsv",&authority),"source writer declarations");libbpf_prog_handler_opts handler={};handler.sz=sizeof(handler);handler.prog_prepare_load_fn=prepare;need(libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&handler)>=0,"normal component loader");
 FILE *loads=fopen("/output/admission.csv","w"),*bindings=fopen("/output/bindings.csv","w"),*samples=fopen("/output/samples.csv","w");fputs("mode,copy,rc,slots,verified,jit_bytes,body_jit_bytes\n",loads);fputs("mode,copy,index,patch_ticks,tsc_khz,root_refused\n",bindings);fputs("mode,copy,input,direct_native,repetitions,trial,ticks,sum_u,sum_s,last_u,last_s,stime,utime,rtime,previous_u,previous_s\n",samples);
 const input cases[]={{"filtered",1,13,0,0,0},{"only_system",4096,0,8192,0,0},{"only_user",0,4096,8192,0,0},{"small",12345,6789,1234567,0,0},{"u32_edge",0xffffffffULL,1,0xffffffffULL,0,0},{"large_low",1ULL<<36,1ULL<<36,1ULL<<20,0,0},{"wide",1ULL<<40,1ULL<<40,1ULL<<42,0,0},{"monotonic",12345,6789,1234567,800000,1},{"near_max",1ULL<<61,1ULL<<61,1ULL<<62,0,0}};
 for(auto mode:native?std::vector<std::string>{"native"}:std::vector<std::string>{"base","divfast","productfast","outline_control","outlined"})for(unsigned copy=0;copy<3;copy++){
  binding bound={};bound.fd=-1;bpf_object *object=nullptr;std::string label=mode+"-"+std::to_string(copy);
  if(!native){std::vector<char> log(16<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=8;object=bpf_object__open_file(("/"+mode+".o").c_str(),&opts);need(!libbpf_get_error(object),"open");loading=object;int rc=bpf_object__load(object);std::ofstream("/output/"+label+".verifier")<<log.data();if(rc){fprintf(loads,"%s,%u,%d,0,0,0,0\n",mode.c_str(),copy,rc);fflush(loads);need(mode=="productfast"&&rc==-E2BIG,"only the recorded complexity refusal is expected");refused++;bpf_object__close(object);continue;}
   admitted++;bound.fd=bpf_program__fd(bpf_object__next_program(object,nullptr));bpf_prog_info counts={};unsigned size=sizeof(counts);need(!bpf_obj_get_info_by_fd(bound.fd,&counts,&size),"counts");need(counts.btf_id&&counts.nr_func_info>=2,"independent GLOBAL BTF");std::vector<bpf_func_info> funcs(counts.nr_func_info);std::vector<unsigned> lengths(counts.nr_jited_func_lens);std::vector<char> bytes(counts.jited_prog_len);bpf_prog_info info={};info.nr_func_info=funcs.size();info.func_info=(U64)funcs.data();info.func_info_rec_size=sizeof(bpf_func_info);info.nr_jited_func_lens=lengths.size();info.jited_func_lens=(U64)lengths.data();info.jited_prog_len=bytes.size();info.jited_prog_insns=(U64)bytes.data();size=sizeof(info);need(!bpf_obj_get_info_by_fd(bound.fd,&info,&size),"JIT");std::ofstream("/output/"+label+".jit",std::ios::binary).write(bytes.data(),bytes.size());std::ofstream lens("/output/"+label+".lengths");for(auto n:lengths)lens<<n<<"\n";bound.index=1;auto *type=btf__type_by_id(bpf_object__btf(object),funcs[1].type_id);need(type&&btf_is_func(type)&&btf_vlen(type)==BTF_FUNC_GLOBAL,"global body");std::ofstream("/output/"+label+".body",std::ios::binary).write(bytes.data()+lengths[0],lengths[1]);fprintf(loads,"%s,%u,0,%u,%u,%u,%u\n",mode.c_str(),copy,counts.xlated_prog_len/8,counts.verified_insns,counts.jited_prog_len,lengths[1]);fflush(loads);binding bad=bound;bad.index=0;need(ioctl(fd,COST_BIND,&bad)==-1&&errno==EINVAL,"wrong root refuses");}
  need(!ioctl(fd,COST_BIND,&bound),"bind");fprintf(bindings,"%s,%u,%u,%llu,%llu,%u\n",mode.c_str(),copy,bound.index,bound.patch_ticks,bound.tsc_khz,!native);fflush(bindings);
  for(auto c:cases){auto run=[&](unsigned reps,unsigned direct){trial t={};t.mode=direct;t.repetitions=reps;t.u=c.u;t.s=c.s;t.rtime=c.rtime;t.previous_u=c.pu;t.previous_s=c.ps;need(!ioctl(fd,COST_RUN,&t),"source call");return t;};auto oracle=run(1,1);for(unsigned warm=0;warm<4;warm++)for(unsigned direct:{0U,1U})run(32,direct);
   for(unsigned reps:{1U,32U})for(unsigned t=0;t<(reps==1?127U:31U);t++)for(unsigned pos=0;pos<2;pos++){unsigned direct=(t+pos)%2;auto r=run(reps,direct);need(r.sum_u==oracle.sum_u*reps&&r.sum_s==oracle.sum_s*reps&&r.last_u==oracle.last_u&&r.last_s==oracle.last_s,"native result and final state");fprintf(samples,"%s,%u,%s,%u,%u,%u,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu\n",mode.c_str(),copy,c.name,direct,reps,t,r.ticks,r.sum_u,r.sum_s,r.last_u,r.last_s,r.u,r.s,r.rtime,r.previous_u,r.previous_s);}fflush(samples);
  }
  binding restore=bound;restore.fd=-1;need(!ioctl(fd,COST_BIND,&restore),"restore");if(object)retained.push_back(object);
 }
 need(native||(admitted==12&&refused==3),"twelve admissions and three complexity refusals");for(auto *object:retained)bpf_object__close(object);need(clock_name()=="tsc","TSC after");fclose(loads);fclose(bindings);fclose(samples);ebpfos_field_authority_close(authority);close(fd);return 0;}
