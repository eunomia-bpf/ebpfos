// SPDX-License-Identifier: GPL-2.0-only
// Cross-block preservation names bitfields, never a new pointer capability.
#include "bitfield_writes.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/LLVMContext.h"
#include "llvm/Support/SourceMgr.h"
#include <cstdio>
int main() {
  using namespace llvm;
  btf *types=btf__new_empty();unsigned byte=btf__add_int(types,"unsigned char",1,BTF_INT_CHAR);
  unsigned record=btf__add_struct(types,"record",1);
  btf__add_field(types,"a",byte,0,1);btf__add_field(types,"b",byte,1,2);btf__add_field(types,"c",byte,3,5);
  const std::string load="%old=load i8,ptr %r\n";
  const std::string mask="%keep=and i8 %old,-7\n%bits=and i8 %n,6\n%v=or i8 %keep,%bits\nstore i8 %v,ptr %r\nret void\n";
  struct Case {const char *name;std::string body;bool accepted;};
  std::vector<Case> cases={
    {"edge",load+"br label %write\nwrite:\n"+mask,true},
    {"guard",load+"%go=icmp ne i64 %x,0\nbr i1 %go,label %write,label %exit\nexit: ret void\nwrite:\n"+mask,true},
    {"diamond",load+"%go=icmp ne i64 %x,0\nbr i1 %go,label %left,label %right\nleft: br label %write\nright: br label %write\nwrite:\n"+mask,true},
    {"nested",load+"%go=icmp ne i64 %x,0\nbr i1 %go,label %inner,label %exit\ninner: %again=icmp ne i8 %old,0\nbr i1 %again,label %write,label %exit\nexit: ret void\nwrite:\n"+mask,true},
    {"readonly-call",load+"call void @readonly(ptr %p)\nbr label %write\nwrite:\n"+mask,true},
    {"switch",load+"switch i8 %n,label %one [i8 1,label %two i8 2,label %three]\none: br label %write\ntwo: br label %write\nthree: br label %write\nwrite:\n"+mask,true},
    {"fresh-loop-load","br label %loop\nloop:\n"+load+"%go=icmp ne i8 %old,0\nbr i1 %go,label %loop,label %write\nwrite:\n"+mask,true},
    {"branch-clobber",load+"%go=icmp ne i64 %x,0\nbr i1 %go,label %left,label %right\nleft: call void @opaque(ptr %p)\nbr label %write\nright: br label %write\nwrite:\n"+mask,false},
    {"alias-store",load+"store i8 0,ptr %p\nbr label %write\nwrite:\n"+mask,false},
    {"separate-loads","%go=icmp ne i64 %x,0\nbr i1 %go,label %left,label %right\nleft: %a=load i8,ptr %r\nbr label %write\nright: %b=load i8,ptr %r\nbr label %write\nwrite: %old=phi i8 [%a,%left],[%b,%right]\n"+mask,false},
    {"loop-without-fresh-load",load+"br label %loop\nloop: %go=icmp ne i64 %x,0\nbr i1 %go,label %loop,label %write\nwrite:\n"+mask,false},
    {"volatile",std::string("%old=load volatile i8,ptr %r\n")+"br label %write\nwrite:\n"+mask,false},
    {"atomic",std::string("%old=load atomic i8,ptr %r seq_cst,align 1\n")+"br label %write\nwrite:\n"+mask,false},
    {"wrong-pointer","%old=load i8,ptr %p\nbr label %write\nwrite:\n"+mask,false},
    {"partial-field",load+"br label %write\nwrite: %v=and i8 %old,-3\nstore i8 %v,ptr %r\nret void\n",false},
  };
  std::puts("case,expected,accepted");
  for(auto &test:cases) {
    LLVMContext context;SMDiagnostic error;
    auto module=parseAssemblyString("target datalayout=\"e-p:64:64-i64:64-n8:16:32:64\"\ndeclare void @readonly(ptr) memory(read)\ndeclare void @opaque(ptr)\ndefine void @write(ptr %r,i64 %x,ptr %p){\nentry: %n=trunc i64 %x to i8\n"+test.body+"}\n",error,context);
    if(!module){error.print(test.name,errs());return 2;}
    StoreInst *store=nullptr;
    for(auto &block:*module->getFunction("write"))for(auto &instruction:block)
      if(auto *candidate=dyn_cast<StoreInst>(&instruction))store=candidate;
    auto proof=source_writes::maskedBitFields(types,record,0,*store);
    bool accepted=bool(proof);
    if(accepted && (proof->size()!=1 || proof->front().name!="b" ||
        proof->front().offset!=1 || proof->front().width!=2))return 3;
    std::printf("%s,%d,%d\n",test.name,test.accepted,accepted);
    if(accepted!=test.accepted)return 4;
  }
  btf__free(types);return 0;
}
