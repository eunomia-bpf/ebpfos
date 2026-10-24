// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "read_address_offsets.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include <map>
#include <tuple>
namespace ebpfos {
// Ordinary independently verified readers preserve source widths and volatile
// loads. Their untrusted read-only arguments acquire no pointer capability.
inline unsigned outlineReadLoads(llvm::Module &module,
                                 const llvm::SmallPtrSetImpl<llvm::LoadInst *> &selected) {
  using namespace llvm;
  if(selected.empty())return outlineReadAddressOffsets(module);
  // Use source order, not pointer-set iteration order, for stable helper names
  // and debug inventories. Identical ODR helpers merge across compilation units.
  SmallVector<LoadInst *,16> loads;
  for(Function &f:module)for(Instruction &i:instructions(f))
    if(auto *load=dyn_cast<LoadInst>(&i);load && selected.contains(load))loads.push_back(load);
  auto &context=module.getContext();DIBuilder debug(module,true);
  auto *file=debug.createFile("readonly-chain-loads",".");
  auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C,file,"eBPFOS read lowering",true,"",0);
  auto *word=debug.createBasicType("unsigned long",64,dwarf::DW_ATE_unsigned);
  auto *address=debug.createPointerType(nullptr,64);
  auto signature=debug.getOrCreateTypeArray({word,address,word,word,word,word});
  auto annotations=debug.getOrCreateArray({MDTuple::get(context,{
      MDString::get(context,"btf_decl_tag"),MDString::get(context,"arg:untrusted")})});
  std::map<std::tuple<unsigned,uint64_t,bool>,Function *> helpers;
  for(LoadInst *load:loads) {
    unsigned bits=load->getType()->isPointerTy() ? 64 : load->getType()->getIntegerBitWidth();
    auto key=std::make_tuple(bits,load->getAlign().value(),load->isVolatile());
    auto [found,inserted]=helpers.try_emplace(key,nullptr);
    if(inserted) {
      std::string name="__ebpfos_read_"+std::to_string(bits)+"_a"+
          std::to_string(load->getAlign().value())+(load->isVolatile() ? "_volatile" : "");
      auto *helper=Function::Create(FunctionType::get(Type::getInt64Ty(context),
          {PointerType::get(context,0),Type::getInt64Ty(context),Type::getInt64Ty(context),
           Type::getInt64Ty(context),Type::getInt64Ty(context)},false),
          GlobalValue::LinkOnceODRLinkage,name,module);
      helper->setDSOLocal(true);helper->addFnAttr("ebpfos.checked.read");helper->addFnAttr(Attribute::NoInline);
      helper->addFnAttr(Attribute::NoUnwind);helper->addFnAttr(Attribute::NullPointerIsValid);
      helper->getArg(0)->addAttr(Attribute::NoCapture);
      auto *scope=debug.createFunction(file,helper->getName(),helper->getName(),file,1,
          debug.createSubroutineType(signature),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
      scope->replaceUnit(unit);helper->setSubprogram(scope);
      debug.createParameterVariable(scope,"address",1,file,1,address,
          true,DINode::FlagArtificial,annotations);
      for (unsigned index=1;index<5;++index)
        debug.createParameterVariable(scope,"unused"+std::to_string(index),index+1,
            file,1,word,true,DINode::FlagArtificial);
      IRBuilder<> builder(BasicBlock::Create(context,"entry",helper));
      auto *read=builder.CreateAlignedLoad(IntegerType::get(context,bits),helper->getArg(0),
          load->getAlign(),load->isVolatile());
      builder.CreateRet(builder.CreateZExt(read,Type::getInt64Ty(context)));
      for(Instruction &i:instructions(helper))i.setDebugLoc(DILocation::get(context,1,0,scope));
      found->second=helper;
    }
    IRBuilder<> builder(load);
    // LLVM permits source loads without locations, but newly introduced
    // calls in a described body require one. Line zero marks generated code.
    builder.SetCurrentDebugLocation(load->getDebugLoc() ? load->getDebugLoc() :
        DebugLoc(DILocation::get(context,0,0,load->getFunction()->getSubprogram())));
    // Define unused physical argument registers too. Otherwise a reader's
    // caller can leave a live stack pointer in r2-r5, and stock call-argument
    // liveness follows that unrelated frame through deeply nested readers.
    // The address and read contract are unchanged; these scalar zeros grant
    // no memory authority and consume no source arguments.
    auto *zero=builder.getInt64(0);
    auto *call=builder.CreateCall(found->second,{load->getPointerOperand(),zero,zero,zero,zero});
    Value *value=load->getType()->isPointerTy() ? builder.CreateIntToPtr(call,load->getType()) :
        builder.CreateTruncOrBitCast(call,load->getType());
    load->replaceAllUsesWith(value);load->eraseFromParent();
  }
  debug.finalize();return loads.size()+outlineReadAddressOffsets(module);
}
} // namespace ebpfos
