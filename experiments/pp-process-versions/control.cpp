// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <sys/resource.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <vector>
#include "abi.h"
static int id(const btf *b,const char *name){return btf__find_by_name_kind(b,name,BTF_KIND_FUNC);}
static bpf_object *load(const char *path,const char *tag)
{
 static char log[1<<20];memset(log,0,sizeof(log));
 LIBBPF_OPTS(bpf_object_open_opts,o,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2);
 bpf_object *object=bpf_object__open_file(path,&o);
 int rc=libbpf_get_error(object);if(!rc){bpf_program *program;bpf_object__for_each_program(program,object)bpf_program__set_flags(program,bpf_program__flags(program)&~BPF_F_SLEEPABLE);rc=bpf_object__load(object);}
 std::ofstream(std::string("/output/")+tag+".verifier")<<log;
 if(rc){fprintf(stderr,"load %s: %d\n",path,rc);return nullptr;}return object;
}
static void dump(bpf_object *o,const char *label)
{
 bpf_prog_info info{};unsigned size=sizeof(info);int fd=bpf_program__fd(bpf_object__next_program(o,nullptr));
 if(bpf_obj_get_info_by_fd(fd,&info,&size))exit(20);
 std::vector<char> jit(info.jited_prog_len);std::vector<bpf_func_info> functions(info.nr_func_info);
 bpf_prog_info details{};details.jited_prog_len=jit.size();details.jited_prog_insns=(__u64)jit.data();details.nr_func_info=functions.size();details.func_info=(__u64)functions.data();details.func_info_rec_size=sizeof(bpf_func_info);
 if(bpf_obj_get_info_by_fd(fd,&details,&size)){perror("dump JIT");exit(21);}
 std::ofstream(std::string("/output/")+label+".jit",std::ios::binary).write(jit.data(),jit.size());
 printf("loaded,%s,%u,%u,%u\n",label,info.id,info.verified_insns,info.nr_func_info);
}
int main(int argc,char **argv)
{
 if(argc!=2)return 2;bool compiled=!strcmp(argv[1],"compiled");
 struct rlimit limit{RLIM_INFINITY,RLIM_INFINITY};setrlimit(RLIMIT_MEMLOCK,&limit);
 auto *native=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(native))return 3;
 int nativeId=id(native,"special_mapping_split");if(nativeId<=0)return 4;
 bpf_object *objects[2]={};int files[2];pp_select requests[2];
 for(unsigned v=0;v<2;v++){
  files[v]=open("/dev/pp-versions",O_RDWR);if(files[v]<0)return 5;
  requests[v]={-1,unsigned(nativeId),0,v};
  if(compiled){objects[v]=load(v?"/allow.o":"/deny.o",v?"allow":"deny");if(!objects[v])return 6;
   dump(objects[v],v?"allow":"deny");requests[v].program=bpf_program__fd(bpf_object__next_program(objects[v],nullptr));requests[v].compiled_function=id(bpf_object__btf(objects[v]),"special_mapping_split");}
  if(ioctl(files[v],PP_SELECT,&requests[v])){perror("select");return 7;}
 }
 unsigned negatives=0;
 if(compiled){
  for(const char *label:{"helper","wrong-return"}){
   std::string path=std::string("/")+label+".o";auto *negative=load(path.c_str(),label);if(!negative)return 26;
   pp_select bad=requests[0];bad.program=bpf_program__fd(bpf_object__next_program(negative,nullptr));bad.compiled_function=id(bpf_object__btf(negative),"special_mapping_split");errno=0;
   int result=ioctl(files[0],PP_SELECT,&bad);bpf_object__close(negative);if(result!=-1||errno!=EPROTOTYPE)return 27;negatives++;
  }
  pp_select bad=requests[0];bad.compiled_function=id(bpf_object__btf(objects[0]),"load_root");errno=0;
  if(ioctl(files[0],PP_SELECT,&bad)!=-1 || errno!=EPROTOTYPE)return 8;negatives++;
  bad=requests[0];bad.native_function=0;errno=0;if(ioctl(files[0],PP_SELECT,&bad)!=-1 || errno!=EPROTOTYPE)return 9;negatives++;
  bad=requests[0];bad.program=0x3fffffff;errno=0;if(ioctl(files[0],PP_SELECT,&bad)!=-1 || errno!=EBADF)return 10;negatives++;
 }
 pp_select bad=requests[0];bad.version=2;errno=0;if(ioctl(files[0],PP_SELECT,&bad)!=-1||errno!=EINVAL)return 11;negatives++;
 // A selection change affects new mappings only. The old private view is pinned.
 void *old=mmap(nullptr,12288,PROT_READ|PROT_WRITE,MAP_SHARED,files[0],0);if(old==MAP_FAILED)return 12;
 if(ioctl(files[0],PP_SELECT,&requests[1]))return 13;
 errno=0;if(mprotect((char*)old+4096,4096,PROT_READ)!=-1 || errno!=EINVAL)return 14;
 void *fresh=mmap(nullptr,12288,PROT_READ|PROT_WRITE,MAP_SHARED,files[0],0);if(fresh==MAP_FAILED)return 15;
 if(mprotect((char*)fresh+4096,4096,PROT_READ))return 16;
 if(munmap(old,12288)||munmap(fresh,12288)||ioctl(files[0],PP_SELECT,&requests[0]))return 17;
 // Measure the existing operation-table call, with binding outside the loop.
 std::ofstream costs("/output/costs.csv");costs<<"version,window,calls,cycles,sum,tsc_khz\n";
 for(unsigned w=0;w<1024;w++)for(unsigned v=0;v<2;v++){
  pp_measure r{};if(ioctl(files[v],PP_MEASURE,&r)||r.calls!=1024||r.sum!=(v?0:-22*1024))return 18;
  costs<<v<<','<<w<<','<<r.calls<<','<<r.cycles<<','<<r.sum<<','<<r.tsc_khz<<'\n';
 }
 int ready[2],release[2];if(pipe(ready)||pipe(release))return 19;
 pid_t children[2];
 for(unsigned v=0;v<2;v++){
  children[v]=fork();if(children[v]<0)return 22;
  if(!children[v]){
   setpgid(0,0);close(files[1-v]);close(ready[0]);close(release[1]);
   char script[512];snprintf(script,sizeof(script),"/worker %d %u %d %d & p=$!; /worker %d %u %d %d & q=$!; wait $p; a=$?; wait $q; b=$?; test $a -eq 0 -a $b -eq 0",files[v],v,ready[1],release[0],files[v],v,ready[1],release[0]);
   execl("/bin/busybox","busybox","sh","-c",script,(char*)nullptr);_exit(127);
  }
  setpgid(children[v],children[v]);
 }
 close(ready[1]);close(release[0]);close(files[0]);close(files[1]);
 // Close all loader handles while the selected objects remain live.
 for(auto *o:objects)if(o)bpf_object__close(o);
 char tokens[4];for(unsigned n=0;n<4;){ssize_t count=read(ready[0],tokens+n,4-n);if(count<=0)return 23;n+=count;}
 if(write(release[1],"rrrr",4)!=4)return 24;close(ready[0]);close(release[1]);
 for(auto p:children){int status;if(waitpid(p,&status,0)!=p||!WIFEXITED(status)||WEXITSTATUS(status))return 25;}
 printf("summary,%s,2,4,136,%u,2,0\n",compiled?"compiled":"native",negatives);
 btf__free(native);return 0;
}
