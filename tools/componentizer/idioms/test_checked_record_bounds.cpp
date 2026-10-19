// SPDX-License-Identifier: GPL-2.0-only
#include "checked_record_bounds.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
int main(int argc,char **argv) {
  using namespace llvm;
  if(argc!=6 && argc!=7)return 2;
  LLVMContext context;SMDiagnostic diagnostic;
  auto module=parseIRFile(argv[1],diagnostic,context),seed=parseIRFile(argv[2],diagnostic,context);
  if(!module || !seed)return 3;
  auto *bindings=seed->getNamedMetadata("ebpfos.koperation.bindings");
  if(!bindings)return 4;
  for(auto *node:bindings->operands())module->getOrInsertNamedMetadata(bindings->getName())->addOperand(node);
  ebpfos::ImageTypes types(argv[3],module->getDataLayout());
  // Append tiny test ABI descriptions in memory. The canonical BTF stays
  // borrowed; its real terminal descriptor and IDs are retained unchanged.
  ebpfos::BTF controls(argv[4]);
  unsigned first=btf__type_cnt(types.image.data);
  if(!controls.data || btf__add_btf(types.image.data,controls.data)<0)return 4;
  for(unsigned id=first;id<btf__type_cnt(types.image.data);++id) {
    auto *type=types.image.type(id);
    types.image.index[{btf_kind(type),types.image.name(id)}].push_back(id);
    if(btf_is_decl_tag(type)) {
      int component=btf_decl_tag(type)->component_idx;
      types.image.storageTags.insert({type->type,component});
      types.image.storageDeclTags[type->type].insert({bool(btf_kflag(type)),component,types.image.name(id)});
    }
  }
  unsigned checks=ebpfos::checkFixedRecordBounds(*module,types);
  if(argc==7) {
    SmallVector<CallInst *,8> traps;
    unsigned trap=component_link::terminalTrapDescriptor(*module,types.image);
    for(Function &function:*module)for(Instruction &instruction:instructions(function))
      if(ebpfos::koperationFunction(instruction)==trap)
        if(auto *call=dyn_cast<CallInst>(&instruction))traps.push_back(call);
    // Host-only diagnostic: keep the actual generated CFG/index comparison;
    // use the host's trap instead of attempting to assemble a BPF KOperation.
    for(auto *call:traps) {
      IRBuilder<> ir(call);ir.SetCurrentDebugLocation(call->getDebugLoc());
      ir.CreateCall(Intrinsic::getDeclaration(module.get(),Intrinsic::trap));
      if(!call->use_empty())return 5;
      call->eraseFromParent();
    }
  }
  if(verifyModule(*module,&errs()))return 6;
  std::error_code error;raw_fd_ostream out(argv[5],error,sys::fs::OF_None);
  if(error)return 7;
  WriteBitcodeToFile(*module,out);
  outs()<<json::Value(json::Object{{"checks",checks}})<<'\n';
}
