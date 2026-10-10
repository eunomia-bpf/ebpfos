// SPDX-License-Identifier: GPL-2.0-only
// Read dependencies from actual nominal alternatives; preserve refusal boundaries.
#include "../static_calls/pass.cpp"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/IR/Verifier.h"
#include <cassert>
int main(int argc,char **argv) {
  if(argc<4)return 2;
  LLVMContext context;SMDiagnostic diagnostic;
  auto module=parseIRFile(argv[1],diagnostic,context);if(!module)return 2;
  Analysis a(*module,argv[2],false);IndirectAnalysis effects(a);
  // Reuse two existing source controls. These are compiler diagnostics,
  // not a new closure fixture or a KVM execution claim.
  StringRef mode(argv[3]);
  bool mismatch=mode=="mismatch",observer=mode=="observer";
  auto *left=module->getNamedGlobal(mismatch ? "source" : "add_operations");
  auto *right=module->getNamedGlobal(mismatch ? "destination" : "unrelated");
  if(!left || !right)return 2;
  auto *f=Function::Create(FunctionType::get(Type::getVoidTy(context),{Type::getInt1Ty(context)},false),
    GlobalValue::InternalLinkage,"read_alternatives_control",*module);
  IRBuilder<> builder(BasicBlock::Create(context,"entry",f));
  auto *merged=builder.CreateSelect(f->getArg(0),left,right);
  auto *load=builder.CreateLoad(PointerType::get(context,0),merged);
  auto *unknown=builder.CreateSelect(f->getArg(0),left,ConstantPointerNull::get(PointerType::get(context,0)));
  auto *unknownLoad=builder.CreateLoad(PointerType::get(context,0),unknown);
  auto *overrun=builder.CreateGEP(builder.getInt8Ty(),merged,builder.getInt64(8));
  auto *overrunLoad=builder.CreateLoad(PointerType::get(context,0),overrun);
  Type *argument=mismatch ? static_cast<Type *>(PointerType::get(context,0)) : builder.getInt64Ty();
  auto *call=builder.CreateCall(FunctionType::get(builder.getInt64Ty(),{argument},false),load,
    {Constant::getNullValue(argument)});
  builder.CreateRetVoid();
  assert(!a.objectType(merged)); // No new nominal pointer authority.
  assert(!effects.residence(merged,load).first);
  auto alternatives=effects.readResidences(merged,load);
  assert(alternatives.size()==2);
  assert(effects.readResidences(unknown,unknownLoad).empty());
  assert(effects.readResidences(overrun,overrunLoad).empty());
  // The two unsupported addresses test discovery above. Remove their unused
  // loads so this lowering control has exactly the supported source readers.
  overrunLoad->eraseFromParent();cast<Instruction>(overrun)->eraseFromParent();
  unknownLoad->eraseFromParent();cast<Instruction>(unknown)->eraseFromParent();
  if(observer) {
    builder.SetInsertPoint(call);
    auto *observed=builder.CreateLoad(PointerType::get(context,0),left);
    builder.CreateICmpUGT(observed,ConstantPointerNull::get(PointerType::get(context,0)),"raw.address.order");
  }
  effects.discover();
  auto values=effects.sourceFlow(load);
  auto site=llvm::find_if(effects.sites,[&](auto &site){return site.call==call;});
  assert(site!=effects.sites.end() && site->fields.size()==2 && site->closed!=mismatch);
  if(mismatch) {
    assert(values.unknown.count("btf_prototype_mismatch"));
  } else {
    std::set<std::string> names;
    for(auto *target:values.targets)names.insert(target->getName().str());
    assert((names==std::set<std::string>{"target_add","target_xor","unrelated_target"}));
    assert(values.unknown.empty());
  }
  assert(!verifyModule(*module,&errs()));
  // Compatible fields share the encoding and dispatch. A raw address observer
  // on either input or an incompatible contract blocks the complete channel.
  setenv("EBPFOS_STATIC_CALL_BTF",argv[2],1);ModuleAnalysisManager manager;
  IndirectLower lower;lower.run(*module,manager);
  bool refused=mismatch || observer || mode=="baseline";
  if(refused) {
    assert(call->getMetadata("ebpfos.unresolved.call"));
    for(auto field:alternatives)assert(!lower.encodedFields.count(field));
  }
  else {
    unsigned dispatchCalls=0;Function *mergedEntry=nullptr;
    for(auto &instruction:instructions(*f))if(auto *lowered=dyn_cast<CallBase>(&instruction))
      if(auto *entry=function(lowered->getCalledOperand());entry && entry->hasFnAttribute("ebpfos.generated")) {
        ++dispatchCalls;mergedEntry=entry;assert(lowered->getMetadata("ebpfos.binding"));
        unsigned directTargets=0;
        for(auto &body:instructions(*entry))if(auto *direct=dyn_cast<CallBase>(&body);direct && !isa<IntrinsicInst>(direct)) {
          assert(function(direct->getCalledOperand()));++directTargets;
        }
        assert(directTargets==3);
        assert(cast<SwitchInst>(entry->getEntryBlock().getTerminator())->getNumCases()==3);
      }
    assert(dispatchCalls==1);
    assert(lower.encodedFields.size()>=2);
    unsigned published=0;
    for(auto *row:module->getNamedMetadata("ebpfos.field.bindings")->operands()) {
      auto *readers=cast<MDNode>(row->getOperand(3));
      bool reader=false;for(auto &value:readers->operands())
        reader |= cast<ValueAsMetadata>(value)->getValue()==f;
      if(reader) {
        ++published;bool registered=false;
        for(auto &value:cast<MDNode>(row->getOperand(4))->operands())
          registered |= cast<ValueAsMetadata>(value)->getValue()==mergedEntry;
        assert(registered);
      }
    }
    assert(published==2);
  }
  assert(!verifyModule(*module,&errs()));
  if(argc>4) {
    std::error_code error;raw_fd_ostream output(argv[4],error);
    if(error)return 2;
    module->print(output,nullptr);
  }
  outs()<<json::Value(json::Object{{"mode",argv[3]},{"fields",2},{"targets",int64_t(values.targets.size())},
    {"prototype_refused",bool(values.unknown.count("btf_prototype_mismatch"))},
    {"unknown_input_refused",true},{"overrun_refused",true},{"nominal_authority_unchanged",true},
    {"dispatch_lowered",!refused},{"raw_observer_refused",observer && refused}})<<'\n';
}
