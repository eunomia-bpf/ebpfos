// SPDX-License-Identifier: GPL-2.0-only
// Load-only controls for checked, read-only, untrusted non-NULL globals.
// No program in this matrix is executed.
#include <bpf/btf.h>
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

static bpf_insn insn(unsigned code, unsigned dst=0, unsigned src=0,
                     int offset=0, int immediate=0) {
 bpf_insn result={}; result.code=code; result.dst_reg=dst; result.src_reg=src;
 result.off=offset; result.imm=immediate; return result;
}
static bpf_insn constant(unsigned dst,int value) {return insn(BPF_ALU64|BPF_MOV|BPF_K,dst,0,0,value);}
static bpf_insn copy(unsigned dst,unsigned src) {return insn(BPF_ALU64|BPF_MOV|BPF_X,dst,src);}
static bpf_insn done() {return insn(BPF_JMP|BPF_EXIT);}
static bpf_insn helper(int id) {return insn(BPF_JMP|BPF_CALL,0,0,0,id);}
static int field(btf *native,int type,const char *name) {
 const btf_type *record=btf__type_by_id(native,type);
 if(!record || !btf_is_struct(record))return -1;
 for(unsigned i=0;i<btf_vlen(record);++i)
  if(!strcmp(btf__name_by_offset(native,btf_members(record)[i].name_off),name))
   return btf_member_bit_offset(record,i)/8;
 return -1;
}

struct Program {
 btf *types; unsigned entry,callee,start=0,outer=0,outer_start=0; std::vector<bpf_insn> code;
 Program(unsigned task_size,bool typed,bool nonnull,const char *space=nullptr,
         bool nullable=false,bool callback=false,const char *object_name="task_struct") {
  types=btf__new_empty(); int integer=btf__add_int(types,"int",4,BTF_INT_SIGNED);
  int word=btf__add_int(types,"word",8,0),voidptr=btf__add_ptr(types,0);
  int object=btf__add_struct(types,object_name,task_size);
  int target=typed?object:0;
  if(space)target=btf__add_type_tag(types,space,target);
  int parameter=btf__add_ptr(types,target);
  int proto=btf__add_func_proto(types,integer);btf__add_func_param(types,"ctx",voidptr);
  entry=btf__add_func(types,"control",BTF_FUNC_GLOBAL,proto);
  proto=btf__add_func_proto(types,integer);
  if(callback)btf__add_func_param(types,"index",word);
  btf__add_func_param(types,"object",parameter);
  callee=btf__add_func(types,"reader",BTF_FUNC_GLOBAL,proto);
  btf__add_decl_tag(types,"arg:untrusted",callee,callback?1:0);
  if(nonnull)btf__add_decl_tag(types,"arg:nonnull",callee,callback?1:0);
  if(nullable)btf__add_decl_tag(types,"arg:nullable",callee,callback?1:0);
 }
 ~Program(){btf__free(types);}
 void finish(const std::vector<bpf_insn> &body) {
  unsigned call=code.size();code.push_back(insn(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL));
  code.push_back(constant(0,0));code.push_back(done());start=code.size();
  code[call].imm=start-call-1;code.insert(code.end(),body.begin(),body.end());
 }
 int load(const char *name,bool expected,const char *message=nullptr,int target=-1,
          unsigned target_id=0) {
  if(btf__load_into_kernel(types)<0){printf("UNTRUSTED_NONNULL case=%s btf_error=1\n",name);return -2;}
  std::vector<bpf_func_info> functions={{0,entry}};
  if(outer)functions.push_back({outer_start,outer});
  functions.push_back({start,callee});
  std::vector<char> log(8<<20);bpf_attr attributes={};
  attributes.prog_type=target>=0?BPF_PROG_TYPE_EXT:BPF_PROG_TYPE_RAW_TRACEPOINT;
  attributes.prog_flags=target>=0?0:BPF_F_EBPFOS_COMPONENT;
  attributes.insns=(unsigned long)code.data();attributes.insn_cnt=code.size();
  attributes.license=(unsigned long)"GPL";attributes.prog_btf_fd=btf__fd(types);
  attributes.func_info=(unsigned long)functions.data();attributes.func_info_cnt=functions.size();
  attributes.func_info_rec_size=sizeof(functions[0]);
  if(target>=0) {
   functions.back().insn_off=0;attributes.func_info=(unsigned long)&functions.back();
   attributes.func_info_cnt=1;attributes.insns=(unsigned long)(code.data()+start);
   attributes.insn_cnt=code.size()-start;attributes.attach_prog_fd=target;
   attributes.attach_btf_id=target_id;
  }
  attributes.log_buf=(unsigned long)log.data();attributes.log_size=log.size();attributes.log_level=2;
  int fd=syscall(__NR_bpf,BPF_PROG_LOAD,&attributes,sizeof(attributes));int error=fd<0?errno:0;
  std::ofstream(std::string(name)+".verifier")<<log.data();
  bool matched=!message || (fd<0 && strstr(log.data(),message));
  printf("UNTRUSTED_NONNULL case=%s expected=%d admitted=%d errno=%d message=%d executed=0\n",
         name,expected,fd>=0,error,matched);
  if(!matched){if(fd>=0)close(fd);return -2;}
  return fd;
 }
};

int main() {
 btf *native=btf__load_vmlinux_btf();if(!native || libbpf_get_error(native))return 2;
 int task=btf__find_by_name_kind(native,"task_struct",BTF_KIND_STRUCT);
 int priority=field(native,task,"prio"),wakee=field(native,task,"last_wakee"),mm=field(native,task,"mm");
 int cast=btf__find_by_name_kind(native,"bpf_rdonly_cast",BTF_KIND_FUNC);
 const btf_type *record=btf__type_by_id(native,task);
 if(!record || priority<0 || wakee<0 || mm<0 || cast<=0)return 2;
 unsigned size=record->size,failures=0,cases=0;
 auto empty=std::vector<bpf_insn>{constant(0,0),done()};
 auto read=std::vector<bpf_insn>{insn(BPF_LDX|BPF_W|BPF_MEM,0,1,priority),done()};
 auto task_argument=std::vector<bpf_insn>{helper(BPF_FUNC_get_current_task_btf),copy(1,0)};
 auto check=[&](const char *name,Program &p,const std::vector<bpf_insn> &body,
                bool expected,const char *message=nullptr) {
  p.finish(body);int fd=p.load(name,expected,message);++cases;
  failures+=fd==-2 || (fd>=0)!=expected;if(fd>=0)close(fd);
 };
 for(bool typed:{false,true})for(int value:{0,7}) {
  Program p(size,typed,true);p.code={constant(1,value)};
  std::string name=std::string(typed?"typed":"primitive")+(value?"-scalar":"-null");
  check(name.c_str(),p,empty,false,"untrusted nonnull requires a non-NULL pointer");
 }
 {Program p(size,true,true);p.code=task_argument;check("typed-task",p,read,true);}
 {Program p(size,false,true);p.code=task_argument;
  check("primitive-task",p,{insn(BPF_LDX|BPF_B|BPF_MEM,0,1),done()},true);}
 {Program p(size,false,true);p.code={insn(BPF_ST|BPF_DW|BPF_MEM,10,0,-8),copy(1,10),
   insn(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,-8)};
  check("primitive-stack",p,{insn(BPF_LDX|BPF_B|BPF_MEM,0,1),done()},true);}
 {Program p(size,true,true);p.code={insn(BPF_ST|BPF_DW|BPF_MEM,10,0,-8),copy(1,10),
   insn(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,-8)};
  check("typed-stack",p,empty,false,"matching BTF pointee at offset zero");}
 for(bool guarded:{false,true}) {
  Program p(size,true,true);p.code=task_argument;
  p.code.push_back(insn(BPF_LDX|BPF_DW|BPF_MEM,1,1,wakee));
  if(guarded)p.code.push_back(insn(BPF_JMP|BPF_JEQ|BPF_K,1,0,1,0));
  check(guarded?"typed-field-guarded":"typed-field-nullable",p,read,guarded,
        guarded?nullptr:"untrusted nonnull requires a non-NULL pointer");
 }
 for(bool wrong_type:{false,true}) {
  Program p(size,true,true);p.code={helper(BPF_FUNC_get_current_task_btf),copy(6,0),
   insn(BPF_LDX|BPF_DW|BPF_MEM,1,6,wrong_type?mm:wakee),
   insn(BPF_JMP|BPF_JNE|BPF_K,1,0,1,0),copy(1,6)};
  check(wrong_type?"typed-selected-wrong-pointee":"typed-selected-fallback",p,read,!wrong_type,
        wrong_type?"matching BTF pointee at offset zero":nullptr);
 }
 {Program p(size,true,true);p.code=task_argument;
  p.code.push_back(insn(BPF_LDX|BPF_DW|BPF_MEM,1,1,mm));
  p.code.push_back(insn(BPF_JMP|BPF_JEQ|BPF_K,1,0,1,0));
  check("typed-wrong-pointee",p,empty,false);}
 {Program p(size,true,true,nullptr,false,false,"mm_struct");p.code=task_argument;
  check("typed-wrong-pointee-root",p,empty,false,"matching BTF pointee at offset zero");}
 {Program p(size,true,true);p.code=task_argument;
  p.code.push_back(insn(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,1));
  check("typed-interior",p,empty,false,"matching BTF pointee at offset zero");}
 for(const char *space:{"user","percpu"}) {
  Program p(size,true,true,space);p.code=task_argument;
  std::string name=std::string("typed-wrong-space-")+space;
  check(name.c_str(),p,empty,false,"incompatible address space");
 }
 {Program p(size,true,true);p.code=task_argument;
  check("typed-write",p,{insn(BPF_ST|BPF_W|BPF_MEM,1,0,priority,7),constant(0,0),done()},false);}
 {Program p(size,false,true);p.code={insn(BPF_ST|BPF_DW|BPF_MEM,10,0,-8),copy(1,10),
   insn(BPF_ALU64|BPF_ADD|BPF_K,1,0,0,-8)};
  check("primitive-write",p,{insn(BPF_ST|BPF_B|BPF_MEM,1,0,0,7),constant(0,0),done()},false);}
 {Program p(size,true,true);p.code=task_argument;
  check("typed-nullable-reload",p,{insn(BPF_LDX|BPF_DW|BPF_MEM,1,1,wakee),
   insn(BPF_LDX|BPF_W|BPF_MEM,0,1,priority),done()},false);}
 {Program p(size,true,true);p.code=task_argument;
  check("typed-guarded-reload",p,{insn(BPF_LDX|BPF_DW|BPF_MEM,1,1,wakee),
   insn(BPF_JMP|BPF_JEQ|BPF_K,1,0,1,0),insn(BPF_LDX|BPF_W|BPF_MEM,0,1,priority),
   constant(0,0),done()},true);}
 {Program p(size,true,true);p.code={helper(BPF_FUNC_get_current_task_btf),copy(1,0),constant(2,task),
   insn(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,cast),copy(1,0)};
  check("typed-untrusted-task",p,read,false,"probe-only provenance cannot establish nonnull");}
 {Program p(size,true,true);p.code={constant(1,0),constant(2,task),
   insn(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_KFUNC_CALL,0,cast),copy(1,0)};
  check("typed-null-cast",p,empty,false,"probe-only provenance cannot establish nonnull");}
 for(int value:{0,7}) {
  Program p(size,true,true);int proto=btf__type_by_id(p.types,p.callee)->type;
  p.outer=btf__add_func(p.types,"probe_reader",BTF_FUNC_GLOBAL,proto);
  btf__add_decl_tag(p.types,"arg:untrusted",p.outer,0);
  p.code={constant(1,value),insn(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL,0,2),constant(0,0),done()};
  p.outer_start=p.code.size();p.code.push_back(insn(BPF_JMP|BPF_CALL,0,BPF_PSEUDO_CALL,0,2));
  p.code.push_back(constant(0,0));p.code.push_back(done());p.start=p.code.size();
  p.code.insert(p.code.end(),empty.begin(),empty.end());
  const char *name=value?"old-probe-scalar-forward":"old-probe-null-forward";
  int fd=p.load(name,false,"probe-only provenance cannot establish nonnull");
  ++cases;failures+=fd==-2 || fd>=0;if(fd>=0)close(fd);
 }
 for(bool typed:{false,true})for(int value:{0,7}) {
  Program p(size,typed,false);p.code={constant(1,value)};
  std::string name=std::string("compat-")+(typed?"typed":"primitive")+(value?"-scalar":"-null");
  check(name.c_str(),p,empty,true);
 }
 {Program p(size,true,true,nullptr,true);p.code=task_argument;
  check("typed-contradictory-nullable",p,empty,false,"untrusted can only be combined with nonnull");}
 {Program p(size,false,true,nullptr,false,true);
  p.code={constant(1,1),insn(BPF_LD|BPF_DW|BPF_IMM,2,BPF_PSEUDO_FUNC),insn(0),
   constant(3,0),constant(4,0),helper(BPF_FUNC_loop),constant(0,0),done()};
  p.start=p.code.size();p.code[1].imm=p.start-2;p.code.insert(p.code.end(),empty.begin(),empty.end());
  int fd=p.load("callback-null-context",false,"callback function not static");
  ++cases;failures+=fd==-2 || fd>=0;if(fd>=0)close(fd);
 }
 {Program target(size,true,false);target.code=task_argument;target.finish(empty);
  int fd=target.load("freplace-target",true);++cases;failures+=fd<0;
  if(fd>=0) {
   Program replacement(size,true,true);replacement.code=task_argument;replacement.finish(empty);
   int other=replacement.load("freplace-nonnull",false,"untrusted nonnull is unsupported for freplace",fd,target.callee);
   ++cases;failures+=other==-2 || other>=0;if(other>=0)close(other);close(fd);
  }
 }
 btf__free(native);printf("UNTRUSTED_NONNULL_COMPLETE cases=%u failures=%u executed=0\n",cases,failures);
 return failures?1:0;
}
