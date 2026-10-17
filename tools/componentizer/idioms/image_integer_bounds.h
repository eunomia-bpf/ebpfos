// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "image_nonnull_arguments.h"
#include "source_integer_bounds.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Support/raw_ostream.h"
#include <functional>
#include <map>
#include <memory>
#include <vector>

namespace ebpfos {
// Interprocedural evidence for the new values stored in fields. This is not a
// new verifier analysis or an LLVM optimization contract. Open writer graphs,
// initialization, publication and lifetime still prevent promoting any read.
struct ImageIntegerOptions {
  bool completeImage=false;
  std::function<bool(const llvm::Function &)> openCallers;
};
struct ImageIntegerEvidence {
  llvm::Function *function;
  int argument; // -1: result, otherwise original physical formal
  llvm::Instruction *site;
  SourceIntegerBound bound;
  unsigned round;
};
struct ImageIntegerDefinition {
  llvm::Function *function;
  llvm::SmallVector<llvm::CallBase *,8> calls;
  llvm::SmallVector<llvm::ReturnInst *,8> returns;
  std::string callerState;
  std::string resultState;
};
struct ImageIntegerResult {
  SourceIntegerContext facts;
  std::vector<ImageIntegerDefinition> definitions;
  std::vector<ImageIntegerEvidence> evidence;
  unsigned rounds=0;
  void write(llvm::raw_ostream &out) const {
    using namespace llvm;
    // The retained witnesses are those actually used in an accepted update,
    // not a recomputation using its own final answer. Round r uses only r-1.
    out<<"record\tfunction\targument\tcaller\tinstruction\tmaximum\tround\tcaller_graph\tguarded\tread_promotion\n";
    auto row=[&](StringRef kind,Function *function,int argument,Instruction *site,
        const SourceIntegerBound *bound,unsigned round,StringRef state) {
      out<<kind<<'\t'<<function->getName()<<'\t'<<argument<<'\t';
      if(site) {
        out<<site->getFunction()->getName()<<'\t';
        unsigned index=0;
        for(Instruction &instruction:instructions(*site->getFunction())) {
          if(&instruction==site)break;
          ++index;
        }
        out<<index;
      } else out<<'\t';
      out<<'\t';if(bound)out<<bound->maximum;
      out<<'\t'<<round<<'\t'<<state<<'\t'<<(bound && bound->guarded)<<"\t0\n";
    };
    for(const auto &definition:definitions) {
      for(Argument &argument:definition.function->args()) {
        if(!argument.getType()->isIntegerTy() || argument.getType()->getIntegerBitWidth()>64)continue;
        auto fact=facts.arguments.find(&argument);
        row("argument",definition.function,argument.getArgNo(),nullptr,
            fact==facts.arguments.end()?nullptr:&fact->second,rounds,definition.callerState);
      }
      auto fact=facts.returns.find(definition.function);
      if(definition.function->getReturnType()->isIntegerTy() &&
          definition.function->getReturnType()->getIntegerBitWidth()<=64)
        row("result",definition.function,-1,nullptr,
            fact==facts.returns.end()?nullptr:&fact->second,rounds,definition.resultState);
    }
    for(const auto &item:evidence)
      row(item.argument<0?"return_witness":"call_witness",item.function,item.argument,
          item.site,&item.bound,item.round,"previous_round_only");
  }
};

inline ImageIntegerResult inferImageIntegerBounds(llvm::Module &module,
    const ImageIntegerOptions &options={}) {
  using namespace llvm;
  ImageIntegerResult result;
  DenseMap<Function *,std::unique_ptr<DominatorTree>> trees;
  auto tree=[&](Function &function) -> DominatorTree & {
    auto &value=trees[&function];if(!value)value=std::make_unique<DominatorTree>(function);
    return *value;
  };
  for(Function &function:module) {
    if(function.isDeclaration() || function.isIntrinsic())continue;
    ImageIntegerDefinition definition{&function,{},{},"closed","all_reachable_returns"};
    SmallPtrSet<Value *,16> uses;
    bool closed=image_nonnull_detail::closedCalls(function,function,uses,definition.calls);
    if(options.openCallers && options.openCallers(function))definition.callerState="open_assembly_callers";
    else if(function.isVarArg() || function.isInterposable())definition.callerState="open_definition";
    else if(!closed)definition.callerState="open_address_or_call_type";
    else if(!function.hasLocalLinkage() && !options.completeImage)definition.callerState="open_image";
    else if(definition.calls.empty())definition.callerState="no_callers";
    for(BasicBlock &block:function)
      if(auto *ret=dyn_cast<ReturnInst>(block.getTerminator());ret && tree(function).isReachableFromEntry(&block))
        definition.returns.push_back(ret);
    if(function.isVarArg() || function.isInterposable() || function.hasFnAttribute(Attribute::Naked))
      definition.resultState="open_definition";
    else if(definition.returns.empty())definition.resultState="no_normal_return";
    // Source assembly can hide a return or a transfer outside the LLVM CFG.
    // Without its complete control effect, enumerating LLVM returns is not a
    // complete result proof, even if they all happen to return a constant.
    for(Instruction &instruction:instructions(function))
      if(auto *call=dyn_cast<CallBase>(&instruction);call && call->isInlineAsm())
        definition.resultState="open_assembly_control";
    result.definitions.push_back(std::move(definition));
  }
  // Start at the full representation, never from a proposed bound. The
  // transfer functions select constants/representation/guard bounds and their
  // min/max joins, so strict decreases terminate on this finite source set.
  bool changed;
  do {
    ++result.rounds;changed=false;
    auto next=result.facts;
    for(auto &definition:result.definitions) {
      auto evaluate=[&](int argument,auto &sites) {
        Function &function=*definition.function;
        Type *type=argument<0?function.getReturnType():function.getArg(argument)->getType();
        if(!type->isIntegerTy() || type->getIntegerBitWidth()>64 || sites.empty())return;
        unsigned width=type->getIntegerBitWidth();
        uint64_t representation=width==64?UINT64_MAX:(uint64_t(1)<<width)-1;
        SourceIntegerBound joined{0,false,true};
        std::vector<ImageIntegerEvidence> witnesses;
        for(auto *site:sites) {
          Value *value=nullptr;
          if(auto *call=dyn_cast<CallBase>(site)) {
            if(argument<0 || unsigned(argument)>=call->arg_size())return;
            value=call->getArgOperand(argument);
          } else if(auto *ret=dyn_cast<ReturnInst>(site))value=ret->getReturnValue();
          if(!value || value->getType()!=type)return;
          SmallPtrSet<Value *,16> active;
          auto bound=sourceIntegerBound(value,*site,tree(*site->getFunction()),active,&result.facts);
          if(!bound)return;
          joined.maximum=std::max(joined.maximum,bound->maximum);joined.guarded|=bound->guarded;
          witnesses.push_back({&function,argument,site,*bound,result.rounds});
        }
        // A full-width result is already known from representation, rather
        // than an additional whole-image fact worth exporting.
        if(joined.maximum==representation)return;
        if(argument<0) {
          auto old=result.facts.returns.find(&function);
          if(old!=result.facts.returns.end() && old->second.maximum<=joined.maximum)return;
          next.returns[&function]=joined;
        } else {
          auto *formal=function.getArg(argument);
          auto old=result.facts.arguments.find(formal);
          if(old!=result.facts.arguments.end() && old->second.maximum<=joined.maximum)return;
          next.arguments[formal]=joined;
        }
        result.evidence.insert(result.evidence.end(),witnesses.begin(),witnesses.end());changed=true;
      };
      if(definition.callerState=="closed")
        for(Argument &argument:definition.function->args())evaluate(argument.getArgNo(),definition.calls);
      // Every direct, exact-prototype invocation returns through these source
      // returns even when the function address also escapes. Formal facts,
      // however, are unavailable in that case. Missing/poison returns refuse.
      if(definition.resultState=="all_reachable_returns")
        evaluate(-1,definition.returns);
    }
    result.facts=std::move(next);
  } while(changed);
  return result;
}
} // namespace ebpfos
