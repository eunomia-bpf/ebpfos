// SPDX-License-Identifier: GPL-2.0
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <fcntl.h>
#include <unistd.h>
#include <sched.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
#include "abi.h"
static unsigned failures, cases;
static bool dump_only;
static unsigned long long task;
static int device;
static __attribute__((noinline)) long enter(const __u64 *args, px3_frame &expected)
{
 register __u64 fourth asm("r10") = args[3];
 register __u64 fifth asm("r8") = args[4];
 register __u64 sixth asm("r9") = args[5];
 long result;
 asm volatile("pushfq\n\tpopq %3\n\tmovq %%rsp, %1\n\tleaq 1f(%%rip), %%rax\n\tmovq %%rax, %2\n\tmovq $186, %%rax\n\tsyscall\n1:"
              : "=&a"(result), "=m"(expected.sp), "=m"(expected.ip), "=m"(expected.flags)
              : "D"(args[0]), "S"(args[1]), "d"(args[2]), "r"(fourth), "r"(fifth), "r"(sixth)
              : "rcx", "r11", "memory", "cc");
 return result;
}
static bpf_object *load(const char *name, bool accepted)
{
 static char log[2 << 20]; memset(log, 0, sizeof(log));
 bpf_object_open_opts opts = {}; opts.sz = sizeof(opts); opts.kernel_log_buf = log;
 opts.kernel_log_size = sizeof(log); opts.kernel_log_level = 2;
 auto *object = bpf_object__open_file((std::string("/")+name+".o").c_str(), &opts);
 if (libbpf_get_error(object)) return nullptr;
 int err = bpf_object__load(object);
 std::ofstream(std::string("/")+name+".log") << log;
 printf("PX3_REG_ADMISSION name=%s accepted=%u error=%d\n", name, !err, err);
 failures += (!err) != accepted;
 if (err) { bpf_object__close(object); return nullptr; }
 auto *prog = bpf_object__next_program(object, nullptr);
 bpf_prog_info info = {}; __u32 size = sizeof(info);
 if (bpf_prog_get_info_by_fd(bpf_program__fd(prog), &info, &size)) return nullptr;
 printf("PX3_REG_PROGRAM name=%s type=%u insns=%u jit_bytes=%u\n", name, info.type, info.xlated_prog_len/8, info.jited_prog_len);
 if (dump_only) {
  std::vector<bpf_insn> insns(info.xlated_prog_len / sizeof(bpf_insn));
  std::vector<unsigned char> jit(info.jited_prog_len);
  bpf_prog_info text = {}; text.xlated_prog_len = info.xlated_prog_len; text.xlated_prog_insns = (__u64)insns.data();
  text.jited_prog_len = info.jited_prog_len; text.jited_prog_insns = (__u64)jit.data();
  if (bpf_prog_get_info_by_fd(bpf_program__fd(prog), &text, &size)) return nullptr;
  const char hex[]="0123456789abcdef";
  auto save = [&](const char *kind, const unsigned char *data, size_t bytes) {
   std::ofstream file(std::string("/")+name+"-"+kind+".log");
   for (size_t i=0;i<bytes;i++) file<<hex[data[i]>>4]<<hex[data[i]&15];
   file<<'\n';
  };
  save("xlated",reinterpret_cast<const unsigned char *>(insns.data()),text.xlated_prog_len);
  save("jit",jit.data(),text.jited_prog_len);
  unsigned probes=0,normal=0;
  for (auto insn:insns) {
   if (BPF_CLASS(insn.code)!=BPF_LDX) continue;
   // BPF_PROBE_MEM=0x20 in this image's include/linux/filter.h.
   probes += BPF_MODE(insn.code)==0x20;
   normal += BPF_MODE(insn.code)==BPF_MEM;
  }
  printf("PX3_REG_TEXT name=%s probe_loads=%u normal_loads=%u\n",name,probes,normal);
 }
 return object;
}
static void measure(const char *name, bpf_object *object)
{
 int map_fd = -1, raw_link = -1; bpf_link *typed_link = nullptr;
 if (object) {
  auto *map = bpf_object__find_map_by_name(object, ".bss");
  if (!map || bpf_map__value_size(map) != sizeof(px3_state)) { failures++; return; }
  map_fd = bpf_map__fd(map);
  auto *prog = bpf_object__next_program(object, nullptr);
  if (!strcmp(name,"btf")) {
   typed_link = bpf_program__attach_trace(prog);
   if (libbpf_get_error(typed_link)) { failures++; return; }
  } else {
   raw_link = bpf_raw_tracepoint_open("sys_enter", bpf_program__fd(prog));
   if (raw_link < 0) { failures++; return; }
  }
 }
 for (unsigned sample=0; sample<64; sample++) {
  px3_state state = {}; state.task = task; state.armed = 1;
  __u32 key = 0;
  if (object) { if (bpf_map_update_elem(map_fd,&key,&state,0)) { failures++; return; } }
  else if (ioctl(device,PX3_ARM,&state)) { failures++; return; }
  px3_frame expected = {};
  for (unsigned i=0; i<6; i++) expected.args[i] = 0xa100000000000000ULL + (static_cast<__u64>(sample)<<16) + i*0x101;
  long result = enter(expected.args,expected);
  if (object) { if (bpf_map_lookup_elem(map_fd,&key,&state)) { failures++; return; } }
  else if (ioctl(device,PX3_READ,&state)) { failures++; return; }
  unsigned argument_errors=0;
  for (unsigned i=0; i<6; i++) argument_errors += state.frame.args[i]!=expected.args[i];
  unsigned return_errors = state.frame.ip!=expected.ip || state.frame.sp!=expected.sp || state.frame.flags!=expected.flags;
  unsigned metadata_errors = state.calls!=1 || state.armed || state.task!=task || !state.frame.same_frame ||
                             state.frame.orig_ax!=186 || static_cast<long>(state.frame.ax)!=-38 ||
                             (state.frame.cs&3)!=3 || (state.frame.ss&3)!=3 || !(state.frame.flags&0x200);
  unsigned result_errors = result != static_cast<long>(task&0xffffffffULL);
  failures += argument_errors || return_errors || metadata_errors || result_errors;
  printf("PX3_REG_CASE name=%s sample=%u calls=%llu argument_errors=%u return_errors=%u metadata_errors=%u result_errors=%u "
         "same_frame=%u orig_ax=%llu ax=%llu ip=%llu sp=%llu flags=%llu expected_ip=%llu expected_sp=%llu expected_flags=%llu cs=%u ss=%u "
         "arg0=%llu arg1=%llu arg2=%llu arg3=%llu arg4=%llu arg5=%llu\n",
         name,sample,state.calls,argument_errors,return_errors,metadata_errors,result_errors,state.frame.same_frame,
         state.frame.orig_ax,state.frame.ax,state.frame.ip,state.frame.sp,state.frame.flags,expected.ip,expected.sp,expected.flags,
         state.frame.cs,state.frame.ss,state.frame.args[0],state.frame.args[1],state.frame.args[2],state.frame.args[3],state.frame.args[4],state.frame.args[5]);
  cases++;
 }
 if (raw_link>=0) close(raw_link); if (typed_link) bpf_link__destroy(typed_link);
}
int main(int argc,char **argv)
{
 if ((argc!=2 && argc!=3) || (strcmp(argv[1],"native") && strcmp(argv[1],"bpf"))) return 2;
 dump_only=argc==3; if (dump_only && (strcmp(argv[2],"dump") || strcmp(argv[1],"bpf"))) return 2;
 cpu_set_t cpus; CPU_ZERO(&cpus); CPU_SET(0,&cpus); if (sched_setaffinity(0,sizeof(cpus),&cpus)) return 2;
 task=(static_cast<unsigned long long>(getpid())<<32)|syscall(SYS_gettid);
 if (!strcmp(argv[1],"native")) {
  device=open("/dev/px3-task-regs",O_RDWR); if (device<0) return 2;
  measure("native",nullptr); close(device);
 } else {
  for (const char *name : {"raw_cast","scalar_task","write_reg"}) {
   auto *object=load(name,false); if (object) bpf_object__close(object);
  }
  for (const char *name : {"typed_task","btf"}) {
   auto *object=load(name,true); if (!object) return 2;
   if (!dump_only) measure(name,object); bpf_object__close(object);
  }
 }
 printf("PX3_REG_DONE implementation=%s cases=%u failures=%u\n",argv[1],cases,failures);
 return failures?1:0;
}
