// SPDX-License-Identifier: GPL-2.0-only
#include "source_call_field_writes.h"
#include "llvm/Analysis/AssumptionCache.h"
#include "llvm/Analysis/BasicAliasAnalysis.h"
#include "llvm/Analysis/TargetLibraryInfo.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/TargetParser/Triple.h"
#include <iostream>
#include <string>
#include <vector>
using namespace llvm;
static bool query(Function &function,Value *field,CallBase &call) {
  auto &layout=function.getParent()->getDataLayout();DominatorTree dominance(function);
  TargetLibraryInfoImpl implementation(Triple(function.getParent()->getTargetTriple()));
  TargetLibraryInfo library(implementation);AssumptionCache assumptions(function);
  BasicAAResult basic(layout,function,library,assumptions,&dominance);
  AAResults aliases(library);aliases.addAAResult(basic);
  return ebpfos::sourceCallMayWriteField(call,MemoryLocation(field,LocationSize::precise(8)),aliases,layout);
}
int main(int argc,char **argv) {
  bool previous=argc==2 && StringRef(argv[1])=="--before";
  if(argc==4) {
    LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(argv[1],diagnostic,context);
    if(!module){diagnostic.print(argv[1],errs());return 2;}
    Function *function=module->getFunction(argv[2]);int64_t wanted=0;
    if(!function || function->isDeclaration() || StringRef(argv[3]).getAsInteger(10,wanted))return 2;
    Value *field=nullptr;
    for(Instruction &instruction:instructions(*function)) {
      Value *pointer=nullptr;
      if(auto *load=dyn_cast<LoadInst>(&instruction);load && load->getType()->isPointerTy())pointer=load->getPointerOperand();
      if(auto *store=dyn_cast<StoreInst>(&instruction);store && store->getValueOperand()->getType()->isPointerTy())pointer=store->getPointerOperand();
      auto address=ebpfos::sourceFieldAddress(pointer,module->getDataLayout());
      if(address.root && address.exact && address.offset==wanted)field=pointer;
    }
    if(!field)return 3;
    unsigned ordinal=0;
    for(Instruction &instruction:instructions(*function)) {
      if(auto *call=dyn_cast<CallBase>(&instruction);call && !isa<DbgInfoIntrinsic>(call))
        std::cout<<function->getName().str()<<','<<ordinal<<','
          <<(call->getCalledFunction() ? call->getCalledFunction()->getName().str() : "indirect")<<','
          <<query(*function,field,*call)<<'\n';
      ++ordinal;
    }
    return 0;
  }
  struct Case {const char *name,*body;bool modifies;const char *before="";bool alias=true,guard=true,nonnull=false,loop=false;};
  const char *load="%slot=getelementptr i8,ptr %object,i64 0\n%p=load ptr,ptr %slot\n";
  const char *scan="br label %loop\nloop:\n%cursor=phi ptr [%p,%entry],[%next,%loop]\n%i=phi i64 [0,%entry],[%j,%loop]\nstore i32 7,ptr %cursor\n%next=getelementptr inbounds i8,ptr %cursor,i64 32\n%j=add i64 %i,1\n%more=icmp ult i64 %j,%n\nbr i1 %more,label %loop,label %exit\nexit:\nret void";
  std::vector<Case> cases={
    {"child_fixed", "store i64 7,ptr %p\nret void",false},
    {"child_cursor",scan,false},
    {"parent_neighbor","%q=getelementptr i8,ptr %object,i64 16\nstore i64 9,ptr %q\nstore i64 7,ptr %p\nret void",false},
    {"slot_overwrite","store ptr null,ptr %slot\nstore i64 7,ptr %p\nret void",true},
    {"slot_partial","store i32 0,ptr %slot\nstore i64 7,ptr %p\nret void",true},
    {"parent_target","%q=getelementptr i8,ptr %object,i64 8\nstore i64 0,ptr %q\nret void",true},
    {"opaque_after_store","store i64 7,ptr %p\nret void",true,"call void @opaque(ptr %object)\n"},
    {"readnone_after_store","store i64 7,ptr %p\nret void",true,"call void @readnone_writer(ptr %object)\n"},
    {"readonly_after_store","store i64 7,ptr %p\nret void",true,"call void @readonly_writer(ptr %object)\n"},
    {"defined_readnone_after_store","store i64 7,ptr %p\nret void",true,"call void @defined_writer(ptr %object)\n"},
    {"partial_before_call","store i64 7,ptr %p\nret void",true,"store i32 0,ptr %slot\n"},
    {"lifetime_before_call","store i64 7,ptr %p\nret void",true,"call void @llvm.lifetime.end.p0(i64 8,ptr %slot)\n"},
    {"volatile_before_call","store i64 7,ptr %p\nret void",true,"store volatile ptr %child,ptr %slot\n"},
    {"atomic_before_call","store i64 7,ptr %p\nret void",true,"store atomic ptr %child,ptr %slot seq_cst,align 8\n"},
    {"opaque_child","store i64 7,ptr %p\nret void",true,"",false},
    {"unguarded_child","store i64 7,ptr %p\nret void",true,"",true,false},
    {"optimization_nonnull_only","store i64 7,ptr %p\nret void",true,"",true,false,true},
    {"nested_opaque","call void @opaque(ptr %p)\nret void",true},
    {"loaded_grandchild","%q=load ptr,ptr %p\nstore i64 7,ptr %q\nret void",true},
    {"store_reload_parent","store ptr %object,ptr %p\n%q=load ptr,ptr %p\n%target=getelementptr i8,ptr %q,i64 8\nstore i64 7,ptr %target\nret void",true},
    {"volatile_child_load","store i64 7,ptr %p\nret void",true},
    {"atomic_child_load","store i64 7,ptr %p\nret void",true},
    {"reentered_allocation","store i64 7,ptr %p\nret void",true,"",true,true,false,true},
    {"integer_slot_value","store i64 7,ptr %p\nret void",true,"store i64 23,ptr %slot\n"},
    {"poison_slot_value","store i64 7,ptr %p\nret void",true,"store ptr poison,ptr %slot\n"},
  };
  unsigned errors=0;
  for (const Case &test:cases) {
    std::string ir="target datalayout=\"e-m:e-p:64:64-i64:64-n8:16:32:64-S128\"\n";
    ir+="declare ";if(test.alias)ir+="noalias ";if(test.nonnull)ir+="nonnull ";
    ir+="ptr @allocate()\ndeclare void @opaque(ptr)\ndeclare void @llvm.lifetime.end.p0(i64,ptr)\n";
    ir+="declare void @readnone_writer(ptr) memory(none)\ndeclare void @readonly_writer(ptr) memory(read)\n"
      "define internal void @defined_writer(ptr %p) memory(none) {store ptr null,ptr %p\nret void}\n";
    ir+="define internal void @callee(ptr %object,i64 %n) null_pointer_is_valid {\nentry:\n";
    std::string prefix=load;
    if(StringRef(test.name)=="volatile_child_load")prefix.replace(prefix.find("load ptr"),8,"load volatile ptr");
    if(StringRef(test.name)=="atomic_child_load")prefix.replace(prefix.find("load ptr,ptr %slot"),18,"load atomic ptr,ptr %slot seq_cst,align 8");
    ir+=prefix;ir+=test.body;ir+="\n}\ndefine void @caller(ptr %object,ptr %value,i64 %n) null_pointer_is_valid {\nentry:\n";
    if(test.loop)ir+="br label %again\nagain:\n";
    ir+="%child=call ptr @allocate()\n%field=getelementptr i8,ptr %object,i64 8\nstore ptr %value,ptr %field\n";
    if(test.guard)ir+="%nonzero=icmp ne ptr %child,null\nbr i1 %nonzero,label %work,label %done\nwork:\n";
    ir+="%slot=getelementptr i8,ptr %object,i64 0\nstore ptr %child,ptr %slot\n";
    ir+=test.before;ir+="call void @callee(ptr %object,i64 %n)\n";
    if(test.loop)ir+="br i1 false,label %again,label %done\n";
    else ir+="br label %done\n";
    ir+="done:\nret void\n}\n";
    LLVMContext context;SMDiagnostic diagnostic;auto module=parseAssemblyString(ir,diagnostic,context);
    if (!module || verifyModule(*module,&errs())) {if(!module)diagnostic.print(test.name,errs());return 2;}
    Function &caller=*module->getFunction("caller");CallBase *call=nullptr;Value *field=nullptr;
    for(Instruction &instruction:instructions(caller)) {
      if(instruction.getName()=="field")field=&instruction;
      if(auto *site=dyn_cast<CallBase>(&instruction);site && site->getCalledFunction()==module->getFunction("callee"))call=site;
    }
    std::string before,after;raw_string_ostream original(before),current(after);
    module->print(original,nullptr);original.flush();bool modifies=query(caller,field,*call);
    module->print(current,nullptr);current.flush();
    bool expected=test.modifies;
    if(previous && (StringRef(test.name)=="readnone_after_store" ||
        StringRef(test.name)=="readonly_after_store" ||
        StringRef(test.name)=="defined_readnone_after_store"))expected=false;
    bool pass=modifies==expected && before==after;
    std::cout<<test.name<<','<<modifies<<','<<pass<<'\n';errors+=!pass;
  }
  std::cout<<"COMPLETED,"<<cases.size()<<",errors,"<<errors<<'\n';return errors ? 1 : 0;
}
