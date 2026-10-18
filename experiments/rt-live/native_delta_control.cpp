// SPDX-License-Identifier: GPL-2.0-only
// Check cold native-set scope; these are not application entry witnesses.
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <cerrno>
#include <cstdio>
#include <fstream>
#include <vector>

struct Preparation {unsigned flags,actual=0;};
static int prepare(bpf_program *,bpf_prog_load_opts *options,long cookie)
{
 auto &state=*reinterpret_cast<Preparation *>(cookie);
 // SEC("syscall") normally makes libbpf add BPF_F_SLEEPABLE. Exercise the
 // actual requested flags at the last prepare-load boundary instead.
 options->prog_flags=state.flags;state.actual=options->prog_flags;return 0;
}

int main()
{
 std::ofstream out("/output/native-delta-controls.csv");
 out << "control,flags,actual_flags,load_rc,execute_rc,retval,pass\n";
 unsigned failures=0;
 struct Case {const char *name;unsigned flags;bool accepted;bool syscall;};
 Case cases[]={{"ordinary_syscall",BPF_F_SLEEPABLE,false,true},
  {"non_sleepable_component",BPF_F_EBPFOS_COMPONENT,false,true},
  {"sleepable_component",BPF_F_EBPFOS_COMPONENT|BPF_F_SLEEPABLE,true,true},
  {"non_syscall_component",BPF_F_EBPFOS_COMPONENT,false,false}};
 for(const auto &test:cases){
  std::vector<char> log(1<<20);
  Preparation state{test.flags};
  LIBBPF_OPTS(libbpf_prog_handler_opts,handler_options,
   .cookie=reinterpret_cast<long>(&state),.prog_prepare_load_fn=prepare);
  int handler=libbpf_register_prog_handler("syscall",
   test.syscall?BPF_PROG_TYPE_SYSCALL:BPF_PROG_TYPE_SOCKET_FILTER,
   static_cast<bpf_attach_type>(0),&handler_options);
  if(handler<0)return 3;
  auto *object=bpf_object__open_file("/delta-control.o",nullptr);
  if(libbpf_get_error(object))return 2;
  auto *program=bpf_object__next_program(object,nullptr);
  if(!test.syscall)bpf_program__set_type(program,BPF_PROG_TYPE_SOCKET_FILTER);
  bpf_program__set_flags(program,test.flags);
  bpf_program__set_log_buf(program,log.data(),log.size());
  bpf_program__set_log_level(program,1);
  int rc=bpf_object__load(object),execute=-1;unsigned value=0;
  if(!rc){LIBBPF_OPTS(bpf_test_run_opts,opts);
   execute=bpf_prog_test_run_opts(bpf_program__fd(program),&opts);value=opts.retval;}
  bool ok=test.accepted?(!rc&&!execute&&value==(unsigned)-EBADF):rc<0;
  out<<test.name<<','<<test.flags<<','<<state.actual<<','<<rc<<','<<execute<<','<<value<<','<<ok<<'\n';
  std::ofstream("/output/"+std::string(test.name)+".verifier")<<log.data();
  failures+=!ok;bpf_object__close(object);libbpf_unregister_prog_handler(handler);
 }
 return failures?1:0;
}
