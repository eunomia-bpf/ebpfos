// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <linux/btf.h>
#include <sys/ioctl.h>
#include <sched.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <string>
#include <vector>
#include "abi.h"
static void need(bool ok,const char *s){if(!ok){perror(s);exit(2);}}
int main(int argc,char **argv){need(argc==2,"argument");bool compiled=std::string(argv[1])=="compiled";cpu_set_t c;CPU_ZERO(&c);CPU_SET(0,&c);need(!sched_setaffinity(0,sizeof(c),&c),"CPU0");int dev=open("/dev/px2-sched-body",O_RDWR);need(dev>=0,"device");
 FILE *samples=fopen("/output/samples.csv","w"),*admission=fopen("/output/admission.csv","w"),*bindings=fopen("/output/bindings.csv","w"),*checks=fopen("/output/checks.csv","w");
 fputs("id,function,copy,cohort,mode,repetitions,trial,elapsed_ns,result\n",samples);fputs("id,function,copy,load_result,slots,jit_bytes,verified,body_bytes\n",admission);fputs("id,copy,index,patch_ns,grace_ns\n",bindings);fputs("id,copy,cohort,input0,input1,input2,input3,result\n",checks);
 std::ifstream selection("/selection.txt");unsigned id;std::string name;
 const U64 inputs[4][4]={{0,0,0,0},{1,256,512,1},{31,512,768,7},{63,1023,1024,2147483647}};
 while(selection>>id>>name)for(unsigned copy=0;copy<(compiled?3U:1U);copy++){
  bpf_object *o=nullptr;int fd=-1;unsigned index=0;
  if(compiled){std::vector<char> log(8<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=1;std::string stem=std::to_string(id)+"-"+std::to_string(copy);o=bpf_object__open_file(("/"+std::to_string(id)+"-base.o").c_str(),&opts);need(!libbpf_get_error(o),"open");int rc=bpf_object__load(o);std::ofstream("/output/"+stem+"-verifier.log")<<log.data();
   if(rc){fprintf(admission,"%u,%s,%u,%d,0,0,0,0\n",id,name.c_str(),copy,rc);bpf_object__close(o);continue;}
   fd=bpf_program__fd(bpf_object__find_program_by_name(o,"root"));bpf_prog_info count={};unsigned size=sizeof(count);need(!bpf_obj_get_info_by_fd(fd,&count,&size),"counts");std::vector<bpf_func_info> functions(count.nr_func_info);std::vector<unsigned> lengths(count.nr_jited_func_lens);std::vector<char> code(count.jited_prog_len);bpf_prog_info info={};info.nr_func_info=functions.size();info.func_info=(U64)functions.data();info.func_info_rec_size=sizeof(bpf_func_info);info.nr_jited_func_lens=lengths.size();info.jited_func_lens=(U64)lengths.data();info.jited_prog_len=code.size();info.jited_prog_insns=(U64)code.data();size=sizeof(info);need(!bpf_obj_get_info_by_fd(fd,&info,&size),"function info");
   for(unsigned i=0;i<functions.size();i++){auto *t=btf__type_by_id(bpf_object__btf(o),functions[i].type_id);if(std::string(btf__name_by_offset(bpf_object__btf(o),t->name_off))=="body")index=i;}
   need(index>0&&index<lengths.size(),"global body index");fprintf(admission,"%u,%s,%u,0,%u,%u,%u,%u\n",id,name.c_str(),copy,count.xlated_prog_len/8,count.jited_prog_len,count.verified_insns,lengths[index]);std::ofstream binary("/output/"+stem+"-jit.bin",std::ios::binary);binary.write(code.data(),code.size());
   binding bad={fd,0,id,0,0};need(ioctl(dev,SCHED_BIND,&bad)==-1&&errno==EINVAL,"context entry refused as scalar");
  }
  binding b={fd,index,id,0,0};need(!ioctl(dev,SCHED_BIND,&b),"bind");fprintf(bindings,"%u,%u,%u,%llu,%llu\n",id,copy,index,b.patch_ns,b.grace_ns);
  for(unsigned cohort=0;cohort<4;cohort++){
   trial oracle={};oracle.mode=2;oracle.repetitions=1;for(unsigned i=0;i<4;i++)oracle.args[i]=inputs[cohort][i];need(!ioctl(dev,SCHED_RUN,&oracle),"reference");fprintf(checks,"%u,%u,%u,%llu,%llu,%llu,%llu,%llu\n",id,copy,cohort,inputs[cohort][0],inputs[cohort][1],inputs[cohort][2],inputs[cohort][3],oracle.result);
   std::vector<unsigned> modes=compiled?std::vector<unsigned>{0,1,2}:std::vector<unsigned>{2};
   for(unsigned reps:{1U,1024U})for(unsigned round=0;round<(reps==1?127U:31U);round++)for(unsigned position=0;position<modes.size();position++){
    unsigned mode=modes[(round+position)%modes.size()];trial t={};t.mode=mode;t.repetitions=reps;for(unsigned i=0;i<4;i++)t.args[i]=inputs[cohort][i];need(!ioctl(dev,SCHED_RUN,&t),"run");need(t.result==oracle.result*reps,"native/BPF result");fprintf(samples,"%u,%s,%u,%u,%u,%u,%u,%llu,%llu\n",id,name.c_str(),copy,cohort,mode,reps,round,t.elapsed,t.result);
   }
  }
  b={-1,0,id,0,0};need(!ioctl(dev,SCHED_BIND,&b),"unbind");bpf_object__close(o);fflush(samples);fflush(admission);fflush(bindings);fflush(checks);
 }
 fclose(samples);fclose(admission);fclose(bindings);fclose(checks);close(dev);return 0;
}
