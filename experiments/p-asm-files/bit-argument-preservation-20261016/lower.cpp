// SPDX-License-Identifier: GPL-2.0-only
// Family PoC: use the product emitter with the unchanged registered recipes.
#include "tools/componentizer/plan/koperation_emitter.h"
#include "tools/componentizer/btf_image.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext context;SMDiagnostic error;
 auto module=parseIRFile(argv[1],error,context);if(!module)return 3;
 ebpfos::BTF image(argv[3]);if(!image.data)return 4;
 bool after=StringRef(argv[4])=="after";SmallVector<CallInst *,8> sites;
 for(auto &f:*module)for(auto &i:instructions(f))if(auto *call=dyn_cast<CallInst>(&i))
  if(auto *target=call->getCalledFunction();target&&target->getName().starts_with("bit_"))sites.push_back(call);
 if(sites.size()!=8)return 5;
 for(auto *call:sites) {
  unsigned recipe=0;if(call->getCalledFunction()->getName().drop_front(4).getAsInteger(10,recipe)||!recipe||recipe>8)return 6;
  StringRef name=recipe==8 ? "bpf_ebpfos_kop_local_btc64" : recipe>=6 ? "bpf_ebpfos_kop_local_bit64_carry" : "bpf_ebpfos_kop_bit64";
  auto ids=image.find(BTF_KIND_FUNC,name);if(ids.size()!=1)return 7;unsigned id=ids[0];
  IRBuilder<> b(call);b.SetCurrentDebugLocation(call->getDebugLoc());Value *value=nullptr;
  auto *memory=call->getArgOperand(0),*index=call->getArgOperand(1);
  if(after&&recipe>=2&&recipe<=3)value=koperation_data::emitLockedBit64(b,id,memory,index,recipe==3);
  else if(after&&recipe>=4)value=koperation_data::emitLocalBit64(b,id,memory,index,recipe==4||recipe==6,recipe>=6,recipe==8);
  else {
   auto [word,bit]=koperation_data::bit64Word(b,memory,index);
   value=koperation_data::emitKoperation(b,id,(uint64_t(id)<<8)|recipe,{word,bit},64,true,8,recipe!=1);
  }
  call->replaceAllUsesWith(value);call->eraseFromParent();
 }
 if(verifyModule(*module,&errs()))return 8;std::error_code ec;raw_fd_ostream out(argv[2],ec);if(ec)return 9;
 WriteBitcodeToFile(*module,out);outs()<<"bit-family recipes=8 changed_input_contracts="<<(after?7:0)<<'\n';
}
