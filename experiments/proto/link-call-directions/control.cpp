// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <linux/btf.h>
#include <sys/ioctl.h>
#include <fcntl.h>
#include <unistd.h>
#include <sched.h>
#include <algorithm>
#include <fstream>
#include <cstdio>
#include <cstdlib>
#include <map>
#include <string>
#include <vector>
#include "abi.h"
static void need(bool ok,const char *why){if(!ok){perror(why);exit(2);}}
struct Loaded {bpf_object *o;int fd;unsigned copy,generation;std::map<std::string,unsigned> indices;};
int main(int argc,char **argv){need(argc==2,"argument");bool compiled=std::string(argv[1])=="compiled";cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(0,&cpus);need(!sched_setaffinity(0,sizeof(cpus),&cpus),"cpu");int dev=open("/dev/px2-link-directions",O_RDWR);need(dev>=0,"device");
 FILE *samples=fopen("/output/samples.csv","w"),*programs=fopen("/output/programs.csv","w"),*functions=fopen("/output/functions.csv","w"),*bindings=fopen("/output/bindings.csv","w"),*checks=fopen("/output/checks.csv","w");
 fprintf(samples,"copy,kind,mode,repetitions,trial,elapsed_ns,result\n");fprintf(programs,"copy,generation,id,slots,jit_bytes,verified\n");fprintf(functions,"copy,generation,index,name,jit_address,jit_bytes\n");fprintf(bindings,"copy,generation,kind,index,patch_ns,grace_ns\n");fprintf(checks,"case,copy,trial,expected,result\n");std::vector<Loaded> all;
 auto load=[&](unsigned copy,unsigned gen){std::vector<char> log(8<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=1;std::string path="/body-"+std::to_string(gen)+".o";auto *o=bpf_object__open_file(path.c_str(),&opts);need(!libbpf_get_error(o),"open");int rc=bpf_object__load(o);std::ofstream("/output/verifier-"+std::to_string(copy)+"-"+std::to_string(gen)+".log")<<log.data();need(!rc,"load");auto *p=bpf_object__find_program_by_name(o,"root");int fd=bpf_program__fd(p);bpf_prog_info counts={};unsigned size=sizeof(counts);need(!bpf_obj_get_info_by_fd(fd,&counts,&size),"info");fprintf(programs,"%u,%u,%u,%u,%u,%u\n",copy,gen,counts.id,counts.xlated_prog_len/8,counts.jited_prog_len,counts.verified_insns);
  std::vector<bpf_func_info> f(counts.nr_func_info);std::vector<U64> addresses(counts.nr_jited_ksyms);std::vector<unsigned> lengths(counts.nr_jited_func_lens);std::vector<char> code(counts.jited_prog_len);bpf_prog_info info={};info.nr_func_info=f.size();info.func_info=(U64)f.data();info.func_info_rec_size=sizeof(bpf_func_info);info.nr_jited_ksyms=addresses.size();info.jited_ksyms=(U64)addresses.data();info.nr_jited_func_lens=lengths.size();info.jited_func_lens=(U64)lengths.data();info.jited_prog_len=code.size();info.jited_prog_insns=(U64)code.data();size=sizeof(info);need(!bpf_obj_get_info_by_fd(fd,&info,&size),"function info");need(f.size()==addresses.size()&&f.size()==lengths.size(),"function arrays");Loaded l{o,fd,copy,gen,{}};
  for(unsigned i=0;i<f.size();i++){auto *t=btf__type_by_id(bpf_object__btf(o),f[i].type_id);need(t,"BTF function");std::string name=btf__name_by_offset(bpf_object__btf(o),t->name_off);l.indices[name]=i;fprintf(functions,"%u,%u,%u,%s,%llu,%u\n",copy,gen,i,name.c_str(),addresses[i],lengths[i]);}
  std::ofstream binary("/output/jit-"+std::to_string(copy)+"-"+std::to_string(gen)+".bin",std::ios::binary);binary.write(code.data(),code.size());all.push_back(l);return all.size()-1;
 };
 auto bind=[&](Loaded &l,const char *kind){unsigned index=l.indices.at(std::string("compiled_")+kind);binding b={l.fd,index,0,0};need(!ioctl(dev,LINK_BIND,&b),"bind");fprintf(bindings,"%u,%u,%s,%u,%llu,%llu\n",l.copy,l.generation,kind,index,b.patch_ns,b.grace_ns);fflush(bindings);};
 for(unsigned copy=0;copy<(compiled?3U:1U);copy++){
  unsigned id=compiled?load(copy,1):0;
  if(compiled){binding bad={all[id].fd,0,0,0};int result=ioctl(dev,LINK_BIND,&bad);need(result==-1&&errno==EINVAL,"root cannot use scalar entry");fprintf(checks,"root_refused,%u,0,-1,%d\n",copy,result);}
  for(const char *kind:{"leaf","import"}){
   if(compiled)bind(all[id],kind);
   unsigned control=std::string(kind)=="leaf"?2:3;std::vector<unsigned> modes=compiled?std::vector<unsigned>{0,1,control}:std::vector<unsigned>{control};
   for(unsigned reps:{1U,4096U})for(unsigned trial_id=0;trial_id<(reps==1?201U:101U);trial_id++)for(unsigned order=0;order<modes.size();order++){
    unsigned mode=modes[(order+trial_id)%modes.size()];U64 seed=(trial_id*17+123)&65535;trial t={mode,reps,seed,0,0};need(!ioctl(dev,LINK_RUN,&t),"run");U64 expected=(((seed+7)&65535)|(1U<<16))^(control==3?64:0);need(t.result==reps*expected,"result");fprintf(samples,"%u,%s,%u,%u,%u,%llu,%llu\n",copy,kind,mode,reps,trial_id,t.elapsed,t.result);
   }
  }
 }
 if(compiled){unsigned second=load(0,2);
  for(unsigned iteration=0;iteration<8;iteration++)for(const char *kind:{"leaf","import"}){auto &l=all[iteration%2?0:second];bind(l,kind);trial t={1,1,123,0,0};need(!ioctl(dev,LINK_RUN,&t),"new version");U64 expected=(130|(l.generation<<16))^(std::string(kind)=="import"?64:0);need(t.result==expected,"version");fprintf(checks,"published_%s,%u,%u,%llu,%llu\n",kind,l.copy,iteration,expected,t.result);}
  binding b={-1,0,0,0};need(!ioctl(dev,LINK_BIND,&b),"unbind");
 }
 for(auto &l:all)bpf_object__close(l.o);fclose(samples);fclose(programs);fclose(functions);fclose(bindings);fclose(checks);close(dev);return 0;
}
