// SPDX-License-Identifier: GPL-2.0-only
// Load-only caller controls around one unchanged extracted Linux publisher.
#include "llvm/IR/Module.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=4)return 1;
  LLVMContext context;SMDiagnostic error;
  auto module=parseIRFile(argv[1],error,context);if(!module)return 2;
  Function *publisher=nullptr;
  for(auto &f:*module)if(!f.isDeclaration() && !f.isIntrinsic()) {
    if(publisher)return 3;publisher=&f;
  }
  bool good=StringRef(argv[3])=="trusted";
  if(!good && StringRef(argv[3])!="untrusted")return 4;
  if(!publisher || !publisher->getReturnType()->isVoidTy() || publisher->arg_size()!=1 ||
      !publisher->getArg(0)->getType()->isPointerTy() || !publisher->getSubprogram())return 5;
  auto *signature=publisher->getSubprogram()->getType();
  if(!signature || signature->getTypeArray().size()!=2)return 6;
  publisher->setSection(".text");
  DIBuilder debug(*module,true);auto *file=debug.createFile("publication-caller-control",".");
  auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C,file,"RT load-only control",false,"",0);
  auto *caller=Function::Create(publisher->getFunctionType(),GlobalValue::ExternalLinkage,"publication_caller",*module);
  caller->setSection(".text");caller->addFnAttr(Attribute::NoInline);caller->addFnAttr(Attribute::OptimizeNone);
  auto *scope=debug.createFunction(file,caller->getName(),caller->getName(),file,1,signature,1,
      DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);scope->replaceUnit(unit);caller->setSubprogram(scope);
  auto annotation=[&](StringRef value)->Metadata * {return MDTuple::get(context,{
      MDString::get(context,"btf_decl_tag"),MDString::get(context,value)});};
  SmallVector<Metadata *,2> requirements{annotation(good ? "arg:trusted":"arg:untrusted")};
  if(good)requirements.push_back(annotation("arg:nullable"));
  auto tags=debug.getOrCreateArray(requirements);
  debug.createParameterVariable(scope,"object",1,file,1,cast<DIType>(signature->getTypeArray()[1]),true,DINode::FlagZero,tags);
  IRBuilder<> body(BasicBlock::Create(context,"entry",caller));body.SetCurrentDebugLocation(DILocation::get(context,1,0,scope));
  body.CreateCall(publisher,{caller->getArg(0)});body.CreateRetVoid();
  auto *ptr=PointerType::get(context,0);
  auto *root=Function::Create(FunctionType::get(body.getInt32Ty(),{ptr},false),GlobalValue::ExternalLinkage,"publication_control",*module);
  root->setSection("syscall");root->addFnAttr(Attribute::NoInline);root->addFnAttr(Attribute::OptimizeNone);
  auto *rootSignature=debug.createSubroutineType(debug.getOrCreateTypeArray({
      debug.createBasicType("int",32,dwarf::DW_ATE_signed),debug.createPointerType(nullptr,64)}));
  auto *rootScope=debug.createFunction(file,root->getName(),root->getName(),file,1,rootSignature,1,
      DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);rootScope->replaceUnit(unit);root->setSubprogram(rootScope);
  debug.createParameterVariable(rootScope,"ctx",1,file,1,cast<DIType>(rootSignature->getTypeArray()[1]),true);
  body.SetInsertPoint(BasicBlock::Create(context,"entry",root));body.SetCurrentDebugLocation(DILocation::get(context,1,0,rootScope));
  Value *argument=ConstantPointerNull::get(ptr);
  if(!good) {
    // Supply the outer untrusted-but-nonnull interface from an actual native
    // cell. The intended rejection is the inner call to the trusted publisher,
    // not an invalid untrusted/nullable tag combination or a NULL outer actual.
    Value *cell=nullptr;
    for(auto &block:*publisher)for(auto &instruction:block)
      if(auto *store=dyn_cast<StoreInst>(&instruction);
          store && store->getValueOperand()==publisher->getArg(0) &&
          isa<GlobalVariable>(store->getPointerOperand()))cell=store->getPointerOperand();
    if(!cell)return 9;
    argument=body.CreateLoad(ptr,cell);
    auto *present=BasicBlock::Create(context,"present",root);
    auto *absent=BasicBlock::Create(context,"absent",root);
    body.CreateCondBr(body.CreateICmpNE(argument,ConstantPointerNull::get(ptr)),present,absent);
    body.SetInsertPoint(absent);body.CreateRet(body.getInt32(0));
    body.SetInsertPoint(present);
  }
  body.CreateCall(caller,{argument});body.CreateRet(body.getInt32(0));
  auto *text=ConstantDataArray::getString(context,"GPL");
  auto *license=new GlobalVariable(*module,text->getType(),true,GlobalValue::ExternalLinkage,text,"control_license");license->setSection("license");
  debug.finalize();if(verifyModule(*module,&errs()))return 7;
  std::error_code ec;raw_fd_ostream output(argv[2],ec,sys::fs::OF_None);if(ec)return 8;
  WriteBitcodeToFile(*module,output);return 0;
}
