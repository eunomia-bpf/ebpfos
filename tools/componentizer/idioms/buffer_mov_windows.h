// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "buffer_size_arguments.h"
#include "buffer_cursor_windows.h"
#include "../plan/koperation_emitter.h"
#include "llvm/Analysis/AssumptionCache.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Analysis/TargetLibraryInfo.h"
#include "llvm/Transforms/Utils/Local.h"

namespace ebpfos {
inline llvm::Value *bufferAddressSeed(llvm::Value *value,unsigned bits) {
  using namespace llvm;
  if (auto *truncate=dyn_cast<TruncInst>(value)) {
    if (!truncate->getType()->isIntegerTy(bits))return nullptr;
    value=truncate->getOperand(0);
  }
  auto *cast=dyn_cast<PtrToIntInst>(value);
  if (cast && cast->getType()->isIntegerTy(64))return cast->getPointerOperand();
  // An MC cursor may already be a full-width register word. Its identity
  // with this load's address is checked below, not inferred from its type.
  return value->getType()->isIntegerTy(64)?value:nullptr;
}
inline bool bufferFaultPredicate(llvm::Value *condition,llvm::Value *status,
                                 llvm::CallInst *call,bool faultWhenTrue=true) {
  using namespace llvm;
  auto *compare=dyn_cast<ICmpInst>(condition);
  if (!compare || compare->getPredicate()!=
      (faultWhenTrue?ICmpInst::ICMP_NE:ICmpInst::ICMP_EQ))return false;
  for (unsigned i=0;i<2;++i) {
    auto *zero=dyn_cast<ConstantInt>(compare->getOperand(i));
    auto *load=dyn_cast<LoadInst>(compare->getOperand(1-i));
    if (!zero || !zero->isZero() || !load || !load->getType()->isIntegerTy(32) ||
        load->isVolatile() || load->isAtomic() || load->getPointerOperand()!=status ||
        load->getParent()!=call->getParent())continue;
    // The condition must read this operation's fresh status. Pointer identity
    // alone does not exclude a stale read or an intervening aliasing write.
    for (Instruction *next=call->getNextNode();next;next=next->getNextNode()) {
      if (next==load)return true;
      if (next->mayWriteToMemory() || isa<CallBase>(next))break;
    }
  }
  return false;
}
// LLVM can merge an always-inline machine wrapper's two register results as
// an aggregate select. Expose only already-observed scalar fields; preserve
// the original predicate and both values, including the independent status.
inline unsigned splitBufferResultSelects(llvm::Function &function) {
  using namespace llvm;
  SmallVector<SelectInst *,8> selections;
  for (Instruction &instruction:instructions(function))
    if (auto *select=dyn_cast<SelectInst>(&instruction);select && select->getType()->isStructTy())
      selections.push_back(select);
  unsigned changed=0;
  for (SelectInst *select:selections) {
    SmallVector<std::tuple<ExtractValueInst *,Value *,Value *>,4> fields;
    bool supported=true;
    auto field=[](Value *aggregate,unsigned index)->Value * {
      while (auto *insert=dyn_cast<InsertValueInst>(aggregate)) {
        if (insert->getNumIndices()!=1)return nullptr;
        if (*insert->idx_begin()==index)return insert->getInsertedValueOperand();
        aggregate=insert->getAggregateOperand();
      }
      return nullptr;
    };
    for (User *user:select->users()) {
      if (isa<DbgInfoIntrinsic>(user))continue;
      auto *extract=dyn_cast<ExtractValueInst>(user);
      if (!extract || extract->getNumIndices()!=1 || !extract->getType()->isIntegerTy()) {supported=false;break;}
      auto *yes=field(select->getTrueValue(),*extract->idx_begin());
      auto *no=field(select->getFalseValue(),*extract->idx_begin());
      if (!yes || !no) {supported=false;break;}
      fields.push_back({extract,yes,no});
    }
    if (!supported || fields.empty())continue;
    IRBuilder<> builder(select);
    for (auto [extract,yes,no]:fields) {
      extract->replaceAllUsesWith(builder.CreateSelect(select->getCondition(),yes,no));
      extract->eraseFromParent();
    }
    RecursivelyDeleteTriviallyDeadInstructions(select);
    ++changed;
  }
  return changed;
}
// Replace a fixed access only after proving both its cursor identity and its
// unsigned window at this access. The actual verifier still checks the whole
// original base/count and the output-status pointer; no range is assumed.
inline unsigned lowerBufferMovWindows(llvm::Module &module) {
  using namespace llvm;
  std::map<unsigned,unsigned> oldLoads;
  std::map<std::pair<unsigned,bool>,unsigned> loads;
  std::map<unsigned,unsigned> stores;
  if (auto *bindings=module.getNamedMetadata("ebpfos.koperation.bindings"))
    for (MDNode *binding:bindings->operands()) {
      auto *name=binding->getNumOperands()==2?dyn_cast<MDString>(binding->getOperand(0)):nullptr;
      auto *id=name?mdconst::dyn_extract<ConstantInt>(binding->getOperand(1)):nullptr;
      if (!name || !id)continue;
      for (unsigned bits:{8,16,32,64}) {
        auto suffix=std::to_string(bits);
        if (name->getString()=="fault_mov"+suffix)oldLoads[id->getZExtValue()]=bits;
        if (name->getString()=="buffer_fault_load"+suffix)loads[{bits,false}]=id->getZExtValue();
        if (name->getString()=="buffer_fault_load"+suffix+"_address_seed")loads[{bits,true}]=id->getZExtValue();
        if (name->getString()=="buffer_store"+suffix)stores[bits]=id->getZExtValue();
      }
    }
  if (loads.empty() && stores.empty())return 0;
  describeBufferSizeArguments(module);
  struct Action {
    Instruction *access;BufferCursorWindow window;unsigned descriptor,bits;
    CallInst *call=nullptr;Value *status=nullptr;
    SmallVector<ExtractValueInst *,2> values;
    SelectInst *seed=nullptr;
  };
  unsigned changed=0;
  for (Function &function:module) {
    if (function.isDeclaration())continue;
    auto sizes=bufferSizeArguments(function);if (sizes.empty())continue;
    changed+=splitBufferResultSelects(function);
    DominatorTree dominators(function);LoopInfo loops(dominators);
    AssumptionCache assumptions(function);
    TargetLibraryInfoImpl implementation(Triple(module.getTargetTriple()));
    TargetLibraryInfo library(implementation);
    ScalarEvolution evolution(function,library,assumptions,dominators,loops);
    LazyValueInfo ranges(&assumptions,&module.getDataLayout());
    SmallVector<Action,16> actions;
    // Read-only discovery finishes before rewriting any CFG or SSA use.
    for (Instruction &instruction:instructions(function)) {
      Value *cursor=nullptr,*status=nullptr;CallInst *call=nullptr;
      unsigned bits=0;bool store=false;
      if (auto *write=dyn_cast<StoreInst>(&instruction)) {
        if (write->isVolatile() || write->isAtomic() || !write->getValueOperand()->getType()->isIntegerTy())continue;
        bits=write->getValueOperand()->getType()->getIntegerBitWidth();
        if (!stores.count(bits))continue;
        cursor=write->getPointerOperand();store=true;
      } else if ((call=dyn_cast<CallInst>(&instruction))) {
        auto found=oldLoads.find(koperationFunction(instruction));
        auto payload=koperationPayload(*call);
        // EX_TYPE_ZEROPAD has different recovery effects. Never infer an
        // exception kind from the descriptor name or assembly spelling.
        if (found==oldLoads.end() || !payload ||
            (*payload&255)!=3 || call->arg_size()!=3 ||
            call->hasOperandBundles())continue;
        auto *dummy=dyn_cast<ConstantInt>(call->getArgOperand(0));
        if (!dummy || !dummy->isZero())continue;
        bits=found->second;if (!loads.count({bits,false}))continue;
        cursor=call->getArgOperand(1);status=call->getArgOperand(2);
      } else continue;
      if (!cursor->getType()->isPointerTy() || cursor->getType()->getPointerAddressSpace())continue;
      std::optional<BufferCursorWindow> window;
      for (auto [index,count]:sizes) {
        if (index>=function.arg_size() || count>=function.arg_size())continue;
        BufferCursorWindowProof proof(*function.getArg(index),*function.getArg(count),ranges,evolution,dominators);
        if (auto candidate=proof.discover(cursor,bits/8,&instruction)) {window=candidate;break;}
      }
      if (!window)continue;
      Action action{&instruction,*window,store?stores[bits]:loads[{bits,false}],bits,call,status};
      if (call) {
        bool supported=true;
        for (User *user:call->users()) {
          if (isa<DbgInfoIntrinsic>(user))continue;
          auto *extract=dyn_cast<ExtractValueInst>(user);
          if (!extract || extract->getNumIndices()!=1 ||
              (*extract->idx_begin()!=0 && !extract->use_empty())) {supported=false;break;}
          if (*extract->idx_begin()==0)action.values.push_back(extract);
        }
        if (!supported || action.values.size()!=1)continue;
        Value *value=action.values.front();
        if (bits<64) {
          Instruction *truncation=nullptr;
          for (User *user:value->users()) {
            if (isa<DbgInfoIntrinsic>(user))continue;
            auto *truncate=dyn_cast<TruncInst>(user);
            if (!truncate || !truncate->getType()->isIntegerTy(bits) || truncation) {supported=false;break;}
            truncation=truncate;
          }
          if (supported && truncation)value=truncation;
        }
        if (supported)for (User *user:value->users()) {
          auto *select=dyn_cast<SelectInst>(user);
          if (!select)continue;
          bool faultWhenTrue=select->getFalseValue()==value;
          if ((!faultWhenTrue && select->getTrueValue()!=value) ||
              !bufferFaultPredicate(select->getCondition(),status,call,faultWhenTrue))continue;
          Value *seed=bufferAddressSeed(faultWhenTrue?select->getTrueValue():select->getFalseValue(),bits);
          // The existing lifter can use a zero-displacement byte GEP.
          Value *address=cursor;
          if (auto *gep=dyn_cast<GetElementPtrInst>(address);gep && gep->hasAllZeroIndices())address=gep->getPointerOperand();
          if (!seed || (BufferCursorWindowProof::representation(seed)!=
              BufferCursorWindowProof::representation(cursor) &&
              BufferCursorWindowProof::representation(seed)!=
              BufferCursorWindowProof::representation(address)))continue;
          if (action.seed) {supported=false;break;}
          action.seed=select;
        }
        if (action.seed) {
          if (!supported || !loads.count({bits,true}))continue;
          // A seeded return differs from the old raw zero-on-fault result.
          // Only the select may observe it; success-only extra uses would need
          // a separate control-flow proof.
          for (User *user:value->users())
            if (user!=action.seed && !isa<DbgInfoIntrinsic>(user))supported=false;
          if (!supported)continue;
          action.descriptor=loads[{bits,true}];
        }
      }
      actions.push_back(std::move(action));
    }
    for (Action &action:actions) {
      IRBuilder<> builder(action.access);builder.SetCurrentDebugLocation(action.access->getDebugLoc());
      Value *offset=builder.CreateSub(action.window.size,action.window.remaining,"buffer.offset");
      if (auto *write=dyn_cast<StoreInst>(action.access)) {
        koperation_data::emitKoperation(builder,action.descriptor,uint64_t(action.descriptor)<<8,
            {action.window.base,action.window.size,offset,
             builder.CreateZExtOrBitCast(write->getValueOperand(),builder.getInt64Ty())},64,true);
        write->eraseFromParent();
      } else {
        Value *value=koperation_data::emitKoperation(builder,action.descriptor,uint64_t(action.descriptor)<<8,
            {action.window.base,action.window.size,offset,action.status},64,true);
        if (action.seed) {
          IRBuilder<> at(action.seed);
          action.seed->replaceAllUsesWith(at.CreateTruncOrBitCast(value,action.seed->getType()));
          action.seed->eraseFromParent();
        }
        for (ExtractValueInst *old:action.values) {old->replaceAllUsesWith(value);old->eraseFromParent();}
        for (User *user:make_early_inc_range(action.call->users()))
          if (auto *dead=dyn_cast<Instruction>(user);dead && isInstructionTriviallyDead(dead))dead->eraseFromParent();
        if (!action.call->use_empty())report_fatal_error("buffer MOV discovery left observed register outputs");
        action.call->eraseFromParent();
      }
      ++changed;errs()<<"BUFFER_MOV_WINDOW "<<function.getName()<<" width="<<action.bits
          <<" fault_load="<<bool(action.call)<<" address_seed="<<bool(action.seed)<<'\n';
    }
  }
  return changed;
}
} // namespace ebpfos
