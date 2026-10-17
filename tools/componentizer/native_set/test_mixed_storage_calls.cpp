// SPDX-License-Identifier: GPL-2.0-only
// Fixed byte packets keep their own checked span beside a kernel object.
#include "cpu_storage_calls.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
using namespace llvm;
using namespace ebpfos::native_set;
int main(int argc,char **argv) {
  assert(argc==2);unsigned controls=0;
  for(StringRef mode:{"valid","repeat","different-counts","different-attributes",
      "dynamic-count","zero-count","negative-count","large-count","wrong-witness",
      "missing-witness","loaded-object","formal-object","other-helper",
      "missing-root","null-buffer","short-buffer","readonly-buffer"}) {
    LLVMContext context;SMDiagnostic error;auto source=parseIRFile(argv[1],error,context);assert(source);
    CallInst *original=nullptr;
    for(Function &function:*source)for(Instruction &instruction:instructions(function))
      if(auto *call=dyn_cast<CallInst>(&instruction);call && call->getCalledFunction() &&
          call->arg_size()==3 && directCpuStorage(call->getArgOperand(0),source->getDataLayout()) &&
          call->getArgOperand(1)->getType()->isPointerTy() && isa<ConstantInt>(call->getArgOperand(2)))original=call;
    assert(original);auto *native=original->getCalledFunction();
    Module module("mixed-storage-call-controls",context);module.setDataLayout(source->getDataLayout());
    module.setTargetTriple(source->getTargetTriple());module.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
    auto *imageSource=source->getNamedGlobal("__percpu_area");assert(imageSource);
    auto *area=new GlobalVariable(module,imageSource->getValueType(),false,GlobalValue::ExternalLinkage,nullptr,"__percpu_area");
    area->setSection(".ksyms");area->setMetadata("ebpfos.percpu.area.root",imageSource->getMetadata("ebpfos.percpu.area.root"));
    if(mode=="missing-root")area->setMetadata("ebpfos.percpu.area.root",nullptr);
    SmallVector<DIGlobalVariableExpression *,2> descriptions;imageSource->getDebugInfo(descriptions);
    for(auto *description:descriptions)area->addDebugInfo(description);
    if(auto *units=source->getNamedMetadata("llvm.dbg.cu"))for(auto *unit:units->operands())module.getOrInsertNamedMetadata("llvm.dbg.cu")->addOperand(unit);
    auto *callee=Function::Create(native->getFunctionType(),GlobalValue::ExternalLinkage,native->getName(),module);
    callee->setSection(".ksyms");auto *identity=native->getMetadata("ebpfos.native.entry");assert(identity);
    callee->setMetadata("ebpfos.native.entry",identity);
    auto *owner=Function::Create(FunctionType::get(Type::getVoidTy(context),{Type::getInt32Ty(context),PointerType::get(context,0)},false),GlobalValue::ExternalLinkage,"root",module);
    IRBuilder<> b(BasicBlock::Create(context,"entry",owner));
    Value *base=original->getArgOperand(0);APInt displacement(64,0);
    while(auto *gep=dyn_cast<GEPOperator>(base)) {APInt part(64,0);assert(gep->accumulateConstantOffset(module.getDataLayout(),part));displacement+=part;base=gep->getPointerOperand();}
    auto *producer=cast<CallInst>(base);
    auto *selected=b.CreateCall(producer->getFunctionType(),producer->getCalledOperand(),{area});
    if(mode=="other-helper")selected->setCalledOperand(ConstantExpr::getIntToPtr(b.getInt64(153),b.getPtrTy()));
    Value *object=b.CreateGEP(b.getInt8Ty(),selected,b.getInt64(displacement.getZExtValue()));
    if(mode=="loaded-object")object=b.CreateLoad(b.getPtrTy(),object);
    if(mode=="formal-object")object=owner->getArg(1);
    auto *count=cast<ConstantInt>(original->getArgOperand(2));unsigned bytes=count->getZExtValue();assert(bytes>1 && bytes<512);
    Value *packet=b.CreateAlloca(ArrayType::get(b.getInt8Ty(),mode=="short-buffer" ? bytes-1:bytes));
    if(mode=="null-buffer")packet=ConstantPointerNull::get(b.getPtrTy());
    if(mode=="readonly-buffer")packet=new GlobalVariable(module,ArrayType::get(b.getInt8Ty(),bytes),true,GlobalValue::PrivateLinkage,ConstantAggregateZero::get(ArrayType::get(b.getInt8Ty(),bytes)),"readonly_packet");
    Value *size=count;
    if(mode=="dynamic-count")size=owner->getArg(0);
    if(mode=="zero-count")size=ConstantInt::get(count->getType(),0);
    if(mode=="negative-count")size=ConstantInt::getSigned(count->getType(),-1);
    if(mode=="large-count")size=ConstantInt::get(count->getType(),uint64_t(INT32_MAX)+1);
    auto *site=b.CreateCall(callee,{object,packet,size});markNativeCall(*site,identity);
    if(mode=="missing-witness")site->setMetadata("ebpfos.native.entry",nullptr);
    if(mode=="wrong-witness")site->setMetadata("ebpfos.native.entry",MDNode::get(context,{}));
    CallInst *other=nullptr;
    if(mode=="different-counts" || mode=="different-attributes") {
      other=cast<CallInst>(site->clone());other->insertBefore(site);
      if(mode=="different-counts")other->setArgOperand(2,ConstantInt::get(count->getType(),bytes+1));
      else other->addParamAttr(1,Attribute::getWithAlignment(context,Align(8)));
    }
    b.CreateRetVoid();assert(!verifyModule(module,&errs()));
    std::string before;raw_string_ostream beforeStream(before);module.print(beforeStream,nullptr);
    unsigned changed=outlineStorageCalls(module);
    bool accepted=mode=="valid" || mode=="repeat" || other || mode=="null-buffer" || mode=="short-buffer" || mode=="readonly-buffer";
    assert(changed==(other ? 2u:unsigned(accepted)));assert(!verifyModule(module,&errs()));
    if(accepted) {
      unsigned wrappers=0;
      for(Function &function:module)if(function.getName().starts_with("__ebpfos_storage_native_")) {
        ++wrappers;assert(function.arg_size()==2);auto *scope=function.getSubprogram();assert(scope);
        unsigned trusted=0,bounded=0;
        for(DINode *node:scope->getRetainedNodes())if(auto *parameter=dyn_cast<DILocalVariable>(node)) {
          auto *pointer=cast<DIDerivedType>(parameter->getType());
          for(const MDOperand &operand:parameter->getAnnotations()->operands()) {
            auto *tuple=cast<MDTuple>(operand);auto text=cast<MDString>(tuple->getOperand(1))->getString();
            trusted+=text=="arg:trusted";
            if(text=="arg:nonnull") {++bounded;auto *array=cast<DICompositeType>(pointer->getBaseType());assert(array->getTag()==dwarf::DW_TAG_array_type);assert(array->getSizeInBits()==bytes*8 || (other && array->getSizeInBits()==(bytes+1)*8));}
          }
        }
        assert(trusted==1 && bounded==1);
        auto &inner=cast<CallInst>(function.getEntryBlock().front());assert(inner.getCalledFunction()==callee && isa<ConstantInt>(inner.getArgOperand(2)));
        assert(inner.getMetadata("ebpfos.native.entry")==identity);
      }
      assert(wrappers==(other ? 2u:1u));assert(outlineStorageCalls(module)==0);
    } else {std::string after;raw_string_ostream stream(after);module.print(stream,nullptr);assert(before==after);}
    outs()<<mode<<','<<changed<<'\n';++controls;
  }
  outs()<<"MIXED_STORAGE_CONTROLS "<<controls<<'\n';
}
