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
  bool mismatch=StringRef(argv[3])=="mismatch";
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
  assert(effects.readResidences(merged,load).size()==2);
  assert(effects.readResidences(unknown,unknownLoad).empty());
  assert(effects.readResidences(overrun,overrunLoad).empty());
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
  // Multi-field storage still needs a common encoded representation.
  // Discovery must not let CALLX escape when that lowering is unavailable.
  setenv("EBPFOS_STATIC_CALL_BTF",argv[2],1);ModuleAnalysisManager manager;
  IndirectLower lower;lower.run(*module,manager);
  assert(call->getMetadata("ebpfos.unresolved.call"));
  assert(!verifyModule(*module,&errs()));
  outs()<<json::Value(json::Object{{"mode",argv[3]},{"fields",2},{"targets",int64_t(values.targets.size())},
    {"prototype_refused",bool(values.unknown.count("btf_prototype_mismatch"))},
    {"unknown_input_refused",true},{"overrun_refused",true},{"nominal_authority_unchanged",true}})<<'\n';
}
