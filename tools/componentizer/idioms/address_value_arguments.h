// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../component_link/parameter_debug.h"
#include "../component_link/transport_abi.h"
#include "../debug_linkage.h"
#include "readonly_source_types.h"
#include "code_value_source.h"
#include "source_callable_abi.h"
#include "numeric_address_uses.h"
#include "integer_field_observations.h"
#include "numeric_pointer_reads.h"
#include "scalar_data_results.h"
#include "checked_pointer_reads.h"
#include "pointer_exchange_values.h"
#include "user_address_values.h"
#include "read_loads.h"
#include "checked_read_body.h"
#include "record_representation_transfers.h"
#include "identity_only_function_tables.h"
#include "llvm/Analysis/TargetTransformInfo.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/ValueHandle.h"
#include "llvm/Transforms/Utils/LowerMemIntrinsics.h"

namespace ebpfos {
// Forwarding an address to an ignored formal does not observe its value.
// Preparation records this requirement before extraction replaces bodies by
// declarations. Recheck available bodies, including forwarding chains; retain
// every call and reject any memory access, comparison, escape or special ABI.
inline bool unusedAddressArgument(llvm::Argument &argument) {
  using namespace llvm;
  SmallVector<Argument *, 8> pending{&argument}; SmallPtrSet<Argument *, 16> seen;
  while (!pending.empty()) {
    auto *value = pending.pop_back_val(); if (!seen.insert(value).second) continue;
    for (Use &use : value->uses()) {
      if (isa<DbgVariableIntrinsic>(use.getUser())) continue;
      auto *call = dyn_cast<CallInst>(use.getUser());
      auto *callee = call ? call->getCalledFunction() : nullptr;
      if (!callee || !call->isArgOperand(&use) || call->isMustTailCall() ||
          call->hasOperandBundles() || call->getFunctionType() != callee->getFunctionType()) return false;
      unsigned index = call->getArgOperandNo(&use);
      if (index >= callee->arg_size() || call->paramHasAttr(index, Attribute::ByVal) ||
          call->paramHasAttr(index, Attribute::StructRet) || call->paramHasAttr(index, Attribute::InAlloca)) return false;
      auto descriptor = callee->getAttributes().getParamAttr(index, "ebpfos.address.value");
      if (!descriptor.isStringAttribute() || descriptor.getValueAsString() != "unused") return false;
      if (!callee->isDeclaration()) pending.push_back(callee->getArg(index));
    }
  }
  return true;
}
// Hashing and comparing an incoming address consumes its representation, even
// when the hash indexes a different object. Close every pointer use: no
// dereference, reconstructed pointer, escaped call or acquired memory authority.
static inline bool numericAddressArgument(llvm::Argument &argument) {
  using namespace llvm;
  SmallVector<Value *, 8> pending{&argument}; SmallPtrSet<Value *, 16> seen;
  bool observed = false;
  while (!pending.empty()) {
    auto *value = pending.pop_back_val(); if (!seen.insert(value).second) continue;
    for (User *user : value->users()) {
      if (isa<DbgVariableIntrinsic>(user)) continue;
      if (auto *integer = dyn_cast<PtrToIntInst>(user)) {
        if (integer->getType()->getIntegerBitWidth() > 64 ||
            !numericAddressUses(*integer,[](User &user, Value &value, Use &use) {
              return numericAddressIndex(user,value,use) ||
                  integerFieldAddressObservationStore(user,value,use);
            })) return false;
        observed = true; continue;
      }
      if (isa<ICmpInst>(user)) { observed = true; continue; }
      // Saving a full address in declared unowned representation storage
      // observes its bits. The destination keeps its own bounded write ABI;
      // this value obtains no pointee, reference or publication authority.
      if (auto *store = dyn_cast<StoreInst>(user); store &&
          store->getValueOperand() == value && pointerRepresentationStore(*store)) {
        observed = true; continue;
      }
      if (auto *gep = dyn_cast<GetElementPtrInst>(user)) {
        if (gep->getPointerOperand() != value || gep->getPointerAddressSpace()) return false;
        pending.push_back(gep); continue;
      }
      if (auto *cast = dyn_cast<BitCastInst>(user)) {
        if (!cast->getType()->isPointerTy() || cast->getType()->getPointerAddressSpace()) return false;
        pending.push_back(cast); continue;
      }
      return false;
    }
  }
  return observed;
}
// A stored code value is not a reference to readable memory. Keep its exact
// representation in the existing caller-owned scalar ABI; the logical source
// prototype and all stores still govern target/effect analysis. This supplies
// neither a new code identity nor permission to invoke an unknown callback.
inline bool codeValueArgument(llvm::Argument &argument) {
  using namespace llvm;
  if(!codeValueSourceArgument(argument))return false;
  SmallVector<Value *,8> pending{&argument};SmallPtrSet<Value *,16> seen;
  bool observed=false;
  while(!pending.empty()) {
    Value *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
    for(Use &use:value->uses()) {
      User *user=use.getUser();
      if(isa<DbgVariableIntrinsic>(user))continue;
      if(auto *store=dyn_cast<StoreInst>(user);store &&
          &use==&store->getOperandUse(0) && !store->isAtomic()) {observed=true;continue;}
      if(auto *compare=dyn_cast<ICmpInst>(user);compare && compare->isEquality()) {
        observed=true;continue;
      }
      // Forwarding is a value use when the real destination formal has the
      // same closed code-only use graph. Extracted declarations retain the
      // existing code descriptor; available bodies must still be rechecked.
      // This conveys neither readable memory nor an invocation target set.
      if(auto *call=dyn_cast<CallInst>(user)) {
        auto *callee=call->getCalledFunction();
        if(!call->isArgOperand(&use) || !callee || callee->isVarArg() ||
            callee->isIntrinsic() || callee->hasFnAttribute(Attribute::Naked) ||
            call->getFunctionType()!=callee->getFunctionType() ||
            call->getCallingConv()!=callee->getCallingConv() ||
            call->isMustTailCall() || call->hasOperandBundles())return false;
        auto *formal=callee->getArg(call->getArgOperandNo(&use));
        if(!codeValueSourceArgument(*formal))return false;
        if(callee->isDeclaration()) {
          auto descriptor=callee->getAttributes().getParamAttr(formal->getArgNo(),
              "ebpfos.address.value");
          if(!descriptor.isStringAttribute() || descriptor.getValueAsString()!="code")return false;
          observed=true;
        } else pending.push_back(formal);
        continue;
      }
      auto *instruction=dyn_cast<Instruction>(user);
      if(instruction && instruction->getType()->isPointerTy() &&
          !instruction->getType()->getPointerAddressSpace() &&
          (isa<PHINode>(instruction) || isa<SelectInst>(instruction) ||
           isa<FreezeInst>(instruction) || isa<BitCastInst>(instruction))) {
        pending.push_back(instruction);continue;
      }
      return false;
    }
  }
  return observed;
}
// An explicit integral-pointer observation needs the pointer's bits, not a
// pointer register. Recover that physical value ABI before argument packing.
// Numeric-only and unused inputs use scalar words. Excess closed read-only
// addresses use words in the caller-owned tail, with loads in stock readers.
// Closed pointer chains retain their loaded bits; every downstream read is
// checked too, so loading an address never grants memory authority.
// Unused inputs become zero words. Stored code values retain their bits;
// data writes, unknown memory operations,
// escaped callable interfaces remain unchanged. A returned read view uses the
// same caller-owned words so its address can reach the scalar result register.
// Close the complete local address graph. The only forwarding permitted is
// an ordinary reader emitted by this compiler, whose body is verified too.
// Atomic reads, writes and unknown calls stay excluded. Returning an address
// requires a separate representation profile; it never supplies a pointee.

inline bool readAddressArgument(llvm::Argument &argument,
                                llvm::SmallPtrSetImpl<llvm::LoadInst *> &reads,
                                llvm::SmallPtrSetImpl<llvm::Argument *> *forwarded = nullptr,
                                llvm::SmallPtrSetImpl<llvm::MemCpyInst *> *copies = nullptr,
                                bool *returnedAddress = nullptr) {
  using namespace llvm;
  SmallVector<Value *, 16> pending{&argument}; SmallPtrSet<Value *, 32> seen;
  bool observed = false;
  while (!pending.empty()) {
    auto *value = pending.pop_back_val(); if (!seen.insert(value).second) continue;
    for (Use &use : value->uses()) {
      auto *user = use.getUser();
      if (isa<DbgVariableIntrinsic>(user) || isa<ICmpInst>(user)) continue;
      if (auto *ret = dyn_cast<ReturnInst>(user); returnedAddress && ret &&
          ret->getReturnValue() == value && value->getType()->isPointerTy() &&
          addressRepresentationResult(*ret->getFunction())) {
        // Loaded address results already cross the ordinary scalar read ABI.
        // Only an incoming or mixed view needs a new argument-word interface.
        *returnedAddress |= !loadedReadAddress(*value);
        continue;
      }
      if (returnedAddress && value->getType()->isIntegerTy(64)) {
        if (auto *pointer=dyn_cast<IntToPtrInst>(user)) {
          if (pointer->getAddressSpace()) return false;
          pending.push_back(pointer);continue;
        }
        auto *instruction=dyn_cast<Instruction>(user);
        if (instruction && readAddressWordStep(*instruction,*value)) {
          pending.push_back(instruction);continue;
        }
        if (instruction && numericAddressOperation(*instruction) &&
            numericAddressUses(*instruction, numericAddressIndex)) continue;
        if (auto *ret=dyn_cast<ReturnInst>(user);ret &&
            ret->getReturnValue()==value && ret->getFunction()->getReturnType()->isIntegerTy()) continue;
        // A callee visited earlier in this module may already use address
        // words. Follow its real body below, including its returned view.
        auto *call=dyn_cast<CallInst>(user);
        auto *callee=call ? call->getCalledFunction() : nullptr;
        if (!callee || !call->isArgOperand(&use) ||
            call->getArgOperandNo(&use)>=callee->arg_size() ||
            !callee->getAttributes().hasParamAttr(call->getArgOperandNo(&use),
                                                 "ebpfos.address.word")) return false;
      }
      // A complete unowned output slot observes address representations.
      // The closed input graph, including every sibling use of a saved cursor,
      // is transported as words before this store. Neither an incoming cursor
      // nor a loaded address obtains writable authority from those bits.
      if (auto *store = dyn_cast<StoreInst>(user); store &&
          store->getValueOperand() == value && pointerRepresentationStore(*store)) continue;
      if (auto *integer = dyn_cast<PtrToIntInst>(user)) {
        if (integer->getPointerOperand() != value || !integer->getType()->isIntegerTy() ||
            integer->getType()->getIntegerBitWidth() > 64) return false;
        if (!numericAddressUses(*integer, numericAddressIndex)) {
          if (!returnedAddress || !integer->getType()->isIntegerTy(64)) return false;
          pending.push_back(integer);
        }
        continue;
      }
      if (auto *load = dyn_cast<LoadInst>(user)) {
        auto *type = load->getType();
        if (load->getPointerOperand() != value || load->isAtomic() ||
            (!type->isIntegerTy(8) && !type->isIntegerTy(16) &&
             !type->isIntegerTy(32) && !type->isIntegerTy(64) &&
             !(type->isPointerTy() && !type->getPointerAddressSpace()))) return false;
        if (type->isPointerTy()) pending.push_back(load);
        else if (returnedAddress && type->isIntegerTy(64) && integerAddressUse(*load))
          pending.push_back(load);
        reads.insert(load); observed = true; continue;
      }
      if (auto *gep = dyn_cast<GetElementPtrInst>(user)) {
        if (gep->getPointerOperand() != value || gep->getPointerAddressSpace()) return false;
        pending.push_back(gep); continue;
      }
      if (auto *instruction = dyn_cast<Instruction>(user);
          instruction && (isa<PHINode>(instruction) || isa<SelectInst>(instruction) ||
                          isa<BitCastInst>(instruction) || isa<FreezeInst>(instruction))) {
        if (!instruction->getType()->isPointerTy() || instruction->getType()->getPointerAddressSpace()) return false;
        pending.push_back(instruction); continue;
      }
      auto *call = dyn_cast<CallInst>(user);
      // memcpy observes source bytes, while its destination retains its own
      // writable capability. Expand selected copies before extraction so the
      // ordinary read rules see every byte load, including in forwarded bodies.
      // An address also used as the destination fails the same closed graph.
      if (auto *copy = dyn_cast_or_null<MemCpyInst>(call)) {
        if (&use != &copy->getArgOperandUse(1) || copy->getRawSource() != value ||
            copy->isVolatile() || copy->hasOperandBundles() || copy->isMustTailCall() ||
            copy->getSourceAddressSpace() ||
            copy->getDestAddressSpace() || !copy->getLength()->getType()->isIntegerTy() ||
            copy->getLength()->getType()->getIntegerBitWidth() > 64) return false;
        if (copies) copies->insert(copy);
        observed = true;
        continue;
      }
      auto *callee = call ? call->getCalledFunction() : nullptr;
      if (!call || !call->isArgOperand(&use) || call->hasOperandBundles() ||
          call->isMustTailCall() || !callee ||
          callee->isInterposable() || call->getFunctionType() != callee->getFunctionType()) return false;
      unsigned index = call->getArgOperandNo(&use);
      if (index >= callee->arg_size()) return false;
      auto &formal = *callee->getArg(index);
      // Follow a reader's returned address as well as its input. Otherwise a
      // caller could hide a write or escape behind a read-only forwarding call.
      if (returnedAddress && call->getType()->isPointerTy()) {
        if (!addressRepresentationResult(*callee)) return false;
        pending.push_back(call);
      } else if (returnedAddress && call->getType()->isIntegerTy(64) &&
                 integerAddressUse(*call)) {
        // Scalar wrappers can return address bits. Reconstructed uses still
        // belong to this graph; a wrapper must not conceal a write or escape.
        pending.push_back(call);
      }
      if (callee->isDeclaration()) {
        auto contract=callee->getAttributes().getParamAttr(index,"ebpfos.read.graph");
        auto representation=callee->getAttributes().getParamAttr(index,"ebpfos.address.value");
        bool returnedRead=returnedAddress && representation.isStringAttribute() &&
            representation.getValueAsString()=="read-result";
        if ((!contract.isStringAttribute() || contract.getValueAsString()!="read") &&
            !returnedRead) return false;
        if (returnedRead) *returnedAddress=true;
        observed=true;
        continue;
      }
      if (index == 0 && checkedReadBody(*callee)) {
        observed = true;
        continue;
      }
      // Close ordinary forwarding through the real callee body, including
      // other scalar or output arguments. Only a retained whole-image contract
      // describes a declaration; available formals must satisfy the same
      // read/representation graph and exclude special memory ABIs.
      auto *description=scalarArgumentSource(formal,true);
      if (returnedAddress && formal.getType()->isIntegerTy(64) && description &&
          callee->getAttributes().hasParamAttr(index,"ebpfos.address.word")) {
        auto *original=callee->getMetadata("ebpfos.source.value-abi");
        auto *signature=original && original->getNumOperands()==1 ?
            dyn_cast_or_null<DISubroutineType>(original->getOperand(0)) : nullptr;
        if (!signature || signature->getTypeArray().size()!=callee->arg_size()+1) return false;
        description=dyn_cast_or_null<DIType>(signature->getTypeArray()[index+1]);
      }
      auto *source = dyn_cast_or_null<DIDerivedType>(mutableStorageType(description));
      if (formal.hasByValAttr() || formal.hasInAllocaAttr() || formal.hasPreallocatedAttr() ||
          formal.hasStructRetAttr() || !source || source->getTag() != dwarf::DW_TAG_pointer_type ||
          source->getSizeInBits() != 64 || source->getDWARFAddressSpace() ||
          !source->getAnnotations().empty() || !readonlySourcePointee(source->getBaseType())) return false;
      if (forwarded) forwarded->insert(&formal);
      pending.push_back(&formal);
    }
  }
  return observed || (returnedAddress && *returnedAddress);
}

// Source record offsets can precede a checked read while the incoming memory
// register is still nullable. Move only these closed read addresses to words;
// a source non-null fact already usable at the offset needs no new interface.
inline bool nullableReadOffsets(llvm::Argument &argument, llvm::DominatorTree &dominance) {
  using namespace llvm;
  SmallVector<Value *,8> pending{&argument};SmallPtrSet<Value *,16> seen;
  const auto &layout=argument.getParent()->getParent()->getDataLayout();
  while(!pending.empty()) {
    Value *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
    for(User *user:value->users()) {
      if(auto *gep=dyn_cast<GetElementPtrInst>(user)) {
        if(gep->getPointerOperand()!=value)continue;
        if(!gep->hasAllZeroIndices() &&
            !isKnownNonZero(value,layout,0,nullptr,gep,&dominance))return true;
        pending.push_back(gep);
      } else if(isa<BitCastInst>(user) || isa<PHINode>(user) || isa<SelectInst>(user) ||
                isa<FreezeInst>(user))
        pending.push_back(cast<Value>(user));
    }
  }
  return false;
}

static inline unsigned lowerAddressValueArguments(llvm::Module &module, bool describeOnly = false,
                                           llvm::Function *only = nullptr,
                                           llvm::ArrayRef<unsigned> zeroExtentInputs = {}) {
  using namespace llvm;
  const auto &layout = module.getDataLayout();
  if (layout.getPointerSizeInBits(0) != 64 || layout.isNonIntegralAddressSpace(0)) return 0;
  SmallVector<Function *, 16> functions;
  for (Function &function : module)
    if (!only || &function == only) functions.push_back(&function);
  // Prove index readers and recheck prepared reader slots before changing any
  // callee interface or outlining its loads. Keep only each owner's loads;
  // actual callees remain independently compiled and verified.
  DenseMap<Argument *,SmallVector<WeakTrackingVH,8>> indexedReaders;
  DenseMap<Argument *,SmallVector<WeakTrackingVH,8>> checkedReturnedReaders;
  SmallPtrSet<Argument *,32> copiedReaders;
  for(Function *function:functions) {
    if(function->isDeclaration() || function->hasFnAttribute("ebpfos.scalar-tail"))continue;
    DominatorTree dominance(*function);
    for(Argument &argument:function->args()) {
      // A complete record-copy source already carries its source byte extent.
      // Expanding it here would erase the transfer graph used by that existing
      // ABI and make later read outlining mistake it for an address-word slot.
      if(recordRepresentationReader(argument))continue;
      auto profile=function->getAttributes().getParamAttr(argument.getArgNo(),"ebpfos.address.value");
      bool prepared=profile.isStringAttribute() && profile.getValueAsString()=="read";
      SmallPtrSet<LoadInst *,32> copyReads;
      SmallPtrSet<MemCpyInst *,16> copies;
      // Optimization can reconstruct a prepared byte loop as memcpy. Type
      // recovery may already have attached the untrusted formal annotation;
      // recheck the complete body and the source eligibility below.
      if((readGraphSourceArgument(argument) || prepared) &&
          readAddressArgument(argument,copyReads,nullptr,&copies) && !copies.empty())
        copiedReaders.insert(&argument);
      // A callee's physical tail introduces local stores at its callers.
      // Prove the complete original returned-view graph before any interface
      // changes, rather than mistaking those compiler stores for source escapes.
      bool returned=false;
      SmallPtrSet<LoadInst *,32> returnedLoads;
      if(readAddressArgument(argument,returnedLoads,nullptr,nullptr,&returned) && returned) {
        auto &saved=checkedReturnedReaders[&argument];
        for(auto *load:returnedLoads)
          if(load->getFunction()==function)saved.push_back(load);
      }
      SmallVector<LoadInst *,8> reads;bool indexed=false;
      if((readGraphSourceArgument(argument) || prepared) &&
          chainReads(argument,*function,reads,true,true,&indexed) &&
          (indexed || prepared || nullableReadOffsets(argument,dominance))) {
        auto &saved=indexedReaders[&argument];
        for(LoadInst *read:reads)saved.emplace_back(read);
      }
    }
  }
  unsigned changed = 0;
  // A leaf rewrite inserts scalar-packet uses in its callers. Analyze the
  // original closed forwarding graph before changing any callable, so source
  // order cannot erase the caller's proved code-only representation uses.
  SmallPtrSet<Argument *,32> checkedCodeValues;
  for(Function *function:functions)
    if(!function->isDeclaration())
      for(Argument &argument:function->args())
        if(argument.getType()->isPointerTy() && codeValueArgument(argument))
          checkedCodeValues.insert(&argument);
  for (Function *old : functions) {
    if (!describeOnly && fixedSourceCallable(*old)) continue;
    // The caller-owned tail already has its complete memory ABI. Its address
    // is not another source address input to transport in a nested record.
    if(old->hasFnAttribute("ebpfos.scalar-tail"))continue;
    if ((old->isDeclaration() && old->getSection() == ".ksyms") ||
        (describeOnly && old->isDeclaration()) || old->isVarArg() ||
        old->hasFnAttribute(Attribute::Naked) || old->hasFnAttribute(Attribute::AllocSize)) continue;
    auto *result = old->getReturnType();
    if (!result->isVoidTy() &&
        !(result->isIntegerTy() && result->getIntegerBitWidth() <= 64) &&
        !(result->isPointerTy() && !result->getPointerAddressSpace())) continue;
    // A musttail site constrains its enclosing callable's prototype too.
    if (llvm::any_of(instructions(*old), [](Instruction &instruction) {
          auto *call = dyn_cast<CallBase>(&instruction);
          return call && call->isMustTailCall();
        })) continue;
    unsigned pointers = 0;
    for (Argument &argument : old->args()) pointers += argument.getType()->isPointerTy();
    bool wide = old->arg_size() > 5 && pointers > 4;
    // An unobserved pointer needs no pointee in the physical prototype, even
    // when the register ABI fits. In particular, void* on an empty tracepoint
    // stub has no reference size for the stock verifier. Reuse the existing
    // zero-word ABI; retain evaluation of every actual argument and the logical
    // source signature. Declarations require the prepared unused descriptor.
    // Closed exchange inputs and user-address copies need caller-owned
    // words even when the original register ABI fits. A scalar-return caller
    // can consume a callee's returned input view too; close both the formal
    // and call-result uses before selecting this representation interface.
    bool representations = llvm::any_of(old->args(), [&](Argument &argument) {
      auto descriptor=old->getAttributes().getParamAttr(argument.getArgNo(), "ebpfos.address.value");
      SmallPtrSet<LoadInst *,32> reads;bool returned=false;
      bool returnedRead=!old->isDeclaration() &&
          argument.getType()->isPointerTy() &&
          readAddressArgument(argument,reads,nullptr,nullptr,&returned) && returned;
      return argument.getType()->isPointerTy() &&
          ((old==only && is_contained(zeroExtentInputs,argument.getArgNo())) ||
           (!old->isDeclaration() && unusedAddressArgument(argument)) ||
           (descriptor.isStringAttribute() && descriptor.getValueAsString()=="unused") ||
           numericAddressArgument(argument) || checkedCodeValues.contains(&argument) ||
           (descriptor.isStringAttribute() && descriptor.getValueAsString()=="code") || (descriptor.isStringAttribute() &&
           descriptor.getValueAsString()=="i64" && unusedAddressArgument(argument)) ||
           returnedRead || checkedReturnedReaders.contains(&argument) || copiedReaders.contains(&argument) || indexedReaders.contains(&argument) || exchangeAddressArgument(argument) || userAddressArgument(argument) || (old->isDeclaration() &&
           descriptor.isStringAttribute() && (descriptor.getValueAsString()=="exchange" || descriptor.getValueAsString()=="user" ||
               descriptor.getValueAsString()=="i64" ||
               descriptor.getValueAsString()=="read" ||
               descriptor.getValueAsString()=="read-result")));
    });
    if (!wide && !representations) continue;
    auto *scope = old->getSubprogram();
    if (!scope || !scope->getType() || scope->getType()->getTypeArray().size() != old->arg_size() + 1) continue;
    SmallVector<CallInst *, 8> callers;
    bool unsupported = false;
    for (Use &use : old->uses()) {
      auto *call = dyn_cast<CallInst>(use.getUser());
      if (!call || !call->isCallee(&use) || call->getCalledFunction() != old ||
          call->getFunctionType() != old->getFunctionType() ||
          call->isMustTailCall() || call->hasOperandBundles()) { unsupported = true; continue; }
      callers.push_back(call);
    }
    if (unsupported && !describeOnly && !identityOnlyFunctionTables(*old)) continue;
    SmallVector<unsigned, 8> selected;
    SmallVector<unsigned, 8> discarded;
    SmallVector<unsigned, 8> numericViews;
    SmallVector<unsigned, 8> codeViews;
    SmallVector<unsigned, 8> readers;
    SmallVector<unsigned, 8> returnedReaders;
    SmallVector<unsigned, 8> readCandidates;
    SmallPtrSet<LoadInst *, 32> selectedReads;
    bool describedReads = llvm::any_of(old->args(), [&](Argument &argument) {
      auto attribute = old->getAttributes().getParamAttr(argument.getArgNo(), "ebpfos.address.value");
      return attribute.isStringAttribute() &&
          (attribute.getValueAsString() == "read" || attribute.getValueAsString() == "read-result");
    });
    auto signature = scope->getType()->getTypeArray();
    for (Argument &argument : old->args()) {
      if (!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace()) continue;
      if (recordRepresentationReader(argument)) continue;
      bool eligible = true, observed = false;
      bool unused = unusedAddressArgument(argument);
      auto descriptor = old->getAttributes().getParamAttr(argument.getArgNo(), "ebpfos.address.value");
      bool numericDescriptor = descriptor.isStringAttribute() && descriptor.getValueAsString() == "i64";
      bool numeric = !old->isDeclaration() ? numericAddressArgument(argument) : numericDescriptor;
      bool codeDescriptor=descriptor.isStringAttribute() && descriptor.getValueAsString()=="code";
      bool code=!old->isDeclaration() ? checkedCodeValues.contains(&argument) :
          codeDescriptor && codeValueSourceArgument(argument);
      // Optimization can erase a prepared observation. Retain its word slot,
      // while a changed body with actual uses must satisfy the graph again.
      if (numericDescriptor && unused) { unused = false; numeric = true; }
      if (codeDescriptor && unused && codeValueSourceArgument(argument)) { unused = false; code = true; }
      SmallPtrSet<LoadInst *, 32> argumentReads;
      bool returned=false;
      bool read = !old->isDeclaration() && readAddressArgument(argument, argumentReads);
      // A native entry with no compiled callers may already have a zero-size
      // untrusted input contract. It grants no object capability; its address
      // bits can cross the scalar ABI even through local loop-state transport.
      // Keep all uses and reverify the resulting body normally. When the read
      // graph is available, retain the existing independently checked readers.
      numeric |= old==only && is_contained(zeroExtentInputs,argument.getArgNo()) && !read;
      bool returnedRead = !old->isDeclaration() &&
          readAddressArgument(argument,argumentReads,nullptr,nullptr,&returned) && returned;
      if(auto saved=checkedReturnedReaders.find(&argument);saved!=checkedReturnedReaders.end()) {
        returnedRead=true;
        for(auto &handle:saved->second)
          if(auto *load=dyn_cast_or_null<LoadInst>(handle))argumentReads.insert(load);
      }
      bool indexedRead=indexedReaders.contains(&argument);
      bool copiedRead=copiedReaders.contains(&argument);
      read |= returnedRead || indexedRead;
      bool returnedDescriptor = descriptor.isStringAttribute() &&
          descriptor.getValueAsString() == "read-result";
      bool readDescriptor = returnedDescriptor ||
          (descriptor.isStringAttribute() && descriptor.getValueAsString() == "read");
      bool discard = descriptor.isStringAttribute() && descriptor.getValueAsString() == "unused";
      bool described = descriptor.isStringAttribute() &&
          (descriptor.getValueAsString() == "i64" || code || descriptor.getValueAsString() == "exchange" || descriptor.getValueAsString() == "user" || discard || readDescriptor);
      if (old->isDeclaration() && !described) continue;
      bool exchange = !old->isDeclaration() ? exchangeAddressArgument(argument) :
          descriptor.isStringAttribute() && descriptor.getValueAsString()=="exchange";
      bool userAddress = !old->isDeclaration() ? userAddressArgument(argument) :
          descriptor.isStringAttribute() && descriptor.getValueAsString()=="user";
      if (!wide && !unused && !numeric && !code && !exchange && !userAddress && !returnedRead && !indexedRead && !copiedRead && !readDescriptor) continue;
      if (old->isDeclaration()) { unused = discard; read = readDescriptor;returnedRead=returnedDescriptor; }
      // Extraction and later optimization must use the prepared slot choice.
      // If its reads disappear, retain the same physical address-word ABI.
      if (!old->isDeclaration() && readDescriptor && unused) {
        unused = false; read = true;returnedRead=returnedDescriptor;
      }
      // Pointer promises and special ABI slots cannot become scalar promises.
      // Keep only noundef on the new integer; readonly/nocapture describe the
      // original pointer's unused memory capability and do not affect its bits.
      // A nonnull input promise is not a scalar-word attribute. Reads remain
      // independently checked; only defined source calls need preservation.
      auto ordinary = [&](AttributeSet attributes) {
        return llvm::all_of(attributes, [&](Attribute attribute) {
          if (attribute.isStringAttribute())
            return attribute.getKindAsString() == "ebpfos.btf.pointee" ||
                // A closed numeric graph observes only address bits. These
                // inferred object roles must not pin that representation to
                // a nominal pointer. A closed read graph may likewise drop
                // an inferred read-only role. Declaration contracts below
                // still exclude trusted, nonnull and stronger interfaces.
                ((numeric || (read && old->getAttributes().hasParamAttr(
                     argument.getArgNo(),"ebpfos.inferred.read.object"))) &&
                            (attribute.getKindAsString() == "ebpfos.typed.object" ||
                             attribute.getKindAsString() == "ebpfos.inferred.read.object")) ||
                // Like LLVM nonnull, this compiler fact carries no value or
                // capability once every non-debug use is absent. Declaration
                // contracts below remain checked; live pointers keep the fact.
                (unused && attribute.getKindAsString() == "ebpfos.inferred.nonnull") ||
                attribute.getKindAsString() == "ebpfos.address.value" ||
                // This extent records a source access through the old
                // pointer. A closed representation graph has no such memory
                // parameter: its reads are checked independently. Retain no
                // pointer requirement on the new scalar word. Explicit source
                // contracts are still excluded by the declaration checks.
                ((read || numeric || unused || code) &&
                 attribute.getKindAsString() == "ebpfos.required.memory.extent") ||
                (attribute.getKindAsString() == "ebpfos.read.graph" &&
                 attribute.getValueAsString() == "read");
          // These are optimizer facts about the original pointer, not a
          // different calling convention. Drop them with the pointer value;
          // retaining them on an integer would be invalid. In particular,
          // literal string callers may carry dereferenceable while the
          // extracted root has no callers. Both must choose the same ABI.
          if ((numeric || returnedRead || indexedRead || copiedRead || readDescriptor) && attribute.isIntAttribute()) {
            auto kind=attribute.getKindAsEnum();
            return kind==Attribute::Alignment || kind==Attribute::Dereferenceable ||
                kind==Attribute::DereferenceableOrNull;
          }
          if ((numeric || returnedRead || indexedRead || copiedRead || readDescriptor) && attribute.isEnumAttribute() &&
              attribute.getKindAsEnum()==Attribute::NoAlias) return true;
          return !attribute.isStringAttribute() && attribute.isEnumAttribute() &&
              (attribute.getKindAsEnum() == Attribute::NoUndef ||
               attribute.getKindAsEnum() == Attribute::ReadOnly ||
               attribute.getKindAsEnum() == Attribute::ReadNone ||
               attribute.getKindAsEnum() == Attribute::NoCapture ||
               attribute.getKindAsEnum() == Attribute::Returned ||
               attribute.getKindAsEnum() == Attribute::NonNull);
        });
      };
      eligible &= ordinary(old->getAttributes().getParamAttrs(argument.getArgNo()));
      for (CallInst *call : callers)
        eligible &= ordinary(call->getAttributes().getParamAttrs(argument.getArgNo()));
      auto *source = dyn_cast_or_null<DIType>(signature[argument.getArgNo() + 1]);
      // A BTF type tag describes the logical pointer kind. A completely
      // unobserved value can keep that kind solely in source.value-abi: the
      // physical zero word transports no address or memory capability. This
      // does not erase parameter declaration contracts or tagged pointer uses.
      auto unusedTypeTags = [&](DIDerivedType *type) {
        if (!unused) return false;
        auto *annotations = type->getAnnotations().get();
        return !annotations || llvm::all_of(annotations->operands(), [](const MDOperand &metadata) {
          auto *annotation = dyn_cast_or_null<MDNode>(metadata.get());
          return annotation && annotation->getNumOperands() == 2 &&
              isa_and_nonnull<MDString>(annotation->getOperand(0)) &&
              cast<MDString>(annotation->getOperand(0))->getString() == "btf_type_tag" &&
              isa_and_nonnull<MDString>(annotation->getOperand(1));
        });
      };
      SmallPtrSet<DIType *, 8> seen;
      while (auto *derived = dyn_cast_or_null<DIDerivedType>(source)) {
        if (!seen.insert(source).second || (!derived->getAnnotations().empty() &&
            !(userAddress && derived==userAddressType(source)) &&
            !unusedTypeTags(derived))) { eligible = false; break; }
        auto tag = derived->getTag();
        if (tag != dwarf::DW_TAG_typedef && tag != dwarf::DW_TAG_const_type &&
            tag != dwarf::DW_TAG_volatile_type && tag != dwarf::DW_TAG_restrict_type) break;
        source = derived->getBaseType();
      }
      auto *pointer = dyn_cast_or_null<DIDerivedType>(source);
      eligible &= pointer && pointer->getTag() == dwarf::DW_TAG_pointer_type &&
          pointer->getSizeInBits() == 64 &&
          (!numeric || !pointer->getDWARFAddressSpace()) &&
          (pointer->getAnnotations().empty() || unusedTypeTags(pointer) ||
           (userAddress && userAddressType(pointer)));
      auto inspect = [&](DILocalVariable *variable) {
        if (variable->getScope() != scope || variable->getArg() != argument.getArgNo() + 1) return;
        eligible &= variable->getType() == signature[argument.getArgNo() + 1];
        auto *annotations = variable->getAnnotations().get();
        if (!annotations) return;
        // Inferred object roles can outlive preparation of a closed numeric
        // address argument. Recheck all uses and the exact source profile;
        // only its representation crosses the existing address-word ABI.
        if(numeric && argumentPointerRepresentation(argument) &&
            scalarArgumentSource(argument,false,false,true)==signature[argument.getArgNo()+1])return;
        for (const MDOperand &metadata : annotations->operands()) {
          auto *annotation = dyn_cast_or_null<MDNode>(metadata.get());
          auto *kind = annotation && annotation->getNumOperands() == 2 ?
              dyn_cast<MDString>(annotation->getOperand(0)) : nullptr;
          auto *value = kind ? dyn_cast<MDString>(annotation->getOperand(1)) : nullptr;
          // Type recovery gives unused formals zero-extent untrusted memory.
          // Dropping this unused capability cannot authorize a memory access.
          eligible &= (unused || read || numeric || code) && kind && value && kind->getString() == "btf_decl_tag" &&
              (value->getString() == "arg:untrusted" ||
               (unused && value->getString() == "arg:address"));
        }
      };
      if (read) read = readonlySourcePointee(pointer ? pointer->getBaseType() : nullptr);
      for (DINode *node : scope->getRetainedNodes())
        if (auto *variable = dyn_cast<DILocalVariable>(node)) inspect(variable);
      for (User *user : argument.users()) {
        if (auto *value = dyn_cast<DbgVariableIntrinsic>(user)) { inspect(value->getVariable()); continue; }
        if (read || unused || numeric || code || (userAddress && describeOnly)) continue;
        auto *conversion = dyn_cast<PtrToIntInst>(user);
        eligible &= conversion && conversion->getType()->isIntegerTy() &&
            conversion->getType()->getIntegerBitWidth() <= 64;
        observed |= conversion != nullptr;
      }
      for (Instruction &instruction : instructions(*old)) {
        if (auto *value = dyn_cast<DbgVariableIntrinsic>(&instruction)) inspect(value->getVariable());
        for (DPValue &value : instruction.getDbgValueRange()) inspect(value.getVariable());
      }
      if (eligible && (unused || read || numeric || code || observed || (userAddress && describeOnly) || (old->isDeclaration() && described))) {
        if (read) {
          // Copy sources need the same checked byte reads even when their
          // original arguments fit the registers. Keep the source copy's
          // length, destination, alignment and zero-length branch; its input
          // address is representation bits, never a new memory capability.
          if (returnedRead || indexedRead || copiedRead || (!wide && readDescriptor)) {
            selected.push_back(argument.getArgNo());readers.push_back(argument.getArgNo());
            if(returnedRead)returnedReaders.push_back(argument.getArgNo());continue;
          }
          if (!describedReads || readDescriptor) readCandidates.push_back(argument.getArgNo());
          continue;
        }
        selected.push_back(argument.getArgNo());
        if (numeric) numericViews.push_back(argument.getArgNo());
        if (code) codeViews.push_back(argument.getArgNo());
        if (unused) discarded.push_back(argument.getArgNo());
      }
    }
    // A ptrtoint remains a pointer register to the BPF verifier. Read addresses
    // therefore belong only in the caller-owned argument record, never in a
    // scalar register argument. Returning readers always use address words;
    // other readers need slots only to leave four pointer registers.
    for (unsigned index : readCandidates) {
      if (pointers - selected.size() <= 4) break;
      selected.push_back(index); readers.push_back(index);
    }
    if (selected.empty() || pointers - selected.size() > 4) continue;
    // Identity-only table references permit dropping unused capabilities,
    // never scalarizing a live pointer or changing a callable read interface.
    if (unsupported && !describeOnly && selected.size()!=discarded.size())continue;
    if (!old->isDeclaration()) {
      SmallPtrSet<MemCpyInst *, 16> selectedCopies;
      for (unsigned index : readers) {
        SmallPtrSet<LoadInst *, 32> reads;
        bool returned=false;
        readAddressArgument(*old->getArg(index), reads, nullptr, &selectedCopies,
            is_contained(returnedReaders,index) ? &returned : nullptr);
      }
      // The baseline TTI emits byte transfers, preserving copy length,
      // alignment and zero-length behavior without introducing native vectors.
      TargetTransformInfo tti(layout);
      SmallVector<MemCpyInst *, 16> orderedCopies;
      if (!selectedCopies.empty())
        for (Function &function : module) for (Instruction &instruction : instructions(function))
          if (auto *copy = dyn_cast<MemCpyInst>(&instruction); copy && selectedCopies.contains(copy))
            orderedCopies.push_back(copy);
      for (MemCpyInst *copy : orderedCopies) {
        expandMemCpyAsLoop(copy, tti);
        copy->eraseFromParent();
      }
      if (!orderedCopies.empty()) {
        errs() << "ADDRESS_READ_COPIES " << old->getName() << " copies=" << orderedCopies.size() << '\n';
      }
      for (unsigned index : readers) {
        SmallPtrSet<LoadInst *, 32> reads;
        bool returned=false;
        readAddressArgument(*old->getArg(index), reads,nullptr,nullptr,
            is_contained(returnedReaders,index) ? &returned : nullptr);
        selectedReads.insert(reads.begin(), reads.end());
        if(auto found=indexedReaders.find(old->getArg(index));found!=indexedReaders.end())
          for(auto &value:found->second)
            if(auto *load=dyn_cast_or_null<LoadInst>(value))selectedReads.insert(load);
      }
    }
    if (describeOnly) {
      // Each extracted caller retains these read-only forwarding contracts;
      // definitions recheck the complete graph rather than trusting the tag.
      for (unsigned index : readers) {
        // Returning an incoming view is a representation ABI, not the ordinary
        // non-escaping read profile consumed by record writers.
        if (is_contained(returnedReaders,index)) continue;
        SmallPtrSet<Argument *,32> forwarded;
        SmallPtrSet<LoadInst *,32> reads;
        if (!readAddressArgument(*old->getArg(index),reads,&forwarded)) continue;
        for (Argument *formal : forwarded)
          formal->addAttr(Attribute::get(module.getContext(),"ebpfos.read.graph","read"));
      }
      // A callback table still has its C prototype during binding analysis.
      // Carry the proven value requirement through extraction; each real
      // body is checked again, and declarations use that same physical ABI.
      unsigned newReaders = 0;
      for (unsigned index : selected) {
        StringRef value = is_contained(discarded, index) ? "unused" :
            is_contained(codeViews,index) ? "code" : is_contained(returnedReaders,index) ? "read-result" :
            is_contained(readers, index) ? "read" : exchangeAddressArgument(*old->getArg(index)) ? "exchange" : userAddressArgument(*old->getArg(index)) ? "user" : "i64";
        auto original = old->getAttributes().getParamAttr(index, "ebpfos.address.value");
        if (original.isStringAttribute() && original.getValueAsString() == value) continue;
        old->addParamAttr(index, Attribute::get(module.getContext(), "ebpfos.address.value", value));
        ++changed;
        newReaders += value == "read" || value == "read-result";
      }
      if (!old->getMetadata("ebpfos.source.value-abi"))
        old->setMetadata("ebpfos.source.value-abi", MDNode::get(module.getContext(), {scope->getType()}));
      if (newReaders) errs() << "ADDRESS_READ_ABI " << old->getName() << " arguments=" << newReaders << '\n';
      continue;
    }
    if (!old->isDeclaration()) {
      outlineReadLoads(module, selectedReads);
      // SelectionDAG can expand an ordinary libc-named call into new loads
      // after this address-word rewrite (fixed-size bcmp, for example). Those
      // loads would bypass the checked source reads. Preserve the real compiled
      // forwarding call and its callee body rather than invoking late builtin
      // recognition on an interface whose memory arguments have changed.
      if (!readers.empty() || (old==only && !zeroExtentInputs.empty()))
        for (Instruction &instruction : instructions(*old))
          if (auto *call = dyn_cast<CallInst>(&instruction);
              call && !call->isInlineAsm() && !isa<IntrinsicInst>(call))
            call->addFnAttr(Attribute::NoBuiltin);
    }
    SmallVector<Type *, 8> types;
    auto reducedAttributes = [&](AttributeList original) {
      SmallVector<AttributeSet, 8> parameters;
      for (Argument &argument : old->args()) {
        auto source = original.getParamAttrs(argument.getArgNo());
        if (is_contained(selected, argument.getArgNo())) {
          AttrBuilder bits(module.getContext());
          if (source.hasAttribute(Attribute::NoUndef)) bits.addAttribute(Attribute::NoUndef);
          // ptrtoint preserves the verifier's pointer register type. Carry
          // real address bits only in caller-owned slots, including numeric
          // observations; zero values for ignored inputs may use registers.
          if (!is_contained(discarded, argument.getArgNo())) bits.addAttribute("ebpfos.address.word");
          // Keep the read requirement while other source callers in this
          // module still see this declaration's address-word interface.
          if (is_contained(returnedReaders,argument.getArgNo()))
            bits.addAttribute("ebpfos.address.value","read-result");
          source = AttributeSet::get(module.getContext(), bits);
        }
        parameters.push_back(source);
      }
      return AttributeList::get(module.getContext(), original.getFnAttrs(), original.getRetAttrs(), parameters);
    };
    for (Argument &argument : old->args())
      types.push_back(is_contained(selected, argument.getArgNo()) ? Type::getInt64Ty(module.getContext()) : argument.getType());
    ::component_link::retainArgumentTransport(*old);
    auto *next = Function::Create(FunctionType::get(result, types, false), old->getLinkage(),
        old->getAddressSpace(), "", &module);
    next->copyAttributesFrom(old); next->setAttributes(reducedAttributes(old->getAttributes()));
    next->setMetadata("ebpfos.verifier.scope", old->getMetadata("ebpfos.verifier.scope"));
    next->setCallingConv(old->getCallingConv());
    // Integer addresses no longer describe argmem to LLVM. Retain all actual
    // effects, widening the summary rather than claiming unrelated memory is free.
    if (!readers.empty() || (old==only && !zeroExtentInputs.empty())) next->setMemoryEffects(MemoryEffects::unknown());
    next->setMetadata("ebpfos.source.value-abi", old->getMetadata("ebpfos.source.value-abi") ?
        old->getMetadata("ebpfos.source.value-abi") : MDNode::get(module.getContext(), {scope->getType()}));
    next->setMetadata("ebpfos.source.transport-abi",old->getMetadata("ebpfos.source.transport-abi"));
    next->takeName(old); next->splice(next->begin(), old);
    for (Argument &argument : old->args()) {
      auto *replacement = next->getArg(argument.getArgNo()); replacement->takeName(&argument);
      if (!is_contained(selected, argument.getArgNo())) { argument.replaceAllUsesWith(replacement); continue; }
      SmallVector<PtrToIntInst *, 8> conversions;
      for (User *user : argument.users()) if (auto *conversion = dyn_cast<PtrToIntInst>(user)) conversions.push_back(conversion);
      for (PtrToIntInst *conversion : conversions) {
        IRBuilder<> builder(conversion); builder.SetCurrentDebugLocation(conversion->getDebugLoc());
        conversion->replaceAllUsesWith(builder.CreateZExtOrTrunc(replacement, conversion->getType()));
        conversion->eraseFromParent();
      }
      if (next->isDeclaration()) continue;
      if (is_contained(readers, argument.getArgNo()) || is_contained(numericViews, argument.getArgNo()) ||
          is_contained(codeViews, argument.getArgNo())) {
        IRBuilder<> builder(&*next->getEntryBlock().getFirstInsertionPt());
        argument.replaceAllUsesWith(builder.CreateIntToPtr(replacement, argument.getType(),
            is_contained(readers, argument.getArgNo()) ? "read.address" : "address.value"));
        continue;
      }
      if (is_contained(discarded, argument.getArgNo())) {
        argument.replaceAllUsesWith(UndefValue::get(argument.getType()));
        continue;
      }
      // Only source debug observations remain. Keep their logical pointer
      // value through a debug-only round trip, removed by ordinary DCE.
      IRBuilder<> builder(&*next->getEntryBlock().getFirstInsertionPt());
      argument.replaceAllUsesWith(builder.CreateIntToPtr(replacement, argument.getType(), "address.debug"));
    }
    next->setSubprogram(scope); old->setSubprogram(nullptr);
    DIBuilder debug(module, true);
    auto *word = debug.createBasicType("__ebpfos_address_bits", 64, dwarf::DW_ATE_unsigned);
    auto *unusedWord = discarded.empty() ? word :
        debug.createBasicType("__ebpfos_unused_argument", 64, dwarf::DW_ATE_unsigned);
    SmallVector<Metadata *, 8> description(signature.begin(), signature.end());
    for (unsigned index : selected)
      description[index + 1] = is_contained(discarded, index) ? unusedWord : word;
    if (next->isDeclaration()) {
      next->setSubprogram(DISubprogram::get(module.getContext(), scope->getScope(),
          scope->getName(), scope->getLinkageName(), scope->getFile(), scope->getLine(),
          debug.createSubroutineType(debug.getOrCreateTypeArray(description)), scope->getScopeLine(),
          scope->getContainingType(), scope->getVirtualIndex(), scope->getThisAdjustment(),
          scope->getFlags(), scope->getSPFlags(), scope->getUnit(), scope->getTemplateParams(),
          scope->getDeclaration(), nullptr, scope->getThrownTypes(), scope->getAnnotations(),
          scope->getTargetFuncName()));
    } else {
    auto *revised = MDNode::replaceWithDistinct(scope->clone());
    rebaseDebugSubprogram(*next, revised); scope = revised;
    DenseMap<DILocalVariable *, DILocalVariable *> variables;
    auto local = [&](DILocalVariable *variable) {
      if (variable->getScope() != scope || !variable->getArg() || !is_contained(selected, variable->getArg() - 1)) return variable;
      auto [found, inserted] = variables.try_emplace(variable, nullptr);
      if (inserted) found->second = DILocalVariable::get(module.getContext(), scope,
          variable->getName(), variable->getFile(), variable->getLine(), variable->getType(),
          0, variable->getFlags(), variable->getAlignInBits(), variable->getAnnotations());
      return found->second;
    };
    SmallVector<Metadata *, 8> retained;
    for (DINode *node : scope->getRetainedNodes()) retained.push_back(isa<DILocalVariable>(node) ? local(cast<DILocalVariable>(node)) : node);
    for (unsigned index : selected) retained.push_back(debug.createParameterVariable(scope,
        "address_bits" + std::to_string(index), index + 1, scope->getFile(), scope->getLine(),
        cast<DIType>(description[index + 1]), false));
    for (Instruction &instruction : instructions(*next)) {
      if (auto *value = dyn_cast<DbgVariableIntrinsic>(&instruction)) value->setVariable(local(value->getVariable()));
      for (DPValue &value : instruction.getDbgValueRange()) value.setVariable(local(value.getVariable()));
    }
    scope->replaceType(debug.createSubroutineType(debug.getOrCreateTypeArray(description)));
    scope->replaceRetainedNodes(debug.getOrCreateArray(retained));
    }
    debug.finalize();
    for (CallInst *call : callers) {
      IRBuilder<> builder(call); builder.SetCurrentDebugLocation(call->getDebugLoc());
      SmallVector<Value *, 8> values;
      for (unsigned index = 0; index < call->arg_size(); ++index) {
        Value *value = call->getArgOperand(index);
        if (is_contained(discarded, index)) value = builder.getInt64(0);
        else if (is_contained(selected, index)) value = builder.CreatePtrToInt(value, builder.getInt64Ty());
        values.push_back(value);
      }
      auto *replacement = builder.CreateCall(next, values);
      replacement->setCallingConv(call->getCallingConv());
      replacement->setAttributes(reducedAttributes(call->getAttributes()));
      if (!readers.empty() || (old==only && !zeroExtentInputs.empty())) replacement->setMemoryEffects(MemoryEffects::unknown());
      replacement->copyMetadata(*call); replacement->takeName(call);
      call->replaceAllUsesWith(replacement); call->eraseFromParent();
    }
    errs() << "ADDRESS_VALUE_ARGUMENTS " << next->getName() << " arguments=" << selected.size()
           << " unused=" << discarded.size() << " read=" << readers.size() << '\n';
    // Opaque function-address leaves keep their identity and logical source
    // prototype. Direct calls above already carry the checked physical ABI.
    old->replaceAllUsesWith(next);
    changed += selected.size(); old->eraseFromParent();
  }
  if(describeOnly)changed+=retainScalarDataResults(module);
  return changed;
}
} // namespace ebpfos
