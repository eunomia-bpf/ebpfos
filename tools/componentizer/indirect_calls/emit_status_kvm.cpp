// SPDX-License-Identifier: GPL-2.0-only
// Reuse the existing ramfs class driver. Emit the actual product status ABI
// from its source BTF/IR signatures; the historical image supplies permanent
// original core symbols as witnesses. No source body is copied or replaced.
#include "checked_dispatch.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include <fstream>
#include <functional>
#include "llvm/IR/IntrinsicInst.h"
using namespace llvm;
int main(int argc,char **argv) {
  bool destructive=argc==7 && StringRef(argv[6])=="destructive";
  if(argc!=6 && !destructive)return 2;
  LLVMContext c;SMDiagnostic error;auto source=getLazyIRFileModule(argv[1],error,c,true);if(!source)return 2;
  Module native("checked_status_driver",c);native.setTargetTriple(source->getTargetTriple());native.setDataLayout(source->getDataLayout());
  native.addModuleFlag(Module::Min,"cf-protection-branch",1);
  native.addModuleFlag(Module::Override,"function_return_thunk_extern",1);
  ebpfos::ImageTypes types(argv[2],native.getDataLayout());std::ifstream input(argv[3]);std::ofstream header(std::string(argv[5])+".h"),defs(argv[5]);
  if(!input || !header || !defs)return 2;
  unsigned count=0;std::string symbol;
  {
    ebpfos::CheckedDispatch dispatch(native,types,true,0,destructive);
    if(destructive)header<<"#define PROTO_DESTRUCTIVE 1\n";
    while(std::getline(input,symbol)) {
      auto *f=source->getFunction(symbol);auto ids=types.image.find(BTF_KIND_FUNC,symbol);
      if(!f || ids.size()!=1 || f->getCallingConv()!=CallingConv::C)return 3;
      unsigned p=types.image.type(ids[0])->type;auto *entry=dispatch.entry(f->getFunctionType(),p);if(!entry)return 3;
      auto *witness=native.getFunction((entry->getName()+"_type").str());if(!witness)return 3;
      auto *original=Function::Create(f->getFunctionType(),GlobalValue::ExternalLinkage,symbol,native);
      original->setAttributes(witness->getAttributes().removeFnAttributes(c));
      entry->addFnAttr(Attribute::NoRedZone);entry->addFnAttr(Attribute::FnRetThunkExtern);entry->addFnAttr("frame-pointer","all");
      for(auto key:{"target-cpu","target-features"})if(f->hasFnAttribute(key))entry->addFnAttr(f->getFnAttribute(key));
      witness->replaceAllUsesWith(original);witness->eraseFromParent();
      header<<"#define PROTO_STATUS_"<<symbol<<" "<<entry->getName().str()<<"\n";
      defs<<"BTF_ID_FLAGS(func, "<<entry->getName().str()<<", KF_SLEEPABLE"
        <<(destructive ? " | KF_DESTRUCTIVE" : "")<<")\n";++count;
    }
  }
  for(auto &f:native)f.setDSOLocal(true);
  if(!count || verifyModule(native,&errs()))return 3;
  std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 3;WriteBitcodeToFile(native,out);
  outs()<<"product_status_entries="<<count<<" historical_core_witnesses=1\n";
}
