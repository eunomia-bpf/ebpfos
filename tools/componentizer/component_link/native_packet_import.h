// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "import_abi.h"
#include "../native_set/call_witness.h"

// Reconcile a compiler-private packet with an already checked native C import.
// The planning declaration has no body and is never emitted. Pointer arguments
// come only from their original SSA ptrtoint operand, never recovered bits.
static unsigned restoreNativePacketImports(llvm::Module &module,ebpfos::ImageTypes &types,
                                           llvm::json::Array &report) {
 using namespace llvm;
 using namespace component_link::compiled_import;
 SmallVector<Function *,8> declarations;
 for(auto &f:module)if(f.isDeclaration() && f.getSection()==".ksyms")declarations.push_back(&f);
 unsigned restored=0;
 for(auto *source:declarations) {
  SmallVector<CallInst *,8> calls;
  Attribute descriptor;
  bool valid=!source->use_empty() && !source->isVarArg() && !source->getAddressSpace() &&
    source->getCallingConv()==CallingConv::C && !source->hasFnAttribute(Attribute::AllocSize) &&
    module.getDataLayout().getPointerSizeInBits()==64 && Triple(module.getTargetTriple()).isBPF() &&
    !module.getDataLayout().isNonIntegralPointerType(PointerType::get(module.getContext(),0));
  for(unsigned i=0;i<source->arg_size();++i)
   for(auto kind:{Attribute::ByVal,Attribute::ByRef,Attribute::StructRet,Attribute::InAlloca,
       Attribute::Preallocated,Attribute::Nest,Attribute::SwiftSelf,Attribute::SwiftError,Attribute::SwiftAsync})
    valid &= !source->hasParamAttribute(i,kind);
  for(auto &use:source->uses()) {
   auto *call=dyn_cast<CallInst>(use.getUser());
   if(!call || !call->isCallee(&use) || !ebpfos::native_set::checkedNativeCall(*call) ||
      call->hasFnAttr(Attribute::AllocSize)){valid=false;break;}
   auto attr=call->getFnAttr("ebpfos.scalar-tail");
   if(!attr.isStringAttribute() || (descriptor.isValid() && attr!=descriptor)){valid=false;break;}
   for(unsigned i=0;i<call->arg_size();++i)
    for(auto kind:{Attribute::ByVal,Attribute::ByRef,Attribute::StructRet,Attribute::InAlloca,
        Attribute::Preallocated,Attribute::Nest,Attribute::SwiftSelf,Attribute::SwiftError,Attribute::SwiftAsync})
     valid &= !call->getAttributes().hasParamAttr(i,kind);
   descriptor=attr;calls.push_back(call);
  }
  if(!valid || !descriptor.isValid() || calls.empty())continue;
  const auto *witness=ebpfos::native_set::checkedNativeCall(*calls.front());
  unsigned native=mdconst::extract<ConstantInt>(witness->getOperand(2))->getZExtValue();
  unsigned prototypeId=mdconst::extract<ConstantInt>(witness->getOperand(3))->getZExtValue();
  auto *entryType=types.image.type(native);
  auto *prototype=types.image.type(prototypeId);
  if(!entryType || !btf_is_func(entryType) || entryType->type!=prototypeId ||
     types.image.name(native)!=source->getName() || !prototype || !btf_is_func_proto(prototype) ||
     btf_vlen(prototype)>5)continue;
  auto *logical=logicalSignature(*source);
  if(!logical || logical->getTypeArray().size()!=btf_vlen(prototype)+1)continue;
  for(unsigned i=0;i<logical->getTypeArray().size();++i)
   valid &= ebpfos::objectParameterLayout(types,i?btf_params(prototype)[i-1].type:prototype->type,
                 dyn_cast_or_null<DIType>(logical->getTypeArray()[i]));
  if(!valid || registerType(types,prototype->type,module.getContext())!=source->getReturnType())continue;
  auto planner=std::unique_ptr<Function>(Function::Create(source->getFunctionType(),
       GlobalValue::ExternalLinkage,"",nullptr));
  planner->setCallingConv(source->getCallingConv());planner->setAttributes(calls.front()->getAttributes());
  PacketImport layout;
  if(!packetLayout(*planner,btf_vlen(prototype),layout) ||
     !planner->hasParamAttribute(layout.registers.size(),Attribute::NoCapture) ||
     !planner->hasParamAttribute(layout.registers.size(),Attribute::ReadOnly))continue;
  SmallVector<Type *,5> arguments;
  SmallVector<AttributeSet,5> attributes(btf_vlen(prototype));
  for(unsigned i=0;i<btf_vlen(prototype);++i) {
   auto *type=registerType(types,btf_params(prototype)[i].type,module.getContext());
   if(!type || type->isVoidTy()){valid=false;break;}
   arguments.push_back(type);
  }
  if(!valid)continue;
  for(unsigned i=0;i<layout.registers.size();++i) {
   unsigned index=layout.registers[i];
   valid &= source->getArg(i)->getType()==arguments[index];
   attributes[index]=source->getAttributes().getParamAttrs(i);
  }
  for(unsigned i=0;i<layout.indices.size();++i) {
   unsigned index=layout.indices[i];auto *type=arguments[index];
   valid &= type->isPointerTy()?(layout.widths[i]==64 && layout.flags[i].empty()):type->isIntegerTy(layout.widths[i]);
   AttrBuilder abi(module.getContext());
   for(auto pair:{std::make_pair('s',Attribute::SExt),std::make_pair('z',Attribute::ZExt),std::make_pair('r',Attribute::InReg)})
    if(layout.flags[i].find(pair.first)!=std::string::npos)abi.addAttribute(pair.second);
   attributes[index]=AttributeSet::get(module.getContext(),abi);
  }
  SmallVector<PacketCall,8> proofs;
  for(auto *call:calls) {
   PacketCall proof;
   if(!valid || !packetValues(*call,*planner,layout,proof)){valid=false;break;}
   for(unsigned i=0;i<layout.indices.size();++i)if(arguments[layout.indices[i]]->isPointerTy()) {
    if(auto *bits=dyn_cast<PtrToIntOperator>(proof.words[i]);bits &&
       bits->getPointerOperand()->getType()==arguments[layout.indices[i]])proof.words[i]=bits->getPointerOperand();
    else if(auto *zero=dyn_cast<ConstantInt>(proof.words[i]);zero && zero->isZero())
     proof.words[i]=ConstantPointerNull::get(cast<PointerType>(arguments[layout.indices[i]]));
    else valid=false;
   }
   proofs.push_back(std::move(proof));
  }
  if(!valid)continue;
  auto *entry=Function::Create(FunctionType::get(source->getReturnType(),arguments,false),
      source->getLinkage(),source->getAddressSpace(),"",&module);
  entry->takeName(source);entry->setSection(source->getSection());entry->setVisibility(source->getVisibility());
  entry->setDSOLocal(source->isDSOLocal());entry->setCallingConv(CallingConv::C);
  entry->setAttributes(AttributeList::get(module.getContext(),
    source->getAttributes().getFnAttrs().removeAttribute(module.getContext(),"ebpfos.scalar-tail"),
    source->getAttributes().getRetAttrs(),attributes));
  SmallVector<std::pair<unsigned,MDNode *>,8> metadata;source->getAllMetadata(metadata);
  for(auto [kind,node]:metadata)entry->setMetadata(kind,node);
  SmallPtrSet<Function *,8> callers;
  for(auto &proof:proofs) {
   auto *call=proof.call;IRBuilder<> builder(call);SmallVector<Value *,5> values(arguments.size(),nullptr);
   for(unsigned i=0;i<layout.registers.size();++i)values[layout.registers[i]]=call->getArgOperand(i);
   for(unsigned i=0;i<layout.indices.size();++i) {
    unsigned index=layout.indices[i];values[index]=arguments[index]->isPointerTy()?proof.words[i]:builder.CreateTruncOrBitCast(proof.words[i],arguments[index]);
   }
   auto *next=builder.CreateCall(entry,values);next->setCallingConv(CallingConv::C);
   next->setAttributes(AttributeList::get(module.getContext(),
     call->getAttributes().getFnAttrs().removeAttribute(module.getContext(),"ebpfos.scalar-tail"),
     call->getAttributes().getRetAttrs(),attributes));
   next->copyMetadata(*call);next->setDebugLoc(call->getDebugLoc());next->takeName(call);
   callers.insert(call->getFunction());call->replaceAllUsesWith(next);call->eraseFromParent();
  }
  source->eraseFromParent();
  legacy::FunctionPassManager cleanup(&module);cleanup.add(createSROAPass(true));cleanup.add(createDeadCodeEliminationPass());
  cleanup.doInitialization();for(auto *caller:callers)cleanup.run(*caller);cleanup.doFinalization();
  report.push_back(json::Object{{"function",entry->getName().str()},{"status","native_packet_restored"},
                    {"calls",int(proofs.size())},{"packet_fields",int(layout.indices.size())}});
  restored+=proofs.size();
 }
 return restored;
}
