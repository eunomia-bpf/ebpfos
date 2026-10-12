// SPDX-License-Identifier: GPL-2.0-only
// Host counterexamples for seed observations and stale/overwritten status.
#include "buffer_mov_windows.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
int main() {
 using namespace llvm;
 for (StringRef mode:{"fresh","integer-fresh","integer-wrong-seed","raw-user","stale","overwrite","zeropad","short","merged-store","declared-contract","imported-contract"}) {
  LLVMContext context;Module module("counterexamples",context);
  module.setDataLayout("e-p:64:64");module.setTargetTriple("x86_64-unknown-linux-gnu");
  auto *i64=Type::getInt64Ty(context),*i32=Type::getInt32Ty(context);
  auto *pointer=PointerType::get(context,0);
  auto *function=Function::Create(FunctionType::get(i64,{pointer,i64,pointer},false),
      GlobalValue::ExternalLinkage,"counterexample",module);
  DIBuilder debug(module);auto *file=debug.createFile("counterexample.c","/");
  debug.createCompileUnit(dwarf::DW_LANG_C,file,"host diagnostics",false,"",0);
  auto *type=debug.createBasicType("word",64,dwarf::DW_ATE_unsigned);
  auto *subtype=debug.createSubroutineType(debug.getOrCreateTypeArray({type,type,type,type}));
  auto *scope=debug.createFunction(file,"counterexample","",file,1,subtype,1,
      DINode::FlagPrototyped,mode.ends_with("contract") ? DISubprogram::SPFlagOptimized : DISubprogram::SPFlagDefinition);
  function->setSubprogram(scope);
  auto *annotations=MDTuple::get(context,{MDTuple::get(context,{
      MDString::get(context,"btf_decl_tag"),MDString::get(context,"arg:sz:1")})});
  auto *argument=debug.createParameterVariable(scope,"base",1,file,1,type,true,
      DINode::FlagZero,annotations);
  scope->replaceRetainedNodes(MDTuple::get(context,{argument}));debug.finalize();
  auto *bindings=module.getOrInsertNamedMetadata("ebpfos.koperation.bindings");
  for (auto [name,id]:std::initializer_list<std::pair<StringRef,unsigned>>{
      {"fault_mov64",101},{"buffer_fault_load64",201},{"buffer_fault_load64_address_seed",202},
      {"buffer_store64",203}})
   bindings->addOperand(MDTuple::get(context,{MDString::get(context,name),
       ConstantAsMetadata::get(ConstantInt::get(i32,id))}));
  if (mode.ends_with("contract")) {
   if (mode=="imported-contract")function->setSection(".ksyms");
   auto sizes=ebpfos::bufferSizeArguments(*function);
   if (!function->isDeclaration() || sizes.size()!=1 || sizes.find(0)==sizes.end() || sizes.at(0)!=1 ||
       verifyModule(module,&errs()))return 2;
   std::string before,after;raw_string_ostream first(before),second(after);
   module.print(first,nullptr);first.flush();
   unsigned changed=ebpfos::lowerBufferMovWindows(module);
   module.print(second,nullptr);second.flush();
   bool passed=!changed && before==after && function->isDeclaration() &&
       ebpfos::bufferSizeArguments(*function)==sizes && !verifyModule(module,&errs());
   outs()<<mode<<",0,0,0,"<<passed<<"\n";
   if (!passed)return 1;
   continue;
  }
  IRBuilder<> builder(BasicBlock::Create(context,"entry",function));
  auto *access=BasicBlock::Create(context,"access",function),*empty=BasicBlock::Create(context,"empty",function);
  builder.CreateCondBr(builder.CreateICmpUGE(function->getArg(1),builder.getInt64(mode=="short"?7:8)),access,empty);
  builder.SetInsertPoint(empty);builder.CreateRet(builder.getInt64(0));
  builder.SetInsertPoint(access);
  Value *status=function->getArg(2),*condition=nullptr;
  if (mode=="stale")condition=builder.CreateICmpNE(builder.CreateLoad(i32,status),builder.getInt32(0));
  Value *seed=builder.CreatePtrToInt(function->getArg(0),i64),*cursor=function->getArg(0);
  if (mode.starts_with("integer-"))cursor=builder.CreateIntToPtr(seed,pointer);
  if (mode=="integer-wrong-seed")seed=builder.CreateAdd(seed,builder.getInt64(1));
  Value *raw=koperation_data::emitKoperation(builder,101,(uint64_t(101)<<8)|(mode=="zeropad"?20:3),
      {builder.getInt64(0),cursor,status},64,true);
  if (mode=="overwrite")builder.CreateStore(builder.getInt32(1),status);
  if (!condition)condition=builder.CreateICmpNE(builder.CreateLoad(i32,status),builder.getInt32(0));
  Value *result=builder.CreateSelect(condition,seed,raw);
  if (mode=="raw-user")result=builder.CreateAdd(result,raw);
  if (mode=="merged-store") {
   auto *yes=BasicBlock::Create(context,"yes",function),*no=BasicBlock::Create(context,"no",function);
   builder.CreateCondBr(condition,yes,no);
   for (BasicBlock *block:{yes,no}) {
    builder.SetInsertPoint(block);builder.CreateStore(result,function->getArg(0));builder.CreateRet(builder.getInt64(0));
   }
  } else builder.CreateRet(result);
  if (verifyModule(module,&errs()))return 2;
  ebpfos::lowerBufferMovWindows(module);
  if (mode=="merged-store") {
   LoopAnalysisManager loops;FunctionAnalysisManager functions;
   CGSCCAnalysisManager graph;ModuleAnalysisManager modules;PassBuilder pipeline;
   pipeline.registerModuleAnalyses(modules);pipeline.registerCGSCCAnalyses(graph);
   pipeline.registerFunctionAnalyses(functions);pipeline.registerLoopAnalyses(loops);
   pipeline.crossRegisterProxies(loops,functions,graph,modules);
   auto passes=pipeline.buildPerModuleDefaultPipeline(OptimizationLevel::O2);
   passes.run(module,modules);
  }
  unsigned seeded=0,plain=0,original=0,stores=0;
  for (Instruction &instruction:instructions(*function)) {
   if (!isa<CallInst>(instruction))continue;
   unsigned id=ebpfos::koperationFunction(instruction);
   seeded+=id==202;plain+=id==201;original+=id==101;
   stores+=id==203;
  }
  bool excluded=mode=="raw-user" || mode=="zeropad" || mode=="short";
  bool passed=seeded==(mode=="fresh" || mode=="integer-fresh" || mode=="merged-store") &&
      plain==(mode=="stale" || mode=="overwrite" || mode=="integer-wrong-seed") && original==excluded;
  if (mode=="merged-store")passed&=stores==1;
  outs()<<mode<<","<<seeded<<","<<plain<<","<<original<<","<<passed<<"\n";
  if (!passed || verifyModule(module,&errs()))return 1;
 }
 return 0;
}
