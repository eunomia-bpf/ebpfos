// SPDX-License-Identifier: GPL-2.0-only
#include "call_witness.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
using namespace llvm;
static std::unique_ptr<Module> parse(StringRef text,LLVMContext &context) {
  SMDiagnostic error;auto module=parseAssemblyString(text,error,context);
  if(!module)error.print("call witness",errs());assert(module);return module;
}
static void optimize(Module &module) {
  LoopAnalysisManager loops;FunctionAnalysisManager functions;CGSCCAnalysisManager graph;ModuleAnalysisManager modules;
  PassBuilder builder;builder.registerModuleAnalyses(modules);builder.registerCGSCCAnalyses(graph);
  builder.registerFunctionAnalyses(functions);builder.registerLoopAnalyses(loops);
  builder.crossRegisterProxies(loops,functions,graph,modules);
  auto pipeline=builder.buildPerModuleDefaultPipeline(OptimizationLevel::O2);pipeline.run(module,modules);
}
static void write(Module &module,StringRef path) {
  assert(!verifyModule(module,&errs()));std::error_code error;raw_fd_ostream output(path,error);assert(!error);WriteBitcodeToFile(module,output);
}
int main(int argc,char **argv) {
  if(argc==4 && (StringRef(argv[1])=="--stamp" || StringRef(argv[1])=="--restore" || StringRef(argv[1])=="--inspect")) {
    LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[2],error,context);assert(module);
    unsigned marked=0,restored=0;json::Array calls;
    if(StringRef(argv[1])=="--restore")restored=ebpfos::native_set::restoreNativeCallWitnesses(*module);
    for(Function &function:*module)for(Instruction &instruction:instructions(function))
      if(auto *call=dyn_cast<CallBase>(&instruction))if(auto *target=call->getCalledFunction();target && target->getSection()==".ksyms") {
        bool valid=ebpfos::native_set::checkedNativeCall(*call);
        if(StringRef(argv[1])=="--stamp" && valid && call->getMetadata("ebpfos.native.entry")) {
          ebpfos::native_set::markNativeCall(*call,call->getMetadata("ebpfos.native.entry"));++marked;
        }
        calls.push_back(json::Object{{"caller",function.getName().str()},{"callee",target->getName().str()},
            {"metadata",bool(call->getMetadata("ebpfos.native.entry"))},
            {"witness",call->getFnAttr("ebpfos.native.call").isValid()},{"checked",valid}});
      }
    if(StringRef(argv[1])!="--inspect")write(*module,argv[3]);
    outs()<<json::Value(json::Object{{"marked",marked},{"restored",restored},{"calls",std::move(calls)}})<<'\n';return 0;
  }
  unsigned controls=0;
  for(StringRef mode:{"metadata","witness","missing","no-declaration","conflict","bad-witness",
      "wrong-cc","wrong-section","different-target","bundle","musttail","definition","bad-name","bad-id","clear"}) {
    LLVMContext context;auto module=parse(R"(
      declare !ebpfos.native.entry !0 void @native(ptr) section ".ksyms"
      define void @caller(ptr %p) { call void @native(ptr %p), !ebpfos.native.entry !0
        ret void }
      !0 = !{!"source", !"native", i32 3, i32 2}
      !1 = !{!"source", !"native", i32 4, i32 2}
    )",context);
    auto *callee=module->getFunction("native");auto *call=cast<CallInst>(&module->getFunction("caller")->getEntryBlock().front());
    auto *record=callee->getMetadata("ebpfos.native.entry");
    ebpfos::native_set::markNativeCall(*call,record);
    bool accepted=mode=="metadata" || mode=="witness";
    if(mode=="witness" || mode=="missing" || mode=="bad-witness")call->setMetadata("ebpfos.native.entry",nullptr);
    if(mode=="missing")call->removeFnAttr("ebpfos.native.call");
    if(mode=="bad-witness")call->addFnAttr(Attribute::get(context,"ebpfos.native.call","native:4:2"));
    if(mode=="no-declaration")callee->setMetadata("ebpfos.native.entry",nullptr);
    if(mode=="conflict")call->setMetadata("ebpfos.native.entry",MDNode::get(context,{
        MDString::get(context,"source"),MDString::get(context,"native"),ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),4)),record->getOperand(3)}));
    if(mode=="wrong-cc")call->setCallingConv(CallingConv::Fast);
    if(mode=="wrong-section")callee->setSection(".text");
    if(mode=="different-target") {
      auto *other=Function::Create(callee->getFunctionType(),GlobalValue::ExternalLinkage,"other",*module);
      other->setSection(".ksyms");other->setMetadata("ebpfos.native.entry",record);call->setCalledFunction(other);
    }
    if(mode=="bundle") {
      IRBuilder<> builder(call);auto *next=builder.CreateCall(callee,{call->getArgOperand(0)},
          {OperandBundleDef("source",std::vector<Value *>{call->getArgOperand(0)})});
      ebpfos::native_set::markNativeCall(*next,record);call->eraseFromParent();call=next;
    }
    if(mode=="musttail")call->setTailCallKind(CallInst::TCK_MustTail);
    if(mode=="definition")IRBuilder<>(BasicBlock::Create(context,"entry",callee)).CreateRetVoid();
    if(mode=="bad-name" || mode=="bad-id") {
      auto *broken=MDNode::get(context,{record->getOperand(0),MDString::get(context,mode=="bad-name" ? "other":"native"),
          ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),mode=="bad-id" ? 0:3)),record->getOperand(3)});
      callee->setMetadata("ebpfos.native.entry",broken);ebpfos::native_set::markNativeCall(*call,broken);
    }
    if(mode=="clear")ebpfos::native_set::markNativeCall(*call,nullptr);
    assert(bool(ebpfos::native_set::checkedNativeCall(*call))==accepted);
    assert(ebpfos::native_set::restoreNativeCallWitnesses(*module)==unsigned(mode=="witness"));
    assert(!ebpfos::native_set::restoreNativeCallWitnesses(*module));assert(!verifyModule(*module,&errs()));++controls;
  }
  // One generic call/effect family. O2 creates one call from two source calls.
  const char *family=R"(
    declare !ebpfos.native.entry !0 i64 @native_hop(i64,ptr) section ".ksyms"
    define i64 @root(i1 %c,i64 %a,i64 %b,ptr %state) {
    entry: br i1 %c,label %x,label %y
    x: %left=call i64 @native_hop(i64 %a,ptr %state), !ebpfos.native.entry !0
       ret i64 %left
    y: %right=call i64 @native_hop(i64 %b,ptr %state), !ebpfos.native.entry !0
       ret i64 %right
    }
    !0 = !{!"native_hop", !"native_hop", i32 3, i32 2}
  )";
  if(argc==3 && StringRef(argv[1])=="--family") {
    for(StringRef arm:{"baseline","witness"}) {
      LLVMContext context;auto module=parse(family,context);
      if(arm=="witness")for(Instruction &instruction:instructions(module->getFunction("root")))
        if(auto *call=dyn_cast<CallBase>(&instruction))ebpfos::native_set::markNativeCall(*call,call->getMetadata("ebpfos.native.entry"));
      optimize(*module);unsigned calls=0;
      for(Instruction &instruction:instructions(module->getFunction("root")))if(auto *call=dyn_cast<CallBase>(&instruction)) {
        ++calls;assert(!call->getMetadata("ebpfos.native.entry"));
        assert(bool(ebpfos::native_set::checkedNativeCall(*call))==(arm=="witness"));
      }
      assert(calls==1);assert(ebpfos::native_set::restoreNativeCallWitnesses(*module)==unsigned(arm=="witness"));
      module->getFunction("root")->setName("root_"+arm);
      write(*module,std::string(argv[2])+"/"+arm.str()+".bc");
    }
    ++controls;
  }
  outs()<<"NATIVE_CALL_WITNESS controls="<<controls<<'\n';
}
