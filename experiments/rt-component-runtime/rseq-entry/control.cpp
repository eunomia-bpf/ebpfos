// SPDX-License-Identifier: GPL-2.0-only
// Test preparation, actual user syscalls and observation. Runtime C owns load/link/close.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
#include <chrono>
#include <unistd.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include "manager.h"
#include "../time_transport.h"
extern "C" {
int native_rseq_manager(rt_rseq_manager_request *);
extern struct rt_rseq_manager_state native_rseq_manager_state;
long ebpfos_test_sys_bpf(unsigned cmd,void *attr,unsigned size){int r=syscall(__NR_bpf,cmd,attr,size);return r<0?-errno:r;}
long ebpfos_test_sys_close(unsigned fd){return close(fd)?-errno:0;}
}
struct Observed {unsigned long long exits,bad;};
struct Source {unsigned long long calls,bad;};
static void require(bool ok,const char *what){if(!ok){fprintf(stderr,"%s errno=%d\n",what,errno);std::exit(7);}}
int main(int argc,char **argv){
 require(argc==2,"mode");bool compiled=!strcmp(argv[1],"compiled");require(compiled||!strcmp(argv[1],"native"),"mode value");
 std::vector<char> log(16<<20);unsigned failures=0;
 auto *observer=bpf_object__open_file("/observer.o",nullptr);require(!libbpf_get_error(observer),"observer open");
 require(!bpf_object__load(observer),"observer load");
 auto *exit_link=bpf_program__attach_trace(bpf_object__find_program_by_name(observer,"rt_rseq_exit"));require(!libbpf_get_error(exit_link),"exit probe");
 Blob ob;ob.locate(observer,bpf_object__find_map_by_name(observer,".bss"),".bss","rt_rseq_observer",sizeof(Observed));
 bpf_object *manager=nullptr;int manager_fd=-1;Blob mb;
 struct rt_rseq_manager_state state={};
 if(compiled){
  manager=bpf_object__open_file("/manager.o",nullptr);require(!libbpf_get_error(manager),"manager open");
  auto *p=bpf_object__find_program_by_name(manager,"rt_rseq_manager");require(p,"manager program");
  bpf_program__set_log_buf(p,log.data(),log.size());bpf_program__set_log_level(p,2);
  int e=bpf_object__load(manager);std::ofstream("/output/manager-verifier.log")<<log.data();require(!e,"manager load");
  bpf_program__set_log_buf(p,nullptr,0);manager_fd=bpf_program__fd(p);
  mb.locate(manager,bpf_object__find_map_by_name(manager,".bss"),".bss","rt_rseq_manager_state",sizeof(state));
 }
 auto write=[&](){if(compiled)mb.write(&state,sizeof(state));else native_rseq_manager_state=state;};
 std::ofstream operations("/output/operations.csv");operations<<"name,result,elapsed_ns\n";
 auto invoke=[&](const char *name,unsigned op,unsigned fd=0,unsigned type=0){
  rt_rseq_manager_request request={op,fd,type,0};auto start=std::chrono::steady_clock::now();
  if(compiled){bpf_test_run_opts r={};r.sz=sizeof(r);r.ctx_in=&request;r.ctx_size_in=sizeof(request);require(!bpf_prog_test_run_opts(manager_fd,&r)&&!r.retval,"manager invocation");}
  else require(!native_rseq_manager(&request),"native manager invocation");
  auto ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();
  operations<<name<<','<<request.result<<','<<ns<<'\n';operations.flush();return request.result;
 };
 std::ofstream cases("/output/cases.csv");cases<<"phase,index,argument0,length,flags,signature,result,error\n";
 std::ofstream phases("/output/phases.csv");phases<<"phase,exits,bad_returns,compiled_calls,compiled_bad\n";
 Blob source;bool source_ready=false;
 auto observed=[&](){Observed s={};ob.read(&s,sizeof(s));return s;};
 auto sourced=[&](){Source s={};if(source_ready)source.read(&s,sizeof(s));return s;};
 auto batch=[&](const char *phase,bool busybox,bool should_compiled){
  auto before=observed();auto old=sourced();
  for(unsigned i=0;i<64;++i){unsigned long arg=(i&1)?0xdead0000UL+i:0,len=(i*31)&255,flags=i&7,sig=i*0x10001U;
   errno=0;long result=syscall(__NR_rseq,arg,len,flags,sig,0xabc000UL+i,0xfed000UL+i);int error=errno;
   failures+=result!=-1||error!=ENOSYS;cases<<phase<<','<<i<<','<<arg<<','<<len<<','<<flags<<','<<sig<<','<<result<<','<<error<<'\n';
  }
  if(busybox){pid_t child=fork();require(child>=0,"workload fork");
   if(!child){FILE *stream=freopen("/output/busybox.stdout","w",stdout);if(!stream)_exit(3);execl("/bin/busybox","busybox","sh","/workload",(char *)nullptr);_exit(3);}
   int status=0;require(waitpid(child,&status,0)==child,"workload wait");failures+=status!=0;
  }
  auto after=observed();auto now=sourced();unsigned long long exits=after.exits-before.exits,calls=now.calls-old.calls,bad=after.bad-before.bad;
  failures+=exits<64||(busybox&&exits==64)||bad!=0||now.bad!=old.bad;
  if(should_compiled)failures+=calls!=exits;
  else failures+=calls!=0;
  phases<<phase<<','<<exits<<','<<bad<<','<<calls<<','<<now.bad-old.bad<<'\n';phases.flush();
 };
 batch("before",false,false);
 auto *component=bpf_object__open_file("/component.o",nullptr);require(!libbpf_get_error(component),"component open");require(!bpf_object__prepare(component),"component prepare");
 source.locate(component,bpf_object__find_map_by_name(component,".bss"),".bss","rt_rseq_observations",sizeof(Source));source_ready=true;
 auto *p=bpf_object__find_program_by_name(component,"rt_rseq_entry");require(p,"component program");
 auto *live_btf=btf__load_vmlinux_btf();require(!libbpf_get_error(live_btf),"live BTF");int target=btf__find_by_name_kind(live_btf,"__x64_sys_rseq",BTF_KIND_FUNC);require(target>0,"target BTF");
 state.description={(unsigned)bpf_program__type(p),bpf_program__flags(p),(unsigned)bpf_program__insn_cnt(p),(unsigned)btf__fd(bpf_object__btf(component)),bpf_program__func_info_cnt(p),(unsigned)log.size(),2,(unsigned long long)log.data()};
 state.attachment={BPF_MODIFY_RETURN,(unsigned)target,0};
 require(state.description.instructions<=1024&&state.description.functions<=64,"prepared extent");
 memcpy(state.instructions,bpf_program__insns(p),state.description.instructions*sizeof(bpf_insn));memcpy(state.functions,bpf_program__func_info(p),state.description.functions*sizeof(bpf_func_info));
 write();memset(log.data(),0,log.size());int missing=invoke("missing-attachment",0);failures+=missing>=0;std::ofstream("/output/missing-verifier.log")<<log.data();if(missing>=0)invoke("close-unexpected-missing",3,missing);
 unsigned correct=state.attachment.btf_id;state.attachment.btf_id=1;write();memset(log.data(),0,log.size());int wrong=invoke("wrong-btf-kind",1);failures+=wrong>=0;std::ofstream("/output/wrong-verifier.log")<<log.data();if(wrong>=0)invoke("close-unexpected-wrong",3,wrong);
 state.attachment.btf_id=correct;write();memset(log.data(),0,log.size());int fd=invoke("load-attached",1);std::ofstream("/output/component-verifier.log")<<log.data();require(fd>=0,"component runtime load");
 bpf_prog_info info={};unsigned size=sizeof(info);require(!bpf_prog_get_info_by_fd(fd,&info,&size),"program readback");
 std::ofstream("/output/program.csv")<<"type,attach_btf_id,slots,functions,jit_bytes\n"<<info.type<<','<<info.attach_btf_id<<','<<info.xlated_prog_len/8<<','<<info.nr_func_info<<','<<info.jited_prog_len<<'\n';
 int link=-1;
 if(compiled){link=invoke("attach",2,fd,BPF_MODIFY_RETURN);require(link>=0,"runtime tracing attach");}
 require(!invoke("close-program",3,fd),"close program");
 batch("installed",true,compiled);
 if(compiled)require(!invoke("remove-link",3,link),"remove tracing link");
 batch("removed",false,false);
 std::ofstream("/output/verdict.csv")<<"implementation,cases,failures\n"<<(compiled?"compiled":"native")<<",192,"<<failures<<'\n';
 btf__free(live_btf);bpf_link__destroy(exit_link);bpf_object__close(component);bpf_object__close(manager);bpf_object__close(observer);
 return failures?1:0;
}
