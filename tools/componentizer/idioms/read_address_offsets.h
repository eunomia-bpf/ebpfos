// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "checked_read_body.h"
#include "llvm/ADT/MapVector.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Operator.h"
#include <optional>
#include <map>
#include <tuple>
namespace ebpfos {
struct ReadAddressTerms {
  llvm::GlobalVariable *base=nullptr;
  bool integerRoundTrip=false;
  llvm::APInt constant{64,0};
  llvm::SmallVector<std::pair<llvm::Value *,llvm::APInt>,4> terms;
};
// These are ordinary integer offsets, never a second pointer capability.
// Calls and loads have already evaluated in the caller; retain those effects.
inline bool numericReadAddressTerm(llvm::Value &root) {
  using namespace llvm;
  SmallVector<Value *,8> pending{&root};SmallPtrSet<Value *,32> seen;
  while(!pending.empty()) {
    auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
    if(!value->getType()->isIntegerTy())return false;
    if(isa<ConstantInt>(value)||isa<LoadInst>(value)||isa<CallBase>(value)||isa<ICmpInst>(value))continue;
    if(auto *argument=dyn_cast<Argument>(value)) {
      if(argument->getParent()->getAttributes().hasParamAttr(argument->getArgNo(),"ebpfos.address.word") ||
          argument->getParent()->getAttributes().hasParamAttr(argument->getArgNo(),"ebpfos.address.value"))return false;
      continue;
    }
    auto *op=dyn_cast<Operator>(value);
    if(!op || op->getOpcode()==Instruction::PtrToInt)return false;
    append_range(pending,op->operand_values());
  }
  return true;
}
inline std::optional<ReadAddressTerms> readAddressInteger(llvm::Value *,const llvm::DataLayout &);
inline std::optional<ReadAddressTerms> readAddressPointer(llvm::Value *value,const llvm::DataLayout &layout) {
  using namespace llvm;
  auto *pointer=dyn_cast<PointerType>(value->getType());
  if(!pointer || pointer->getAddressSpace() || layout.isNonIntegralPointerType(pointer) ||
      layout.getPointerSizeInBits(0)!=64 || layout.getIndexSizeInBits(0)!=64)return std::nullopt;
  if(auto *global=dyn_cast<GlobalVariable>(value)) {
    ReadAddressTerms result;result.base=global;return result;
  }
  if(auto *gep=dyn_cast<GEPOperator>(value)) {
    auto result=readAddressPointer(gep->getPointerOperand(),layout);if(!result)return std::nullopt;
    MapVector<Value *,APInt> offsets;APInt constant(64,0);
    if(!gep->collectOffset(layout,64,offsets,constant))return std::nullopt;
    result->constant+=constant;
    for(auto &[index,scale]:offsets) {
      if(!numericReadAddressTerm(*index))return std::nullopt;
      result->terms.emplace_back(index,scale);
    }
    return result;
  }
  auto *op=dyn_cast<Operator>(value);if(!op)return std::nullopt;
  if(op->getOpcode()==Instruction::BitCast)return readAddressPointer(op->getOperand(0),layout);
  if(op->getOpcode()==Instruction::IntToPtr && op->getOperand(0)->getType()->isIntegerTy(64)) {
    auto result=readAddressInteger(op->getOperand(0),layout);
    if(result)result->integerRoundTrip=true;return result;
  }
  return std::nullopt;
}
inline std::optional<ReadAddressTerms> readAddressInteger(llvm::Value *value,const llvm::DataLayout &layout) {
  using namespace llvm;
  auto *op=dyn_cast<Operator>(value);if(!op || !value->getType()->isIntegerTy(64))return std::nullopt;
  if(op->getOpcode()==Instruction::PtrToInt)return readAddressPointer(op->getOperand(0),layout);
  if(op->getOpcode()!=Instruction::Add && op->getOpcode()!=Instruction::Sub)return std::nullopt;
  auto result=readAddressInteger(op->getOperand(0),layout);Value *offset=op->getOperand(1);
  APInt scale(64,op->getOpcode()==Instruction::Sub ? uint64_t(-1) : 1);
  if(!result && op->getOpcode()==Instruction::Add) {
    result=readAddressInteger(op->getOperand(1),layout);offset=op->getOperand(0);
  }
  if(!result || !numericReadAddressTerm(*offset))return std::nullopt;
  if(auto *constant=dyn_cast<ConstantInt>(offset))result->constant+=constant->getValue()*scale;
  else result->terms.emplace_back(offset,scale);
  return result;
}
// Keep the existing probe-only read and its precise footprint. Its ordinary
// global argument contract accepts the base address without writable/trusted
// authority; the independently checked body computes the same relative address.
inline unsigned outlineReadAddressOffsets(llvm::Module &module) {
  using namespace llvm;
  struct Site {CallInst *call;ReadAddressTerms address;LoadInst *read;};
  SmallVector<Site,8> sites;
  for(Function &function:module)for(Instruction &instruction:instructions(function)) {
    auto *call=dyn_cast<CallInst>(&instruction);auto *callee=call ? call->getCalledFunction():nullptr;
    if(!callee || call->hasOperandBundles() || call->isMustTailCall() || call->isConvergent() ||
        call->getCallingConv()!=CallingConv::C || callee->getCallingConv()!=CallingConv::C ||
        call->getFunctionType()!=callee->getFunctionType() || !checkedReadBody(*callee))continue;
    LoadInst *read=nullptr;
    for(Instruction &inst:instructions(callee))if(auto *load=dyn_cast<LoadInst>(&inst))read=load;
    // A previously generated relative reader already consumes its offset.
    if(!read || read->getPointerOperand()!=callee->getArg(0))continue;
    auto address=readAddressPointer(call->getArgOperand(0),module.getDataLayout());
    if(address && address->integerRoundTrip && !address->terms.empty())sites.push_back({call,std::move(*address),read});
  }
  if(sites.empty())return 0;
  auto &context=module.getContext();DIBuilder debug(module,true);
  auto *file=debug.createFile("readonly-relative-loads",".");
  auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C,file,"eBPFOS read lowering",true,"",0);
  auto *word=debug.createBasicType("unsigned long",64,dwarf::DW_ATE_unsigned);
  auto *pointer=debug.createPointerType(nullptr,64);
  auto signature=debug.getOrCreateTypeArray({word,pointer,word,word,word,word});
  auto tags=debug.getOrCreateArray({MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),MDString::get(context,"arg:untrusted")})});
  std::map<std::tuple<unsigned,uint64_t,bool>,Function *> helpers;
  for(auto &site:sites) {
    unsigned bits=site.read->getType()->getIntegerBitWidth();auto alignment=site.read->getAlign();bool vol=site.read->isVolatile();
    auto [found,inserted]=helpers.try_emplace({bits,alignment.value(),vol},nullptr);
    if(inserted) {
      std::string name="__ebpfos_read_relative_"+std::to_string(bits)+"_a"+std::to_string(alignment.value())+(vol ? "_volatile":"");
      auto *helper=module.getFunction(name);
      if(!helper) {
        auto *type=FunctionType::get(Type::getInt64Ty(context),{PointerType::get(context,0),Type::getInt64Ty(context),Type::getInt64Ty(context),Type::getInt64Ty(context),Type::getInt64Ty(context)},false);
        helper=Function::Create(type,GlobalValue::LinkOnceODRLinkage,name,module);helper->setDSOLocal(true);
        helper->addFnAttr("ebpfos.checked.read");helper->addFnAttr(Attribute::NoInline);helper->addFnAttr(Attribute::NoUnwind);helper->addFnAttr(Attribute::NullPointerIsValid);helper->getArg(0)->addAttr(Attribute::NoCapture);
        auto *scope=debug.createFunction(file,name,name,file,1,debug.createSubroutineType(signature),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);scope->replaceUnit(unit);helper->setSubprogram(scope);
        debug.createParameterVariable(scope,"base",1,file,1,pointer,true,DINode::FlagArtificial,tags);
        for(unsigned i=1;i<5;++i)debug.createParameterVariable(scope,i==1 ? "offset":"unused",i+1,file,1,word,true,DINode::FlagArtificial);
        IRBuilder<> builder(BasicBlock::Create(context,"entry",helper));
        auto *address=builder.CreateGEP(builder.getInt8Ty(),helper->getArg(0),helper->getArg(1));
        auto *load=builder.CreateAlignedLoad(IntegerType::get(context,bits),address,alignment,vol);builder.CreateRet(builder.CreateZExt(load,builder.getInt64Ty()));
        for(Instruction &i:instructions(helper))i.setDebugLoc(DILocation::get(context,1,0,scope));
      }
      found->second=helper;
    }
    IRBuilder<> builder(site.call);Value *offset=ConstantInt::get(context,site.address.constant);
    for(auto &[value,scale]:site.address.terms) {
      Value *index=builder.CreateSExtOrTrunc(value,builder.getInt64Ty());
      offset=builder.CreateAdd(offset,builder.CreateMul(index,ConstantInt::get(context,scale)));
    }
    // All five registers remain defined, including a former one-argument read.
    auto *zero=builder.getInt64(0);auto *replacement=builder.CreateCall(found->second,{site.address.base,offset,zero,zero,zero});
    replacement->setDebugLoc(site.call->getDebugLoc());site.call->replaceAllUsesWith(replacement);site.call->eraseFromParent();
  }
  debug.finalize();return sites.size();
}
} // namespace ebpfos
