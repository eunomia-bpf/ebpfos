// SPDX-License-Identifier: GPL-2.0-only
// Generate storage-liveness fixtures without modifying selected Linux bodies.
#include "llvm/IR/Module.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
using namespace llvm;
int main(int argc,char**argv) {
 if(argc!=3)return 2;LLVMContext context;Module module("inert-storage",context);
 module.setTargetTriple("bpf");module.setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 module.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
 module.addModuleFlag(Module::Warning,"Dwarf Version",5);
 StringRef mode(argv[1]);bool plain=mode=="plain",definition=mode.starts_with("definition-");
 if(!plain)module.setModuleInlineAsm("# retained assembly comment\n");
 StringRef shape=definition?mode.drop_front(11):mode;Type *value=Type::getInt32Ty(context);
 if(shape=="pointer")value=PointerType::getUnqual(context);
 if(shape=="array")value=ArrayType::get(Type::getInt64Ty(context),4);
 if(shape=="record")value=StructType::get(context,{Type::getInt64Ty(context),PointerType::getUnqual(context)});
 auto *global=new GlobalVariable(module,value,false,GlobalValue::ExternalLinkage,
      (definition || mode=="alias")?Constant::getNullValue(value):nullptr,"missing_source_object");
 if(shape=="cpu")global->setSection(".data..percpu..hot..missing_source_object");
 DIBuilder debug(module);auto *file=debug.createFile("inert-storage.c","/");
 auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C11,file,"host fixture",false,"",0);
 auto *word=debug.createBasicType("unsigned long",64,dwarf::DW_ATE_unsigned);
 auto *integer=debug.createBasicType("unsigned int",32,dwarf::DW_ATE_unsigned);
 DIType *description=integer;
 if(shape=="pointer")description=debug.createPointerType(integer,64);
 if(shape=="array")description=debug.createArrayType(256,64,word,
     debug.getOrCreateArray({debug.getOrCreateSubrange(0,4)}));
 if(shape=="record") {
  auto *first=debug.createMemberType(unit,"value",file,1,64,64,0,DINode::FlagZero,word);
  auto *second=debug.createMemberType(unit,"next",file,1,64,64,64,DINode::FlagZero,
      debug.createPointerType(integer,64));
  description=debug.createStructType(unit,"record",file,1,128,64,DINode::FlagZero,
      nullptr,debug.getOrCreateArray({first,second}));
 }
 // Source identity is deliberately retained even on an unused declaration.
 global->addDebugInfo(debug.createGlobalVariableExpression(unit,global->getName(),global->getName(),file,1,description,false,definition || mode=="alias",debug.createExpression()));
 auto *function=Function::Create(FunctionType::get(Type::getInt64Ty(context),false),GlobalValue::ExternalLinkage,"observe",module);
 auto *sp=debug.createFunction(file,"observe","observe",file,1,debug.createSubroutineType(debug.getOrCreateTypeArray({word})),1,DINode::FlagZero,DISubprogram::SPFlagDefinition);sp->replaceUnit(unit);function->setSubprogram(sp);
 auto *entry=BasicBlock::Create(context,"entry",function);IRBuilder<> builder(entry);builder.SetCurrentDebugLocation(DILocation::get(context,1,1,sp));Value *result=builder.getInt64(7);
 if(mode=="load")result=builder.CreateZExt(builder.CreateLoad(value,global),builder.getInt64Ty());
 if(mode=="call") {auto callee=module.getOrInsertFunction("unknown_consumer",builder.getVoidTy(),builder.getPtrTy());builder.CreateCall(callee,{global});}
 if(mode=="initializer") {auto *root=new GlobalVariable(module,builder.getPtrTy(),false,GlobalValue::ExternalLinkage,global,"root");result=builder.CreatePtrToInt(builder.CreateLoad(builder.getPtrTy(),root),builder.getInt64Ty());}
 if(mode=="alias") {auto *alias=GlobalAlias::create(value,0,GlobalValue::ExternalLinkage,"source_alias",global);result=builder.CreateZExt(builder.CreateLoad(value,alias),builder.getInt64Ty());}
 builder.CreateRet(result);debug.finalize();if(verifyModule(module,&errs()))return 3;
 std::error_code error;raw_fd_ostream out(argv[2],error);if(error)return 4;WriteBitcodeToFile(module,out);return 0;
}
