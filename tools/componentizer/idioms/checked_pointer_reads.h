// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "numeric_pointer_reads.h"
#include "checked_read_body.h"
#include "scalar_data_results.h"
#include "writable_byte_arguments.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/InstIterator.h"

namespace ebpfos {
using namespace llvm;
// Follow the complete read-only address graph, including loaded pointers.
// Writes, atomics and unknown calls exclude the graph. Returned loaded addresses
// use the existing scalar result ABI and retain their logical source contract.
// Explicit numeric conversions are leaves only when their entire use graph
// stays numeric. Full-width add/subtract, joins and casts may carry an address
// to further checked reads. Integer results do not supply pointer authority.
// Follow an encoded integer field only when its integer users reconstruct an
// address. Ordinary counter/value loads remain leaves of the memory-use graph.
inline bool readAddressWordStep(Instruction &instruction,Value &address) {
  if(!instruction.getType()->isIntegerTy(64))return false;
  if(isa<PHINode>(instruction) || isa<SelectInst>(instruction) ||
      isa<FreezeInst>(instruction))return true;
  auto *binary=dyn_cast<BinaryOperator>(&instruction);
  if(!binary)return false;
  if(binary->getOpcode()==Instruction::Add ||
      (binary->getOpcode()==Instruction::Sub && binary->getOperand(0)==&address))return true;
  // Encoded address fields also clear high bits and restore disjoint fields,
  // or XOR their representation with a source key. Keep every operand and
  // operation: these integer bits supply no allocation, alignment, lifetime
  // or pointer authority. Each reconstructed-address read is checked separately.
  return binary->getOpcode()==Instruction::And ||
      binary->getOpcode()==Instruction::Or || binary->getOpcode()==Instruction::Xor;
}
// A saved read cursor contains loaded address representations. Establish its
// SSA origins separately from its uses so saving a cursor and reading through
// it do not recursively depend on one another. Every origin must be a
// non-atomic load, typed scalar-result call or source numeric offset; incoming pointer
// arguments, globals, narrow address steps and unidentified call results fail.
// This establishes bits only, never a pointee, reference or writable address.
inline bool loadedReadAddress(Value &root) {
  if (!root.getType()->isPointerTy() || root.getType()->getPointerAddressSpace())return false;
  auto *owner=dyn_cast<Instruction>(&root);
  if (!owner)return false;
  const auto &layout=owner->getModule()->getDataLayout();
  if (layout.getPointerSizeInBits(0)!=64 || layout.isNonIntegralAddressSpace(0))return false;
  SmallVector<Value *,16> pending{&root};SmallPtrSet<Value *,32> seen;bool loaded=false;
  while (!pending.empty()) {
    auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
    auto *type=value->getType();
    if ((!type->isPointerTy() || type->getPointerAddressSpace()) && !type->isIntegerTy(64))return false;
    if (auto *load=dyn_cast<LoadInst>(value)) {
      if(load->isAtomic())return false;
      loaded=true;continue;
    }
    if(auto *call=dyn_cast<CallInst>(value)) {
      auto *callee=call->getCalledFunction();
      // The ordinary global ABI returns an integral address representation.
      // Its retained unannotated source result supplies bits, never a pointee;
      // stock verification checks the actual callee and every subsequent read.
      bool checkedWordRead=callee && type->isIntegerTy(64) &&
          call->getCallingConv()==callee->getCallingConv() && checkedReadBody(*callee) &&
          llvm::any_of(instructions(*callee),[](Instruction &instruction) {
            auto *read=dyn_cast<LoadInst>(&instruction);
            return read && read->getType()->isIntegerTy(64);
          });
      if(call->hasOperandBundles() || call->isMustTailCall() || !callee ||
          callee->isIntrinsic() || callee->isInterposable() ||
          call->getFunctionType()!=callee->getFunctionType() ||
          (!checkedWordRead && (!callee->isDeclaration() ? !addressRepresentationResult(*callee) :
           !callee->getMetadata("ebpfos.source.value-abi") || !addressRepresentationResult(*callee))))return false;
      loaded=true;continue;
    }
    if(isa<ConstantPointerNull>(value) || isa<ConstantInt>(value))continue;
    if(auto *literal=dyn_cast<ConstantExpr>(value)) {
      if(literal->getOpcode()!=Instruction::IntToPtr ||
          !literal->getOperand(0)->getType()->isIntegerTy(64) ||
          !isa<ConstantInt>(literal->getOperand(0)))return false;
      continue;
    }
    if(auto *argument=dyn_cast<Argument>(value)) {
      auto *source=mutableStorageType(scalarArgumentSource(*argument,true));
      auto *basic=dyn_cast_or_null<DIBasicType>(source);
      if(!type->isIntegerTy(64) || !basic || basic->getSizeInBits()>64 ||
          (basic->getEncoding()!=dwarf::DW_ATE_signed && basic->getEncoding()!=dwarf::DW_ATE_unsigned))return false;
      continue;
    }
    if(auto *gep=dyn_cast<GetElementPtrInst>(value)) {
      pending.push_back(gep->getPointerOperand());continue;
    }
    if(auto *freeze=dyn_cast<FreezeInst>(value)) {
      pending.push_back(freeze->getOperand(0));continue;
    }
    if(auto *cast=dyn_cast<CastInst>(value)) {
      if(!isa<BitCastInst>(cast) && !isa<PtrToIntInst>(cast) && !isa<IntToPtrInst>(cast))return false;
      pending.push_back(cast->getOperand(0));continue;
    }
    if(auto *phi=dyn_cast<PHINode>(value)) {
      for(Value *input:phi->incoming_values())pending.push_back(input);
      continue;
    }
    if(auto *select=dyn_cast<SelectInst>(value)) {
      pending.push_back(select->getTrueValue());pending.push_back(select->getFalseValue());continue;
    }
    if(auto *binary=dyn_cast<BinaryOperator>(value)) {
      if(!readAddressWordStep(*binary,*binary->getOperand(0)))return false;
      pending.push_back(binary->getOperand(0));pending.push_back(binary->getOperand(1));continue;
    }
    return false;
  }
  return loaded;
}

inline bool chainReads(Value &root,Function &owner,SmallVectorImpl<LoadInst *> &reads,
                       bool scalarView=false,bool describe=false,bool *numericIndices=nullptr) {
  SmallVector<Value *,16> pending{&root};SmallPtrSet<Value *,32> seen;
  SmallPtrSet<Value *,32> incomingViews;
  if(isa<Argument>(root))incomingViews.insert(&root);
  bool pointerLoad=isa<LoadInst>(root),wordAddress=false,returnedPointer=false,observed=false,indexed=false;
  auto numericReadIndices=[&](Value &bits,bool incoming=false) {
    bool numeric=numericAddressUses(bits,[&](User &user,Value &value,Use &use) {
      // A reader can report a cursor distance in its integer result object.
      // Close both address conversions and every numeric result observer;
      // transport incoming addresses as bits before a callee packet rewrite.
      // The result storage still needs its ordinary writable call contract.
      if(auto *difference=dyn_cast<BinaryOperator>(&user);
          difference && numericByteAddressDifference(*difference)) {
        wordAddress=true;indexed|=incoming;return true;
      }
      // A scalar output observes the incoming address bits. Transport that
      // address in the existing argument record, then check its reads; a
      // ptrtoint in a register would still have the verifier's pointer type.
      if(scalarAddressObservationStore(user,value,use)) {
        wordAddress=true;indexed|=incoming;return true;
      }
      auto *gep=dyn_cast<GetElementPtrInst>(&user);
      // An index contributes an integer offset, not an address capability.
      // Its base must already belong to this closed pointer graph. Follow
      // every resulting address use too, so an indexed write cannot hide
      // behind a numeric observation of the input pointer.
      if(!gep || &use==&gep->getOperandUse(0) || gep->getPointerAddressSpace() ||
          !seen.contains(getUnderlyingObject(gep->getPointerOperand())))return false;
      wordAddress=true;indexed|=incoming;pending.push_back(gep);return true;
    });
    // A source count, comparison or integer return also observes address
    // bits. Carry incoming bits through the existing scalar argument record;
    // register ptrtoint alone retains the verifier's pointer capability.
    // The complete use graph above still checks every reconstructed read.
    if(numeric && incoming){wordAddress=true;indexed=true;}
    return numeric;
  };
  while (!pending.empty()) {
    auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
    for (Use &use:value->uses()) {
      auto *user=use.getUser();
      if (isa<DbgVariableIntrinsic>(user) || isa<ICmpInst>(user))continue;
      if (auto *ret=dyn_cast<ReturnInst>(user);ret && value->getType()->isPointerTy() &&
          ret->getReturnValue()==value && addressRepresentationResult(*ret->getFunction())) {
        if (describe && !loadedReadAddress(*value))return false;
        returnedPointer=true;continue;
      }
      if(auto *store=dyn_cast<StoreInst>(user);store &&
          store->getValueOperand()==value && ebpfos::pointerRepresentationStore(*store)) {
        if(ebpfos::loadedReadAddress(*value))continue;
        // An incoming read cursor can also be reported as address bits in a
        // complete unowned slot. Keep closing every sibling cursor use and
        // transport the input as a word before the store; ptrtoint alone does
        // not remove a verifier pointer capability. The destination retains
        // its independent writable-storage contract.
        if(incomingViews.contains(value)) {
          wordAddress=true;indexed=true;continue;
        }
        return false;
      }
      if (value->getType()->isIntegerTy(64)) {
        // Integral 64-bit round trips retain the original address bits. Do
        // not reconstruct a capability: every downstream load is separately
        // checked through the ordinary untrusted-memory reader. Restrict the
        // address path to full-width offsets/joins and source low-tag masks;
        // truncations, writes and escapes keep their existing obligations.
        if (auto *pointer=dyn_cast<IntToPtrInst>(user)) {
          if (pointer->getAddressSpace()!=0)return false;
          if(incomingViews.contains(value))incomingViews.insert(pointer);
          pending.push_back(pointer);continue;
        }
        auto *instruction=dyn_cast<Instruction>(user);
        if (instruction && readAddressWordStep(*instruction,*value)) {
          if(incomingViews.contains(value))incomingViews.insert(instruction);
          pending.push_back(instruction);continue;
        }
        if (auto *ret=dyn_cast<ReturnInst>(user)) {
          if (ret->getReturnValue()==value && ret->getFunction()->getReturnType()->isIntegerTy())continue;
        }
        if (instruction && ebpfos::numericAddressOperation(*instruction) &&
            numericReadIndices(*instruction,incomingViews.contains(value)))continue;
        return false;
      }
      if (auto *integer=dyn_cast<PtrToIntInst>(user)) {
        if (integer->getPointerOperand()!=value)return false;
        if(incomingViews.contains(value))incomingViews.insert(integer);
        if (!numericReadIndices(*integer,incomingViews.contains(value))) {
          if (!integer->getType()->isIntegerTy(64))return false;
          wordAddress=true;pending.push_back(integer);
        }
        continue;
      }
      if (auto *load=dyn_cast<LoadInst>(user)) {
        if (load->getPointerOperand()!=value || load->isAtomic())return false;
        auto *type=load->getType();
        if (type->isPointerTy()) {
          if (type->getPointerAddressSpace()!=0)return false;
          pointerLoad=true;pending.push_back(load);
        } else if (!type->isIntegerTy(8) && !type->isIntegerTy(16) &&
                   !type->isIntegerTy(32) && !type->isIntegerTy(64))return false;
        else if(type->isIntegerTy(64) && integerAddressUse(*load)) {
          wordAddress=true;pending.push_back(load);
        }
        observed=true;
        if (load->getFunction()==&owner)reads.push_back(load);
        continue;
      }
      if (auto *gep=dyn_cast<GetElementPtrInst>(user)) {
        if (gep->getPointerOperand()!=value)return false;
        if(incomingViews.contains(value))incomingViews.insert(gep);
        pending.push_back(gep);continue;
      }
      if (auto *cast=dyn_cast<BitCastInst>(user)) {
        if (!cast->getType()->isPointerTy())return false;
        if(incomingViews.contains(value))incomingViews.insert(cast);
        pending.push_back(cast);continue;
      }
      // Freeze chooses stable bits for an undefined/poison value; it never
      // establishes a pointee, bounds or write authority. Keep the operation
      // and close every use of its result, including downstream loaded links.
      if (auto *freeze=dyn_cast<FreezeInst>(user)) {
        if (!freeze->getType()->isPointerTy() ||
            freeze->getType()->getPointerAddressSpace())return false;
        if(incomingViews.contains(value))incomingViews.insert(freeze);
        pending.push_back(freeze);continue;
      }
      if (isa<PHINode>(user) || isa<SelectInst>(user)) {
        if(incomingViews.contains(value))incomingViews.insert(cast<Instruction>(user));
        pending.push_back(cast<Instruction>(user));continue;
      }
      auto *call=dyn_cast<CallInst>(user);
      if (!call || !call->isArgOperand(&use) || call->hasOperandBundles() ||
          call->isMustTailCall())return false;
      auto *callee=call->getCalledFunction();unsigned index=call->getArgOperandNo(&use);
      // Preserve source object walks across calls instead of forcing their
      // pointer producers through a scalar-returning reader ABI.
      if(callee && index<callee->arg_size() &&
          callee->getAttributes().hasParamAttr(index,"ebpfos.typed.object"))return false;
      if (!callee || callee->isInterposable() || index>=callee->arg_size() ||
          call->getFunctionType()!=callee->getFunctionType())return false;
      auto &formal=*callee->getArg(index);
      if (!formal.getType()->isPointerTy() || formal.getType()->getPointerAddressSpace() ||
          formal.hasByValAttr() || formal.hasInAllocaAttr() || formal.hasPreallocatedAttr() ||
          formal.hasStructRetAttr())return false;
      if (callee->isDeclaration()) {
        // Whole-image preparation proved this complete read graph while the
        // real body was available. Extraction retains that profile, not a
        // replacement body or a memory capability. Recheck definitions.
        auto contract=callee->getAttributes().getParamAttr(index,"ebpfos.read.graph");
        auto representation=callee->getAttributes().getParamAttr(index,"ebpfos.address.value");
        bool readResult=representation.isStringAttribute() &&
            representation.getValueAsString()=="read-result";
        bool ordinaryRead=contract.isStringAttribute() && contract.getValueAsString()=="read";
        if(!ordinaryRead) {
          if(!readResult)return false;
          // This representation profile can also return the incoming view.
          // Close every use of that result in this caller; a returned pointer
          // or reconstructed word must not conceal a write or escape.
          if(call->getType()->isPointerTy()) {
            if(!addressRepresentationResult(*callee))return false;
            pending.push_back(call);
          } else if(call->getType()->isIntegerTy() && integerAddressUse(*call))
            pending.push_back(call);
        }
        observed=true;continue;
      }
      if(incomingViews.contains(value))incomingViews.insert(&formal);
      pending.push_back(&formal);
    }
  }
  if(numericIndices)*numericIndices=indexed;
  if (describe)return observed;
  return (pointerLoad || scalarView || wordAddress) &&
      (observed || (returnedPointer && isa<LoadInst>(root)));
}

// A complete unowned output slot may save a cursor that is also read here.
// The data-flow check supplies only loaded bits; the complete use graph must
// still exclude writes through the cursor, atomics, escapes and unknown calls.
inline bool checkedReadAddressRepresentation(Value &root) {
  auto *value=dyn_cast<Instruction>(&root);
  if(!value)return false;
  // A derived cursor may be saved after its last read. Close every loaded
  // origin's entire use graph, including sibling uses, rather than requiring
  // another read of the saved suffix. The origin walk still excludes incoming
  // pointers, non-NULL fabricated arms, integer reconstruction and atomics.
  SmallVector<LoadInst *,8> reads;
  if(loadedPointerRepresentation(root,[&](LoadInst &origin) {
        return chainReads(origin,*value->getFunction(),reads,true);
      }))return true;
  reads.clear();
  if(!loadedReadAddress(root))return false;
  return chainReads(root,*value->getFunction(),reads,true);
}

// An actual source integer is already a scalar in the global ABI. Follow its
// numeric address calculation without changing that ABI. All address origins
// must be unannotated integer inputs or constants: a pointer conversion or a
// loaded word must retain its own read-graph obligations, including exclusions
// for narrowed pointer round trips. Every reconstructed address use is closed.
inline bool integerReadSource(Argument &argument) {
  if(!argument.getType()->isIntegerTy() ||
      argument.getParent()->getAttributes().hasParamAttr(argument.getArgNo(),"ebpfos.address.word"))return false;
  auto *source=scalarArgumentSource(argument);
  if(auto *original=argument.getParent()->getMetadata("ebpfos.source.value-abi")) {
    auto *signature=original->getNumOperands()==1 ?
        dyn_cast_or_null<DISubroutineType>(original->getOperand(0)) : nullptr;
    if(!signature || signature->getTypeArray().size()!=argument.getParent()->arg_size()+1 ||
        signature->getTypeArray()[argument.getArgNo()+1]!=source)return false;
  }
  while(auto *derived=dyn_cast_or_null<DIDerivedType>(source)) {
    if(!derived->getAnnotations().empty())return false;
    unsigned tag=derived->getTag();
    if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
       tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)return false;
    source=derived->getBaseType();
  }
  auto *basic=dyn_cast_or_null<DIBasicType>(source);
  unsigned bits=argument.getType()->getIntegerBitWidth();
  return basic && basic->getSizeInBits()==bits &&
      (bits==8 || bits==16 || bits==32 || bits==64) &&
      (basic->getEncoding()==dwarf::DW_ATE_signed || basic->getEncoding()==dwarf::DW_ATE_unsigned ||
       basic->getEncoding()==dwarf::DW_ATE_signed_char || basic->getEncoding()==dwarf::DW_ATE_unsigned_char);
}
inline bool sourceIntegerAddress(Value &root,SmallVectorImpl<Argument *> &origins) {
  SmallVector<Value *,16> pending{&root};SmallPtrSet<Value *,32> seen;
  while(!pending.empty()) {
    auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
    if(!value->getType()->isIntegerTy() || value->getType()->getIntegerBitWidth()>64)return false;
    if(isa<ConstantInt>(value))continue;
    if(auto *argument=dyn_cast<Argument>(value)) {
      if(!integerReadSource(*argument))return false;
      origins.push_back(argument);
      continue;
    }
    auto *instruction=dyn_cast<Instruction>(value);
    if(!instruction || !numericAddressOperation(*instruction))return false;
    // Intrinsic operands include the callee; only its numeric arguments
    // contribute to the representation.
    if(auto *call=dyn_cast<IntrinsicInst>(instruction)) {
      for(Value *operand:call->args())pending.push_back(operand);
    } else for(Value *operand:instruction->operands())pending.push_back(operand);
  }
  return true;
}
inline bool integerInputReads(Argument &argument,SmallVectorImpl<LoadInst *> &reads) {
  if(!integerReadSource(argument) || !integerAddressUse(argument))return false;
  SmallVector<Argument *,8> origins{&argument};SmallPtrSet<Argument *,16> seen;
  while(!origins.empty()) {
    auto *origin=origins.pop_back_val();if(!seen.insert(origin).second)continue;
    if(!numericAddressUses(*origin,[&](User &user,Value &value,Use &use) {
      auto *pointer=dyn_cast<IntToPtrInst>(&user);
      return pointer && &use==&pointer->getOperandUse(0) && !pointer->getAddressSpace() &&
          sourceIntegerAddress(value,origins) && chainReads(*pointer,*argument.getParent(),reads,true);
    }))return false;
  }
  return true;
}

// A source formal can describe only the compiler's ordinary read ABI.
// Keep qualifiers and explicit ownership/address-space annotations intact.
inline bool readGraphSourceArgument(Argument &argument) {
  auto &function=*argument.getParent();auto *scope=function.getSubprogram();
  if (!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
      argument.hasByValAttr() || argument.hasInAllocaAttr() || argument.hasPreallocatedAttr() ||
      argument.hasStructRetAttr() || !scope || !scope->getType())return false;
  auto signature=scope->getType()->getTypeArray();
  if (signature.size()!=function.arg_size()+1)return false;
  auto *source=dyn_cast_or_null<DIType>(signature[argument.getArgNo()+1]);
  auto *type=source;SmallPtrSet<DIType *,8> seen;
  while (auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
    if (!seen.insert(type).second || !derived->getAnnotations().empty())return false;
    unsigned tag=derived->getTag();
    if (tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
        tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
    type=derived->getBaseType();
  }
  auto *pointer=dyn_cast_or_null<DIDerivedType>(type);
  if (!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
      pointer->getSizeInBits()!=64 || pointer->getDWARFAddressSpace() ||
      !pointer->getAnnotations().empty() || !readonlySourcePointee(pointer->getBaseType()))return false;
  bool described=false,conflict=false;
  auto inspect=[&](DILocalVariable *variable) {
    if (variable->getScope()!=scope || variable->getArg()!=argument.getArgNo()+1)return;
    described=true;conflict|=variable->getType()!=source || !variable->getAnnotations().empty();
  };
  for (DINode *node:scope->getRetainedNodes())if(auto *v=dyn_cast<DILocalVariable>(node))inspect(v);
  for (Instruction &instruction:instructions(function)) {
    if(auto *v=dyn_cast<DbgVariableIntrinsic>(&instruction))inspect(v->getVariable());
    for(DPValue &v:instruction.getDbgValueRange())inspect(v.getVariable());
  }
  return described && !conflict;
}
// An ordinary call may read a writer's record without becoming a writer.
// Recheck available bodies; only the prepared whole-image read profile can
// describe a declaration. This supplies no extent, native identity or effects.
inline bool closedReadArgumentCall(CallBase &call,Use &use) {
  if(!isa<CallInst>(call) || !call.isArgOperand(&use) || call.hasOperandBundles() ||
      cast<CallInst>(call).isMustTailCall())return false;
  auto *callee=call.getCalledFunction();
  if(!callee || callee->isInterposable() || callee->isVarArg() ||
      call.getFunctionType()!=callee->getFunctionType())return false;
  unsigned index=call.getArgOperandNo(&use);if(index>=callee->arg_size())return false;
  if(callee->getAttributes().hasParamAttr(index,"ebpfos.typed.object"))return false;
  auto *formal=callee->getArg(index);
  if(!formal->getType()->isPointerTy() || formal->getType()->getPointerAddressSpace() ||
      formal->hasByValAttr() || formal->hasInAllocaAttr() || formal->hasPreallocatedAttr() ||
      formal->hasStructRetAttr())return false;
  if(!callee->isDeclaration()) {
    SmallVector<LoadInst *,8> reads;
    return readGraphSourceArgument(*formal) && chainReads(*formal,*callee,reads,true,true);
  }
  auto profile=callee->getAttributes().getParamAttr(index,"ebpfos.read.graph");
  return profile.isStringAttribute() && profile.getValueAsString()=="read";
}

// Retain access information before each whole-image body becomes an extracted
// global with declarations for its callees. This changes no source instruction
// and adds no LLVM readonly, nonnull or dereferenceable promise. Each callee
// remains compiled and independently checked by the stock verifier.
inline unsigned markReadGraphContracts(Module &module) {
  const auto &layout=module.getDataLayout();
  if (layout.getPointerSizeInBits(0)!=64 || layout.isNonIntegralAddressSpace(0))return 0;
  unsigned changed=0;
  for (Function &function:module) {
    if (function.isDeclaration() || function.isInterposable())continue;
    for (Argument &argument:function.args()) {
      auto previous=function.getAttributes().getParamAttr(argument.getArgNo(),"ebpfos.read.graph");
      SmallVector<LoadInst *,8> reads;
      if (!readGraphSourceArgument(argument) || !chainReads(argument,function,reads,false,true)) {
        // Re-preparing a changed body must not export an obsolete profile to
        // callers whose extracted units can see only its declaration.
        if (previous.isStringAttribute()) {
          function.removeParamAttr(argument.getArgNo(),"ebpfos.read.graph");++changed;
        }
        continue;
      }
      if (previous.isStringAttribute() && previous.getValueAsString()=="read")continue;
      argument.addAttr(Attribute::get(module.getContext(),"ebpfos.read.graph","read"));++changed;
    }
  }
  return changed;
}

// A loaded pointer may feed only the closed read graph above. The lowering
// must outline the original slot load and every selected downstream read;
// this predicate alone supplies no pointee authority.
inline bool checkedPointerRead(LoadInst &load) {
  SmallVector<LoadInst *,8> reads;
  return !load.isAtomic() && load.getType()->isPointerTy() &&
      !load.getType()->getPointerAddressSpace() &&
      chainReads(load,*load.getFunction(),reads);
}
} // namespace ebpfos
