// SPDX-License-Identifier: GPL-2.0-only
// Model the observed LTO attribute removal on a generic result-storage control.
#include "../debug_linkage.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=4)return 2;
  LLVMContext context;SMDiagnostic diagnostic;
  auto module=parseIRFile(argv[1],diagnostic,context);if(!module)return 3;
  auto *function=module->getFunction("implicit_result");
  if(!function || !function->getArg(0)->hasStructRetAttr())return 4;
  function->removeParamAttr(0,Attribute::StructRet);
  function->getArg(0)->addAttr(Attribute::NonNull);
  for(User *user:function->users())
    if(auto *call=dyn_cast<CallBase>(user))call->removeParamAttr(0,Attribute::StructRet);
  StringRef mode=argv[3];
  if(mode=="missing-nonnull")function->removeParamAttr(0,Attribute::NonNull);
  else if(mode=="missing-result-binding") {
    for(Instruction &instruction:instructions(function))
      if(auto *declare=dyn_cast<DbgDeclareInst>(&instruction))
        if(declare->getAddress()==function->getArg(0))
          declare->replaceVariableLocationOp(function->getArg(0),
              UndefValue::get(function->getArg(0)->getType()));
    // Current recovery also accepts a complete result binding at each caller.
    // Remove that independent witness in this negative fixture as well.
    for (User *user:function->users())
      if (auto *call=dyn_cast<CallBase>(user))
        for (Instruction &instruction:instructions(call->getFunction()))
          if (auto *declare=dyn_cast<DbgDeclareInst>(&instruction)) {
            if (declare->getAddress()==call->getArgOperand(0))
              declare->replaceVariableLocationOp(declare->getAddress(),
                  UndefValue::get(declare->getAddress()->getType()));
          } else if (auto *assign=dyn_cast<DbgAssignIntrinsic>(&instruction)) {
            if (assign->getAddress()==call->getArgOperand(0))
              assign->setAddress(UndefValue::get(assign->getAddress()->getType()));
          }
  } else if(mode=="local-input-binding") {
    for(Instruction &instruction:instructions(function))
      if(auto *value=dyn_cast<DbgValueInst>(&instruction)) {
        auto *variable=value->getVariable();
        if(variable->getScope()==function->getSubprogram() && variable->getArg()==1)
          value->setVariable(DILocalVariable::get(context,variable->getScope(),variable->getName(),
              variable->getFile(),variable->getLine(),variable->getType(),0,
              variable->getFlags(),variable->getAlignInBits(),variable->getAnnotations()));
      }
  } else if(mode=="oversized-output") {
    IRBuilder<> builder(&*function->getEntryBlock().getFirstInsertionPt());
    auto *pointer=builder.CreateGEP(builder.getInt8Ty(),function->getArg(0),builder.getInt64(24));
    builder.CreateStore(builder.getInt64(1),pointer);
  } else if(mode=="escaped-output") {
    IRBuilder<> builder(&*function->getEntryBlock().getFirstInsertionPt());
    auto sink=module->getOrInsertFunction("unknown_output",builder.getVoidTy(),builder.getPtrTy());
    auto *call=builder.CreateCall(sink,{function->getArg(0)});
    call->setDebugLoc(DILocation::get(context,0,0,function->getSubprogram()));
  } else if(mode!="valid")return 5;
  // A separately checked result-storage helper, like an extracted WK body.
  function->setLinkage(GlobalValue::ExternalLinkage);
  ebpfos::normalizeDebugLinkage(*function);
  if(verifyModule(*module,&errs()))return 6;
  std::error_code error;raw_fd_ostream output(argv[2],error,sys::fs::OF_None);
  if(error)return 7;
  WriteBitcodeToFile(*module,output);return 0;
}
