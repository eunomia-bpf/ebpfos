// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <sys/ioctl.h>
#include <sched.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <vector>
#include <string>
#include "abi.h"

static bpf_object *load(const char *path,const char *name,int target=-1,const char *symbol=nullptr,int shared=-1){
 static char log[2<<20];log[0]=0;
 bpf_object_open_opts options={};options.sz=sizeof(options);options.kernel_log_buf=log;options.kernel_log_size=sizeof(log);options.kernel_log_level=2;
 auto *object=bpf_object__open_file(path,&options);if(libbpf_get_error(object))return nullptr;
 auto *p=bpf_object__next_program(object,nullptr);
 if(target>=0&&bpf_program__set_attach_target(p,target,symbol)){bpf_object__close(object);return nullptr;}
 if(shared>=0){auto *m=bpf_object__next_map(object,nullptr);if(!m||bpf_object__next_map(object,m)||bpf_map__value_size(m)!=sizeof(publication_answer)||bpf_map__reuse_fd(m,shared)){bpf_object__close(object);return nullptr;}}
 int error=bpf_object__load(object);
 std::ofstream(std::string("/output/")+name+"-verifier.log")<<log;
 std::ofstream(std::string("/output/")+name+"-admission.csv")<<"error\n"<<error<<'\n';
 if(error){bpf_object__close(object);return nullptr;}return object;
}
static bool machine(int fd,const char *name){
 bpf_prog_info initial={};__u32 size=sizeof(initial);if(bpf_prog_get_info_by_fd(fd,&initial,&size))return false;
 std::vector<unsigned char>x(initial.xlated_prog_len),j(initial.jited_prog_len);std::vector<__u32> lengths(initial.nr_jited_func_lens);
 bpf_prog_info info={};info.xlated_prog_len=x.size();info.xlated_prog_insns=(unsigned long)x.data();info.jited_prog_len=j.size();info.jited_prog_insns=(unsigned long)j.data();info.nr_jited_func_lens=lengths.size();info.jited_func_lens=(unsigned long)lengths.data();size=sizeof(info);
 if(bpf_prog_get_info_by_fd(fd,&info,&size))return false;
 std::string base=std::string("/output/")+name;std::ofstream xf(base+"-translated.bin",std::ios::binary),jf(base+"-jit.bin",std::ios::binary),lf(base+"-lengths.csv");
 xf.write((char *)x.data(),x.size());jf.write((char *)j.data(),j.size());lf<<"function,bytes\n";for(unsigned i=0;i<lengths.size();i++)lf<<i<<','<<lengths[i]<<'\n';
 std::ofstream(base+"-program.csv")<<"instructions,jit_bytes,functions\n"<<initial.xlated_prog_len/8<<','<<initial.jited_prog_len<<','<<lengths.size()<<'\n';return xf&&jf&&lf;
}
static int attach(bpf_object *o,int target,const char *symbol,bpf_link **link){
 *link=bpf_program__attach_freplace(bpf_object__next_program(o,nullptr),target,symbol);
 int error=libbpf_get_error(*link);if(error)*link=nullptr;return error;
}
int main(int argc,char **argv){
 if(argc!=2)return 2;bool compiled=!strcmp(argv[1],"compiled");if(!compiled&&strcmp(argv[1],"native"))return 2;
 cpu_set_t cpu;CPU_ZERO(&cpu);CPU_SET(0,&cpu);if(sched_setaffinity(0,sizeof(cpu),&cpu))return 2;
 int device=open("/dev/two-helper-publication",O_RDWR);if(device<0)return 3;
 bpf_object *base=nullptr;bpf_link *entry=nullptr;int target=-1,map=-1;
 if(compiled){
  base=load("/component.o","base");if(!base)return 4;auto *p=bpf_object__next_program(base,nullptr);target=bpf_program__fd(p);
  auto *m=bpf_object__next_map(base,nullptr);while(m&&bpf_map__value_size(m)!=sizeof(publication_answer))m=bpf_object__next_map(base,m);if(!m)return 5;map=bpf_map__fd(m);
  entry=bpf_program__attach_raw_tracepoint(p,"two_publication_tp");if(libbpf_get_error(entry))return 6;
  if(!machine(target,"base"))return 7;
 }
 std::ofstream bindings("/output/bindings.csv");
 bindings<<"mode,policy,trial,incumbent_b_attach,candidate_a_attach,candidate_b_rejected,rollback_a,success_a_attach,success_b_attach,final_a_close,final_b_close\n";
 printf("mode,policy,trial,phase,first_generation,second_generation,new_a,new_b,calls,helper_calls,local_errors,errors\n");
 unsigned failures=0;
 for(unsigned policy=0;policy<2;policy++)for(unsigned trial=0;trial<16;trial++){
  const char *label=policy?"hold_entries":"call_during_partial";
  bpf_object *a=nullptr,*b=nullptr,*incumbent=nullptr;bpf_link *al=nullptr,*bl=nullptr,*il=nullptr;
  int incumbent_rc=0,a_rc=0,b_rc=0,rollback_rc=0,success_a_rc=0,success_b_rc=0,final_a_rc=0,final_b_rc=0;
  if(compiled){
   std::string prefix=std::to_string(policy)+"-"+std::to_string(trial);
   a=load("/candidate-a.o",("a-"+prefix).c_str(),target,"version_a",map);
   b=load("/candidate-b.o",("b-"+prefix).c_str(),target,"version_b",map);
   incumbent=load("/incumbent-b.o",("incumbent-"+prefix).c_str(),target,"version_b",map);
   if(!a||!b||!incumbent)return 8;
   for(auto pair:std::vector<std::pair<bpf_object *,std::string>>{{a,"a-"+prefix},{b,"b-"+prefix},{incumbent,"incumbent-"+prefix}})
    if(!machine(bpf_program__fd(bpf_object__next_program(pair.first,nullptr)),pair.second.c_str()))return 7;
   incumbent_rc=attach(incumbent,target,"version_b",&il);if(incumbent_rc)return 9;
   unsigned key=0;publication_answer empty={};if(bpf_map_update_elem(map,&key,&empty,BPF_ANY))return 10;
  }else if(ioctl(device,PUBLICATION_NATIVE_SET,0)||ioctl(device,PUBLICATION_RESET))return 10;
  unsigned calls=0,new_a=0,new_b=0;
  auto run=[&](const char *phase,unsigned ga,unsigned gb){
   publication_request r={};r.seed=0xdef000+trial;r.compiled=compiled;
   if(ioctl(device,PUBLICATION_RUN,&r))return false;publication_answer answer=r.answer;
   if(compiled){unsigned key=0;if(bpf_map_lookup_elem(map,&key,&answer))return false;}
   calls++;new_a+=ga;new_b+=gb;
   bool bad=answer.first!=step_value(r.seed,ga)||answer.second!=step_value(r.seed+1,gb)||answer.new_a!=new_a||answer.new_b!=new_b||answer.calls!=calls||answer.helper_calls!=calls*2||answer.local_errors;
   failures+=bad;
   printf("%s,%s,%u,%s,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%u\n",compiled?"compiled":"native",label,trial,phase,(answer.first>>32)-1,(answer.second>>32)-1,answer.new_a,answer.new_b,answer.calls,answer.helper_calls,answer.local_errors,bad);fflush(stdout);return true;
  };
  if(!run("before",0,0))return 11;
  if(compiled){
   a_rc=attach(a,target,"version_a",&al);if(a_rc)return 12;
   b_rc=attach(b,target,"version_b",&bl);
   /* The occupied B target rejects this link; neither candidate admission nor A is undone. */
   if(b_rc!=-EBUSY){fprintf(stderr,"expected occupied B rejection, got %d\n",b_rc);return 13;}
  }else if(ioctl(device,PUBLICATION_NATIVE_SET,1))return 12;
  if(!policy&&!run("partial",1,0))return 11;
  if(compiled){rollback_rc=bpf_link__destroy(al);al=nullptr;if(rollback_rc)return 14;}
  else if(ioctl(device,PUBLICATION_NATIVE_SET,0))return 14;
  if(!run("after_rollback",0,0))return 11;
  if(compiled){
   if(bpf_link__destroy(il))return 15;il=nullptr;
   success_a_rc=attach(a,target,"version_a",&al);success_b_rc=attach(b,target,"version_b",&bl);
   if(success_a_rc||success_b_rc)return 16;
  }else if(ioctl(device,PUBLICATION_NATIVE_SET,3))return 16;
  if(!run("after_success",1,1))return 11;
  if(compiled){final_a_rc=bpf_link__destroy(al);al=nullptr;final_b_rc=bpf_link__destroy(bl);bl=nullptr;if(final_a_rc||final_b_rc)return 17;}
  else if(ioctl(device,PUBLICATION_NATIVE_SET,0))return 17;
  if(!run("after_final_close",0,0))return 11;
  bindings<<(compiled?"compiled":"native")<<','<<label<<','<<trial<<',';
  if(compiled)bindings<<incumbent_rc<<','<<a_rc<<','<<b_rc<<','<<rollback_rc<<','<<success_a_rc<<','<<success_b_rc<<','<<final_a_rc<<','<<final_b_rc;
  else bindings<<",,,,,,,";bindings<<'\n';bindings.flush();
  if(a)bpf_object__close(a);if(b)bpf_object__close(b);if(incumbent)bpf_object__close(incumbent);
 }
 bpf_prog_info info={};__u32 size=sizeof(info);if(compiled&&bpf_prog_get_info_by_fd(target,&info,&size))return 18;failures+=info.recursion_misses!=0;
 std::ofstream("/output/verdict.csv")<<"failures,base_recursion_misses\n"<<failures<<','<<info.recursion_misses<<'\n';
 if(entry)bpf_link__destroy(entry);if(base)bpf_object__close(base);close(device);return failures?19:0;
}
