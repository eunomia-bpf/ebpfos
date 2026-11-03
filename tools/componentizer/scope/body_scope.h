// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../native_set/native_alias.h"
#include <llvm/Analysis/ValueTracking.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/IntrinsicInst.h>
#include <deque>
#include <map>
#include <set>

namespace ebpfos::scope {
// A read-only sufficient class for an empty emitted-body scope. Ordinary
// verifier admission still proves stack bounds, initialization and control.
// Reject unknown calls and memory rather than guessing from LLVM attributes.
struct BodyScope {
  struct Fact {
    std::string localStop, stop;
    unsigned stackAccesses=0, definedCalls=0;
    std::set<llvm::Function *> callees;
    bool complete() const { return stop.empty(); }
  };
  std::map<llvm::Function *,Fact> facts;
  static bool integerIntrinsic(llvm::Intrinsic::ID id) {
    using namespace llvm;
    switch(id) {
    case Intrinsic::bswap: case Intrinsic::bitreverse:
    case Intrinsic::ctpop: case Intrinsic::ctlz: case Intrinsic::cttz:
    case Intrinsic::abs: case Intrinsic::smax: case Intrinsic::smin:
    case Intrinsic::umax: case Intrinsic::umin:
    case Intrinsic::fshl: case Intrinsic::fshr:
    case Intrinsic::sadd_with_overflow: case Intrinsic::uadd_with_overflow:
    case Intrinsic::ssub_with_overflow: case Intrinsic::usub_with_overflow:
    case Intrinsic::smul_with_overflow: case Intrinsic::umul_with_overflow:
    case Intrinsic::sadd_sat: case Intrinsic::uadd_sat:
    case Intrinsic::ssub_sat: case Intrinsic::usub_sat:
    case Intrinsic::sshl_sat: case Intrinsic::ushl_sat:
    case Intrinsic::expect: case Intrinsic::expect_with_probability:
      return true;
    default:return false;
    }
  }
  static bool privateStack(llvm::Value *pointer, llvm::Function &function) {
    auto *allocation=llvm::dyn_cast<llvm::AllocaInst>(llvm::getUnderlyingObject(pointer));
    return allocation && allocation->getFunction()==&function;
  }
  static Fact inspect(llvm::Function &function) {
    using namespace llvm;
    Fact fact;
    auto stop=[&](StringRef reason) { if(fact.localStop.empty())fact.localStop=reason.str(); };
    if(function.isVarArg() || (!function.getReturnType()->isVoidTy() &&
        !function.getReturnType()->isIntegerTy()))stop("non_integer_interface");
    for(auto &argument:function.args())if(!argument.getType()->isIntegerTy())stop("non_integer_interface");
    if(auto *scope=function.getSubprogram())
      if(!scope->getAnnotations().empty())stop("function_annotations");
    if(auto *scope=function.getMetadata("ebpfos.verifier.scope"))
      if(scope->getNumOperands())stop("nonempty_scope_metadata");
    for(auto &instruction:instructions(function)) {
      if(auto *load=dyn_cast<LoadInst>(&instruction)) {
        if(privateStack(load->getPointerOperand(),function))++fact.stackAccesses;
        else stop("nonprivate_memory");
      } else if(auto *store=dyn_cast<StoreInst>(&instruction)) {
        if(privateStack(store->getPointerOperand(),function))++fact.stackAccesses;
        else stop("nonprivate_memory");
      } else if(auto *call=dyn_cast<CallBase>(&instruction)) {
        if(call->isInlineAsm()){stop("inline_assembly");continue;}
        auto chain=native_set::nativeAliasChain(call->getCalledOperand());
        if(chain.interposable) {stop("interposable_call");continue;}
        // An alias with no body in this module is an external binding.
        if(chain.declaration||chain.cycle) {stop("external_call");continue;}
        auto *callee=dyn_cast<Function>(chain.target);
        if(!callee){stop("indirect_or_numeric_call");continue;}
        if(callee->isInterposable()) {stop("interposable_call");continue;}
        if(callee->isIntrinsic()) {
          auto id=callee->getIntrinsicID();
          if(isa<DbgInfoIntrinsic>(call))continue;
          if(id==Intrinsic::lifetime_start || id==Intrinsic::lifetime_end) {
            if(!privateStack(call->getArgOperand(1),function))stop("nonprivate_lifetime");
          } else if(!integerIntrinsic(id) || call->mayReadOrWriteMemory() || call->mayHaveSideEffects())
            stop("unlisted_intrinsic");
        } else if(callee->isDeclaration())stop("external_call");
        else if(call->getFunctionType()!=callee->getFunctionType())stop("incompatible_defined_call");
        else {fact.callees.insert(callee);++fact.definedCalls;}
      } else if(instruction.mayReadOrWriteMemory())stop("other_memory_operation");
    }
    fact.stop=fact.localStop;return fact;
  }
  explicit BodyScope(llvm::Module &module) {
    std::map<llvm::Function *,std::set<llvm::Function *>> callers;
    std::deque<llvm::Function *> rejected;
    for(auto &function:module)if(!function.isDeclaration()) {
      auto &fact=facts[&function];fact=inspect(function);
      for(auto *callee:fact.callees)callers[callee].insert(&function);
      if(!fact.complete())rejected.push_back(&function);
    }
    // Remove every caller of an unsupported body, including through cycles.
    // Closed recursive groups stay candidates; this proves no termination.
    while(!rejected.empty()) {
      auto *callee=rejected.front();rejected.pop_front();
      for(auto *caller:callers[callee])if(facts[caller].complete()) {
        facts[caller].stop="unsupported_defined_callee";rejected.push_back(caller);
      }
    }
  }
};
}
