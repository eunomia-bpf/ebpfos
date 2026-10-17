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
#include <thread>
#include <chrono>
#include <vector>
#include <string>
#include "abi.h"
static bool pin(unsigned cpu){cpu_set_t c;CPU_ZERO(&c);CPU_SET(cpu,&c);return !sched_setaffinity(0,sizeof(c),&c);}
static bpf_object *load(const char *path,const char *name,int target=-1,int shared_map=-1){
 static char log[2<<20];log[0]=0;bpf_object_open_opts options={};options.sz=sizeof(options);options.kernel_log_buf=log;options.kernel_log_size=sizeof(log);options.kernel_log_level=2;
 auto *object=bpf_object__open_file(path,&options);if(libbpf_get_error(object))return nullptr;
 auto *p=bpf_object__next_program(object,nullptr);
 if(target>=0&&bpf_program__set_attach_target(p,target,"version_step"))return nullptr;
 if(shared_map>=0){auto *m=bpf_object__next_map(object,nullptr);if(!m||bpf_object__next_map(object,m)||bpf_map__value_size(m)!=sizeof(rebind_answer)||bpf_map__reuse_fd(m,shared_map))return nullptr;}
 int error=bpf_object__load(object);std::ofstream(std::string("/output/")+name+"-verifier.log")<<log;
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
int main(int argc,char **argv){
 if(argc!=2)return 2;bool compiled=!strcmp(argv[1],"compiled");if(!compiled&&strcmp(argv[1],"native"))return 2;if(!pin(1))return 2;
 int device=open("/dev/active-helper-rebind",O_RDWR);if(device<0)return 3;
 bpf_object *base=nullptr,*extension=nullptr;bpf_link *target_link=nullptr,*replacement_link=nullptr;bpf_program *ext=nullptr;
 int target=-1,extfd=-1,map=-1;
 if(compiled){
  base=load("/component.o","base");if(!base)return 4;auto *p=bpf_object__next_program(base,nullptr);target=bpf_program__fd(p);
  auto *m=bpf_object__next_map(base,nullptr);while(m&&bpf_map__value_size(m)!=sizeof(rebind_answer))m=bpf_object__next_map(base,m);if(!m)return 5;map=bpf_map__fd(m);
  target_link=bpf_program__attach_raw_tracepoint(p,"active_rebind_tp");if(libbpf_get_error(target_link))return 6;
  extension=load("/replacement.o","extension",target,map);if(!extension)return 7;
  ext=bpf_object__next_program(extension,nullptr);extfd=bpf_program__fd(ext);
  if(!machine(target,"base")||!machine(extfd,"extension"))return 8;
 }
 std::ofstream publications("/output/publication.csv");publications<<"generation,error\n";
 auto publish=[&](unsigned generation){
  int rc=0;
  if(!compiled){if(ioctl(device,REBIND_NATIVE_SET,generation))rc=-errno;}
  else if(generation){replacement_link=bpf_program__attach_freplace(ext,target,"version_step");rc=libbpf_get_error(replacement_link);if(rc)replacement_link=nullptr;}
  else {rc=bpf_link__destroy(replacement_link);replacement_link=nullptr;}
  publications<<generation<<','<<rc<<'\n';publications.flush();return !rc;
 };
 auto answer=[&](const rebind_request &r,rebind_answer &a){
  a=r.answer;if(compiled){unsigned key=0;if(bpf_map_lookup_elem(map,&key,&a))return false;}return true;
 };
 auto clear=[&](){if(!compiled)return true;unsigned key=0;rebind_answer a={};return bpf_map_update_elem(map,&key,&a,BPF_ANY)==0;};
 printf("mode,policy,trial,old_generation,new_generation,first_generation,second_generation,post_first_generation,post_second_generation,calls,post_calls,local_errors,timeouts,errors\n");unsigned failures=0;
 for(unsigned policy=0;policy<2;policy++){
  unsigned generation=0;if(!publish(0))return 9;
  for(unsigned trial=0;trial<16;trial++){
   if(!clear())return 10;rebind_request r={};r.seed=0xabc000+trial;r.compiled=compiled;r.pause=1;int worker_rc=-1;
   std::thread worker([&](){if(pin(0))worker_rc=ioctl(device,REBIND_RUN,&r);});
   unsigned ready=0;auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(10);
   while(!ready&&std::chrono::steady_clock::now()<deadline){if(ioctl(device,REBIND_POLL,&ready))break;std::this_thread::yield();}
   unsigned next=generation^1;bool published=true;
   if(!ready){ioctl(device,REBIND_RELEASE);worker.join();return 11;}
   if(policy==0)published=publish(next);
   if(ioctl(device,REBIND_RELEASE)){worker.join();return 12;}worker.join();
   rebind_answer a={};if(worker_rc||!answer(r,a))return 13;
   if(policy==1)published=publish(next);
   if(!published)return 14;
   if(!clear())return 10;rebind_request post={};post.seed=r.seed;post.compiled=compiled;
   if(ioctl(device,REBIND_RUN,&post))return 15;rebind_answer b={};if(!answer(post,b))return 15;
   unsigned second=policy==0?next:generation;
   bool bad=a.first!=step_value(r.seed,generation)||a.second!=step_value(r.seed+1,second)||a.calls!=1||a.local_errors||r.timeouts||b.first!=step_value(r.seed,next)||b.second!=step_value(r.seed+1,next)||b.calls!=1||b.local_errors||post.timeouts;
   failures+=bad;printf("%s,%s,%u,%u,%u,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%u\n",compiled?"compiled":"native",policy?"after_return":"active_caller",trial,generation,next,(a.first>>32)-1,(a.second>>32)-1,(b.first>>32)-1,(b.second>>32)-1,a.calls,b.calls,a.local_errors+b.local_errors,r.timeouts+post.timeouts,bad);generation=next;
  }
 }
 std::ofstream done("/output/verdict.csv");done<<"failures,base_recursion_misses,extension_recursion_misses\n"<<failures;
 for(int fd:{target,extfd}){bpf_prog_info info={};__u32 size=sizeof(info);if(fd>=0&&bpf_prog_get_info_by_fd(fd,&info,&size))return 16;failures+=info.recursion_misses!=0;done<<','<<info.recursion_misses;}done<<'\n';
 if(replacement_link)bpf_link__destroy(replacement_link);if(target_link)bpf_link__destroy(target_link);if(extension)bpf_object__close(extension);if(base)bpf_object__close(base);close(device);return failures?17:0;
}
