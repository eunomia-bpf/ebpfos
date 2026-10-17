// SPDX-License-Identifier: GPL-2.0-only
#include "source_call_field_writes.h"
#include "pointer_field_postconditions.h"
#include "llvm/Analysis/AssumptionCache.h"
#include "llvm/Analysis/BasicAliasAnalysis.h"
#include "llvm/Analysis/TargetLibraryInfo.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/TargetParser/Triple.h"
#include <iostream>

static bool query(llvm::Function &function,llvm::Value *field,llvm::CallBase &call) {
  using namespace llvm;
  auto &layout=function.getParent()->getDataLayout();DominatorTree dominance(function);
  TargetLibraryInfoImpl implementation(Triple(function.getParent()->getTargetTriple()));
  TargetLibraryInfo library(implementation);AssumptionCache assumptions(function);
  BasicAAResult basic(layout,function,library,assumptions,&dominance);
  AAResults aliases(library);aliases.addAAResult(basic);
  return ebpfos::sourceCallMayWriteField(call,MemoryLocation(field,LocationSize::precise(8)),aliases,layout);
}
int main(int argc,char **argv) {
  using namespace llvm;
  if (argc==3) {
    LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
    if (!module) {error.print(argv[1],errs());return 2;}
    Function *function=module->getFunction(argv[2]);if (!function || function->isDeclaration())return 2;
    Value *field=nullptr;
    for (Instruction &instruction:instructions(*function)) {
      Value *pointer=nullptr;
      if (auto *load=dyn_cast<LoadInst>(&instruction);load && load->getType()->isPointerTy())pointer=load->getPointerOperand();
      if (auto *store=dyn_cast<StoreInst>(&instruction);store && store->getValueOperand()->getType()->isPointerTy())pointer=store->getPointerOperand();
      if (!pointer)continue;
      APInt offset(64,0);
      pointer->stripAndAccumulateConstantOffsets(module->getDataLayout(),offset,true);
      if (offset==80)field=pointer;
    }
    Instruction *temporary=nullptr;
    if (!field && function->arg_size() && function->getArg(0)->getType()->isPointerTy()) {
      temporary=GetElementPtrInst::Create(Type::getInt8Ty(context),function->getArg(0),
          {ConstantInt::get(Type::getInt64Ty(context),80)},"query_field",
          &*function->getEntryBlock().getFirstInsertionPt());
      field=temporary;
    }
    if (!field)return 3;
    unsigned ordinal=0;
    for (Instruction &instruction:instructions(*function)) {
      if (auto *call=dyn_cast<CallBase>(&instruction);call && !isa<DbgInfoIntrinsic>(call)) {
        std::cout<<function->getName().str()<<','<<ordinal<<','
          <<(call->getCalledFunction() ? call->getCalledFunction()->getName().str() : "indirect")<<','
          <<query(*function,field,*call)<<'\n';
      }
      ++ordinal;
    }
    if (temporary)temporary->eraseFromParent();
    return 0;
  }
  struct Case {const char *name,*body,*extra;bool modifies;};
  const Case cases[]={
    {"same_field","%p=getelementptr i8,ptr %object,i64 8\nstore ptr null,ptr %p","",true},
    {"marker","%p=getelementptr i8,ptr %object,i64 16\nstore i64 7,ptr %p","",false},
    {"before","store i64 7,ptr %object","",false},
    {"partial_overlap","%p=getelementptr i8,ptr %object,i64 15\nstore i16 0,ptr %p","",true},
    {"adjacent","%p=getelementptr i8,ptr %object,i64 16\nstore i8 0,ptr %p","",false},
    {"crossing_before","%p=getelementptr i8,ptr %object,i64 7\nstore i16 0,ptr %p","",true},
    {"variable_offset","%p=getelementptr i8,ptr %object,i64 %n\nstore i64 7,ptr %p","",true},
    {"loaded_child","%p=load ptr,ptr %object\nstore i64 7,ptr %p","",true},
    {"private_local","%local=alloca i64\nstore i64 7,ptr %local","",false},
    {"private_oob","%local=alloca i64\n%p=getelementptr i8,ptr %local,i64 8\nstore i64 7,ptr %p","",true},
    {"private_variable","%local=alloca i64\n%p=getelementptr i8,ptr %local,i64 %n\nstore i64 7,ptr %p","",true},
    {"opaque","call void @opaque(ptr %object)","declare void @opaque(ptr)\n",true},
    {"readonly","call void @opaque(ptr %object)","declare void @opaque(ptr) memory(read)\n",true},
    {"readonly_asm","call void asm sideeffect \"\",\"r\"(ptr %object) memory(none)","",false},
    {"volatile_neighbor","%p=getelementptr i8,ptr %object,i64 16\nstore volatile i64 7,ptr %p","",true},
    {"atomic_neighbor","%p=getelementptr i8,ptr %object,i64 16\nstore atomic i64 7,ptr %p seq_cst,align 8","",true},
    {"atomic_read","%x=load atomic i64,ptr %object seq_cst,align 8","",true},
    {"fence","fence seq_cst","",true},
    {"nested_neighbor","%p=getelementptr i8,ptr %object,i64 16\ncall void @leaf(ptr %p)","define internal void @leaf(ptr %p) {store i64 7,ptr %p\nret void}\n",false},
    {"nested_overlap","%p=getelementptr i8,ptr %object,i64 8\ncall void @leaf(ptr %p)","define internal void @leaf(ptr %p) {store ptr null,ptr %p\nret void}\n",true},
    {"nested_private","%local=alloca i64\ncall void @leaf(ptr %local)","define internal void @leaf(ptr %p) {store i64 7,ptr %p\nret void}\n",false},
    {"nested_private_oob","%local=alloca i64\ncall void @leaf(ptr %local)","define internal void @leaf(ptr %p) {%q=getelementptr i8,ptr %p,i64 8\nstore i64 7,ptr %q\nret void}\n",true},
    {"recursive","call void @leaf(ptr %object)","define internal void @leaf(ptr %p) {call void @leaf(ptr %p)\nret void}\n",true},
    {"zero_memset","call void @llvm.memset.p0.i64(ptr %object,i8 0,i64 0,i1 false)","declare void @llvm.memset.p0.i64(ptr,i8,i64,i1)\n",false},
    {"marker_memset","%p=getelementptr i8,ptr %object,i64 16\ncall void @llvm.memset.p0.i64(ptr %p,i8 0,i64 8,i1 false)","declare void @llvm.memset.p0.i64(ptr,i8,i64,i1)\n",false},
    {"overlap_memset","call void @llvm.memset.p0.i64(ptr %object,i8 0,i64 16,i1 false)","declare void @llvm.memset.p0.i64(ptr,i8,i64,i1)\n",true},
    {"variable_memset","call void @llvm.memset.p0.i64(ptr %object,i8 0,i64 %n,i1 false)","declare void @llvm.memset.p0.i64(ptr,i8,i64,i1)\n",true},
    {"opaque_producer","%p=call ptr @raw()\nstore i64 7,ptr %p","declare noalias ptr @raw()\n",true},
    {"global_alias","store i64 7,ptr @data","@data=internal global i64 0\n",true},
    {"huge_offset","%p=getelementptr i8,ptr %object,i64 9223372036854775807\nstore i64 7,ptr %p","",true},
    {"huge_target","%p=getelementptr i8,ptr %object,i64 -9223372036854775808\nstore i64 7,ptr %p","",true},
    {"local_lifetime","%local=alloca i64\ncall void @llvm.lifetime.start.p0(i64 8,ptr %local)\nstore i64 7,ptr %local\ncall void @llvm.lifetime.end.p0(i64 8,ptr %local)","declare void @llvm.lifetime.start.p0(i64 immarg,ptr nocapture)\ndeclare void @llvm.lifetime.end.p0(i64 immarg,ptr nocapture)\n",false},
    {"field_lifetime","call void @llvm.lifetime.end.p0(i64 16,ptr %object)","declare void @llvm.lifetime.end.p0(i64 immarg,ptr nocapture)\n",true},
    {"unknown_lifetime","call void @llvm.lifetime.end.p0(i64 -1,ptr %object)","declare void @llvm.lifetime.end.p0(i64 immarg,ptr nocapture)\n",true},
    {"callee_noalias","call void @leaf(ptr %object,ptr %object)","define internal void @leaf(ptr noalias %p,ptr noalias %q) {%field=getelementptr i8,ptr %q,i64 8\nstore ptr null,ptr %field\nret void}\n",true},
    {"narrow_index_layout","%p=getelementptr i8,ptr %object,i64 16\nstore i64 7,ptr %p","",true},
  };
  unsigned failures=0;
  for (auto &test:cases) {
    LLVMContext context;SMDiagnostic error;
    std::string ir="target datalayout=\"e-m:e-p:64:64-i64:64-n8:16:32:64-S128\"\n";
    if (StringRef(test.name)=="narrow_index_layout")
      ir="target datalayout=\"e-m:e-p:64:64:64:32-i64:64-n8:16:32:64-S128\"\n";
    ir+=test.extra;ir+="define internal void @callee(ptr %object,i64 %n) {\n";
    ir+=test.body;ir+="\nret void\n}\ndefine void @caller(ptr %object,ptr %value,i64 %n) {\n"
      "%field=getelementptr i8,ptr %object,i64 8\nstore ptr %value,ptr %field\n"
      "call void @callee(ptr %object,i64 %n)\nret void\n}\n";
    if (StringRef(test.name)=="huge_target") {
      auto position=ir.find("%field=getelementptr i8,ptr %object,i64 8");
      ir.replace(position,std::string("%field=getelementptr i8,ptr %object,i64 8").size(),
        "%field=getelementptr i8,ptr %object,i64 9223372036854775807");
    }
    auto module=parseAssemblyString(ir,error,context);
    if (!module) {error.print(test.name,errs());return 2;}
    Function &function=*module->getFunction("caller");CallBase *call=nullptr;StoreInst *store=nullptr;
    for (Instruction &instruction:instructions(function)) {
      if (auto *c=dyn_cast<CallBase>(&instruction))call=c;
      if (auto *s=dyn_cast<StoreInst>(&instruction))store=s;
    }
    bool observed=query(function,store->getPointerOperand(),*call);
    DominatorTree dominance(function);
    auto summary=ebpfos::pointerFieldResult(*store,dominance);
    bool passed=observed==test.modifies &&
      (summary.value==function.getArg(1))==!test.modifies;
    std::cout<<test.name<<','<<observed<<','<<passed<<'\n';failures+=!passed;
  }
  std::cout<<"COMPLETED,"<<std::size(cases)<<",errors,"<<failures<<'\n';
  return failures ? 1 : 0;
}
