// SPDX-License-Identifier: GPL-2.0-only
// Global pointer/count ABI controls. Rejected programs are never executed.
#include <bpf/btf.h>
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
static bpf_insn I(unsigned c,unsigned d=0,unsigned s=0,int off=0,int imm=0) {
 bpf_insn i={};i.code=c;i.dst_reg=d;i.src_reg=s;i.off=off;i.imm=imm;return i;
}
static bpf_insn mov(unsigned d,int v) {return I(BPF_ALU64|BPF_MOV|BPF_K,d,0,0,v);}
static bpf_insn copy(unsigned d,unsigned s) {return I(BPF_ALU64|BPF_MOV|BPF_X,d,s);}
static bpf_insn jump(unsigned op,unsigned d,int v,int off) {return I(BPF_JMP|op|BPF_K,d,0,off,v);}
static bpf_insn exit_() {return I(BPF_JMP|BPF_EXIT);}
struct Program {
 btf *types; unsigned entry,callee; std::vector<bpf_insn> code; unsigned start;
 Program(bool paired=true,bool readonly=false,bool address=false,bool bad_size=false,bool record=false,bool buffers=false) {
  types=btf__new_empty();int integer=btf__add_int(types,"int",4,BTF_INT_SIGNED);
  int word=btf__add_int(types,"word",8,bad_size?BTF_INT_SIGNED:0),ptr=btf__add_ptr(types,0);
  int e=btf__add_func_proto(types,integer);btf__add_func_param(types,"ctx",ptr);
  entry=btf__add_func(types,"control",BTF_FUNC_GLOBAL,e);
  int user=address?btf__add_type_tag(types,"user",0):0;
  int region=record?btf__add_struct(types,"buffer_record",8):0;
  if(record)btf__add_field(types,"value",word,0,0);
  int parameter=address?btf__add_ptr(types,user):(record?btf__add_ptr(types,region):ptr);
  int p=btf__add_func_proto(types,integer);btf__add_func_param(types,"buffer",parameter);
  if(buffers)btf__add_func_param(types,"source",ptr);
  if(!address)btf__add_func_param(types,"count",word);
  callee=btf__add_func(types,"buffer",BTF_FUNC_GLOBAL,p);
  if(address)btf__add_decl_tag(types,"arg:address",callee,0);
  else if(paired)btf__add_decl_tag(types,buffers?"arg:sz:2":"arg:sz:1",callee,0);
  if(buffers){btf__add_decl_tag(types,"arg:sz:2",callee,1);btf__add_decl_tag(types,"arg:readonly",callee,1);}
  if(readonly)btf__add_decl_tag(types,"arg:readonly",callee,0);
 }
 ~Program(){btf__free(types);}
 void stack(unsigned bytes,unsigned count) {
  for(unsigned n=8;n<=bytes;n+=8)code.push_back(I(BPF_ST|BPF_DW|BPF_MEM,10,0,-int(n),0));
  code.push_back(copy(1,10));code.push_back(I(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,-int(bytes)));
  code.push_back(mov(2,count));
 }
 void finish(const std::vector<bpf_insn> &body,bool zero_return=false,
             const std::vector<bpf_insn> &after_call={}) {
  unsigned call=code.size();code.push_back(I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL));
  if(zero_return)code.push_back(mov(0,0));
  code.insert(code.end(),after_call.begin(),after_call.end());
  code.push_back(exit_());start=code.size();code[call].imm=start-call-1;
  code.insert(code.end(),body.begin(),body.end());
 }
 int load(const char *name,int target=-1,unsigned target_id=0,bool expected=false,bool raw_tracepoint=false) {
  if(btf__load_into_kernel(types)<0)return -2;
  bpf_func_info info[]={{0,entry},{start,callee}};
  std::vector<char> log(8<<20);bpf_attr a={};
  a.prog_type=target<0?(raw_tracepoint?BPF_PROG_TYPE_RAW_TRACEPOINT:BPF_PROG_TYPE_SYSCALL):BPF_PROG_TYPE_EXT;
  a.prog_flags=!raw_tracepoint && target<0?BPF_F_SLEEPABLE:0;

  a.insns=(unsigned long)code.data();a.insn_cnt=code.size();a.license=(unsigned long)"GPL";
  a.prog_btf_fd=btf__fd(types);a.func_info=(unsigned long)(target<0?info:info+1);
  a.func_info_cnt=target<0?2:1;a.func_info_rec_size=sizeof(info[0]);
  if(target>=0) {a.attach_prog_fd=target;a.attach_btf_id=target_id;
   a.insns=(unsigned long)(code.data()+start);a.insn_cnt=code.size()-start;info[1].insn_off=0;}
  a.log_buf=(unsigned long)log.data();a.log_size=log.size();a.log_level=2;
  int fd=syscall(__NR_bpf,BPF_PROG_LOAD,&a,sizeof(a));int saved=errno;
  std::ofstream(std::string(name)+".verifier")<<log.data();
  printf("BUFFER case=%s expected=%d admitted=%d errno=%d executed=0\n",name,expected,fd>=0,fd<0?saved:0);
  if(fd<0 && ((target>=0 && !strstr(log.data(),"byte-count/address contract is unsupported for freplace")) ||
     (!strcmp(name,"untrusted-readonly-buffer") && !strstr(log.data(),"cannot erase untrusted provenance")))) {
   puts("FREPLACE_REJECTION_NOT_MEASURED");return -2;
  }
  return fd;
 }
};
// Fixed-size global memory must not spend a caller's typed field authority.
// Load-only controls: even the deliberately admitted baseline writes never run.
static int fixed_authority_controls(bool before) {
 auto *native=btf__load_vmlinux_btf();if(!native || libbpf_get_error(native))return 2;
 int task=btf__find_by_name_kind(native,"task_struct",BTF_KIND_STRUCT),priority=-1,wakee=-1;
 const auto *record=btf__type_by_id(native,task);if(!record)return 2;
 for(unsigned n=0;n<btf_vlen(record);++n) {
  const char *name=btf__name_by_offset(native,btf_members(record)[n].name_off);
  if(!strcmp(name,"prio"))priority=btf_member_bit_offset(record,n)/8;
  if(!strcmp(name,"last_wakee"))wakee=btf_member_bit_offset(record,n)/8;
 }
 if(priority<0 || wakee<0)return 2;
 unsigned failures=0;
 for(unsigned mode=0;mode<10;++mode) {
  const char *names[]={"fixed-scalar-missing-authority","fixed-scalar-caller-authority",
   "fixed-pointer-caller-authority","fixed-stack","direct-null-authority",
   "typed-global-authority","typed-global-caller-only","readonly-field",
   "readonly-past-record","readonly-pointer-field"};
  bool pointer=mode==2 || mode==4 || mode==9,stack=mode==3,direct=mode==4,typed=mode==5 || mode==6,readonly=mode>=7;
  int offset=mode==8?record->size:pointer?wakee:priority;
  auto *types=btf__new_empty();int integer=btf__add_int(types,"int",4,BTF_INT_SIGNED);
  int object=btf__add_struct(types,"task_struct",record->size),taskptr=btf__add_ptr(types,object);
  int voidptr=btf__add_ptr(types,0),scalarptr=btf__add_ptr(types,integer);
  int pointerptr=btf__add_ptr(types,taskptr);
  int word=btf__add_int(types,"word",8,0);
  int p=btf__add_func_proto(types,integer);btf__add_func_param(types,"ctx",voidptr);
  int entry=btf__add_func(types,"control",BTF_FUNC_GLOBAL,p);
  p=btf__add_func_proto(types,integer);
  btf__add_func_param(types,"destination",typed?taskptr:pointer?pointerptr:scalarptr);
  if(readonly)btf__add_func_param(types,"count",word);
  int writer=btf__add_func(types,"fixed_writer",BTF_FUNC_GLOBAL,p);
  if(readonly){btf__add_decl_tag(types,"arg:sz:1",writer,0);btf__add_decl_tag(types,"arg:readonly",writer,0);}
  else btf__add_decl_tag(types,typed?"arg:trusted":"arg:nonnull",writer,0);
  if(btf__load_into_kernel(types)<0)return 2;
  std::vector<bpf_insn> code;
  if(stack)code={I(BPF_ST|BPF_DW|BPF_MEM,10,0,-8),copy(1,10),I(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,-8)};
  else {
   code={I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_get_current_task_btf),copy(1,0)};
   if(!typed)code.push_back(I(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,offset));
  }
  if(readonly)code.push_back(mov(2,pointer?8:4));
  unsigned start=0;
  if(direct)code.insert(code.end(),{I(BPF_ST|BPF_DW|BPF_MEM,1),mov(0,0),exit_()});
  else {
   unsigned call=code.size();code.push_back(I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL));
   code.push_back(exit_());start=code.size();code[call].imm=start-call-1;
   if(!readonly)code.push_back(I(BPF_ST|(pointer?BPF_DW:BPF_W)|BPF_MEM,1,0,typed?priority:0,pointer?7:23));
   code.insert(code.end(),{mov(0,0),exit_()});
  }
  bpf_func_info info[]={{0,(unsigned)entry},{start,(unsigned)writer}};
  bpf_ebpfos_field_access field={(unsigned)task,(unsigned)offset,pointer?8u:4u,mode==5?1u:0u};
  bool authority=mode!=0 && !readonly && !stack,expected=mode<3?before:mode!=6 && mode!=8;
  std::vector<char> log(4<<20);bpf_attr a={};
  a.prog_type=BPF_PROG_TYPE_SYSCALL;a.prog_flags=BPF_F_SLEEPABLE|BPF_F_EBPFOS_COMPONENT;
  a.insns=(unsigned long)code.data();a.insn_cnt=code.size();a.license=(unsigned long)"GPL";
  a.prog_btf_fd=btf__fd(types);a.func_info=(unsigned long)info;a.func_info_cnt=direct?1:2;a.func_info_rec_size=sizeof(info[0]);
  a.ebpfos_field_accesses=authority?(unsigned long)&field:0;a.ebpfos_field_access_cnt=authority?1:0;
  a.log_buf=(unsigned long)log.data();a.log_size=log.size();a.log_level=2;
  int fd=syscall(__NR_bpf,BPF_PROG_LOAD,&a,sizeof(a));int error=fd<0?errno:0;
  std::ofstream(std::string(names[mode])+".verifier")<<log.data();
  bool message=fd>=0 || (mode<3 && !before?strstr(log.data(),"fixed memory cannot erase typed write authority")!=nullptr:
    mode==6?strstr(log.data(),"field authority missing for func#1")!=nullptr:
    mode==8?strstr(log.data(),"access beyond struct task_struct")!=nullptr:false);
  printf("FIXED case=%s expected=%d admitted=%d errno=%d message=%d executed=0\n",names[mode],expected,fd>=0,error,message);
  failures+=(fd>=0)!=expected || !message;
  if(fd>=0)close(fd);btf__free(types);
 }
 btf__free(native);printf("FIXED failures=%u\n",failures);return failures?1:0;
}
int main(int argc,char **argv) {
 if(argc==2 && (!strcmp(argv[1],"--fixed-authority") || !strcmp(argv[1],"--fixed-authority-before")))
  return fixed_authority_controls(!strcmp(argv[1],"--fixed-authority-before"));
 unsigned failures=0;
 auto check=[&](const char *name,Program &p,const std::vector<bpf_insn> &body,bool accepted) {
  p.finish(body);int fd=p.load(name,-1,0,accepted);failures+=fd==-2 || (fd>=0)!=accepted;if(fd>=0)close(fd);
 };
 auto guarded=std::vector<bpf_insn>{jump(BPF_JEQ,2,0,1),I(BPF_ST|BPF_B|BPF_MEM,1,0,0,7),mov(0,0),exit_()};
 {Program p;p.stack(16,16);check("guarded-write",p,guarded,false);}
 {Program p;p.code={mov(1,0),mov(2,0)};check("zero-null",p,{mov(0,0),exit_()},true);}
 {Program p;btf__add_decl_tag(p.types,"arg:nonnull",p.callee,0);p.code={mov(1,0),mov(2,0)};
  check("nonnull-zero-null",p,{mov(0,0),exit_()},false);}
 {Program p;p.code={mov(1,0),mov(2,1)};check("nonzero-null",p,guarded,false);}
 {Program p;p.stack(8,16);check("caller-extent",p,guarded,false);}
 {Program p;p.stack(16,16);check("unguarded-write",p,{I(BPF_ST|BPF_B|BPF_MEM,1,0,0,7),mov(0,0),exit_()},false);}
 {Program p;p.stack(16,16);auto body=guarded;body[1].off=1;check("one-byte-overrun",p,body,false);}
 {Program p(true,true);p.stack(16,16);check("readonly-write",p,guarded,false);}
 {Program p(true,false,false,true);p.stack(16,16);check("signed-count",p,guarded,false);}
 {Program p;p.stack(16,1<<29);check("size-limit",p,guarded,false);}
 {Program p;p.code={copy(3,1)};p.stack(16,16);p.code.back()=I(BPF_LDX|BPF_DW|BPF_MEM,2,3);check("unbounded-count",p,guarded,false);}
 {Program p;p.stack(16,16);check("alias-delta-overrun",p,{jump(BPF_JLT,2,8,5),copy(4,2),copy(5,2),
   I(BPF_ALU64|BPF_SUB|BPF_K,5,0,0,8),jump(BPF_JLT,5,8,1),
   I(BPF_ST|BPF_B|BPF_MEM,1,0,16,7),copy(0,4),exit_()},false);}
 {Program p;p.stack(16,16);check("alu32-width",p,{jump(BPF_JLT,2,8,5),
   I(BPF_LD|BPF_DW|BPF_IMM,3,0,0,0),I(0,0,0,0,1),I(BPF_ALU|BPF_ADD|BPF_X,2,3),
   jump(BPF_JLT,2,16,1),I(BPF_ST|BPF_DW|BPF_MEM,1,0,8,7),mov(0,0),exit_()},false);}
 {Program p;p.stack(16,16);check("guarded-cursor",p,{jump(BPF_JLT,2,16,3),
   I(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,8),I(BPF_ALU64|BPF_SUB|BPF_K,2,0,0,8),
   I(BPF_ST|BPF_DW|BPF_MEM,1,0,0,7),mov(0,0),exit_()},false);}
 {Program p(true,true);p.stack(16,16);check("readonly-read",p,{jump(BPF_JEQ,2,0,1),
   I(BPF_LDX|BPF_B|BPF_MEM,0,1),mov(0,0),exit_()},false);}
 {Program p(false,false,true);p.code={mov(1,4096)};
  check("user-address-value",p,{copy(0,1),exit_()},true);}
 {Program p(false,false,true);p.code={mov(1,4096)};
  check("user-address-read",p,{I(BPF_LDX|BPF_B|BPF_MEM,0,1),exit_()},false);}
 {Program p(false,false,true);p.code={I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_get_current_task_btf),copy(1,0)};
  check("kernel-pointer-address",p,{copy(0,1),exit_()},false);}
 {Program p;p.code={I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_get_current_task_btf),copy(1,0),mov(2,8)};
  check("typed-write-erasure",p,guarded,false);}
 {Program p;p.stack(16,16);check("opaque-boundary",p,{copy(0,2),exit_()},true);}
 btf *image=btf__load_vmlinux_btf();int service=btf__find_by_name_kind(image,"bpf_ebpfos_x86_fault_rep_movsb",BTF_KIND_FUNC);
 int cast_service=btf__find_by_name_kind(image,"bpf_rdonly_cast",BTF_KIND_FUNC);
 int task_type=btf__find_by_name_kind(image,"task_struct",BTF_KIND_STRUCT);btf__free(image);
 if(service<=0 || cast_service<=0 || task_type<=0)return 2;
 {Program p(true,true);p.code={I(BPF_JMP|BPF_CALL,0,0,0,BPF_FUNC_get_current_task_btf),copy(1,0),mov(2,task_type),
  I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,cast_service),copy(1,0),mov(2,8)};
  check("untrusted-readonly-buffer",p,{mov(0,0),exit_()},false);}
 {Program p;p.stack(16,16);p.code.push_back(copy(3,1));p.code.push_back(copy(4,2));p.code.push_back(mov(1,0));
  p.code.push_back(I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,service));
  p.code.push_back(mov(1,0));p.code.push_back(mov(2,0));check("service-null-nonzero",p,{mov(0,0),exit_()},false);}
 {Program p;p.code={mov(1,0),mov(2,0),mov(3,0),mov(4,0),
  I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,service),mov(1,0),mov(2,0)};
  check("service-null-zero",p,{mov(0,0),exit_()},true);}
 auto bulk=std::vector<bpf_insn>{copy(4,3),copy(3,2),copy(2,4),
  I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,service),exit_()};
 auto buffers=[&](Program &p){p.stack(32,16);p.code.pop_back();p.code.push_back(copy(2,10));
  p.code.push_back(I(BPF_ALU64|BPF_ADD|BPF_K,2,0,0,-16));p.code.push_back(mov(3,16));};
 {Program p(true,false,false,false,false,true);buffers(p);check("bulk-forward",p,bulk,true);}
 {Program p(true,false,false,false,false,true);buffers(p);auto body=bulk;
  body.insert(body.begin(),I(BPF_ALU64|BPF_ADD|BPF_K,3,0,0,1));
  body.insert(body.begin(),jump(BPF_JGT,3,64,body.size()));body.push_back(mov(0,0));body.push_back(exit_());
  check("bulk-count-expanded",p,body,false);}
 {Program p(true,false,false,false,false,true);buffers(p);auto body=bulk;
  body.insert(body.begin(),I(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,1));
  body.insert(body.begin(),jump(BPF_JEQ,1,0,body.size()));body.push_back(mov(0,0));body.push_back(exit_());
  check("bulk-pointer-advanced",p,body,false);}
 {Program p(true,false,false,false,false,true);buffers(p);auto body=bulk;
  body.insert(body.begin(),I(BPF_ALU64|BPF_XOR|BPF_K,3,0,0,7));check("bulk-count-transformed",p,body,false);}
 int stos=0;
 {btf *types=btf__load_vmlinux_btf();stos=btf__find_by_name_kind(types,"bpf_ebpfos_kop_buffer_stosb",BTF_KIND_FUNC);btf__free(types);}
 if(stos>0) {
  auto window=[&](int offset,int count) {
   uint64_t payload=uint64_t(stos)<<8;
   return std::vector<bpf_insn>{mov(3,offset),mov(4,count),mov(5,89),
    I(BPF_ALU64|BPF_MOV|BPF_K,payload&15,BPF_PSEUDO_KOP_SIDECAR,(payload>>4)&65535,payload>>20),
    I(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KOP_CALL,0,stos),exit_()};
  };
  {Program p;p.stack(16,16);check("window-forward",p,window(8,8),true);}
  {Program p;p.code={mov(1,0),mov(2,0)};check("window-zero-null",p,window(0,0),true);}
  {Program p;p.code={mov(1,0),mov(2,1)};check("window-null-nonzero",p,window(0,0),false);}
  {Program p;p.stack(8,16);check("window-caller-extent",p,window(0,1),false);}
  {Program p(true,true);p.stack(16,16);check("window-readonly",p,window(8,8),false);}
  {Program p;p.stack(16,16);auto body=window(0,1);
   body.insert(body.begin(),I(BPF_ALU64|BPF_ADD|BPF_K,2,0,0,1));check("window-transformed-size",p,body,false);}
  for(bool partial:{false,true}) {
   Program p;p.stack(16,16);
   if(partial)p.code.erase(p.code.begin()+1);
   else p.code.erase(p.code.begin(),p.code.begin()+2);
   p.finish(window(8,8),false,{I(BPF_LDX|BPF_B|BPF_MEM,0,10,-16)});
   // CAP_PERFMON permits uninitialized stack reads in stock Linux. These
   // admissions calibrate that privilege policy; they are never executed.
   int fd=p.load(partial?"window-partial-uninitialized-prefix":"window-uninitialized-prefix",-1,0,true);
   failures+=fd<0;if(fd>=0)close(fd);
  }
  {Program p;p.code={I(BPF_LDX|BPF_B|BPF_MEM,0,10,-16),mov(1,0),mov(2,0)};
   p.finish({mov(0,0),exit_()});
   int fd=p.load("privileged-direct-uninitialized-baseline",-1,0,true);failures+=fd<0;if(fd>=0)close(fd);}
  // Executed admitted controls check the full caller buffer and the result,
  // including wraparound/out-of-span windows. No rejected program executes.
  for(auto item:{std::pair<int,int>{0,16},{8,8},{16,0},{17,0},{16,1},{-1,1},{0,-1}}) {
   int offset=item.first,count=item.second;
   bool valid=offset>=0 && offset<=16 && count>=0 && count<=16-offset;
   Program p;p.stack(16,16);std::vector<bpf_insn> after;
   after.push_back(jump(BPF_JNE,0,valid?0:-1,0));
   for(int i=0;i<16;++i) {
    after.push_back(I(BPF_LDX|BPF_B|BPF_MEM,0,10,-16+i));
    after.push_back(jump(BPF_JNE,0,valid && i>=offset && i-offset<count?89:0,0));
   }
   after.push_back(mov(0,0));after.push_back(exit_());unsigned failure=after.size();after.push_back(mov(0,1));
   for(unsigned i=0;i<failure;++i)if(after[i].code==(BPF_JMP|BPF_JNE|BPF_K))after[i].off=failure-i-1;
   p.finish(window(offset,count),false,after);
   std::string name="window-execute-"+std::to_string(offset)+"-"+std::to_string(count);
   int fd=p.load(name.c_str(),-1,0,true);bool passed=false;
   if(fd>=0) {LIBBPF_OPTS(bpf_test_run_opts,run);int rc=bpf_prog_test_run_opts(fd,&run);passed=!rc && !run.retval;close(fd);}
   failures+=!passed;printf("WINDOW_EXEC offset=%d count=%d valid=%d passed=%d executed=%d\n",offset,count,valid,passed,fd>=0);
  }
 }
 {Program target(false,false,false,false,true);target.stack(8,16);target.finish({mov(0,0),exit_()},true);
  int fd=target.load("freplace-target",-1,0,true,true);if(fd<0)++failures;
  else {Program replacement(true,false,false,false,true);replacement.stack(8,16);
   replacement.finish({jump(BPF_JLT,2,16,1),I(BPF_ST|BPF_B|BPF_MEM,1,0,8,7),mov(0,0),exit_()});
   int other=replacement.load("freplace-precondition",fd,target.callee,false);
   failures+=other>=0 || other==-2;if(other>=0)close(other);close(fd);}}
 printf("BUFFER_COMPLETE failures=%u\n",failures);return failures?1:0;
}
