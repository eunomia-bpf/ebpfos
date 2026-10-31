// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Analysis/LazyValueInfo.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/IR/CFG.h"
#include "llvm/IR/IntrinsicInst.h"
#include "asm_register_progress.h"
#include "koperation_result.h"

namespace asm_lifter {
// Result projection describes a C-callable view, not the assembly entry.
// Keep the entry before dropping identities, constants or unused operands;
// its original register contract cannot be recovered from the reduced type.
inline Function *registerCallView(Function &entry,const FunctionRegisterABI &abi) {
  if (!entry.hasFnAttribute("ebpfos.asm.register-abi")) return &entry;
  ValueToValueMapTy mapping;
  auto *view=CloneFunction(&entry,mapping);
  view->setName("__ebpfos_asm_view_"+entry.getName());
  entry.replaceAllUsesWith(view);
  entry.addFnAttr("ebpfos.asm.native-entry");
  auto registers=[](const std::vector<std::string> &names) {
    std::string result;
    for (unsigned i=0;i<names.size();++i) {
      if (i) result+=',';
      result+=names[i];
    }
    return result;
  };
  entry.addFnAttr("ebpfos.asm.input-registers",registers(abi.inputs));
  entry.addFnAttr("ebpfos.asm.output-registers",registers(abi.outputs));
  return view;
}

inline bool isStackRegisterIntrinsic(Value *value,Intrinsic::ID kind) {
  auto *call=dyn_cast_or_null<CallInst>(value);
  if (!call || call->getIntrinsicID()!=kind || call->arg_empty()) return false;
  auto *metadata=dyn_cast<MetadataAsValue>(call->getArgOperand(0));
  auto *node=metadata?dyn_cast<MDNode>(metadata->getMetadata()):nullptr;
  auto *name=node && node->getNumOperands()==1?dyn_cast<MDString>(node->getOperand(0)):nullptr;
  return name && name->getString()=="rsp";
}
struct RegisterResultProjection {
  // Original result positions: a proven input identity, constant, or retained result.
  std::vector<int> inputs;
  std::vector<Constant *> constants;
  std::vector<unsigned> retained;
  std::vector<unsigned> arguments;
  struct Progress {unsigned pointer, count, result;};
  std::map<unsigned,Progress> progress;
  bool aggregate=false;
  bool stackIdentity=false;
  Value *reconstruct(IRBuilder<> &builder,CallBase &source,Value *result,
                     ArrayRef<Value *> arguments={}) const {
    if (inputs.empty()) return result;
    auto input=[&](unsigned index) {return arguments.empty()?source.getArgOperand(index):arguments[index];};
    if (!aggregate) return constants[0]?constants[0]:inputs[0]>=0?input(inputs[0]):result;
    SmallVector<Value *> outputs(inputs.size(),nullptr);unsigned next=0;
    for (unsigned i=0;i<inputs.size();++i) {
      if (progress.count(i)) continue;
      outputs[i]=constants[i]?constants[i]:inputs[i]>=0?input(inputs[i]):
          retained.size()==1?result:builder.CreateExtractValue(result,next++);
    }
    for (auto [index,relation]:progress)
      outputs[index]=builder.CreateGEP(builder.getInt8Ty(),input(relation.pointer),
          builder.CreateSub(input(relation.count),outputs[relation.result]));
    Value *aggregate=PoisonValue::get(source.getType());
    for (unsigned i=0;i<inputs.size();++i) aggregate=builder.CreateInsertValue(aggregate,outputs[i],i);
    return aggregate;
  }
};

// A register entry without a source C prototype acquires its result ABI from
// its observed callers. Discard only fields that every compatible caller
// leaves unobserved; an escaping aggregate retains the complete ABI. The body
// and all its effects remain present. Unbound callers keep their assembly.
inline void discardUnobservedRegisterResults(Function &function,
    ArrayRef<CallInst *> callers) {
  auto *structure=dyn_cast<StructType>(function.getReturnType());
  if (!structure || !function.use_empty() || callers.empty() ||
      !function.hasFnAttribute("ebpfos.asm.register-abi")) return;
  std::set<unsigned> observed;
  for (auto *call:callers) {
    if (call->getType()!=structure) return;
    // Clang merges alternative source calls before extracting their results.
    // Follow aggregate transport, retaining every field if it escapes instead
    // of treating an unexamined PHI/select as an unobserved result.
    SmallVector<Value *> pending{call};SmallPtrSet<Value *,16> visited;
    while (!pending.empty()) {
      Value *value=pending.pop_back_val();if (!visited.insert(value).second) continue;
      for (User *user:value->users()) {
        if (isa<DbgInfoIntrinsic>(user)) continue;
        if (auto *phi=dyn_cast<PHINode>(user)) {
          if (phi->getType()!=structure) return;
          pending.push_back(phi);continue;
        }
        if (auto *select=dyn_cast<SelectInst>(user)) {
          if (select->getCondition()==value || select->getType()!=structure) return;
          pending.push_back(select);continue;
        }
        auto *extract=dyn_cast<ExtractValueInst>(user);
        if (!extract || extract->getNumIndices()!=1) return;
        if (!extract->use_empty()) observed.insert(extract->getIndices()[0]);
      }
    }
  }
  SmallVector<Metadata *> discarded;
  for (unsigned i=0;i<structure->getNumElements();++i) {
    if (observed.count(i)) continue;
    discarded.push_back(ConstantAsMetadata::get(ConstantInt::get(
        Type::getInt32Ty(function.getContext()),i)));
    for (auto &block:function) if (auto *ret=dyn_cast<ReturnInst>(block.getTerminator())) {
      IRBuilder<> builder(ret);
      ret->setOperand(0,builder.CreateInsertValue(ret->getReturnValue(),
          PoisonValue::get(structure->getElementType(i)),i));
    }
  }
  if (!discarded.empty()) function.setMetadata("ebpfos.asm.unobserved-results",
      MDNode::get(function.getContext(),discarded));
}

// Register constraints can include outputs that merely forward an input,
// such as the balanced stack register in ASM_CALL_CONSTRAINT. Prove identity
// from the lifted SSA at every return. No register name selects this rule.
inline RegisterResultProjection projectRegisterResults(Function *&function,
    FunctionRegisterABI &abi) {
  RegisterResultProjection projection;
  auto *structure=dyn_cast<StructType>(function->getReturnType());
  Type *originalResult=function->getReturnType();
  unsigned count=structure?structure->getNumElements():originalResult->isVoidTy()?0:1;
  if (!function->hasFnAttribute("ebpfos.asm.register-abi") ||
      !function->use_empty() || !count || count!=abi.outputs.size()) return projection;
  projection.aggregate=bool(structure);
  auto element=[&](ReturnInst *ret,unsigned index)->Value * {
    return structure?FindInsertedValue(ret->getReturnValue(),{index}):ret->getReturnValue();
  };
  SmallVector<ReturnInst *> returns;
  for (auto &block:*function) if (auto *ret=dyn_cast<ReturnInst>(block.getTerminator())) returns.push_back(ret);
  if (returns.empty()) return projection;
  FunctionAnalysisManager analyses;PassBuilder passes;
  passes.registerFunctionAnalyses(analyses);
  auto &values=analyses.getResult<LazyValueAnalysis>(*function);
  // Constant operands that encoded the CALL target have no register state
  // in the decoded callee. Drop them even when every result is retained.
  bool changed=!abi.encodingInputs.empty();
  std::set<unsigned> discarded;
  if (auto *record=function->getMetadata("ebpfos.asm.unobserved-results"))
    for (const auto &operand:record->operands())
      if (auto *index=mdconst::dyn_extract<ConstantInt>(operand))
        discarded.insert(index->getZExtValue());
  for (unsigned i=0;i<count;++i) {
    Argument *identity=nullptr;bool same=true;
    for (auto *ret:returns) {
      auto *argument=dyn_cast_or_null<Argument>(element(ret,i));
      if (!argument || (identity && identity!=argument)) {same=false;break;}
      identity=argument;
    }
    Constant *constant=nullptr;bool fixed=true;
    for (auto *ret:returns) {
      Value *value=element(ret,i);
      Constant *observed=discarded.count(i) && isa_and_nonnull<PoisonValue>(value)?
          cast<Constant>(value):value?values.getConstant(value,ret):nullptr;
      if ((!isa_and_nonnull<ConstantInt>(observed) && !isa_and_nonnull<ConstantPointerNull>(observed) &&
           !(discarded.count(i) && isa_and_nonnull<PoisonValue>(observed))) ||
          (constant && constant!=observed)) {fixed=false;break;}
      constant=observed;
    }
    projection.constants.push_back(fixed?constant:nullptr);
    if (same) {
      projection.inputs.push_back(identity->getArgNo());changed=true;
      auto output=machineRegister(abi.outputs[i]);
      auto input=machineRegister(abi.inputs[identity->getArgNo()]);
      if (output && input && output->index==4 && input->index==4 &&
          output->bits==64 && input->bits==64) projection.stackIdentity=true;
    }
    else if (fixed) {projection.inputs.push_back(-1);changed=true;}
    else {projection.inputs.push_back(-1);projection.retained.push_back(i);}
  }
  // Transport pointer progress through the existing input pointer rather
  // than an aggregate return or byte storage. The remaining count stays a
  // real result, including recovery exits with partially completed work.
  if (structure) for (unsigned i=0;i<count;++i) {
    if (!structure->getElementType(i)->isPointerTy() || projection.inputs[i]>=0 ||
        projection.constants[i]) continue;
    bool found=false;
    for (auto &pointer:function->args()) {
      if (pointer.getType()!=structure->getElementType(i)) continue;
      for (auto &counter:function->args()) {
        if (!counter.getType()->isIntegerTy(64)) continue;
        for (unsigned j=0;j<count;++j) {
          if (!structure->getElementType(j)->isIntegerTy(64)) continue;
          bool valid=llvm::all_of(returns,[&](ReturnInst *ret) {
            return RegisterProgressProof(&pointer,&counter,values).holds(element(ret,i),element(ret,j),ret);
          });
          if (!valid) continue;
          projection.progress.emplace(i,RegisterResultProjection::Progress{pointer.getArgNo(),counter.getArgNo(),j});
          llvm::erase(projection.retained,i);changed=true;found=true;break;
        }
        if (found) break;
      }
      if (found) break;
    }
  }
  if (!changed) return {};
  for (auto *ret:returns) for (unsigned i:projection.retained)
    if (!element(ret,i)) return {};
  SmallVector<Type *> outputs;
  std::vector<std::string> registers;
  for (unsigned i:projection.retained) {outputs.push_back(structure?structure->getElementType(i):originalResult);registers.push_back(abi.outputs[i]);}
  Type *result=outputs.empty()?Type::getVoidTy(function->getContext()):
      outputs.size()==1?outputs[0]:StructType::get(function->getContext(),outputs);
  auto *signature=FunctionType::get(result,function->getFunctionType()->params(),false);
  auto *copy=Function::Create(signature,function->getLinkage(),"",function->getParent());
  copy->takeName(function);copy->copyAttributesFrom(function);
  ValueToValueMapTy mapping;mapping[function]=copy;
  auto destination=copy->arg_begin();
  for (auto &argument:function->args()) {destination->setName(argument.getName());mapping[&argument]=&*destination++;}
  SmallVector<ReturnInst *> cloned;
  CloneFunctionInto(copy,function,mapping,CloneFunctionChangeType::LocalChangesOnly,cloned);
  for (unsigned r=0;r<returns.size();++r) {
    auto *ret=cast<ReturnInst>(mapping[returns[r]]);IRBuilder<> builder(ret);
    Value *value=outputs.size()>1?PoisonValue::get(result):nullptr;
    for (unsigned j=0;j<projection.retained.size();++j) {
      Value *part=MapValue(element(returns[r],projection.retained[j]),mapping);
      assert(part && "retained register result must have a cloned value");
      value=outputs.size()==1?part:builder.CreateInsertValue(value,part,j);
    }
    if (value) builder.CreateRet(value);else builder.CreateRetVoid();
    ret->eraseFromParent();
  }
  // Remove the now-dead aggregate construction before code generation.
  bool removed;
  do {
    removed=false;
    for (auto &block:*copy) for (auto &instruction:make_early_inc_range(block))
      if (isInstructionTriviallyDead(&instruction)) {instruction.eraseFromParent();removed=true;}
  } while (removed);
  analyses.clear();
  function->eraseFromParent();function=copy;abi.outputs=std::move(registers);
  SmallVector<Type *> parameters;
  std::vector<std::string> inputs;
  std::set<unsigned> zeroHigh,encoding;
  for (auto &argument:function->args()) if (!argument.use_empty()) {
    unsigned old=argument.getArgNo();
    if (abi.zeroHighInputs.count(old)) zeroHigh.insert(parameters.size());
    if (abi.encodingInputs.count(old)) encoding.insert(parameters.size());
    projection.arguments.push_back(old);parameters.push_back(argument.getType());inputs.push_back(abi.inputs[old]);
  }
  if (parameters.size()!=function->arg_size()) {
    auto *reduced=Function::Create(FunctionType::get(result,parameters,false),function->getLinkage(),"",function->getParent());
    reduced->takeName(function);reduced->copyAttributesFrom(function);
    ValueToValueMapTy reducedMapping;reducedMapping[function]=reduced;
    auto next=reduced->arg_begin();
    for (auto &argument:function->args()) {
      if (argument.use_empty()) reducedMapping[&argument]=PoisonValue::get(argument.getType());
      else {next->setName(argument.getName());reducedMapping[&argument]=&*next++;}
    }
    SmallVector<ReturnInst *> reducedReturns;
    CloneFunctionInto(reduced,function,reducedMapping,CloneFunctionChangeType::LocalChangesOnly,reducedReturns);
    function->eraseFromParent();function=reduced;abi.inputs=std::move(inputs);abi.zeroHighInputs=std::move(zeroHigh);
    abi.encodingInputs=std::move(encoding);
  }
  return projection;
}

// A proved stack identity can close Clang's ASM_CALL_CONSTRAINT pair.
// Require that both machine-register intrinsics exist solely for this site;
// no observed stack address or other register write is removed.
inline std::pair<CallInst *,CallInst *> projectedStackIdentity(CallInst &source,
    const RegisterResultProjection &projection,ArrayRef<Value *> inputs={}) {
  auto stack=isStackRegisterIntrinsic;
  for (unsigned i=0;i<projection.inputs.size();++i) {
    if (projection.inputs[i]<0 || projection.constants[i]) continue;
    auto *read=dyn_cast<CallInst>(inputs.empty()?source.getArgOperand(projection.inputs[i]):inputs[projection.inputs[i]]);
    if (!stack(read,Intrinsic::read_register) || !read->hasOneUse() ||
        read->getNextNonDebugInstruction()!=&source) continue;
    Value *result=&source;
    if (projection.aggregate) {
      result=nullptr;bool valid=true;
      for (User *user:source.users()) {
        auto *extract=dyn_cast<ExtractValueInst>(user);
        if (!extract || extract->getNumIndices()!=1) {valid=false;break;}
        if (extract->getIndices()[0]!=i) continue;
        if (result) {valid=false;break;}
        result=extract;
      }
      if (!valid || !result) continue;
    }
    if (!result->hasOneUse()) continue;
    auto *write=dyn_cast<CallInst>(*result->user_begin());
    if (!stack(write,Intrinsic::write_register) || write->arg_size()!=2 ||
        write->getArgOperand(1)!=result || write->getParent()!=source.getParent()) continue;
    bool closed=true;
    for (Instruction *next=source.getNextNonDebugInstruction();next!=write;
         next=next->getNextNonDebugInstruction()) {
      // Clang inserts range assumptions for scalar flag outputs before
      // writing its fixed stack variable. These comparisons and assumptions
      // do not change the stack; the stack result still has just one use.
      if (!next || (!isa<ExtractValueInst>(next) && !isa<ICmpInst>(next) &&
                    !isa<AssumeInst>(next))) {closed=false;break;}
    }
    if (closed) return {read,write};
  }
  return {};
}

// Follow a projected register field through SSA aggregates and merges. Every
// leaf must be a stack read, every use of those leaves must be transport to
// this one write, and every path between read and write must preserve RSP.
// The proof is over IR values/CFG edges, not source assembly spellings.
// A source-frame binder can retain its proved returning RSP identity on the
// replacement call. The fact belongs to that call site, not every call to a
// native function. Do not accept nonordinary ABI calls or register observers.
inline bool returningStackIdentity(CallInst &call) {
  auto *target=call.getCalledFunction();
  return call.hasFnAttr("ebpfos.asm.stack-identity") && target &&
      !target->isIntrinsic() && !target->isVarArg() && !target->getAddressSpace() &&
      call.getCallingConv()==CallingConv::C && target->getCallingConv()==CallingConv::C &&
      call.getFunctionType()==target->getFunctionType() && !call.isMustTailCall() &&
      !call.getNumOperandBundles() &&
      !call.hasFnAttr(Attribute::NoReturn) && !call.hasFnAttr(Attribute::ReturnsTwice) &&
      !target->hasFnAttribute(Attribute::Naked) && !target->hasFnAttribute(Attribute::NoReturn) &&
      !target->hasFnAttribute(Attribute::ReturnsTwice);
}
inline unsigned closeMergedStackIdentities(Function &function,
    ArrayRef<CallInst *> sourceStackIdentities={}) {
  auto stack=isStackRegisterIntrinsic;
  using Path=std::vector<unsigned>;
  using State=std::pair<Value *,Path>;
  auto prefix=[](ArrayRef<unsigned> a,ArrayRef<unsigned> b) {
    return a.size()<=b.size() && std::equal(a.begin(),a.end(),b.begin());
  };
  SmallVector<CallInst *> writes;
  for (auto &block:function) for (auto &instruction:block)
    if (stack(&instruction,Intrinsic::write_register)) writes.push_back(cast<CallInst>(&instruction));
  unsigned closed=0;
  for (auto *write:writes) {
    if (write->arg_size()!=2) continue;
    std::set<State> active;SmallPtrSet<CallInst *,8> reads;
    std::function<bool(Value *,Path)> trace=[&](Value *value,Path path) {
      State state{value,path};if (!active.insert(state).second) return false;
      auto finish=[&](bool result) {active.erase(state);return result;};
      if (path.empty() && stack(value,Intrinsic::read_register)) {
        reads.insert(cast<CallInst>(value));return finish(true);
      }
      if (auto *extract=dyn_cast<ExtractValueInst>(value)) {
        Path combined(extract->idx_begin(),extract->idx_end());
        combined.insert(combined.end(),path.begin(),path.end());
        return finish(trace(extract->getAggregateOperand(),std::move(combined)));
      }
      if (auto *insert=dyn_cast<InsertValueInst>(value)) {
        auto indices=insert->getIndices();
        if (prefix(indices,path))
          return finish(trace(insert->getInsertedValueOperand(),Path(path.begin()+indices.size(),path.end())));
        if (prefix(path,indices)) return finish(false);
        return finish(trace(insert->getAggregateOperand(),std::move(path)));
      }
      if (auto *phi=dyn_cast<PHINode>(value)) {
        for (Value *input:phi->incoming_values()) if (!trace(input,path)) return finish(false);
        return finish(true);
      }
      if (auto *select=dyn_cast<SelectInst>(value))
        return finish(trace(select->getTrueValue(),path) && trace(select->getFalseValue(),path));
      // Freeze is element-wise for aggregates. This field is unchanged only
      // if its complete trace reaches actual stack reads on every path;
      // poison/undef or an unrelated field still fails that trace below.
      if (auto *freeze=dyn_cast<FreezeInst>(value))
        return finish(trace(freeze->getOperand(0),path));
      return finish(false);
    };
    if (!trace(write->getArgOperand(1),{}) || reads.empty()) continue;
    std::set<State> visited;
    std::function<bool(Value *,Path)> uses=[&](Value *value,Path path) {
      if (!visited.insert({value,path}).second) return true;
      for (User *user:value->users()) {
        if (user==write) {if (!path.empty() || write->getArgOperand(1)!=value) return false;continue;}
        if (auto *insert=dyn_cast<InsertValueInst>(user)) {
          if (insert->getInsertedValueOperand()==value) {
            Path combined(insert->idx_begin(),insert->idx_end());combined.insert(combined.end(),path.begin(),path.end());
            if (!uses(insert,std::move(combined))) return false;
          }
          if (insert->getAggregateOperand()==value && !prefix(insert->getIndices(),path)) {
            if (prefix(path,insert->getIndices()) || !uses(insert,path)) return false;
          }
        } else if (auto *extract=dyn_cast<ExtractValueInst>(user)) {
          auto indices=extract->getIndices();
          if (prefix(indices,path)) {
            if (!uses(extract,Path(path.begin()+indices.size(),path.end()))) return false;
          } else if (prefix(path,indices)) return false;
        } else if (auto *phi=dyn_cast<PHINode>(user)) {
          if (!uses(phi,path)) return false;
        } else if (auto *select=dyn_cast<SelectInst>(user)) {
          if (select->getCondition()==value || !uses(select,path)) return false;
        } else if (auto *freeze=dyn_cast<FreezeInst>(user)) {
          if (!uses(freeze,path)) return false;
        } else return false;
      }
      return true;
    };
    bool safe=true;
    for (auto *read:reads) safe&=uses(read,{});
    if (!safe) continue;
    SmallPtrSet<BasicBlock *,32> reachesWrite;
    SmallVector<BasicBlock *> pending{write->getParent()};
    while (!pending.empty()) {
      auto *block=pending.pop_back_val();
      if (reachesWrite.insert(block).second)
        for (auto *predecessor:predecessors(block)) pending.push_back(predecessor);
    }
    // Check each read independently. A later read on the same path must not
    // hide a stack-changing instruction between an older read and the write.
    for (auto *read:reads) {
      SmallPtrSet<BasicBlock *,16> done,walking;
      std::function<bool(BasicBlock *,Instruction *)> paths=[&](BasicBlock *block,Instruction *start) {
        if (!reachesWrite.count(block)) return true;
        if (!start && done.count(block)) return true;
        if (!walking.insert(block).second) return false;
        auto finish=[&](bool result) {walking.erase(block);if (result && !start) done.insert(block);return result;};
        auto position=start?start->getIterator():block->begin();
        for (;position!=block->end();++position) {
          auto &instruction=*position;
          if (&instruction==write) return finish(true);
          if (auto *call=dyn_cast<CallInst>(&instruction)) {
            if (stack(call,Intrinsic::read_register) || call->getIntrinsicID()==Intrinsic::assume || isa<DbgInfoIntrinsic>(call)) continue;
            auto *assembly=dyn_cast<InlineAsm>(call->getCalledOperand());
            if (assembly && assembly->getAsmString().empty() && call->arg_empty() &&
                (assembly->getConstraintString().empty() || assembly->getConstraintString()=="~{memory}")) continue;
            // A complete source-macro import may carry a per-call proof of
            // its returning stack identity. The caller supplies only imports
            // whose full frame/ABI was checked, never an arbitrary callee.
            if (llvm::is_contained(sourceStackIdentities,call)) continue;
            if (returningStackIdentity(*call)) continue;
            auto *target=call->getCalledFunction();
            if (target && target->hasFnAttribute("ebpfos.asm.stack-identity") && target->hasFnAttribute(Attribute::AlwaysInline)) continue;
            return finish(false);
          }
          if (auto *branch=dyn_cast<CallBrInst>(&instruction)) {
            auto *target=ebpfos::protectedCallTarget(*branch);
            if (target && target->hasFnAttribute("ebpfos.asm.stack-identity")) continue;
            return finish(false);
          }
          if (isa<CallBase>(instruction) || isa<AllocaInst>(instruction) || instruction.mayHaveSideEffects()) return finish(false);
        }
        if (succ_empty(block)) return finish(false);
        for (auto *successor:successors(block)) if (!paths(successor,nullptr)) return finish(false);
        return finish(true);
      };
      if (!paths(read->getParent(),read->getNextNode())) {safe=false;break;}
    }
    if (!safe) continue;
    write->eraseFromParent();
    // Only unobserved aggregate fields still contain these values. Leaving
    // poison in those dead fields lets normal scalar replacement remove them.
    for (auto *read:reads) {read->replaceAllUsesWith(PoisonValue::get(read->getType()));read->eraseFromParent();}
    ++closed;
  }
  return closed;
}
} // namespace asm_lifter
