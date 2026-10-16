// SPDX-License-Identifier: GPL-2.0-only
// Measurement adapters only; no source arithmetic or table value is rewritten.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/Linker/Linker.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/ModRef.h"
using namespace llvm;
int main(int argc,char **argv){
 if(argc!=5)return 2;LLVMContext context;SMDiagnostic error;
 auto module=parseIRFile(argv[2],error,context);if(!module){error.print(argv[0],errs());return 3;}
 auto *function=module->getFunction("__accumulate_pelt_segments");
 if(!function||function->isDeclaration())return 4;
 if(StringRef(argv[1])=="native"){
  // Keep exactly the three source scalar parameters and result. No four-word
  // adapter, table replacement, handwritten oracle or new kernel image.
  function->setName("px2_native");function->setLinkage(GlobalValue::ExternalLinkage);
  function->setCallingConv(CallingConv::C);function->addFnAttr(Attribute::NoInline);
  // The execution image has CONFIG_RETHUNK disabled. Match that configuration
  // instead of supplying an invented userspace return thunk.
  function->removeFnAttr(Attribute::FnRetThunkExtern);
  // Time the body without native profiling; Linux patches this entry hook.
  function->removeFnAttr("fentry-call");
  if(auto *flags=module->getNamedMetadata("llvm.module.flags")){
   SmallVector<MDNode *,8> keep;
   for(auto *node:flags->operands()){
    auto *key=dyn_cast<MDString>(node->getOperand(1));
    if(!key||key->getString()!="function_return_thunk_extern")keep.push_back(node);
   }
   flags->clearOperands();for(auto *node:keep)flags->addOperand(node);
  }
  auto *table=module->getGlobalVariable("runnable_avg_yN_inv",true);
  auto *values=table?dyn_cast_or_null<ConstantDataArray>(table->getInitializer()):nullptr;
  if(!values||values->getNumElements()!=32)return 5;
  outs()<<"table";for(unsigned n=0;n<32;++n)outs()<<' '<<values->getElementAsInteger(n);outs()<<'\n';
  StripDebugInfo(*module);
 }else if(StringRef(argv[1])=="roots"){
  for(const char *name:{"llvm.used","llvm.compiler.used"})
   if(auto *global=module->getNamedGlobal(name))global->eraseFromParent();
  if(auto *entry=module->getFunction("__wk_load_test")){
   if(!entry->use_empty())return 6;entry->eraseFromParent();
  }
  SmallVector<GlobalVariable *,8> remove;
  for(auto &global:module->globals())if(global.getSection()=="license")remove.push_back(&global);
  for(auto *global:remove){if(!global->use_empty())return 7;global->eraseFromParent();}
  // The measurement loop must retain a call every iteration. Withhold only
  // optimization-side effects at this boundary; emit no verifier pointer fact.
  function->setCallingConv(CallingConv::C);
  function->setMemoryEffects(MemoryEffects::unknown());function->addFnAttr(Attribute::NoInline);
  auto roots=parseIRFile(argv[3],error,context);if(!roots){error.print(argv[0],errs());return 8;}
  if(Linker::linkModules(*module,std::move(roots)))return 9;
 }else return 10;
 if(verifyModule(*module,&errs()))return 11;
 std::error_code ec;raw_fd_ostream output(argv[4],ec);if(ec)return 12;
 WriteBitcodeToFile(*module,output);return 0;
}
