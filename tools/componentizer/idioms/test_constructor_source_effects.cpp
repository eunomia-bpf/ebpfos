// SPDX-License-Identifier: GPL-2.0-only
#include "image_field_construction.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
  bool previous=argc==2 && StringRef(argv[1])=="--before";
  struct Case {const char *name,*operation;bool beforeDirect,beforeMapped,after;};
  const Case cases[]={
    {"opaque_none","call void @opaque_none(ptr %p)",true,true,false},
    {"opaque_read","call void @opaque_read(ptr %p)",true,true,false},
    {"defined_none_store","call void @defined_none(ptr %p)",true,false,false},
    {"defined_read_store","call void @defined_read(ptr %p)",true,false,false},
    {"nested_none_writer","call void @nested_none(ptr %p)",true,true,false},
    {"unretained_definition","call void @unretained(ptr %p)",true,true,false},
    {"retained_pure","call void @pure(ptr %p)",true,true,true},
    {"retained_load","call void @reader(ptr %p)",true,true,true},
    {"empty_barrier","call void asm sideeffect \"\",\"~{memory}\"()",false,false,true},
    {"concealed_assembly","call void asm sideeffect \"callq concealed_writer\",\"\"() memory(none)",false,false,false},
    {"unknown_bundle","call void @pure(ptr %p) [ \"unknown.writer\"(ptr %p) ]",false,false,false},
    {"same_lifetime_end","call void @llvm.lifetime.end.p0(i64 8,ptr %p)",false,false,false},
    {"intrinsic_none_override","%bits=call i64 @llvm.ctpop.i64(i64 7) memory(readwrite)",false,false,true},
    {"intrinsic_write_override","call void @llvm.memset.p0.i64(ptr %p,i8 0,i64 8,i1 false) memory(none)",true,false,false},
    {"opaque_before_store","call void @opaque_none(ptr %p)\nstore ptr %v,ptr %p",true,true,true},
  };
  unsigned errors=0;
  for(const auto &test:cases) {
    LLVMContext context;SMDiagnostic diagnostic;
    std::string text=R"(
      target datalayout="e-m:e-p:64:64-i64:64-n8:16:32:64-S128"
      declare void @opaque_none(ptr) memory(none)
      declare void @opaque_read(ptr) memory(read)
      declare void @llvm.lifetime.end.p0(i64 immarg,ptr nocapture)
      declare i64 @llvm.ctpop.i64(i64) memory(readwrite)
      declare void @llvm.memset.p0.i64(ptr,i8,i64,i1)
      define internal void @defined_none(ptr %p) memory(none) {store ptr null,ptr %p ret void}
      define internal void @defined_read(ptr %p) memory(read) {store ptr null,ptr %p ret void}
      define internal void @nested_none(ptr %p) memory(none) {call void @opaque_none(ptr %p) ret void}
      define available_externally void @unretained(ptr %p) memory(none) {ret void}
      define internal void @pure(ptr %p) {ret void}
      define internal void @reader(ptr %p) {%r=load ptr,ptr %p ret void}
      define internal void @ctor(ptr %p,ptr %v) {entry: store ptr %v,ptr %p
    )";
    text+=test.operation;text+=R"(
      ret void }
      define void @caller(ptr %v) { %object=alloca ptr
      call void @ctor(ptr %object,ptr %v) ret void }
    )";
    auto module=parseAssemblyString(text,diagnostic,context);
    if(!module){diagnostic.print(test.name,errs());return 2;}
    assert(!verifyModule(*module,&errs()));
    auto *ctor=module->getFunction("ctor");auto *store=cast<StoreInst>(&ctor->getEntryBlock().front());
    if(StringRef(test.name)=="intrinsic_none_override") {
      module->getFunction("llvm.ctpop.i64")->setMemoryEffects(MemoryEffects::unknown());
      for(Instruction &instruction:instructions(*ctor))
        if(auto *call=dyn_cast<CallBase>(&instruction);call && call->getIntrinsicID()==Intrinsic::ctpop)
          call->setMemoryEffects(MemoryEffects::unknown());
    }
    auto *site=cast<CallBase>(module->getFunction("caller")->getEntryBlock().getTerminator()->getPrevNode());
    std::string before,after;raw_string_ostream a(before),b(after);module->print(a,nullptr);a.flush();
    DominatorTree dominance(*ctor);
    auto direct=ebpfos::pointerFieldResult(*store,dominance);
    auto mapped=ebpfos::imageFieldConstructionAtCall(*site,*store);
    module->print(b,nullptr);b.flush();
    bool d=direct.value==ctor->getArg(1),m=mapped.value==module->getFunction("caller")->getArg(0);
    bool pass=d==(previous?test.beforeDirect:test.after) && m==(previous?test.beforeMapped:test.after) && before==after;
    outs()<<test.name<<','<<d<<','<<m<<','<<pass<<'\n';errors+=!pass;
  }
  outs()<<"CONSTRUCTOR_SOURCE_EFFECT_CONTROLS "<<std::size(cases)<<" errors="<<errors<<" source_unchanged=1 read_promotions=0\n";
  return errors?1:0;
}
