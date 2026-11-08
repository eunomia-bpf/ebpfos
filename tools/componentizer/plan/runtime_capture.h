// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/CFG.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Transforms/Utils/Local.h"

namespace runtime_capture {
using namespace llvm;

// A compiled cell replaces a group of once-patched instruction immediates.
// Its only writer is the original boot patch loop, at the same source point.
// The mutable variable which supplied that value is never read by consumers.
inline GlobalVariable *cell(Module &module, StringRef group) {
  auto *value=module.getGlobalVariable("__ebpfos_captured_"+group.str(),true);
  auto *record=value?value->getMetadata("ebpfos.runtime.capture"):nullptr;
  auto *name=record && record->getNumOperands()==2?
      dyn_cast<MDString>(record->getOperand(0)):nullptr;
  auto *ready=record && record->getNumOperands()==2?
      dyn_cast<MDString>(record->getOperand(1)):nullptr;
  return name && name->getString()==group && ready && ready->getString()=="bound" ? value : nullptr;
}

inline GlobalVariable *bind(Module &module,StringRef group,unsigned bits,
                            uint64_t initial) {
  auto *value=cell(module,group);
  if (!value || (!value->getValueType()->isIntegerTy(bits) &&
      !(bits==64 && value->getValueType()->isPointerTy()))) return nullptr;
  // A native provider was initialized at the original patch point. Its ELF
  // initializer is not the captured value; native storage binding checks the
  // actual permanent read-only allocation before a compiled consumer can load.
  if(value->getMetadata("ebpfos.runtime.native"))return value;
  Constant *constant=ConstantInt::get(IntegerType::get(module.getContext(),bits),initial);
  if (value->getValueType()->isPointerTy())
    constant=ConstantExpr::getIntToPtr(constant,value->getValueType());
  if (isa<PoisonValue>(value->getInitializer())) value->setInitializer(constant);
  else if (value->getInitializer()!=constant) return nullptr;
  return value;
}

inline void widenReaders(Module &module) {
  SmallPtrSet<Function *,32> readers;
  for (GlobalVariable &global:module.globals())
    if (global.getMetadata("ebpfos.runtime.capture"))
      for (User *user:global.users())
        if (auto *load=dyn_cast<LoadInst>(user)) readers.insert(load->getFunction());
  bool changed=true;
  while (changed) {
    changed=false;
    for (Function &function:module) {
      if (readers.contains(&function))
        function.setMemoryEffects(function.getMemoryEffects()|MemoryEffects::readOnly());
      for (BasicBlock &block:function) for (Instruction &instruction:block)
        if (auto *call=dyn_cast<CallBase>(&instruction)) {
          if (call->isInlineAsm()) continue;
          auto *callee=dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases());
          if (callee && callee->isIntrinsic()) continue;
          bool indirect=!callee && llvm::any_of(readers,[](Function *f){return f->hasAddressTaken();});
          if ((callee && readers.contains(callee)) || indirect) {
            call->setMemoryEffects(call->getMemoryEffects()|MemoryEffects::readOnly());
            changed|=readers.insert(&function).second;
          }
        }
    }
  }
}

inline unsigned lowerInitializers(Module &module,bool native=false) {
  unsigned count=0;SmallPtrSet<User *,32> nativePatches;
  for (Function &function:module) {
    if (function.isDeclaration() || !function.getSection().starts_with(".init.text")) continue;
    DominatorTree dominance(function);
    SmallVector<BasicBlock *> loops;
    for (BasicBlock &block:function) loops.push_back(&block);
    for (BasicBlock *loop:loops) {
      if (!loop->getParent()) continue;
      SmallVector<Instruction *> body;
      for (Instruction &instruction:*loop)
        if (!isa<DbgInfoIntrinsic>(instruction)) body.push_back(&instruction);
      if (body.size()!=8) continue;
      auto *cursor=dyn_cast<PHINode>(body[0]);
      auto *relative=dyn_cast<LoadInst>(body[1]);
      auto *extend=dyn_cast<SExtInst>(body[2]);
      auto *where=dyn_cast<GetElementPtrInst>(body[3]);
      auto *write=dyn_cast<StoreInst>(body[4]);
      auto *next=dyn_cast<GetElementPtrInst>(body[5]);
      auto *test=dyn_cast<ICmpInst>(body[6]);
      auto *back=dyn_cast<BranchInst>(body[7]);
      if (!cursor || !cursor->getType()->isPointerTy() || cursor->getNumIncomingValues()!=2 ||
          !relative || relative->isVolatile() || relative->isAtomic() ||
          !relative->getType()->isIntegerTy(32) || relative->getPointerOperand()!=cursor ||
          !extend || extend->getOperand(0)!=relative || !extend->getType()->isIntegerTy(64) ||
          !where || !where->getSourceElementType()->isIntegerTy(8) ||
          where->getPointerOperand()!=cursor || where->getNumIndices()!=1 ||
          where->getOperand(1)!=extend || !write || write->isVolatile() || write->isAtomic() ||
          write->getPointerOperand()!=where || !next ||
          !next->getSourceElementType()->isIntegerTy(32) || next->getPointerOperand()!=cursor ||
          next->getNumIndices()!=1 || !isa<ConstantInt>(next->getOperand(1)) ||
          !cast<ConstantInt>(next->getOperand(1))->isOne() || !test ||
          test->getPredicate()!=ICmpInst::ICMP_ULT || test->getOperand(0)!=next ||
          !back || !back->isConditional() || back->getCondition()!=test ||
          back->getSuccessor(0)!=loop || back->getSuccessor(1)==loop) continue;
      int self=cursor->getBasicBlockIndex(loop);
      if (self<0 || cursor->getIncomingValue(self)!=next) continue;
      BasicBlock *entry=cursor->getIncomingBlock(1-self),*exit=back->getSuccessor(1);
      auto *start=dyn_cast<GlobalVariable>(cursor->getIncomingValue(1-self));
      auto *end=dyn_cast<GlobalVariable>(test->getOperand(1));
      auto *guard=dyn_cast<BranchInst>(entry->getTerminator());
      BranchInst *prepared=nullptr;
      if (guard && guard->isUnconditional() && guard->getSuccessor(0)==loop) {
        BasicBlock *previous=entry->getSinglePredecessor();
        prepared=guard;guard=previous?dyn_cast<BranchInst>(previous->getTerminator()):nullptr;
        bool onlyPreparation=true;
        for (Instruction &instruction:*entry) {
          if (isa<DbgInfoIntrinsic>(instruction) || &instruction==prepared) continue;
          if (auto *load=dyn_cast<LoadInst>(&instruction))
            onlyPreparation &= !load->isVolatile() && !load->isAtomic();
          else if(auto *store=dyn_cast<StoreInst>(&instruction)) {
            auto *target=dyn_cast<GlobalVariable>(store->getPointerOperand());
            onlyPreparation &= store->getMetadata("ebpfos.runtime.native") && target &&
                target->getMetadata("ebpfos.runtime.native");
          } else onlyPreparation &= isa<CastInst>(instruction);
          for (User *user:instruction.users())
            if (auto *use=dyn_cast<Instruction>(user))
              onlyPreparation &= use->getParent()==entry || use->getParent()==loop || isa<DbgInfoIntrinsic>(use);
        }
        if (!onlyPreparation) continue;
      }
      Value *before=guard && guard->isConditional()?guard->getCondition():nullptr;
      auto *comparison=dyn_cast_or_null<ICmpInst>(before);
      auto *constant=dyn_cast_or_null<ConstantExpr>(before);
      bool compares=comparison || (constant && constant->getOpcode()==Instruction::ICmp);
      auto predicate=comparison?comparison->getPredicate():compares?
          static_cast<CmpInst::Predicate>(constant->getPredicate()):CmpInst::BAD_ICMP_PREDICATE;
      auto *operands=dyn_cast_or_null<User>(before);
      if (!start || !end || start->getAddressSpace() || end->getAddressSpace() ||
          !compares || predicate!=ICmpInst::ICMP_ULT ||
          operands->getOperand(0)!=start || operands->getOperand(1)!=end ||
          guard->getSuccessor(0)!=(prepared?entry:loop) || guard->getSuccessor(1)!=exit ||
          llvm::any_of(predecessors(loop),[&](BasicBlock *p){return p!=entry && p!=loop;})) continue;
      StringRef group=start->getName();
      if (!group.consume_front("__start_runtime_") ||
          end->getName()!=("__stop_runtime_"+group).str()) continue;
      unsigned bits=group.starts_with("ptr_")?64:group.starts_with("shift_")?8:0;
      if (!bits || group.size()<=(bits==64?4:6) ||
          !write->getValueOperand()->getType()->isIntegerTy(bits)) continue;
      Value *value=write->getValueOperand();
      auto *source=module.getGlobalVariable(group.drop_front(bits==64?4:6),true);
      Type *storage=source && bits==64 && source->getValueType()->isPointerTy()?
          source->getValueType():IntegerType::get(module.getContext(),bits);
      if (auto *instruction=dyn_cast<Instruction>(value))
        if (!dominance.dominates(instruction,prepared?prepared:guard)) continue;
      bool privateUses=true;
      for (Instruction *instruction:body) {
        if (!instruction->getType()->isVoidTy()) for (User *user:instruction->users()) {
          if (auto *use=dyn_cast<Instruction>(user))
            privateUses &= use->getParent()==loop || isa<DbgInfoIntrinsic>(use);
          else privateUses=false;
        }
      }
      for (PHINode &phi:exit->phis()) {
        int fromLoop=phi.getBasicBlockIndex(loop),fromEntry=phi.getBasicBlockIndex(guard->getParent());
        privateUses &= fromLoop>=0 && fromEntry>=0 &&
            phi.getIncomingValue(fromLoop)==phi.getIncomingValue(fromEntry);
      }
      if (!privateUses) continue;
      std::string name="__ebpfos_captured_runtime_"+group.str();
      auto *captured=module.getGlobalVariable(name,true);
      if (module.getNamedValue(name) && (!captured ||
          !captured->getMetadata("ebpfos.runtime.capture") ||
          captured->getValueType()!=storage)) continue;
      if (!captured) {
      captured=new GlobalVariable(module,storage,false,
          GlobalValue::ExternalLinkage,PoisonValue::get(storage),
          name);
      captured->setAlignment(Align(bits/8));captured->setSection(".data.ebpfos.runtime.capture");
      captured->setMetadata("ebpfos.runtime.capture",MDNode::get(module.getContext(),
          MDString::get(module.getContext(),"runtime_"+group.str())));
      DIBuilder debug(module,true);
      auto *file=debug.createFile("runtime-const.h","arch/x86/include/asm");
      DIType *type=nullptr;
      if (storage->isPointerTy()) {
        SmallVector<DIGlobalVariableExpression *,1> expressions;source->getDebugInfo(expressions);
        if (!expressions.empty()) type=expressions.front()->getVariable()->getType();
        if (!type) type=debug.createPointerType(nullptr,64);
      } else type=debug.createBasicType(bits==64?"unsigned long":"unsigned char",bits,dwarf::DW_ATE_unsigned);
      DIScope *scope=file;
      if(native) {
        if(!module.getModuleFlag("Debug Info Version"))
          module.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
        scope=debug.createCompileUnit(dwarf::DW_LANG_C11,file,"native runtime constant",true,"",0);
        // Give the allocated word the same one-field storage description
        // used for native scalar VARs. No bytes or executable accesses change.
        auto *view=debug.createStructType(scope,"__btf_global_storage_runtime_"+group.str(),
            file,0,bits,bits,DINode::FlagZero,nullptr,debug.getOrCreateArray({}));
        auto *field=debug.createMemberType(view,"__value",file,0,bits,bits,0,DINode::FlagZero,type);
        debug.replaceArrays(view,debug.getOrCreateArray({field}));type=view;
      }
      captured->addDebugInfo(debug.createGlobalVariableExpression(scope,captured->getName(),
          captured->getName(),file,0,type,false,true));debug.finalize();
      }
      auto *point=prepared?prepared:guard;
      // The capture is the boot's one write of the cell, and an AOT image
      // retires every patch site of a group whose users it replaces, so the
      // write runs before the test for remaining sites. The width conversion
      // prepared for the loop is repeated there.
      Instruction *capture=point;
      CastInst *conversion=nullptr;
      if(prepared) {
        auto *computed=dyn_cast<Instruction>(value);
        auto *cast=dyn_cast_or_null<CastInst>(computed);
        auto *input=cast?dyn_cast<Instruction>(cast->getOperand(0)):nullptr;
        if(!computed || dominance.dominates(computed,guard)) capture=guard;
        else if(cast && cast->getParent()==entry && (!input || dominance.dominates(input,guard))) {
          capture=guard;conversion=cast;
        }
      }
      auto *previous=dyn_cast_or_null<StoreInst>(capture->getPrevNonDebugInstruction());
      Value *stored=previous?previous->getValueOperand():nullptr;
      if(auto *cast=dyn_cast_or_null<IntToPtrInst>(stored))stored=cast->getOperand(0);
      auto *storedInstruction=dyn_cast_or_null<Instruction>(stored);
      bool same=stored==value || (conversion && storedInstruction && storedInstruction->isIdenticalTo(conversion));
      bool supplied=previous && previous->getMetadata("ebpfos.runtime.native") &&
          previous->getPointerOperand()==captured && same;
      bool preserveNative=native || captured->getMetadata("ebpfos.runtime.native");
      IRBuilder<> builder(point);builder.SetCurrentDebugLocation(write->getDebugLoc());
      if(!supplied) {
        IRBuilder<> writer(capture);writer.SetCurrentDebugLocation(write->getDebugLoc());
        Value *written=value;
        if(conversion) {
          Instruction *copy=conversion->clone();
          writer.Insert(copy);written=copy;
        }
        auto *store=writer.CreateStore(storage->isPointerTy()?writer.CreateIntToPtr(written,storage):written,captured);
        if(preserveNative)store->setMetadata("ebpfos.runtime.native",MDNode::get(module.getContext(),{}));
      }
      if(preserveNative) {
        // Native and raw JIT consumers still use patched immediates. Keep
        // the original Linux loop as well as its existing capture store.
        if(native) {
          captured->setMetadata("ebpfos.runtime.native",MDNode::get(module.getContext(),{}));
          captured->setInitializer(Constant::getNullValue(storage));
        }
        nativePatches.insert(cursor);nativePatches.insert(test);nativePatches.insert(operands);
        ++count;continue;
      }
      for (PHINode &phi:exit->phis()) {
        phi.removeIncomingValue(loop,false);
        if (prepared) phi.setIncomingBlock(phi.getBasicBlockIndex(guard->getParent()),entry);
      }
      builder.CreateBr(exit);
      if (prepared) {
        IRBuilder<> before(guard);before.CreateBr(entry);
        prepared->eraseFromParent();
      }
      guard->eraseFromParent();
      loop->dropAllReferences();loop->eraseFromParent();
      dominance.recalculate(function);
      errs()<<"runtime_constant_capture\t"<<function.getName()<<'\t'<<group<<'\n';
      ++count;
    }
  }
  // A recognized writer must not hide another unconverted patch loop or
  // an escaped patch-group bound. Extraction later carries this checked fact.
  for (GlobalVariable &captured:module.globals()) {
    auto *record=captured.getMetadata("ebpfos.runtime.capture");
    auto *name=record && record->getNumOperands()?dyn_cast<MDString>(record->getOperand(0)):nullptr;
    if (!name) continue;
    bool bound=true;
    for (StringRef prefix:{"__start_","__stop_"}) {
      auto *global=module.getGlobalVariable((prefix+name->getString()).str(),true);
      if (!global) continue;
      global->removeDeadConstantUsers();
      for (User *user:global->users())
        if (auto *instruction=dyn_cast<Instruction>(user))
          bound &= isa<DbgInfoIntrinsic>(instruction) || instruction->use_empty() ||
              ((native || captured.getMetadata("ebpfos.runtime.native")) && nativePatches.contains(instruction));
        else bound &= (native || captured.getMetadata("ebpfos.runtime.native")) && nativePatches.contains(user);
    }
    captured.setMetadata("ebpfos.runtime.capture",MDNode::get(module.getContext(),
        {name,MDString::get(module.getContext(),bound?"bound":"unbound")}));
    if(native && captured.getMetadata("ebpfos.runtime.native"))
      captured.setSection(bound?".data..ro_after_init":".data.ebpfos.runtime.capture.unbound");
  }
  return count;
}
} // namespace runtime_capture
