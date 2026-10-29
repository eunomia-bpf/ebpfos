// SPDX-License-Identifier: GPL-2.0-only
// Compose supplied live populations into one stopped layout transaction.
#ifndef EBPFOS_GROUP_MIGRATION_H
#define EBPFOS_GROUP_MIGRATION_H
#include "../../../runtime/link/epoch_population.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Linker/Linker.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include <set>
using namespace llvm;
static int groupMigration(const char *planPath,const char *outputPath,const char *reportPath) {
 auto buffer=MemoryBuffer::getFile(planPath);if(!buffer){errs()<<"cannot read epoch plan\n";return 1;}
 auto parsed=json::parse((*buffer)->getBuffer());if(!parsed){consumeError(parsed.takeError());return 1;}
 auto *plan=parsed->getAsObject();if(!plan)return 1;
 auto name=plan->getString("entry");auto *populations=plan->getArray("populations");
 if(!name||name->empty()||!populations||populations->empty()){errs()<<"epoch needs an entry and populations\n";return 1;}
 LLVMContext context;SMDiagnostic diagnostic;std::unique_ptr<Module> module;
 SmallVector<std::string> names;std::set<std::string> seen;
 for(auto &value:*populations){
  auto *population=value.getAsObject();if(!population)return 1;
  auto entry=population->getString("entry"),path=population->getString("ir");
  if(!entry||!path||*entry==*name||!seen.insert(entry->str()).second){errs()<<"distinct population entries required\n";return 1;}
  auto member=parseIRFile(*path,diagnostic,context);if(!member){diagnostic.print(planPath,errs());return 1;}
  auto *function=member->getFunction(*entry);
  auto *signature=FunctionType::get(Type::getInt32Ty(context),{Type::getInt32Ty(context)},false);
  if(!StringRef(member->getTargetTriple()).starts_with("bpf")||!member->getDataLayout().isLittleEndian()||
     member->getDataLayout().getPointerSize()!=8||!function||function->isDeclaration()||
     function->getFunctionType()!=signature||function->getCallingConv()!=CallingConv::C){
   errs()<<"population needs BPF int(unsigned int) ABI\n";return 1;
  }
  // A population is an internal member, never a separately loadable root.
  for(auto &f:*member)if(!f.isDeclaration()&&f.hasSection()){
   errs()<<"group population must not contain an entry root\n";return 1;
  }
  names.push_back(entry->str());
  if(!module)module=std::move(member);
  else if(module->getDataLayout()!=member->getDataLayout()||Linker::linkModules(*module,std::move(member)))return 1;
 }
 if(module->getNamedValue(*name)){errs()<<"epoch entry already exists\n";return 1;}
 auto *i32=Type::getInt32Ty(context);auto *signature=FunctionType::get(i32,{i32},false);
 auto *entry=Function::Create(signature,GlobalValue::ExternalLinkage,*name,*module);
 entry->addFnAttr(Attribute::NoInline);
 DIBuilder debug(*module);auto *file=debug.createFile("population-epoch",".");
 debug.createCompileUnit(dwarf::DW_LANG_C11,file,"LLVM population epoch linker",true,"",0);
 auto *integer=debug.createBasicType("unsigned int",32,dwarf::DW_ATE_unsigned);
 auto *resultType=debug.createBasicType("int",32,dwarf::DW_ATE_signed);
 auto *scope=debug.createFunction(file,*name,*name,file,1,
   debug.createSubroutineType(debug.getOrCreateTypeArray({resultType,integer})),1,
   DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
 entry->setSubprogram(scope);
 auto *actionVariable=debug.createParameterVariable(scope,"action",1,file,1,integer,true);
 auto *started=new GlobalVariable(*module,i32,false,GlobalValue::InternalLinkage,
                                  ConstantInt::get(i32,0),"epoch.started");
 auto *first=BasicBlock::Create(context,"entry",entry);
 auto *apply=BasicBlock::Create(context,"apply",entry),*undo=BasicBlock::Create(context,"undo",entry);
 auto *invalid=BasicBlock::Create(context,"invalid",entry);
 IRBuilder<> b(first);b.SetCurrentDebugLocation(DILocation::get(context,1,1,scope));
 auto *select=b.CreateSwitch(entry->getArg(0),invalid,2);select->addCase(b.getInt32(RT_EPOCH_APPLY),apply);select->addCase(b.getInt32(RT_EPOCH_UNDO),undo);
 b.SetInsertPoint(invalid);b.CreateRet(b.getInt32(-22));
 b.SetInsertPoint(apply);b.CreateStore(b.getInt32(0),started);
 // Count before PREPARE: even a failing adapter may need to discard its
 // partial snapshot. Unvisited populations must never undo stale snapshots.
 auto checkedCall=[&](Function *function,unsigned action){
  auto *error=b.CreateCall(function,{b.getInt32(action)});
  auto *failed=BasicBlock::Create(context,"failed",entry),*next=BasicBlock::Create(context,"next",entry);
  b.CreateCondBr(b.CreateICmpNE(error,b.getInt32(0)),failed,next);
  b.SetInsertPoint(failed);b.CreateRet(error);b.SetInsertPoint(next);
 };
 bool collect=plan->getBoolean("collect").value_or(false);
 if(collect)for(unsigned i=0;i<names.size();++i){
  b.CreateStore(b.getInt32(i+1),started);checkedCall(module->getFunction(names[i]),RT_EPOCH_COLLECT_ONLY);
 }
 for(unsigned i=0;i<names.size();++i){
  if(!collect)b.CreateStore(b.getInt32(i+1),started);
  checkedCall(module->getFunction(names[i]),RT_EPOCH_PREPARE_ONLY);
 }
 for(auto &n:names)checkedCall(module->getFunction(n),RT_EPOCH_COMMIT_ONLY);
 b.CreateRet(b.getInt32(0));
 b.SetInsertPoint(undo);Value *error=b.getInt32(0);auto *count=b.CreateLoad(i32,started);
 for(unsigned i=names.size();i>0;--i){
  auto *restore=BasicBlock::Create(context,"restore",entry),*next=BasicBlock::Create(context,"restored",entry);
  auto *before=b.GetInsertBlock();b.CreateCondBr(b.CreateICmpUGE(count,b.getInt32(i)),restore,next);
  b.SetInsertPoint(restore);auto *result=b.CreateCall(module->getFunction(names[i-1]),{b.getInt32(RT_EPOCH_UNDO)});
  // Restore all visited populations even if one adapter reports a failure.
  auto *combined=b.CreateSelect(b.CreateICmpNE(error,b.getInt32(0)),error,result);b.CreateBr(next);
  b.SetInsertPoint(next);auto *phi=b.CreatePHI(i32,2);phi->addIncoming(error,before);phi->addIncoming(combined,restore);error=phi;
 }
 b.CreateStore(b.getInt32(0),started);b.CreateRet(error);
 debug.insertDbgValueIntrinsic(entry->getArg(0),actionVariable,debug.createExpression(),
                               DILocation::get(context,1,1,scope),first->getTerminator());
 auto *pointer=PointerType::getUnqual(context);
 auto *root=Function::Create(FunctionType::get(i32,{pointer},false),GlobalValue::ExternalLinkage,
                            "epoch.dispatch",*module);
 root->setSection("component/"+name->str());
 auto *pointerType=debug.createPointerType(debug.createBasicType("unsigned long",64,dwarf::DW_ATE_unsigned),64);
 auto *rootScope=debug.createFunction(file,root->getName(),root->getName(),file,1,
   debug.createSubroutineType(debug.getOrCreateTypeArray({resultType,pointerType})),1,
   DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
 root->setSubprogram(rootScope);
 auto *contextVariable=debug.createParameterVariable(rootScope,"context",1,file,1,pointerType,true);
 b.SetInsertPoint(BasicBlock::Create(context,"entry",root));
 b.SetCurrentDebugLocation(DILocation::get(context,1,1,rootScope));
 b.CreateRet(b.CreateCall(entry,{b.CreateTrunc(b.CreateLoad(Type::getInt64Ty(context),root->getArg(0)),i32)}));
 debug.insertDbgValueIntrinsic(root->getArg(0),contextVariable,debug.createExpression(),
                               DILocation::get(context,1,1,rootScope),root->getEntryBlock().getTerminator());
 auto *license=ConstantDataArray::getString(context,"GPL");
 auto *global=new GlobalVariable(*module,license->getType(),false,GlobalValue::ExternalLinkage,license,"LICENSE");global->setSection("license");
 debug.finalize();if(verifyModule(*module,&errs()))return 1;
 std::error_code ec;raw_fd_ostream output(outputPath,ec);if(ec)return 1;WriteBitcodeToFile(*module,output);output.flush();
 raw_fd_ostream report(reportPath,ec);if(ec)return 1;
 report<<json::Value(json::Object{{"entry",*name},{"populations",int64_t(names.size())},
  {"publication",collect?"enumerate every population, prepare every population, then commit every population":
                         "prepare every population, then commit every population"},
  {"rollback","visited populations in reverse order"},
  {"scope","supplied disjoint populations and complete owned-type users remain caller obligations"}})<<'\n';
 return 0;
}
#endif
