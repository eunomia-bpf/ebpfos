// SPDX-License-Identifier: GPL-2.0-only
/* Package one existing memory-free Linux definition; never supply its body. */
#include "../../tools/componentizer/idioms/address_value_arguments.h"
#include "../../tools/componentizer/debug_linkage.h"
#include <llvm/IRReader/IRReader.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/IR/DIBuilder.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Transforms/Utils/Cloning.h>
#include <llvm/IR/DebugInfo.h>
#include <llvm/Transforms/IPO/StripSymbols.h>
using namespace llvm;
int main(int argc,char **argv)
{
 if(argc!=4){errs()<<"usage: source-policy INPUT.bc SYMBOL OUTPUT.bc\n";return 2;}
 LLVMContext context;SMDiagnostic diagnostic;
 auto module=parseIRFile(argv[1],diagnostic,context);
 if(!module){diagnostic.print(argv[0],errs());return 3;}
 Function *source=module->getFunction(argv[2]);
 if(!source || source->isDeclaration() || source->isVarArg() ||
    !source->doesNotAccessMemory() || !source->getReturnType()->isIntegerTy() ||
    source->getReturnType()->getIntegerBitWidth()>64)return 4;
 // Use the existing compiler's all-use and source-type checks for an unused
 // pointer. It discards no executable operation and creates no pointer from
 // an integer. All other unsupported arguments remain refused below.
 errs()<<"SOURCE_BEFORE\n";source->print(errs());
 unsigned lowered=ebpfos::lowerAddressValueArguments(*module);
 source=module->getFunction(argv[2]);
 errs()<<"SOURCE_AFTER_UNUSED_POINTER_LOWERING\n";source->print(errs());
 for(auto &argument:source->args())if(!argument.getType()->isIntegerTy() ||
    argument.getType()->getIntegerBitWidth()>64)return 5;
 for(auto &function:*module)if(!function.isDeclaration() && &function!=source)return 6;
 source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);
 source->setSection(".text");source->addFnAttr(Attribute::NoInline);
 ebpfos::normalizeDebugLinkage(*source);
 for(auto &function:*module){
  for(const char *name:{"target-cpu","target-features","tune-cpu","fentry-call"})function.removeFnAttr(name);
 }
 module->setTargetTriple("bpfel");module->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 auto *root=Function::Create(FunctionType::get(Type::getInt32Ty(context),{PointerType::getUnqual(context)},false),GlobalValue::ExternalLinkage,"load_root",*module);
 root->setSection("raw_tp/sys_enter");root->addFnAttr(Attribute::NoInline);root->addFnAttr(Attribute::OptimizeNone);
 DIBuilder debug(*module);auto *file=debug.createFile("binding-root","eBPFOS");
 auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C11,file,"eBPFOS source policy packaging",false,"",0);
 auto *result=debug.createBasicType("int",32,dwarf::DW_ATE_signed);
 auto *pointer=debug.createPointerType(nullptr,64);
 auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray({result,pointer}));
 auto *scope=debug.createFunction(unit,"load_root","load_root",file,1,signature,1,DINode::FlagZero,DISubprogram::SPFlagDefinition);root->setSubprogram(scope);
 auto *block=BasicBlock::Create(context,"entry",root);IRBuilder<> builder(block);builder.SetCurrentDebugLocation(DILocation::get(context,1,1,scope));
 root->getArg(0)->setName("context");
 auto *variable=debug.createParameterVariable(scope,"context",1,file,1,pointer,true);
 debug.insertDbgValueIntrinsic(root->getArg(0),variable,debug.createExpression(),DILocation::get(context,1,1,scope),block);
 SmallVector<Value *,8> args;for(auto &argument:source->args())args.push_back(ConstantInt::get(argument.getType(),0));
 auto *value=builder.CreateCall(source,args);
 builder.CreateRet(builder.CreateIntCast(value,Type::getInt32Ty(context),false));
 auto *license=ConstantDataArray::getString(context,"GPL");auto *global=new GlobalVariable(*module,license->getType(),true,GlobalValue::ExternalLinkage,license,"LICENSE");global->setSection("license");
 debug.finalize();scope->replaceRetainedNodes(MDTuple::get(context,{variable}));
 // Match WK's normal extracted-unit debug trimming. The retained native
 // module has unrelated globals in its compile-unit metadata; they are not
 // storage or types used by this memory-free definition.
 if(auto *units=module->getNamedMetadata("llvm.dbg.cu"))
  for(auto *operand:units->operands())if(auto *unit=dyn_cast<DICompileUnit>(operand)){
   unit->replaceEnumTypes(nullptr);unit->replaceRetainedTypes(nullptr);
   unit->replaceGlobalVariables(nullptr);unit->replaceImportedEntities(nullptr);
  }
 ModuleAnalysisManager analyses;StripDeadDebugInfoPass().run(*module,analyses);
 if(verifyModule(*module,&errs()))return 7;
 std::error_code error;raw_fd_ostream output(argv[3],error,sys::fs::OF_None);if(error)return 8;
 WriteBitcodeToFile(*module,output);outs()<<"original_definition="<<source->getName()<<" unused_pointer_arguments="<<lowered<<"\n";return 0;
}
