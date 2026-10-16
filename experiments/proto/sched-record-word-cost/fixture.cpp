// SPDX-License-Identifier: GPL-2.0-only
// Isolate one actual scheduler field load; preserve its volatile/alignment flags.
#include "tools/componentizer/component_link/exception_paths.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Linker/Linker.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv){
 if(argc!=5)return 2;LLVMContext context;SMDiagnostic error;
 auto module=parseIRFile(argv[1],error,context),source=parseIRFile(argv[2],error,context);
 if(!module||!source)return 3;
 auto *original=source->getFunction("find_lock_lowest_rq");if(!original)return 4;
 LoadInst *selected=nullptr;int64_t offset=0;
 for(auto &i:instructions(original))if(auto *load=dyn_cast<LoadInst>(&i)) {
  auto *gep=dyn_cast<GetElementPtrInst>(load->getPointerOperand());
  if(!load->getType()->isIntegerTy(64)||!load->isVolatile()||!gep||gep->getNumIndices()!=1||
     !gep->getSourceElementType()->isIntegerTy(64)||isa<ConstantInt>(gep->getOperand(1)))continue;
  int64_t delta=0;auto *base=GetPointerBaseWithConstantOffset(gep->getPointerOperand(),delta,source->getDataLayout());
  if(base!=original->getArg(0))continue;if(selected)return 5;selected=load;offset=delta;
 }
 if(!selected||offset<0)return 6;
 auto attr=original->getAttributes().getParamAttr(0,"ebpfos.btf.pointee");if(!attr.isStringAttribute())return 7;
 auto *type=dyn_cast_or_null<DIType>(original->getSubprogram()->getType()->getTypeArray()[1]);if(!type)return 8;
 // Import only source debug descriptions; no source function or global is linked.
 auto *units=module->getOrInsertNamedMetadata("llvm.dbg.cu");
 for(auto *unit:source->getNamedMetadata("llvm.dbg.cu")->operands())units->addOperand(unit);
 SmallPtrSet<Function *,4> changed;
 for(StringRef name:{"record_before","record_after","record_before_twin"}) {
  auto *f=module->getFunction(name);if(!f)return 9;
  DIBuilder debug(*module,true);auto *old=f->getSubprogram();auto signature=old->getType()->getTypeArray();
  auto *scope=debug.createFunction(old->getScope(),name,name,old->getFile(),1,
    debug.createSubroutineType(debug.getOrCreateTypeArray({signature[0],type,signature[2]})),
    1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
  scope->replaceUnit(old->getUnit());
  SmallVector<DILocalVariable *,2> parameters;
  for(auto *node:old->getRetainedNodes())if(auto *parameter=dyn_cast<DILocalVariable>(node))if(parameter->getArg())
   parameters.push_back(debug.createParameterVariable(scope,parameter->getName(),parameter->getArg(),old->getFile(),1,
     parameter->getArg()==1?type:parameter->getType(),true,parameter->getFlags(),parameter->getAnnotations()));
  f->deleteBody();f->setSubprogram(scope);f->setMemoryEffects(MemoryEffects::unknown());
  f->addParamAttr(0,attr);f->removeParamAttr(0,Attribute::ReadNone);f->removeParamAttr(0,Attribute::WriteOnly);
  IRBuilder<> builder(BasicBlock::Create(context,"entry",f));builder.SetCurrentDebugLocation(DILocation::get(context,1,0,scope));
  for(auto *parameter:parameters)debug.insertDbgValueIntrinsic(f->getArg(parameter->getArg()-1),parameter,
    debug.createExpression(),builder.getCurrentDebugLocation(),builder.GetInsertBlock());
  auto *field=builder.CreateGEP(builder.getInt8Ty(),f->getArg(0),builder.getInt64(offset));
  auto *address=builder.CreateGEP(builder.getInt64Ty(),field,f->getArg(1));
  if(auto *barrier=dyn_cast_or_null<CallInst>(selected->getPrevNonDebugInstruction()))
   if(auto *assembly=dyn_cast<InlineAsm>(barrier->getCalledOperand());assembly&&assembly->getAsmString().empty()){
    auto *copy=barrier->clone();copy->setDebugLoc(builder.getCurrentDebugLocation());builder.Insert(copy);
   }
  auto *load=cast<LoadInst>(selected->clone());load->setOperand(0,address);load->setDebugLoc(builder.getCurrentDebugLocation());
  builder.Insert(load);builder.CreateRet(load);debug.finalize();
  SmallVector<Metadata *,2> retained(parameters.begin(),parameters.end());
  scope->replaceRetainedNodes(debug.getOrCreateArray(retained));changed.insert(f);
 }
 component_link::invalidateFailureEffects(*module,changed);
 auto roots=parseIRFile(argv[3],error,context);if(!roots||Linker::linkModules(*module,std::move(roots)))return 10;
 if(verifyModule(*module,&errs()))return 11;
 std::error_code ec;raw_fd_ostream output(argv[4],ec);if(ec)return 12;WriteBitcodeToFile(*module,output);
 outs()<<json::Value(json::Object{{"source","find_lock_lowest_rq"},{"object_btf_id",attr.getValueAsString()},
  {"field_offset",offset},{"bytes",8},{"alignment",int64_t(selected->getAlign().value())},
  {"volatile",selected->isVolatile()},{"source_calls_linked",0},{"real_pointer_producer","bpf_get_current_task_btf"}})<<'\n';
 return 0;
}
